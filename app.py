import sys
import time
from importlib import import_module

try:
    cv2 = import_module("cv2")
except ModuleNotFoundError:
    cv2 = None
import numpy as np
import streamlit as st
from bookagent import LibreriaAgent, books_api, db

st.set_page_config(
    page_title="⚜ Agente de Librería",
    page_icon="⚜",
    layout="wide",
)

# --- ESTILO ROSITA Y CAFÉ RÚSTICO, REDONDEADO Y LETRA GRANDE ---
ESTILO_ROSITA = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Lora:ital,wght@0,400;0,600;0,700;1,400&display=swap');

/* Fondo rosita pastel suave */
.stApp {
    background-color: #F7EBEB;
    background-image: radial-gradient(#E3C2C2 1px, transparent 1px);
    background-size: 22px 22px;
    color: #4A2E2A !important;
    font-family: 'Lora', Georgia, serif !important;
}

/* Barra lateral en rosa empolvado con borde café */
section[data-testid="stSidebar"] {
    background-color: #EDD6D6 !important;
    border-right: 3px solid #A37E79;
    border-radius: 0 24px 24px 0;
}

section[data-testid="stSidebar"] * {
    color: #4A2E2A !important;
    font-size: 1.15rem !important;
}

/* Títulos grandes y elegantes */
h1 {
    font-family: 'Cinzel', Georgia, serif !important;
    color: #5C3B34 !important;
    font-size: 2.5rem !important;
    letter-spacing: 0.03em;
}

h2, h3, .stSubheader {
    font-family: 'Cinzel', Georgia, serif !important;
    color: #5C3B34 !important;
    font-size: 1.85rem !important;
}

/* Textos generales mucho más grandes y legibles */
p, label, li, .stMarkdown, .stCaption {
    font-family: 'Lora', Georgia, serif !important;
    font-size: 1.25rem !important;
    line-height: 1.6 !important;
    color: #4A2E2A !important;
}

/* Botones redondeados estilo café y rosa */
.stButton > button, .stLinkButton > a {
    background-color: #6E473F !important;
    color: #FFF6F6 !important;
    border: 2px solid #A37E79 !important;
    border-radius: 25px !important;
    padding: 0.6rem 1.4rem !important;
    font-family: 'Cinzel', serif !important;
    font-size: 1.05rem !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 10px rgba(92, 59, 52, 0.2);
    transition: all 0.25s ease;
}

.stButton > button p, .stLinkButton > a p,
.stButton > button span, .stLinkButton > a span {
    color: #FFF6F6 !important;
    font-size: 1.05rem !important;
}

.stButton > button:hover, .stLinkButton > a:hover {
    background-color: #A37E79 !important;
    border-color: #5C3B34 !important;
    transform: translateY(-2px);
}

/* Inputs, selectores y cajas de texto redondeados */
.stTextInput > div > div > input,
.stMultiSelect > div > div,
.stSelectbox > div > div {
    background-color: #FFF8F8 !important;
    border: 2px solid #C99E9E !important;
    border-radius: 18px !important;
    color: #4A2E2A !important;
    font-size: 1.2rem !important;
    padding: 0.5rem 0.9rem !important;
}

/* Tarjeta rosita redondeada para cada libro */
.ficha-rosita {
    background-color: #F2DFDF;
    border: 2px solid #B88B86;
    border-radius: 26px;
    padding: 1.6rem 2rem;
    margin-bottom: 1.4rem;
    box-shadow: 0 8px 20px rgba(163, 126, 121, 0.25);
}

/* Arreglo para que los mensajes (info, warning, error) SE VEAN CLAROS */
div[data-testid="stAlert"] {
    background-color: #FFF2F2 !important;
    border: 2px solid #8C5A52 !important;
    border-radius: 20px !important;
    padding: 1rem 1.3rem !important;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] div {
    color: #4A2E2A !important;
    font-size: 1.2rem !important;
    font-weight: 600 !important;
}

/* Separador ornamental */
.ornamento {
    text-align: center;
    color: #6E473F;
    font-size: 1.5rem;
    margin: 1.4rem 0;
    letter-spacing: 0.2em;
}

/* Pestañas de la estantería redondeadas */
button[data-baseweb="tab"] {
    font-family: 'Cinzel', serif !important;
    font-size: 1.15rem !important;
    color: #4A2E2A !important;
    background-color: #E6C7C7 !important;
    border-radius: 18px 18px 0 0 !important;
    padding: 0.6rem 1.3rem !important;
    margin-right: 6px;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background-color: #6E473F !important;
    color: #FFF6F6 !important;
}

button[data-baseweb="tab"][aria-selected="true"] p {
    color: #FFF6F6 !important;
}

/* Imagen redondeada */
img {
    border-radius: 18px !important;
    border: 2px solid #A37E79;
}
</style>
"""
st.markdown(ESTILO_ROSITA, unsafe_allow_html=True)

GENEROS = [
    "Fantasía",
    "Ciencia ficción",
    "Misterio",
    "Terror",
    "Romance",
    "Autoayuda",
    "Novela histórica",
    "Thriller",
    "Aventura",
    "Biografía",
    "Poesía",
    "Cómics y manga",
]


def divisor_rustico(simbolo="⋆༺𓆩⚔𓆪༻⋆"):
    st.markdown(f"<div class='ornamento'>{simbolo}</div>", unsafe_allow_html=True)


def ficha(libro, clave):
    agente = st.session_state.agente
    st.markdown("<div class='ficha-rosita'>", unsafe_allow_html=True)
    c1, c2 = st.columns([1, 2.2])
    with c1:
        if libro["portada"]:
            st.image(libro["portada"], width=250)
        else:
            st.caption("⚜ El catálogo no tiene una portada para este libro ⚜")
    with c2:
        st.subheader(f"⚜ {libro['titulo']}")
        st.write(f"**Autor:** {libro['autor']}")
        st.write(f"**Género:** {libro['genero']}")
        st.write(f"**Fecha de lanzamiento:** {libro['fecha']}")
        if libro["calificacion"]:
            st.write(
                f"**Calificación:** {libro['calificacion']}/5 "
                f"({libro['num_calificaciones']} opiniones)"
            )
        else:
            st.write("**Calificación:** sin calificaciones")
        if libro.get("sinopsis_fuente"):
            st.caption(f"Sinopsis tomada de {libro['sinopsis_fuente']}.")
        st.write(libro["sinopsis"])

        st.markdown("**༺𓆩༒︎𓆪༻ Dónde comprarlo**")
        cols = st.columns(2)
        enlaces = books_api.enlaces_compra(libro["titulo"], libro["autor"])
        for col, (tienda, url) in zip(cols, enlaces.items()):
            col.link_button(tienda, url)

        st.markdown("**𓃗 Guardar en mi estantería**")
        botones = st.columns(3)
        for col, (estado, etiqueta) in zip(botones, db.ESTADOS.items()):
            if col.button(f"⚜ {etiqueta}", key=f"{clave}_{estado}"):
                agente.ejecutar("guardar", libro=libro, estado=estado)
                st.toast(f"⚜ Guardado en: {etiqueta}")
    st.markdown("</div>", unsafe_allow_html=True)


def _dibujar_guia_libro(frame, texto_estado="Centra la portada dentro del marco"):
    """Dibuja un marco vertical tipo portada de libro y oscurece ligeramente los bordes."""
    vista = frame.copy()
    alto, ancho = vista.shape[:2]
    y1, y2 = int(alto * 0.08), int(alto * 0.92)
    x1, x2 = int(ancho * 0.22), int(ancho * 0.78)

    oscura = (vista * 0.55).astype(np.uint8)
    oscura[y1:y2, x1:x2] = vista[y1:y2, x1:x2]
    vista = oscura

    color = (180, 165, 235)
    grosor = 3
    largo = 32
    cv2.line(vista, (x1, y1), (x1 + largo, y1), color, grosor)
    cv2.line(vista, (x1, y1), (x1, y1 + largo), color, grosor)
    cv2.line(vista, (x2, y1), (x2 - largo, y1), color, grosor)
    cv2.line(vista, (x2, y1), (x2, y1 + largo), color, grosor)
    cv2.line(vista, (x1, y2), (x1 + largo, y2), color, grosor)
    cv2.line(vista, (x1, y2), (x1, y2 - largo), color, grosor)
    cv2.line(vista, (x2, y2), (x2 - largo, y2), color, grosor)
    cv2.line(vista, (x2, y2), (x2, y2 - largo), color, grosor)

    y_autor = y1 + int((y2 - y1) * 0.22)
    cv2.line(vista, (x1 + 15, y_autor), (x2 - 15, y_autor), (160, 140, 200), 1)

    cv2.putText(
        vista,
        texto_estado,
        (x1, max(24, y1 - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (245, 235, 250),
        2,
        cv2.LINE_AA,
    )
    return vista


def escanear():
    if cv2 is None:
        st.error("El escáner requiere OpenCV. Instálalo con: pip install opencv-python")
        return

    agente = st.session_state.agente
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(0)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    if not cam.isOpened():
        st.error("No pude abrir la cámara. Ciérrala en otras apps (Zoom, Teams) e intenta de nuevo.")
        return

    visor, estado = st.empty(), st.empty()
    estado.info("🔵 CÁMARA ACTIVA · Encuadra toda la portada (título y autor) dentro del marco.")
    previo = None
    inicio_quieto = None
    SEGUNDOS_OBJETIVO = 5.0

    try:
        while True:
            ok, frame = cam.read()
            if not ok:
                estado.error("La cámara no entrega imagen.")
                break

            alto, ancho = frame.shape[:2]
            recorte_guia = frame[
                int(alto * 0.08) : int(alto * 0.92),
                int(ancho * 0.22) : int(ancho * 0.78),
            ]
            gris = cv2.GaussianBlur(
                cv2.cvtColor(cv2.resize(recorte_guia, (120, 160)), cv2.COLOR_BGR2GRAY),
                (5, 5),
                0,
            )
            mov = 255.0 if previo is None else float(np.mean(cv2.absdiff(gris, previo)))
            previo = gris

            if mov < 6.5:
                if inicio_quieto is None:
                    inicio_quieto = time.time()
                transcurrido = time.time() - inicio_quieto
                restante = max(0.0, SEGUNDOS_OBJETIVO - transcurrido)

                if restante > 0:
                    etiqueta_cam = f"No te muevas: {restante:.1f} s"
                    visor.image(
                        cv2.cvtColor(_dibujar_guia_libro(frame, etiqueta_cam), cv2.COLOR_BGR2RGB),
                        channels="RGB",
                        width=620,
                    )
                    estado.info(f"⏳ Mantén la portada dentro del marco... escaneando en {restante:.1f} s")
                else:
                    visor.image(
                        cv2.cvtColor(_dibujar_guia_libro(frame, "Capturando..."), cv2.COLOR_BGR2RGB),
                        channels="RGB",
                        width=620,
                    )
                    estado.info("⋆༺𓆩⚔𓆪༻⋆ Leyendo título y autor...")
                    inicio_api = time.perf_counter()
                    with st.spinner("Identificando portada y rellenando ficha..."):
                        libro = agente.ejecutar("reconocer", frame=frame, usar_vision=True)
                    duracion = time.perf_counter() - inicio_api

                    if libro:
                        estado.success(
                            f"🟢 DETECTADO ({libro.get('fuente_reconocimiento', 'IA')}): "
                            f"{libro['titulo']} — {libro['autor']} ({duracion:.1f} s)"
                        )
                        st.session_state.libro_vivo = libro
                        break
                    else:
                        estado.warning(
                            "🔴 No pude leer bien la portada. Mejora la luz o acerca el libro al marco."
                        )
                        inicio_quieto = None
                        time.sleep(1.5)
            else:
                inicio_quieto = None
                visor.image(
                    cv2.cvtColor(
                        _dibujar_guia_libro(frame, "Encuadra titulo y autor aqui"),
                        cv2.COLOR_BGR2RGB,
                    ),
                    channels="RGB",
                    width=620,
                )
                estado.info("🔵 CÁMARA ACTIVA · Coloca la portada completa dentro del marco y mantenla quieta 5 s.")

            time.sleep(0.04)
    finally:
        cam.release()

    if st.session_state.get("libro_vivo"):
        st.rerun()


def pantalla_bienvenida():
    divisor_rustico("༺𓆩༒︎𓆪༻  ⚜  ⋆༺𓆩⚔𓆪༻⋆")
    st.title("⚜ Bienvenido a tu Agente de Librería")
    st.write("*Soy tu librero personal. Esto puedo hacer por ti:*")
    st.markdown(
        "- ⚜ **Recomendarte 3 libros** según los géneros que te gustan\n"
        "- 𓃗 **Guardar tu estantería**: quiero leer, leyendo y terminado\n"
        "- ⋆༺𓆩⚔𓆪༻⋆ **Reconocer en vivo** un libro con tu cámara y mostrarte su ficha completa"
    )
    nombre = st.text_input("¿Cómo te llamas?")
    if st.button("⚜ Entrar a la biblioteca", type="primary") and nombre.strip():
        st.session_state.agente = LibreriaAgent(nombre)
        st.rerun()
    divisor_rustico("༺𓆩༒︎𓆪༻")


if "agente" not in st.session_state:
    pantalla_bienvenida()
    st.stop()

agente = st.session_state.agente
st.sidebar.markdown(f"## ⚜ {agente.nombre}")
st.sidebar.markdown("<div style='color:#6E473F; font-size:1.3rem;'>⋆༺𓆩⚔𓆪༻⋆</div>", unsafe_allow_html=True)

pagina = st.sidebar.radio(
    "Archivo",
    [
        "⚜ Inicio",
        "⋆༺𓆩⚔𓆪༻⋆ Recomendador",
        "𓃗 Mi estantería",
        "༺𓆩༒︎𓆪༻ Reconocedor en vivo",
    ],
)

if st.sidebar.button("Cambiar de lector"):
    st.session_state.clear()
    st.rerun()

if pagina == "⚜ Inicio":
    st.title("⚜ Inicio")
    st.write(agente.ejecutar("bienvenida"))
    divisor_rustico("⋆༺𓆩⚔𓆪༻⋆   𓃗   ༺𓆩༒︎𓆪༻")

elif pagina == "⋆༺𓆩⚔𓆪༻⋆ Recomendador":
    st.header("⋆༺𓆩⚔𓆪༻⋆ Recomendador")
    generos = st.multiselect("¿Qué géneros te gustan?", GENEROS)
    if st.button("⚜ Recomiéndame 3 libros", type="primary"):
        if not generos:
            st.warning("Elige al menos un género.")
        else:
            with st.spinner("Consultando los archivos antiguos..."):
                st.session_state.recs = agente.ejecutar(
                    "recomendar", generos=generos
                )
            if not st.session_state.recs:
                st.warning("No pude verificar libros ahora. Intenta de nuevo.")

    for i, libro in enumerate(st.session_state.get("recs", [])):
        ficha(libro, f"rec{i}")
        divisor_rustico("༺𓆩༒︎𓆪༻")

elif pagina == "𓃗 Mi estantería":
    st.header("𓃗 Mi estantería")
    estados = list(db.ESTADOS)
    for tab, estado in zip(st.tabs(list(db.ESTADOS.values())), estados):
        with tab:
            libros = agente.ejecutar("estanteria", estado=estado)
            if not libros:
                st.info("⚜ Aún no hay ejemplares en este estante.")
            for l in libros:
                st.markdown("<div class='ficha-rosita'>", unsafe_allow_html=True)
                c1, c2, c3, c4 = st.columns([1, 4, 2, 1])
                if l["portada_url"]:
                    c1.image(l["portada_url"], width=95)
                c2.markdown(f"**⚜ {l['titulo']}** \n{l['autor']} · *{l['genero']}*")
                nuevo = c3.selectbox(
                    "Mover a",
                    estados,
                    index=estados.index(estado),
                    format_func=db.ESTADOS.get,
                    key=f"mv_{estado}_{l['id']}",
                )
                if nuevo != estado:
                    agente.ejecutar("mover", libro_id=l["id"], estado=nuevo)
                    st.rerun()
                if c4.button("Quitar", key=f"rm_{estado}_{l['id']}"):
                    agente.ejecutar("quitar", libro_id=l["id"])
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)

elif pagina == "༺𓆩༒︎𓆪༻ Reconocedor en vivo":
    st.header("༺𓆩༒︎𓆪༻ Reconocedor en vivo")
    st.caption(
        "Muestra la portada de un libro dentro del marco y mantenla quieta 5 segundos."
    )
    with st.expander("Buscar por título (opción secundaria)"):
        titulo_manual = st.text_input("Título del libro", key="titulo_manual")
        if st.button("Buscar ficha", key="buscar_ficha_manual"):
            if not titulo_manual.strip():
                st.warning("Escribe el título del libro.")
            else:
                with st.spinner("Buscando los datos del libro..."):
                    st.session_state.libro_manual = agente.ejecutar(
                        "buscar_por_titulo", titulo=titulo_manual
                    )
                if not st.session_state.libro_manual:
                    st.warning("No encontré ese libro en el catálogo.")
        if st.session_state.get("libro_manual"):
            ficha(st.session_state.libro_manual, "manual")

    activar = st.toggle("⚜ Activar cámara")
    if st.session_state.get("libro_vivo"):
        st.success(
            f"🟢 LIBRO DETECTADO "
            f"({st.session_state.libro_vivo.get('fuente_reconocimiento', 'IA')}): "
            f"{st.session_state.libro_vivo['titulo']}"
        )
        ficha(st.session_state.libro_vivo, "vivo")
        if st.button("⋆༺𓆩⚔𓆪༻⋆ Escanear otro libro"):
            st.session_state.libro_vivo = None
            st.rerun()
    elif activar:
        escanear()
    else:
        st.info("⚪ SIN ESCANEO · Activa la cámara para buscar un libro.")