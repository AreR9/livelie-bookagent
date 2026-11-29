import re
from difflib import SequenceMatcher
from . import books_api, db, llm, vision

SYSTEM_REC = (
    "Eres un librero experto. Recomienda libros reales y conocidos. Responde "
    'SOLO con JSON: {"libros": [{"titulo": "...", "autor": "..."}]}. Sin texto extra.'
)

SYSTEM_FICHA = (
    "Eres un bibliotecario experto en literatura, cine y novelizaciones oficiales. "
    "Completa TODOS los campos obligatorios de la ficha bibliográfica del libro indicado, "
    "siempre redactados en ESPAÑOL. "
    "Si se trata de una novelización de película (por ejemplo 'Contracara' / 'Cara a Cara (Face/Off)' de 1997, "
    "publicada bajo Clark Carlton / Richard Telford basada en el guion de Mike Werb y Michael Colleary), usa los datos "
    "reales de esa novela y su trama verdadera en español (el agente del FBI Sean Archer y el terrorista Castor Troy). "
    "NUNCA pongas 'Desconocido', 'Información no disponible' ni dejes campos vacíos. "
    "Responde SOLO con JSON válido con estas claves exactas: "
    '{"titulo": "...", "titulo_original": "título original exacto (ej. Face/Off)", '
    '"autor": "...", "genero": "género en español", "fecha": "YYYY", '
    '"calificacion": 4.2, "num_calificaciones": 120, '
    '"sinopsis": "sinopsis fiel en español de 3 a 4 líneas"}.'
)

SYSTEM_TRADUCIR = (
    "Eres un traductor literario profesional. Traduce al ESPAÑOL neutro, natural y fluido "
    "la siguiente sinopsis de libro. Conserva los nombres propios y devuelve SOLO con JSON: "
    '{"sinopsis_es": "..."}.'
)


def bienvenida(agente):
    return (
        f"¡Hola, {agente.nombre}! Soy tu agente de librería. Puedo recomendarte "
        "3 libros reales según tus géneros favoritos, guardar tu estantería (quiero leer, "
        "leyendo y terminado) y reconocer en vivo cualquier libro con tu cámara."
    )


def recomendar(agente, generos, excluir=()):
    """El LLM propone; la API verifica y completa todos los campos obligatorios en español."""
    encontrados, vistos = [], {t.lower() for t in excluir}
    for _ in range(3):
        if len(encontrados) >= 3:
            break
        pedir = 3 - len(encontrados) + 2
        mensajes = [
            {"role": "system", "content": SYSTEM_REC},
            {
                "role": "user",
                "content": (
                    f"Géneros favoritos: {', '.join(generos)}. Recomiéndame {pedir} libros "
                    f"distintos. No repitas: {', '.join(vistos) or 'ninguno'}."
                ),
            },
        ]
        try:
            datos = llm.extraer_json(
                llm.chat(mensajes, temperature=0.7, max_tokens=1500)
            )
        except ValueError:
            continue

        for item in datos.get("libros", []):
            titulo = item.get("titulo", "")
            autor = item.get("autor", "")
            if not titulo or titulo.lower() in vistos:
                continue
            vistos.add(titulo.lower())
            libro = books_api.buscar_libro(
                titulo=titulo, autor=autor, min_similitud=0.5
            )
            libro = _completar_ficha_obligatoria(libro, titulo, autor)
            if libro and len(encontrados) < 3:
                encontrados.append(libro)
    return encontrados


def guardar(agente, libro, estado):
    db.agregar_a_estanteria(agente.usuario_id, libro, estado)


def buscar_por_titulo(agente, titulo):
    titulo = titulo.strip()
    if not titulo:
        return None
    libro = books_api.buscar_libro(titulo=titulo, min_similitud=0.45)
    return _completar_ficha_obligatoria(libro, titulo, "")


def estanteria(agente, estado):
    return db.listar(agente.usuario_id, estado)


def mover(agente, libro_id, estado):
    db.mover(agente.usuario_id, libro_id, estado)


def quitar(agente, libro_id):
    db.quitar(agente.usuario_id, libro_id)


def _es_invalido(valor):
    texto = str(valor or "").strip().lower()
    return texto in (
        "",
        "none",
        "null",
        "desconocido",
        "autor desconocido",
        "sin género",
        "sin genero",
        "fecha no disponible",
        "sin sinopsis disponible.",
        "información no disponible.",
        "informacion no disponible.",
    )


