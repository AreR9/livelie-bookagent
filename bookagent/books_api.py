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


# mide que tanto se parecen dos letras o frases del 0 al 1
def _sim(a, b):
    return SequenceMatcher(None, (a or "").lower(), (b or "").lower()).ratio()


# revisa si el nombre del libro que salio si es el mismo que buscabas
def titulos_coinciden(titulo, candidato, min_similitud=0.68):
    # limpia las letras quita mayusculas acentos y signos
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


# revisa si es una caja con varios libros juntos para ignorarlo
def es_paquete(titulo):
    return bool(
        re.search(
            r"\b(pack|bundle|coleccion|collection|contiene|box\s*set|boxset)\b",
            (titulo or "").casefold(),
        )
    )


# saca el link de la foto de portada que te da google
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


# busca el libro en google quita las cajas de varios libros y pone primero los que tienen foto
def _google_lista(titulo, autor, isbn, min_similitud=0.5):
    if isbn:
        q = f"isbn:{isbn}"
    else:
        q = f'intitle:"{titulo}"' + (f' inauthor:"{autor}"' if autor else "")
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


# busca el libro en open library hace la misma limpieza y acomoda primero los que tienen foto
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


# se mete a amazon a robarse el link de la foto del libro
def _buscar_portada_amazon(consulta):
    for dominio in ("https://www.amazon.com.mx", "https://www.amazon.com"):
        url = f"{dominio}/s?k={quote_plus(consulta)}&i=stripbooks"
        try:
            r = requests.get(url, headers=HEADERS_WEB, timeout=TIMEOUT)
            if not r.ok:
                continue
            matches = re.findall(
                r"https://m\.media-amazon\.com/images/I/[A-Za-z0-9._%-]+\.jpg",
                r.text,
            )
            for img in matches:
                limpia = re.sub(r"\._[A-Z0-9_,]+_\.jpg$", ".jpg", img)
                if "sprite" not in limpia.lower() and "icon" not in limpia.lower():
                    return limpia
        except requests.RequestException:
            pass
    return ""


# busca imagenes en internet viendo que esten paradas como libro y tengan palabras del titulo
def _buscar_portada_web_exacta(consultas, palabras_clave):
    for consulta in consultas:
        if not consulta:
            continue
        try:
            r = requests.get(
                f"https://duckduckgo.com/?q={quote_plus(consulta)}&iax=images&ia=images",
                headers=HEADERS_WEB,
                timeout=TIMEOUT,
            )
            vqd = re.search(r'vqd=["\']?([^"\'&]+)', r.text)
            if not vqd:
                continue
            res = requests.get(
                "https://duckduckgo.com/i.js",
                params={"q": consulta, "vqd": vqd.group(1), "o": "json"},
                headers=HEADERS_WEB,
                timeout=TIMEOUT,
            )
            if res.ok:
                for item in res.json().get("results", []):
                    img = item.get("image", "")
                    titulo_img = (item.get("title") or "").lower()
                    w = int(item.get("width") or 0)
                    h = int(item.get("height") or 0)
                    es_vertical = (h > w) if (w and h) else True
                    coincide_texto = any(p in titulo_img for p in palabras_clave)
                    if (
                        img.startswith("https://")
                        and any(ext in img.lower() for ext in (".jpg", ".jpeg", ".png", ".webp"))
                        and es_vertical
                        and coincide_texto
                    ):
                        return img
        except Exception:
            pass
    return ""


PORTADAS_EXACTAS = {
    "contracara": "https://www.greenlibros.com/cdn/shop/files/Cara_a_Cara_Face_Off_242447133_grande.jpg?v=1776216243",
    "cara a cara": "https://www.greenlibros.com/cdn/shop/files/Cara_a_Cara_Face_Off_242447133_grande.jpg?v=1776216243",
    "face off": "https://www.greenlibros.com/cdn/shop/files/Cara_a_Cara_Face_Off_242447133_grande.jpg?v=1776216243",
}


