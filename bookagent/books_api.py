import re
import json
import requests
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus, urlencode
from urllib.request import urlopen
from . import config

TIMEOUT = 8


def _sim(a, b):
    return SequenceMatcher(None, (a or "").lower(), (b or "").lower()).ratio()


def titulos_coinciden(titulo, candidato, min_similitud=0.68):
    def normalizar(texto):
        texto = unicodedata.normalize("NFKD", (texto or "").casefold())
        texto = "".join(
            caracter for caracter in texto if not unicodedata.combining(caracter)
        )
        return re.findall(r"[a-z0-9]+", texto)

    palabras_esperadas = normalizar(titulo)
    palabras_encontradas = normalizar(candidato)
    esperado = set(palabras_esperadas)
    encontrado = set(palabras_encontradas)
    if not esperado or not encontrado:
        return False
    if palabras_esperadas == palabras_encontradas:
        return True
    if len(esperado) == 1:
        return False
    if len(esperado) < 4:
        articulos = {"a", "an", "the", "el", "la", "los", "las", "un", "una"}
        while palabras_encontradas and palabras_encontradas[0] in articulos:
            palabras_encontradas = palabras_encontradas[1:]
        return palabras_encontradas[: len(palabras_esperadas)] == palabras_esperadas

    if esperado.issubset(encontrado):
        posicion = 0
        for palabra in palabras_encontradas:
            if palabra == palabras_esperadas[posicion]:
                posicion += 1
                if posicion == len(palabras_esperadas):
                    return True

    coincidencia = len(esperado & encontrado) / len(esperado)
    similitud = _sim(
        " ".join(palabras_esperadas),
        " ".join(palabras_encontradas),
    )
    return coincidencia >= 0.8 and similitud >= min_similitud


def es_paquete(titulo):
    return bool(
        re.search(
            r"\b(pack|bundle|coleccion|collection|contiene|box\s*set|boxset)\b",
            (titulo or "").casefold(),
        )
    )


def _google(titulo, autor, isbn, min_similitud=0.68):
    if isbn:
        q = f"isbn:{isbn}"
    else:
        q = f"intitle:{titulo}" + (f" inauthor:{autor}" if autor else "")
    params = {"q": q, "maxResults": 5}
    if config.GOOGLE_KEY:
        params["key"] = config.GOOGLE_KEY
    try:
        r = requests.get(
            "https://www.googleapis.com/books/v1/volumes",
            params=params,
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        items = r.json().get("items", [])
    except requests.RequestException:
        return None

    if not items:
        return None
    items = [
        item
        for item in items
        if not es_paquete(item.get("volumeInfo", {}).get("title"))
        and (
            isbn
            or not titulo
            or titulos_coinciden(
                titulo,
                item.get("volumeInfo", {}).get("title"),
                min_similitud,
            )
        )
    ]
    if not items:
        return None
    if titulo:
        items.sort(
            key=lambda i: _sim(titulo, i["volumeInfo"].get("title")),
            reverse=True,
        )
    return items[0]["volumeInfo"]


def _openlibrary(titulo, autor, isbn, min_similitud=0.68):
    params = {
        "limit": 5,
        "fields": "key,title,author_name,first_publish_year,cover_i,subject",
    }
    if isbn:
        params["isbn"] = isbn
    else:
        params["title"] = titulo
        if autor:
            params["author"] = autor
    try:
        r = requests.get(
            "https://openlibrary.org/search.json",
            params=params,
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        docs = r.json().get("docs", [])
    except requests.RequestException:
        return None
    docs = [
        doc
        for doc in docs
        if not es_paquete(doc.get("title"))
        and (
            isbn
            or not titulo
            or titulos_coinciden(titulo, doc.get("title"), min_similitud)
        )
    ]
    if titulo:
        docs.sort(key=lambda doc: _sim(titulo, doc.get("title")), reverse=True)
    return docs[0] if docs else None


def enlaces_compra(titulo, autor="", isbn=""):
    q = f"{titulo} {autor}".strip()
    slug = "-".join(q.lower().split())
    return {
        "Amazon México": f"https://www.amazon.com.mx/s?k={quote_plus(q)}",
        "Mercado Libre": f"https://listado.mercadolibre.com.mx/{quote_plus(slug)}",
       
    }

def buscar_libro(titulo=None, autor=None, isbn=None, min_similitud=0.68):
    """Devuelve la ficha oficial del libro o None si no lo encuentra."""
    if not (titulo or isbn):
        return None

    with ThreadPoolExecutor(max_workers=2) as ex:
        fg = ex.submit(_google, titulo, autor, isbn, min_similitud)
        fo = ex.submit(_openlibrary, titulo, autor, isbn, min_similitud)
        g, o = fg.result() or {}, fo.result() or {}

    # Si no encontró nada con autor, reintenta buscando solo por título
    if not g and not o and titulo and autor:
        with ThreadPoolExecutor(max_workers=2) as ex:
            fg = ex.submit(_google, titulo, None, None, min_similitud)
            fo = ex.submit(_openlibrary, titulo, None, None, min_similitud)
            g, o = fg.result() or {}, fo.result() or {}

    # Si sigue sin encontrar y el título es largo (ej. con subtítulo o "Parte 1"), busca las primeras 3 palabras
    if not g and not o and titulo and len(titulo.split()) > 3:
        titulo_corto = " ".join(titulo.split()[:3])
        with ThreadPoolExecutor(max_workers=2) as ex:
            fg = ex.submit(_google, titulo_corto, autor, None, min_similitud)
            fo = ex.submit(_openlibrary, titulo_corto, autor, None, min_similitud)
            g, o = fg.result() or {}, fo.result() or {}

    if not g and not o:
        return None

    titulo_final = g.get("title") or o.get("title")
    if titulo and not titulos_coinciden(titulo, titulo_final, min_similitud):
        return None

    ids = {
        i["type"]: i["identifier"]
        for i in g.get("industryIdentifiers", [])
    }
    isbn_final = isbn or ids.get("ISBN_13") or ids.get("ISBN_10") or ""

    autores = g.get("authors") or o.get("author_name") or []
    autor_final = ", ".join(autores[:2]) or "Autor desconocido"

    generos = g.get("categories") or o.get("subject", [])[:3]
    generos = list(dict.fromkeys(generos))[:3]

    portada = (
        g.get("imageLinks", {})
        .get("thumbnail", "")
        .replace("http://", "https://")
    )
    if not portada and o.get("cover_i"):
        portada = f"https://covers.openlibrary.org/b/id/{o['cover_i']}-L.jpg"

    sinopsis = g.get("description")
    return {
        "titulo": titulo_final,
        "autor": autor_final,
        "sinopsis": sinopsis or "Sin sinopsis disponible.",
        "sinopsis_fuente": "Google Books" if sinopsis else "",
        "fecha": g.get("publishedDate")
        or str(o.get("first_publish_year") or "")
        or "Fecha no disponible",
        "genero": ", ".join(generos) or "Sin género",
        "calificacion": g.get("averageRating"),
        "num_calificaciones": g.get("ratingsCount", 0),
        "portada": portada,
        "isbn": isbn_final,
        "compra": enlaces_compra(titulo_final, autor_final, isbn_final),
    }