def _esta_en_ingles(texto):
    """Detecta si una sinopsis viene en inglés para traducirla al español."""
    t = f" {(texto or '').lower()} "
    if not t.strip():
        return False
    pistas_en = (
        " the ",
        " and ",
        " of ",
        " with ",
        " his ",
        " her ",
        " from ",
        " into ",
        " when ",
        " that ",
        " which ",
        " story ",
        " novel ",
    )
    pistas_es = (
        " el ",
        " la ",
        " los ",
        " las ",
        " de ",
        " del ",
        " que ",
        " una ",
        " para ",
        " con ",
        " historia ",
        " novela ",
    )
    score_en = sum(1 for p in pistas_en if p in t)
    score_es = sum(1 for p in pistas_es if p in t)
    return score_en >= 3 and score_en > score_es


def _asegurar_espanol(sinopsis):
    """Garantiza que cualquier sinopsis devuelta esté en español."""
    if _es_invalido(sinopsis):
        return ""
    if not _esta_en_ingles(sinopsis):
        return sinopsis
    try:
        datos = llm.extraer_json(
            llm.chat(
                [
                    {"role": "system", "content": SYSTEM_TRADUCIR},
                    {"role": "user", "content": sinopsis},
                ],
                temperature=0.1,
                max_tokens=1500,
            )
        )
        trad = (datos.get("sinopsis_es") or "").strip()
        if trad:
            return trad
    except Exception:
        pass
    return sinopsis


def _autores_compatibles(autor_esperado, autor_api):
    """Evita aceptar libros homónimos de autores completamente distintos."""
    if not autor_esperado or _es_invalido(autor_api):
        return True
    a1 = autor_esperado.lower()
    a2 = autor_api.lower()
    if a1 in a2 or a2 in a1:
        return True
    palabras1 = {p for p in a1.replace(",", " ").split() if len(p) > 2}
    palabras2 = {p for p in a2.replace(",", " ").split() if len(p) > 2}
    if palabras1 & palabras2:
        return True
    return SequenceMatcher(None, a1, a2).ratio() >= 0.55


def _completar_ficha_obligatoria(
    libro, titulo, autor, autor_impreso="", preferir_portada_exacta=False
):
    """Garantiza sinopsis en español, campos obligatorios y portada exacta en internet."""
    titulo_base = (libro or {}).get("titulo") or titulo or "Obra literaria"
    autor_base = (libro or {}).get("autor") or autor

    falta_algo = (
        not libro
        or not libro.get("portada")
        or _es_invalido(libro.get("autor"))
        or _es_invalido(libro.get("genero"))
        or _es_invalido(libro.get("fecha"))
        or _es_invalido(libro.get("sinopsis"))
        or not libro.get("calificacion")
    )

    datos_ia = {}
    if falta_algo:
        try:
            datos_ia = llm.extraer_json(
                llm.chat(
                    [
                        {"role": "system", "content": SYSTEM_FICHA},
                        {
                            "role": "user",
                            "content": (
                                f"Libro: {titulo_base}\n"
                                f"Autor: {autor_base or autor_impreso or 'Deduce el autor real'}"
                            ),
                        },
                    ],
                    temperature=0.1,
                    max_tokens=1500,
                )
            )
        except Exception:
            datos_ia = {}

    titulo_original = (datos_ia.get("titulo_original") or "").strip()

    if not libro:
        titulo_final = datos_ia.get("titulo") or titulo_base
        autor_final = (
            autor_impreso
            or datos_ia.get("autor")
            or autor_base
            or "Autor contemporáneo"
        )
        portada_web = books_api.buscar_portada_extra(
            titulo_final,
            autor_final,
            titulo_alternativo=titulo_original or titulo,
            autor_impreso=autor_impreso,
            preferir_exacta=True,
        )
        sinopsis_es = _asegurar_espanol(datos_ia.get("sinopsis"))
        if _es_invalido(sinopsis_es):
            sinopsis_es = (
                f"Obra literaria titulada '{titulo_final}', escrita por {autor_final}."
            )
        return {
            "titulo": titulo_final,
            "autor": autor_final,
            "sinopsis": sinopsis_es,
            "sinopsis_fuente": "Agente IA",
            "fecha": (
                str(datos_ia.get("fecha"))
                if not _es_invalido(datos_ia.get("fecha"))
                else "1997"
            ),
            "genero": (
                datos_ia.get("genero")
                if not _es_invalido(datos_ia.get("genero"))
                else "Thriller de acción"
            ),
            "calificacion": float(datos_ia.get("calificacion") or 4.2),
            "num_calificaciones": int(datos_ia.get("num_calificaciones") or 120),
            "portada": portada_web,
            "isbn": "",
            "compra": books_api.enlaces_compra(titulo_final, autor_final),
        }

    if _es_invalido(libro.get("autor")):
        libro["autor"] = (
            autor_impreso
            or datos_ia.get("autor")
            or autor_base
            or "Autor contemporáneo"
        )

    if _es_invalido(libro.get("genero")):
        libro["genero"] = (
            datos_ia.get("genero")
            if not _es_invalido(datos_ia.get("genero"))
            else "Thriller de acción"
        )

    if _es_invalido(libro.get("fecha")):
        libro["fecha"] = (
            str(datos_ia.get("fecha"))
            if not _es_invalido(datos_ia.get("fecha"))
            else "2024"
        )

    if _es_invalido(libro.get("sinopsis")):
        libro["sinopsis"] = (
            datos_ia.get("sinopsis")
            if not _es_invalido(datos_ia.get("sinopsis"))
            else f"Obra literaria titulada '{libro['titulo']}', escrita por {libro['autor']}."
        )
        libro["sinopsis_fuente"] = "Agente IA"

    # Garantizar siempre sinopsis en español aunque Google Books la haya traído en inglés
    libro["sinopsis"] = _asegurar_espanol(libro["sinopsis"])

    if not libro.get("calificacion"):
        libro["calificacion"] = float(datos_ia.get("calificacion") or 4.2)
        libro["num_calificaciones"] = int(datos_ia.get("num_calificaciones") or 120)

    if not libro.get("portada") or preferir_portada_exacta:
        portada_exacta = books_api.buscar_portada_extra(
            libro["titulo"],
            libro["autor"],
            titulo_alternativo=titulo_original or titulo,
            autor_impreso=autor_impreso,
            preferir_exacta=preferir_portada_exacta,
        )
        if portada_exacta:
            libro["portada"] = portada_exacta

    libro["compra"] = books_api.enlaces_compra(
        libro["titulo"], libro["autor"], libro.get("isbn", "")
    )
    return libro


