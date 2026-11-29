import re
import requests
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from urllib.parse import quote_plus
from . import config

TIMEOUT = 8
HEADERS_WEB = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
}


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
        return esperado.issubset(encontrado)
    if len(esperado) < 4:
        articulos = {"a", "an", "the", "el", "la", "los", "las", "un", "una"}
        while palabras_encontradas and palabras_encontradas[0] in articulos:
            palabras_encontradas = palabras_encontradas[1:]
        if palabras_encontradas[: len(palabras_esperadas)] == palabras_esperadas:
            return True

    if esperado.issubset(encontrado):
        return True

    coincidencia = len(esperado & encontrado) / len(esperado)
    similitud = _sim(
        " ".join(palabras_esperadas),
        " ".join(palabras_encontradas),
    )
    return coincidencia >= 0.75 and similitud >= min_similitud


def es_paquete(titulo):
    return bool(
        re.search(
            r"\b(pack|bundle|coleccion|collection|contiene|box\s*set|boxset)\b",
            (titulo or "").casefold(),
        )
    )


def _extraer_portada_google(item):
    links = item.get("volumeInfo", {}).get("imageLinks", {})
    url = (
        links.get("medium")
        or links.get("large")
        or links.get("thumbnail")
        or links.get("smallThumbnail")
        or ""
    )
    return url.replace("http://", "https://").replace("&edge=curl", "")


