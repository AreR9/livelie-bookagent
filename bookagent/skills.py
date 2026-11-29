from . import books_api, db, llm, vision

SYSTEM_REC = (
    "Eres un librero experto. Recomienda libros reales y conocidos. Responde "
    'SOLO con JSON: {"libros": [{"titulo": "...", "autor": "..."}]}. Sin texto extra.'
)

SYSTEM_FICHA = (
    "Eres un bibliotecario experto. Completa la ficha bibliográfica real del libro indicado. "
    "Responde SOLO con JSON válido con estas claves exactas: "
    '{"titulo": "...", "autor": "...", "genero": "...", "fecha": "año de publicación", '
    '"sinopsis": "sinopsis clara en español de 3 a 4 líneas"}. Sin texto extra.'
)


def bienvenida(agente):
    return (
        f"¡Hola, {agente.nombre}! Soy tu agente de librería. Puedo recomendarte "
        "3 libros reales según tus géneros favoritos, guardar tu estantería (quiero leer, "
        "leyendo y terminado) y reconocer en vivo cualquier libro con tu cámara."
    )


def recomendar(agente, generos, excluir=()):
    """El LLM propone; la API verifica. Devuelve hasta 3 fichas reales."""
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
                llm.chat(mensajes, temperature=0.7, max_tokens=1000)
            )
        except ValueError:
            continue

        for item in datos.get("libros", []):
            titulo = item.get("titulo", "")
            if not titulo or titulo.lower() in vistos:
                continue
            vistos.add(titulo.lower())
            libro = books_api.buscar_libro(
                titulo=titulo, autor=item.get("autor"), min_similitud=0.5
            )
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
    return _completar_ficha_con_ia(libro, titulo, "")


def estanteria(agente, estado):
    return db.listar(agente.usuario_id, estado)


def mover(agente, libro_id, estado):
    db.mover(agente.usuario_id, libro_id, estado)


def quitar(agente, libro_id):
    db.quitar(agente.usuario_id, libro_id)


def _completar_ficha_con_ia(libro, titulo, autor):
    """Si falta sinopsis, género o el catálogo no lo encontró, Groq rellena toda la ficha."""
    necesita_ia = (
        not libro
        or not libro.get("sinopsis")
        or libro.get("sinopsis") == "Sin sinopsis disponible."
        or libro.get("genero") == "Sin género"
    )
    if not necesita_ia:
        return libro

    titulo_base = (libro or {}).get("titulo") or titulo
    autor_base = (libro or {}).get("autor") or autor or "Desconocido"

    try:
        datos_ia = llm.extraer_json(
            llm.chat(
                [
                    {"role": "system", "content": SYSTEM_FICHA},
                    {
                        "role": "user",
                        "content": f"Libro: {titulo_base}\nAutor: {autor_base}",
                    },
                ],
                temperature=0.2,
                max_tokens=500,
            )
        )
    except Exception:
        datos_ia = {}

    if not libro:
        titulo_final = datos_ia.get("titulo") or titulo_base
        autor_final = datos_ia.get("autor") or autor_base
        return {
            "titulo": titulo_final,
            "autor": autor_final,
            "sinopsis": datos_ia.get("sinopsis") or "Sin sinopsis disponible.",
            "sinopsis_fuente": "Agente IA",
            "fecha": str(datos_ia.get("fecha") or "Fecha no disponible"),
            "genero": datos_ia.get("genero") or "Literatura",
            "calificacion": None,
            "num_calificaciones": 0,
            "portada": "",
            "isbn": "",
            "compra": books_api.enlaces_compra(titulo_final, autor_final),
        }

    # Rellenar solo los campos que venían vacíos en el catálogo
    if not libro.get("sinopsis") or libro["sinopsis"] == "Sin sinopsis disponible.":
        if datos_ia.get("sinopsis"):
            libro["sinopsis"] = datos_ia["sinopsis"]
            libro["sinopsis_fuente"] = "Agente IA"
    if libro.get("genero") == "Sin género" and datos_ia.get("genero"):
        libro["genero"] = datos_ia["genero"]
    if libro.get("fecha") == "Fecha no disponible" and datos_ia.get("fecha"):
        libro["fecha"] = str(datos_ia["fecha"])
    if libro.get("autor") == "Autor desconocido" and datos_ia.get("autor"):
        libro["autor"] = datos_ia["autor"]

    return libro


def reconocer(agente, frame, usar_vision=True):
    """Identifica el libro en cámara y garantiza que todos los campos vengan llenos."""
    if not usar_vision:
        return None

    isbn = vision.leer_isbn(frame)
    datos = vision.identificar_portada(frame)

    if not datos and not isbn:
        return None

    fuente = (datos or {}).get("fuente", "Groq Vision")
    titulo = (datos or {}).get("titulo", "").strip()
    autor = (datos or {}).get("autor", "").strip()

    libro = None
    if isbn:
        libro = books_api.buscar_libro(isbn=isbn, min_similitud=0.45)
    if not libro and titulo:
        libro = books_api.buscar_libro(titulo=titulo, autor=autor, min_similitud=0.45)
    if not libro and titulo:
        libro = books_api.buscar_libro(titulo=titulo, min_similitud=0.35)

    libro = _completar_ficha_con_ia(libro, titulo, autor)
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