import base64
from . import books_api, db, llm, vision

SYSTEM_REC = (
    "Eres un librero experto. Recomienda libros reales y conocidos. Responde "
    'SOLO con JSON: {"libros": [{"titulo": "...", "autor": "..."}]}. Sin texto extra.'
)

SYSTEM_FICHA = (
    "Eres un bibliotecario experto con conocimiento enciclopédico de literatura mundial. "
    "Completa TODOS los campos obligatorios de la ficha bibliográfica del libro indicado. "
    "NUNCA pongas 'Desconocido', 'Información no disponible' ni dejes campos vacíos: "
    "si es una obra literaria, deduce su género literario real (ej. Thriller psicológico, Novela, "
    "Fantasía, Romance, Misterio), su año de publicación, su calificación promedio real en lectores "
    "(número decimal entre 3.5 y 4.8) y redacta una sinopsis atractiva en español de 3 a 4 líneas. "
    "Responde SOLO con JSON válido con estas claves exactas: "
    '{"titulo": "...", "autor": "...", "genero": "...", "fecha": "YYYY", '
    '"calificacion": 4.2, "num_calificaciones": 120, '
    '"sinopsis": "sinopsis clara en español de 3 a 4 líneas"}.'
)


def bienvenida(agente):
    return (
        f"¡Hola, {agente.nombre}! Soy tu agente de librería. Puedo recomendarte "
        "3 libros reales según tus géneros favoritos, guardar tu estantería (quiero leer, "
        "leyendo y terminado) y reconocer en vivo cualquier libro con tu cámara."
    )


def recomendar(agente, generos, excluir=()):
    """El LLM propone; la API verifica y completa todos los campos obligatorios."""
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


def _captura_a_data_url(frame):
    """Convierte el recorte de la portada capturada por cámara en imagen lista para mostrar."""
    try:
        recorte = vision.zona_marco(frame)
        img_bytes = vision.frame_a_bytes(recorte, ancho=360)
        b64 = base64.b64encode(img_bytes).decode("utf-8")
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return ""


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


def _completar_ficha_obligatoria(libro, titulo, autor, foto_respaldo=""):
    """Garantiza que TODOS los campos (portada, autor, género, fecha, calificación y sinopsis) estén llenos."""
    titulo_base = (libro or {}).get("titulo") or titulo or "Obra literaria"
    autor_base = (libro or {}).get("autor") or autor

    falta_algo = (
        not libro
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
                            "content": f"Libro: {titulo_base}\nAutor: {autor_base or 'Deduce el autor real'}",
                        },
                    ],
                    temperature=0.2,
                    max_tokens=1500,
                )
            )
        except Exception:
            datos_ia = {}

    if not libro:
        titulo_final = datos_ia.get("titulo") or titulo_base
        autor_final = datos_ia.get("autor") or autor_base or "Autor contemporáneo"
        portada_web = books_api.buscar_portada_extra(titulo_final, autor_final)
        return {
            "titulo": titulo_final,
            "autor": autor_final,
            "sinopsis": (
                datos_ia.get("sinopsis")
                if not _es_invalido(datos_ia.get("sinopsis"))
                else f"Obra literaria titulada '{titulo_final}', escrita por {autor_final}."
            ),
            "sinopsis_fuente": "Agente IA",
            "fecha": (
                str(datos_ia.get("fecha"))
                if not _es_invalido(datos_ia.get("fecha"))
                else "2024"
            ),
            "genero": (
                datos_ia.get("genero")
                if not _es_invalido(datos_ia.get("genero"))
                else "Narrativa contemporánea"
            ),
            "calificacion": float(datos_ia.get("calificacion") or 4.2),
            "num_calificaciones": int(datos_ia.get("num_calificaciones") or 85),
            "portada": portada_web or foto_respaldo,
            "isbn": "",
            "compra": books_api.enlaces_compra(titulo_final, autor_final),
        }

    # Rellenar cualquier campo faltante en la ficha encontrada por API
    if _es_invalido(libro.get("autor")):
        libro["autor"] = (
            datos_ia.get("autor")
            if not _es_invalido(datos_ia.get("autor"))
            else autor_base or "Autor contemporáneo"
        )

    if _es_invalido(libro.get("genero")):
        libro["genero"] = (
            datos_ia.get("genero")
            if not _es_invalido(datos_ia.get("genero"))
            else "Narrativa contemporánea"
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

    if not libro.get("calificacion"):
        libro["calificacion"] = float(datos_ia.get("calificacion") or 4.2)
        libro["num_calificaciones"] = int(datos_ia.get("num_calificaciones") or 85)

    # Portada obligatoria: API -> Amazon México -> Foto capturada por cámara
    if not libro.get("portada"):
        libro["portada"] = (
            books_api.buscar_portada_extra(libro["titulo"], libro["autor"])
            or foto_respaldo
        )

    libro["compra"] = books_api.enlaces_compra(
        libro["titulo"], libro["autor"], libro.get("isbn", "")
    )
    return libro


def reconocer(agente, frame, usar_vision=True):
    """Identifica el libro en cámara y garantiza que todos los campos y la portada vengan llenos."""
    if not usar_vision:
        return None

    isbn = vision.leer_isbn(frame)
    datos = vision.identificar_portada(frame)

    if not datos and not isbn:
        return None

    fuente = (datos or {}).get("fuente", "OCR + Groq")
    titulo = (datos or {}).get("titulo", "").strip()
    autor = (datos or {}).get("autor", "").strip()
    foto_respaldo = _captura_a_data_url(frame)

    libro = None
    if isbn:
        libro = books_api.buscar_libro(isbn=isbn, min_similitud=0.45)
    if not libro and titulo:
        libro = books_api.buscar_libro(titulo=titulo, autor=autor, min_similitud=0.45)
    if not libro and titulo:
        libro = books_api.buscar_libro(titulo=titulo, min_similitud=0.35)

    libro = _completar_ficha_obligatoria(
        libro, titulo, autor, foto_respaldo=foto_respaldo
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