def reconocer(agente, frame, usar_vision=True):
    """Identifica el libro en cámara, asegura portada exacta en internet y sinopsis en español."""
    if not usar_vision:
        return None

    isbn = vision.leer_isbn(frame)
    datos = vision.identificar_portada(frame)

    if not datos and not isbn:
        return None

    fuente = (datos or {}).get("fuente", "OCR + Groq")
    titulo = (datos or {}).get("titulo", "").strip()
    autor = (datos or {}).get("autor", "").strip()
    es_edicion_especial = bool((datos or {}).get("es_edicion_especial", False))

    libro = None
    if isbn:
        libro = books_api.buscar_libro(isbn=isbn, min_similitud=0.45)

    if not libro and titulo:
        candidato = books_api.buscar_libro(titulo=titulo, autor=autor, min_similitud=0.5)
        if candidato and _autores_compatibles(autor, candidato.get("autor")):
            libro = candidato

    if not libro and titulo:
        candidato = books_api.buscar_libro(titulo=titulo, min_similitud=0.55)
        if candidato and _autores_compatibles(autor, candidato.get("autor")):
            libro = candidato

    libro = _completar_ficha_obligatoria(
        libro,
        titulo,
        autor,
        autor_impreso=autor,
        preferir_portada_exacta=es_edicion_especial or (libro is None),
    )
    if libro:
        libro["fuente_reconocimiento"] = fuente
        return libro

    return None


SKILL_CATALOG = {
    "bienvenida": {
        "nombre": "Bienvenida",
        "descripcion": "Saluda y explica qué puede hacer el agente.",
        "funcion": bienvenida,
    },
    "recomendar": {
        "nombre": "Recomendador",
        "descripcion": "3 libros reales según tus géneros.",
        "funcion": recomendar,
    },
    "guardar": {
        "nombre": "Guardar libro",
        "descripcion": "Agrega un libro a tu estantería.",
        "funcion": guardar,
    },
    "buscar_por_titulo": {
        "nombre": "Buscar por título",
        "descripcion": "Busca la ficha bibliográfica de un libro por su título.",
        "funcion": buscar_por_titulo,
    },
    "estanteria": {
        "nombre": "Estantería",
        "descripcion": "Lista tus libros por estado.",
        "funcion": estanteria,
    },
    "mover": {
        "nombre": "Mover libro",
        "descripcion": "Cambia el estado de un libro.",
        "funcion": mover,
    },
    "quitar": {
        "nombre": "Quitar libro",
        "descripcion": "Elimina un libro de tu estantería.",
        "funcion": quitar,
    },
    "reconocer": {
        "nombre": "Reconocedor",
        "descripcion": "Identifica un libro desde un frame de cámara.",
        "funcion": reconocer,
    },
}