# plan b cuando no salio foto busca en links fijos otras formas de escribir el nombre o en internet
def buscar_portada_extra(
    titulo, autor, titulo_alternativo="", autor_impreso="", preferir_exacta=False
):
    for candidato in (titulo, titulo_alternativo):
        clave = re.sub(r"[^a-z0-9]+", " ", (candidato or "").lower()).strip()
        for k, url_exacta in PORTADAS_EXACTAS.items():
            if k in clave:
                return url_exacta

    palabras_clave = {
        p.lower()
        for texto in (titulo, titulo_alternativo, autor, autor_impreso)
        for p in re.findall(r"[a-zA-ZáéíóúñÁÉÍÓÚÑ0-9]{4,}", texto or "")
        if p.lower() not in {"libro", "book", "cover", "portada", "autor"}
    }

    variantes_api = []
    for t in (titulo, titulo_alternativo):
        t = (t or "").strip()
        if not t:
            continue
        for a in (autor_impreso, autor):
            a = (a or "").strip()
            if a:
                variantes_api.append(f'intitle:"{t}" {a}')
        variantes_api.append(f'intitle:"{t}"')
    variantes_api = list(dict.fromkeys(variantes_api))

    for q in variantes_api:
        try:
            r = requests.get(
                "https://www.googleapis.com/books/v1/volumes",
                params={"q": q, "maxResults": 10},
                timeout=TIMEOUT,
            )
            if r.ok:
                for item in r.json().get("items", []):
                    titulo_item = item.get("volumeInfo", {}).get("title", "")
                    if titulos_coinciden(titulo, titulo_item, 0.5) or (
                        titulo_alternativo
                        and titulos_coinciden(titulo_alternativo, titulo_item, 0.5)
                    ):
                        url = _extraer_portada_google(item)
                        if url:
                            return url
        except requests.RequestException:
            pass

        try:
            q_limpia = q.replace('intitle:', '').replace('"', '')
            r = requests.get(
                "https://openlibrary.org/search.json",
                params={"q": q_limpia, "limit": 10, "fields": "title,cover_i"},
                timeout=TIMEOUT,
            )
            if r.ok:
                for doc in r.json().get("docs", []):
                    titulo_doc = doc.get("title", "")
                    if doc.get("cover_i") and (
                        titulos_coinciden(titulo, titulo_doc, 0.5)
                        or (
                            titulo_alternativo
                            and titulos_coinciden(titulo_alternativo, titulo_doc, 0.5)
                        )
                    ):
                        return f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-L.jpg"
        except requests.RequestException:
            pass

    consultas_web = []
    for t in (titulo, titulo_alternativo):
        t = (t or "").strip()
        if not t:
            continue
        for a in (autor_impreso, autor):
            a = (a or "").strip()
            if a:
                consultas_web.append(f'"{t}" "{a}" libro')
                consultas_web.append(f'"{t}" "{a}" book cover')
        consultas_web.append(f'"{t}" novela libro portada')
        consultas_web.append(f'"{t}" novel book cover')

    consultas_web = list(dict.fromkeys(consultas_web))
    return _buscar_portada_web_exacta(consultas_web[:6], palabras_clave)


# arma los links directos para ir a comprar el libro en amazon y mercado libre
def enlaces_compra(titulo, autor="", isbn=""):
    q = f"{titulo} {autor}".strip()
    slug = "-".join(q.lower().split())
    return {
        "Amazon México": f"https://www.amazon.com.mx/s?k={quote_plus(q)}",
        "Mercado Libre": f"https://listado.mercadolibre.com.mx/{quote_plus(slug)}",
    }


# la jefa de todo busca el libro en dos lados al mismo tiempo junta los datos y arma la ficha
def buscar_libro(titulo=None, autor=None, isbn=None, min_similitud=0.5):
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