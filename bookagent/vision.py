import re
from importlib import import_module

try:
    cv2 = import_module("cv2")
except ModuleNotFoundError:
    cv2 = None
try:
    genai = import_module("google.genai")
    types = import_module("google.genai.types")
except ModuleNotFoundError:
    genai = None
    types = None
try:
    RapidOCR = import_module("rapidocr_onnxruntime").RapidOCR
except ModuleNotFoundError:
    RapidOCR = None

from . import config, llm

PROMPT_IMAGEN = (
    "Identifica solamente el libro más grande y centrado en la imagen; ignora el fondo. "
    "Transcribe el título principal y el autor que se ven en la portada. "
    'Responde SOLO con JSON válido: {"es_libro": true, "titulo": "título del libro", '
    '"autor": "nombre del autor"}. Si no hay ningún libro claro, responde {"es_libro": false}.'
)

PROMPT_OCR_GROQ = (
    "Eres un librero experto en literatura contemporánea, bestsellers, novelas, mangas y novelizaciones de películas. "
    "Recibirás fragmentos de texto leídos por OCR dentro del marco de una portada de libro físico. "
    "1. Corrige errores de lectura del OCR e identifica el título oficial completo. "
    "   - Ejemplo: si el OCR dice 'Cara a cara' o 'Contra cara' y menciona 'Face/Off', 'John Travolta', 'Nicolas Cage', 'John Woo' o 'película', el título real es 'Contracara (Face/Off)' y los autores son 'Richard Telford, Mike Werb, Michael Colleary'. "
    "   - Ejemplo: si dice 'La furia', el autor es 'Alex Michaelides'. "
    "2. Si el OCR leyó el autor, úsalo. Si no alcanzó a leerlo, deduce el autor real de la obra o novelización. "
    "3. Ignora nombres de editoriales (Ediciones B, Alfaguara, Planeta, Salamandra, Penguin, etc.) o frases promocionales. "
    'Responde SOLO con JSON válido: {"es_libro": true, "titulo": "título oficial", '
    '"autor": "nombre del autor", "es_edicion_especial": true o false}. '
    'Si el texto es pura basura o no corresponde a un libro, responde {"es_libro": false}.'
)

_detector = None
_client = None
_ocr = None


# recorta la foto de la camara para quedarse solo con el cuadrito del centro donde pones el libro
def zona_marco(frame):
    """Recorta exactamente el rectángulo guía vertical que se dibuja en pantalla."""
    alto, ancho = frame.shape[:2]
    y1, y2 = int(alto * 0.08), int(alto * 0.92)
    x1, x2 = int(ancho * 0.22), int(ancho * 0.78)
    return frame[y1:y2, x1:x2]


# prende la conexion con gemini usando tu llave secreta si es que pusiste una valida
def _get_client():
    global _client
    if _client is None:
        if genai is None:
            return None
        key = (config.GEMINI_API_KEY or "").strip()
        if not key or not key.startswith("AIza"):
            return None
        _client = genai.Client(api_key=key)
    return _client


# achica la foto y la convierte a archivo jpg en memoria para poder mandarla por internet
def frame_a_bytes(frame, ancho=768):
    if cv2 is None:
        raise RuntimeError("OpenCV no está instalado. Instala opencv-python.")
    h, w = frame.shape[:2]
    if w > ancho:
        frame = cv2.resize(frame, (ancho, int(h * ancho / w)))
    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return buf.tobytes()


# agranda la portada le sube el contraste y lee todas las letras de arriba abajo
def leer_texto_portada_nitido(frame):
    """Extrae texto grande y pequeño (como el autor o subtítulos) mejorando contraste y nitidez."""
    global _ocr
    if cv2 is None or RapidOCR is None:
        return []
    if _ocr is None:
        _ocr = RapidOCR()

    recorte = zona_marco(frame)
    h, w = recorte.shape[:2]
    escala = 960.0 / max(h, 1)
    recorte = cv2.resize(recorte, (int(w * escala), 960), interpolation=cv2.INTER_CUBIC)

    lab = cv2.cvtColor(recorte, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    mejorada = cv2.cvtColor(cv2.merge((clahe.apply(l), a, b)), cv2.COLOR_LAB2BGR)

    resultados, _ = _ocr(mejorada)
    if not resultados:
        return []

    items = []
    for caja, texto, confianza in resultados:
        limpio = (texto or "").strip()
        if float(confianza) >= 0.35 and len(limpio) >= 2:
            y_centro = sum(p[1] for p in caja) / len(caja)
            items.append((y_centro, limpio))

    items.sort(key=lambda x: x[0])
    return [texto for _, texto in items]


# saca las letras de la imagen y se las pasa a groq para que adivine que libro es
def _identificar_con_ocr_y_groq(frame):
    """Lee toda la portada con RapidOCR mejorado y la interpreta con Groq."""
    textos = leer_texto_portada_nitido(frame)
    if not textos:
        return None

    texto_unido = " | ".join(textos)
    resp = llm.chat(
        [
            {"role": "system", "content": PROMPT_OCR_GROQ},
            {
                "role": "user",
                "content": f"Texto leído de arriba a abajo en la portada: {texto_unido}",
            },
        ],
        temperature=0,
        max_tokens=800,
    )
    datos = llm.extraer_json(resp)
    titulo = datos.get("titulo")
    if datos.get("es_libro") and isinstance(titulo, str) and titulo.strip():
        datos["fuente"] = "LIVELIE OCR+Groq"
        return datos
    return None


# intenta ver la foto primero con gemini y si no hay llave o falla usa el lector de letras con groq
def identificar_portada(frame):
    """Usa Gemini si la API key AIza... está configurada; si no, usa RapidOCR nítido + Groq."""
    client = _get_client()
    if client is not None:
        try:
            img_bytes = frame_a_bytes(zona_marco(frame))
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[
                    PROMPT_IMAGEN,
                    types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
                ],
                config=types.GenerateContentConfig(
                    temperature=0,
                    max_output_tokens=300,
                ),
            )
            datos = llm.extraer_json(resp.text)
            titulo = datos.get("titulo")
            if datos.get("es_libro") and isinstance(titulo, str) and titulo.strip():
                datos["fuente"] = "Gemini"
                return datos
        except Exception:
            pass

    if config.GROQ_API_KEY:
        return _identificar_con_ocr_y_groq(frame)

    return None


# escanea el cuadrito buscando un codigo de barras y revisa que sean los numeros validos de un libro
def leer_isbn(frame):
    """Busca un código de barras ISBN con OpenCV."""
    global _detector
    if cv2 is None:
        return None
    try:
        if _detector is None:
            _detector = cv2.barcode.BarcodeDetector()
        info = _detector.detectAndDecode(zona_marco(frame))[1]
    except Exception:
        return None

    codigos = [info] if isinstance(info, str) else list(info or [])
    for c in codigos:
        if c.isdigit() and (
            len(c) == 10 or (len(c) == 13 and c[:3] in ("978", "979"))
        ):
            return c
    return None