def _google_lista(titulo, autor, isbn, min_similitud=0.5):
    if isbn:
        q = f"isbn:{isbn}"
    else:
        q = f"intitle:{titulo}" + (f" inauthor:{autor}" if autor else "")
    params = {"q": q, "maxResults": 10}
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
        return []

    filtrados = [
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
    if titulo:
        filtrados.sort(
            key=lambda i: (
                bool(_extraer_portada_google(i)),
                _sim(titulo, i["volumeInfo"].get("title")),
            ),
            reverse=True,
        )
    return filtrados


def _openlibrary_lista(titulo, autor, isbn, min_similitud=0.5):
    params = {
        "limit": 10,
        "fields": "key,title,author_name,first_publish_year,cover_i,subject,ratings_average,ratings_count",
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
        return []

    filtrados = [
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
        filtrados.sort(
            key=lambda doc: (
                bool(doc.get("cover_i")),
                _sim(titulo, doc.get("title")),
            ),
            reverse=True,
        )
    return filtrados


def _buscar_portada_amazon(titulo, autor):
    """Busca la imagen de portada del libro en resultados de Amazon México."""
    q = quote_plus(f"{titulo} {autor} libro".strip())
    url = f"https://www.amazon.com.mx/s?k={q}&i=stripbooks"
    try:
        r = requests.get(url, headers=HEADERS_WEB, timeout=TIMEOUT)
        if not r.ok:
            return ""
        # Imágenes reales de productos en Amazon (m.media-amazon.com/images/I/...)
        matches = re.findall(
            r"https://m\.media-amazon\.com/images/I/[A-Za-z0-9._%-]+\.jpg",
            r.text,
        )
        for img in matches:
            # Limpiar sufijos de miniatura para obtener alta resolución
            limpia = re.sub(r"\._[A-Z0-9_,]+_\.jpg$", ".jpg", img)
            if "sprite" not in limpia.lower() and "icon" not in limpia.lower():
                return limpia
    except requests.RequestException:
        pass
    return ""


def buscar_portada_extra(titulo, autor):
    """Busca portada oficial en Google Books, Open Library y Amazon México."""
    queries = [f"{titulo} {autor}".strip(), titulo]
    for q in queries:
        if not q:
            continue
        try:
            r = requests.get(
                "https://www.googleapis.com/books/v1/volumes",
                params={"q": q, "maxResults": 10},
                timeout=TIMEOUT,
            )
            if r.ok:
                for item in r.json().get("items", []):
                    url = _extraer_portada_google(item)
                    if url:
                        return url
        except requests.RequestException:
            pass

        try:
            r = requests.get(
                "https://openlibrary.org/search.json",
                params={"q": q, "limit": 10, "fields": "cover_i"},
                timeout=TIMEOUT,
            )
            if r.ok:
                for doc in r.json().get("docs", []):
                    if doc.get("cover_i"):
                        return f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-L.jpg"
        except requests.RequestException:
            pass

    return _buscar_portada_amazon(titulo, autor)


def enlaces_compra(titulo, autor="", isbn=""):
    q = f"{titulo} {autor}".strip()
    slug = "-".join(q.lower().split())
    return {
        "Amazon México": f"https://www.amazon.com.mx/s?k={quote_plus(q)}",
        "Mercado Libre": f"https://listado.mercadolibre.com.mx/{quote_plus(slug)}",
    }


def buscar_libro(titulo=None, autor=None, isbn=None, min_similitud=0.5):
    """Devuelve la ficha del libro buscando portada en todas las ediciones y tiendas."""
    if not (titulo or isbn):
        return None

    with ThreadPoolExecutor(max_workers=2) as ex:
        fg = ex.submit(_google_lista, titulo, autor, isbn, min_similitud)
        fo = ex.submit(_openlibrary_lista, titulo, autor, isbn, min_similitud)
        lista_g, lista_o = fg.result(), fo.result()

    if not lista_g and not lista_o and titulo and autor:
        with ThreadPoolExecutor(max_workers=2) as ex:
            fg = ex.submit(_google_lista, titulo, None, None, min_similitud)
            fo = ex.submit(_openlibrary_lista, titulo, None, None, min_similitud)
            lista_g, lista_o = fg.result(), fo.result()

    if not lista_g and not lista_o and titulo and len(titulo.split()) > 3:
        titulo_corto = " ".join(titulo.split()[:3])
        with ThreadPoolExecutor(max_workers=2) as ex:
            fg = ex.submit(_google_lista, titulo_corto, autor, None, min_similitud)
            fo = ex.submit(_openlibrary_lista, titulo_corto, autor, None, min_similitud)
            lista_g, lista_o = fg.result(), fo.result()

    if not lista_g and not lista_o:
        return None

    g = lista_g[0]["volumeInfo"] if lista_g else {}
    o = lista_o[0] if lista_o else {}

    titulo_final = g.get("title") or o.get("title")
    if titulo and not titulos_coinciden(titulo, titulo_final, min_similitud):
        return None

    ids = {
        i["type"]: i["identifier"]
        for i in g.get("industryIdentifiers", [])
    }
    isbn_final = isbn or ids.get("ISBN_13") or ids.get("ISBN_10") or ""

    autores = g.get("authors") or o.get("author_name") or []
    autor_final = ", ".join(autores[:2]) or autor or ""

    generos = g.get("categories") or o.get("subject", [])[:3]
    generos = list(dict.fromkeys(generos))[:3]

    portada = ""
    for item in lista_g:
        portada = _extraer_portada_google(item)
        if portada:
            break
    if not portada:
        for doc in lista_o:
            if doc.get("cover_i"):
                portada = f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-L.jpg"
                break
    if not portada:
        portada = buscar_portada_extra(titulo_final, autor_final)

    calif = g.get("averageRating") or (
        round(float(o["ratings_average"]), 1) if o.get("ratings_average") else None
    )
    num_calif = g.get("ratingsCount") or o.get("ratings_count") or 0

    sinopsis = g.get("description")
    return {
        "titulo": titulo_final,
        "autor": autor_final,
        "sinopsis": sinopsis or "",
        "sinopsis_fuente": "Google Books" if sinopsis else "",
        "fecha": g.get("publishedDate") or str(o.get("first_publish_year") or ""),
        "genero": ", ".join(generos),
        "calificacion": calif,
        "num_calificaciones": num_calif,
        "portada": portada,
        "isbn": isbn_final,
        "compra": enlaces_compra(titulo_final, autor_final, isbn_final),
    }