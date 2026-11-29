import base64
import html
import random
import sys
import time
from importlib import import_module
from pathlib import Path

try:
    cv2 = import_module("cv2")
except ModuleNotFoundError:
    cv2 = None
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from bookagent import LibreriaAgent, books_api, db

st.set_page_config(
    page_title="LIVÉLIE · Estudio de Lectura",
    page_icon="♞",
    layout="wide",
    initial_sidebar_state="collapsed",
)

FRASES_LECTORES = [
    "Un lector vive mil vidas antes de morir; quien nunca lee vive solo una.",
    "Siempre imaginé que el Paraíso sería algún tipo de biblioteca.",
    "Los libros son una magia única y portátil que cabe entre tus manos.",
    "No hay mejor refugio que una taza tibia y un capítulo más antes de dormir.",
    "Cada libro en esta repisa guarda una conversación esperando ser abierta.",
    "Leer es viajar sin mover los pies y volver siendo alguien distinto.",
    "Entre página y página siempre cabe un instante de calma.",
]

# --- ESTILO MEDIEVAL: NEGRO PROFUNDO, CAFÉ DE MADERA Y ROSA VIVO (ALTO CONTRASTE PARA PROYECTOR) ---
ESTILO_ESTANTERIA = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Alegreya:ital,wght@0,500;0,700;1,500&family=Noto+Sans+Symbols+2&family=Noto+Sans+Egyptian+Hieroglyphs&display=swap');

.fondo-video { position: fixed; inset: 0; width: 100vw; height: 100vh; object-fit: cover; z-index: -2; pointer-events: none; }
.fondo-capa { position: fixed; inset: 0; z-index: -1; pointer-events: none; }
div[data-testid="stElementContainer"]:has(.fondo-video) { height: 0 !important; margin: 0 !important; }
html, body { background: #2A1912 !important; }
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main { background: transparent !important; }
.stApp { color: #F6E9DD !important; font-family: 'Alegreya', Georgia, serif !important; }
header[data-testid="stHeader"] { background: transparent !important; }
header[data-testid="stHeader"] * { color: #F6E9DD !important; }
.block-container { max-width: 1100px !important; padding-top: 1.5rem !important; padding-bottom: 3rem !important; }

section[data-testid="stSidebar"] { background: #CBB09E !important; border-right: 1px solid #B8977F !important; }
section[data-testid="stSidebar"] * { color: #3B2A22 !important; }
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2 { font-family: 'Cormorant Garamond', Georgia, serif !important; }

h1, h2, h3, .stSubheader {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    color: #F6E9DD !important; font-weight: 700 !important; letter-spacing: 0.01em !important;
}
h1 { font-size: 2.6rem !important; }
h2 { font-size: 2.1rem !important; }
h3, .stSubheader { font-size: 1.7rem !important; }

p, label, li, .stMarkdown, .stCaption {
    font-family: 'Alegreya', Georgia, serif !important;
    font-size: 1.22rem !important; line-height: 1.55 !important; color: #F6E9DD !important;
}
.stCaption, small { color: #E3C9B8 !important; }
[class*="st-key-panel"] h1, [class*="st-key-panel"] h2, [class*="st-key-panel"] h3,
[class*="st-key-panel"] p, [class*="st-key-panel"] label, [class*="st-key-panel"] li,
div[data-testid="stExpander"] p, div[data-testid="stExpander"] label, div[data-testid="stExpander"] li { color: #3B2A22 !important; }
[class*="st-key-panel"] .stCaption, [class*="st-key-panel"] small, div[data-testid="stExpander"] .stCaption { color: #6B4E40 !important; }
.glifo { font-family: 'Noto Sans Symbols 2', 'Noto Sans Egyptian Hieroglyphs', 'Segoe UI Symbol', 'Apple Symbols', serif !important; }

/* PORTADA */
.portada-reino {
    min-height: 72vh; display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 1rem; margin: 0 auto; max-width: 900px;
}
.portada-reino.compacta { min-height: auto; padding-bottom: 0.5rem; }
.orn-linea { font-size: 1.5rem; letter-spacing: 0.7em; color: #E8C9B8; text-shadow: 0 1px 10px rgba(0,0,0,0.5); margin: 0 0 0.8rem 0; }
.titulo-livelie {
    font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 700;
    font-size: clamp(3.6rem, 9vw, 7rem); letter-spacing: 0.22em; line-height: 1.1;
    color: #FBEFE4; text-shadow: 0 2px 22px rgba(0, 0, 0, 0.6); margin: 0; padding-left: 0.22em;
}
.caballo { font-size: 3.6rem; line-height: 1; color: #F0D3C2; text-shadow: 0 2px 14px rgba(0,0,0,0.55); margin: 0.6rem 0 1.6rem 0; }
.frase-dinamica {
    display: grid; align-items: center; min-height: 6.2rem; max-width: 760px; margin: 0 auto;
    font-family: 'Cormorant Garamond', Georgia, serif; font-style: italic; font-weight: 600;
    font-size: 1.9rem; line-height: 1.35; color: #FBEFE4; text-shadow: 0 1px 14px rgba(0,0,0,0.65);
}
.frase-item { grid-area: 1 / 1; opacity: 0; animation-name: fraseciclo; animation-iteration-count: infinite; animation-timing-function: linear; }
@media (prefers-reduced-motion: reduce) { .frase-item:first-child { opacity: 1; animation: none; } }
.pista-bajar { text-align: center; font-family: 'Cormorant Garamond', serif; font-size: 1.1rem; letter-spacing: 0.3em; color: #E8C9B8; margin: 1rem 0 0.4rem 0; }
.titulo-seccion {
    text-align: center; font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 700;
    font-size: 2rem; letter-spacing: 0.18em; color: #FBEFE4; text-shadow: 0 1px 12px rgba(0,0,0,0.5); margin: 2rem 0 1.2rem 0;
}

/* PÁGINAS INDIVIDUALES */
.banner-pagina { text-align: center; padding: 0.4rem 0 1rem 0; margin-bottom: 1.4rem; border-bottom: 1px solid rgba(240, 211, 194, 0.5); }
.orn-mini { font-size: 1.3rem; letter-spacing: 0.6em; color: #E8C9B8; }
.titulo-pagina { font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 700; font-size: 3rem; letter-spacing: 0.08em; color: #FBEFE4; text-shadow: 0 2px 16px rgba(0,0,0,0.55); margin: 0.2rem 0; }
.sub-pagina { font-style: italic; font-size: 1.35rem; color: #EBD3C3; }

/* TARJETAS */
[class*="st-key-panel"] {
    background: rgba(236, 222, 210, 0.95) !important; border: 1px solid #B8977F !important; border-radius: 10px !important;
    padding: 1.6rem 1.8rem !important; box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35) !important; margin-bottom: 1.4rem !important;
}
.repisa-madera { height: 12px; width: 100%; background: #8A6652; border-radius: 3px; margin: 0.6rem 0 1.4rem 0; box-shadow: 0 6px 8px rgba(60, 40, 30, 0.22); }
.nicho-libro { display: flex; flex-direction: column; align-items: center; text-align: center; padding: 0.2rem; transition: transform 0.2s ease; }
.nicho-libro:hover { transform: translateY(-5px); }
.nicho-libro img { display: block; margin: 0 auto; border-radius: 6px !important; box-shadow: -4px 8px 14px rgba(60, 40, 30, 0.35); }
.rol-skill { font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 700; font-size: 1.2rem; color: #5A3A2E; margin: 0.7rem 0 0.2rem 0; }

/* BOTONES */
.stButton > button, .stLinkButton > a {
    background: #5A3A2E !important; color: #FAF0E6 !important; border: none !important; border-radius: 8px !important;
    padding: 0.6rem 1.2rem !important; font-family: 'Cormorant Garamond', Georgia, serif !important;
    font-size: 1.2rem !important; font-weight: 700 !important; letter-spacing: 0.04em !important;
    box-shadow: none !important; transition: background 0.2s ease, transform 0.2s ease !important;
}
.stButton > button p, .stLinkButton > a p, .stButton > button span, .stLinkButton > a span,
section[data-testid="stSidebar"] .stButton button * {
    color: #FAF0E6 !important; font-family: 'Cormorant Garamond', Georgia, serif !important; font-size: 1.2rem !important; font-weight: 700 !important;
}
.stButton > button:hover, .stLinkButton > a:hover { background: #77503F !important; transform: translateY(-1px) !important; }
.st-key-tomo_btn_estanteria button { background: #8A5A52 !important; }
.st-key-tomo_btn_recomendador button { background: #8A6A4A !important; }
.st-key-tomo_btn_reconocedor button { background: #86606B !important; }
.st-key-tomo_btn_bitacora button { background: #5A4036 !important; }

/* CAMPOS */
.stTextInput > div > div > input, .stNumberInput > div > div > input, .stTextArea textarea,
.stMultiSelect > div > div, .stSelectbox > div > div {
    background-color: #F6EBE1 !important; border: 1px solid #B8977F !important; border-radius: 8px !important;
    color: #3B2A22 !important; font-size: 1.15rem !important;
}
.stSelectbox *, .stMultiSelect * { color: #3B2A22 !important; }
span[data-baseweb="tag"] { background-color: #8A5A52 !important; }
span[data-baseweb="tag"] * { color: #FAF0E6 !important; }
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li, div[data-baseweb="popover"] div { background-color: #F6EBE1 !important; color: #3B2A22 !important; }

/* MÉTRICAS Y MARCAPÁGINAS */
.stat-caja { background: transparent; border: 1px solid #B8977F; border-radius: 10px; padding: 0.9rem 0.8rem; text-align: center; }
.stat-num { font-family: 'Cormorant Garamond', serif; font-size: 2.6rem; font-weight: 700; color: #3B2A22; line-height: 1.05; }
.stat-txt { font-family: 'Cormorant Garamond', serif; font-size: 1.15rem; font-weight: 600; color: #6B4E40; }
.progreso-caja { background: transparent; border: 1px solid #B8977F; border-radius: 10px; padding: 0.8rem 1rem; margin: 0.6rem 0 1rem 0; }
.progreso-fondo { width: 100%; height: 8px; background: #D5BFAE; border-radius: 999px; overflow: hidden; margin-top: 0.4rem; }
.progreso-relleno { height: 100%; background: #8A5A52; border-radius: 999px; }

div[data-testid="stAlert"] { background: #F6EBE1 !important; border: 1px solid #B8977F !important; border-radius: 8px !important; }
div[data-testid="stAlert"] p, div[data-testid="stAlert"] div { color: #3B2A22 !important; font-size: 1.15rem !important; }
div[data-testid="stToast"], div[data-testid="stToast"] * { background-color: #F6EBE1 !important; color: #3B2A22 !important; }
div[data-testid="stExpander"] { background: #EADCD0 !important; border: 1px solid #B8977F !important; border-radius: 10px !important; }
div[data-testid="stExpander"] summary, div[data-testid="stExpander"] summary * { color: #3B2A22 !important; }
div[data-testid="stExpander"] summary p { font-family: 'Cormorant Garamond', serif !important; font-weight: 700 !important; font-size: 1.25rem !important; }

button[data-baseweb="tab"] {
    font-family: 'Cormorant Garamond', Georgia, serif !important; font-size: 1.15rem !important; font-weight: 700 !important;
    color: #F6E9DD !important; background: transparent !important; border: 1px solid rgba(240, 211, 194, 0.6) !important;
    border-radius: 8px !important; padding: 0.4rem 1.1rem !important; margin-right: 8px;
}
button[data-baseweb="tab"] p { color: #F6E9DD !important; font-family: 'Cormorant Garamond', serif !important; font-weight: 700 !important; }
button[data-baseweb="tab"][aria-selected="true"] { background: #EBD3C3 !important; border-color: #EBD3C3 !important; }
button[data-baseweb="tab"][aria-selected="true"] p { color: #3B2A22 !important; }
.ficha-titulo { font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 700; font-size: 2.5rem; line-height: 1.1; color: #3B2A22; }
.ficha-autor { font-family: 'Cormorant Garamond', Georgia, serif; font-style: italic; font-weight: 600; font-size: 1.5rem; color: #5A3A2E; margin-top: 0.2rem; }
.ficha-meta { font-size: 1.1rem; color: #6B4E40; margin: 0.3rem 0 1rem 0; }
.ficha-label { font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 700; font-size: 1.2rem; color: #5A3A2E; margin: 0.9rem 0 0.3rem 0; }
.stLinkButton > a { background: transparent !important; color: #5A3A2E !important; border: 1.5px solid #5A3A2E !important; }
.stLinkButton > a p, .stLinkButton > a span { color: #5A3A2E !important; }
.stLinkButton > a:hover { background: #5A3A2E !important; transform: translateY(-1px) !important; }
.stLinkButton > a:hover p, .stLinkButton > a:hover span { color: #FAF0E6 !important; }
.stButton > button { border: 1.5px solid rgba(240, 211, 194, 0.55) !important; }
.st-key-toggle_camara { display: flex; justify-content: center; }
span[data-testid="stIconMaterial"], [data-testid="stIconMaterial"] { font-family: 'Material Symbols Rounded', 'Material Icons' !important; }
div[data-testid="stImage"] { display: flex; justify-content: center; }
div[data-testid="stToggle"] { display: flex; justify-content: center; }
img { border-radius: 6px !important; }
</style>
"""
st.markdown(ESTILO_ESTANTERIA, unsafe_allow_html=True)

# --- VIDEO DE FONDO (archivo fondo.mp4 junto a este app.py) ---
VIDEO_FONDO = Path(__file__).with_name("fondo.mp4")
OPACIDAD_CAPA = 0.50  # 0 = video sin filtro, 1 = sin video. Sube el número si el texto se lee difícil.


@st.cache_resource(show_spinner=False)
def _video_base64():
    try:
        return base64.b64encode(VIDEO_FONDO.read_bytes()).decode("utf-8")
    except OSError:
        return None


_video_b64 = _video_base64()
if _video_b64:
    st.markdown(
        f"<video class='fondo-video' autoplay muted loop playsinline "
        f"src='data:video/mp4;base64,{_video_b64}'></video>"
        f"<div class='fondo-capa' style='background:rgba(38, 22, 16, {OPACIDAD_CAPA});'></div>",
        unsafe_allow_html=True,
    )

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


def _obtener_frase_dinamica():
    if "frase_actual" not in st.session_state:
        st.session_state.frase_actual = random.choice(FRASES_LECTORES)
    return st.session_state.frase_actual


def _cambiar_frase_dinamica():
    actual = st.session_state.get("frase_actual")
    opciones = [f for f in FRASES_LECTORES if f != actual]
    st.session_state.frase_actual = random.choice(opciones)


def _portada_ornamental_svg(titulo_linea1, titulo_linea2, subtitulo, fondo, borde_oro):
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="220" height="305" viewBox="0 0 220 305">
      <rect x="4" y="4" width="212" height="297" rx="10" fill="{fondo}"/>
      <rect x="4" y="4" width="16" height="297" rx="8" fill="#000000" opacity="0.18"/>
      <rect x="34" y="20" width="168" height="265" rx="4" fill="none" stroke="{borde_oro}" stroke-width="1.2" opacity="0.85"/>
      <text x="118" y="104" text-anchor="middle" fill="{borde_oro}" font-family="Georgia, serif" font-size="28">&#9884;</text>
      <text x="118" y="156" text-anchor="middle" fill="#FFF8F2" font-family="Georgia, serif" font-size="18" font-weight="bold">{html.escape(titulo_linea1)}</text>
      <text x="118" y="180" text-anchor="middle" fill="#FFF8F2" font-family="Georgia, serif" font-size="18" font-weight="bold">{html.escape(titulo_linea2)}</text>
      <line x1="92" y1="198" x2="144" y2="198" stroke="{borde_oro}" stroke-width="1"/>
      <text x="118" y="220" text-anchor="middle" fill="{borde_oro}" font-family="Georgia, serif" font-size="11" font-style="italic">{html.escape(subtitulo)}</text>
    </svg>
    """
    b64 = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return f"data:image/svg+xml;base64,{b64}"


TOMOS_MENU = [
    {
        "vista": "estanteria",
        "rol": "Colección y páginas",
        "boton": "Mi Estantería",
        "linea1": "MI",
        "linea2": "ESTANTERIA",
        "subtitulo": "Repisas y progreso",
        "fondo": "#8A5A52",
        "oro": "#F3E2D6",
    },
    {
        "vista": "recomendador",
        "rol": "Curaduría por género",
        "boton": "Recomendador",
        "linea1": "ORACULO",
        "linea2": "LITERARIO",
        "subtitulo": "Tres lecturas para ti",
        "fondo": "#8A6A4A",
        "oro": "#F3E2D6",
    },
    {
        "vista": "reconocedor",
        "rol": "Cámara y catálogo",
        "boton": "Reconocedor",
        "linea1": "ESPEJO DE",
        "linea2": "PORTADAS",
        "subtitulo": "Escaner en vivo",
        "fondo": "#86606B",
        "oro": "#F3E2D6",
    },
    {
        "vista": "bitacora",
        "rol": "Guía del librero",
        "boton": "Bitácora",
        "linea1": "BITACORA",
        "linea2": "DEL LECTOR",
        "subtitulo": "Guia y resumen",
        "fondo": "#5A4036",
        "oro": "#F3E2D6",
    },
]


def _porcentaje_lectura(actual, total):
    total = max(1, int(total or 1))
    actual = max(0, min(int(actual or 0), total))
    return int(round((actual / total) * 100))


def _barra_progreso_html(actual, total):
    pct = _porcentaje_lectura(actual, total)
    return (
        f"<div class='progreso-caja'>"
        f"<div style='display:flex; justify-content:space-between; font-size:1.05rem; font-weight:700; color:#3B2A22;'>"
        f"<span>Marcapáginas: página {actual} de {total}</span>"
        f"<span>{pct}% completado</span>"
        f"</div>"
        f"<div class='progreso-fondo'>"
        f"<div class='progreso-relleno' style='width:{pct}%;'></div>"
        f"</div>"
        f"</div>"
    )


def _banner_pagina(titulo, subtitulo, simbolo):
    st.markdown(
        f"<div class='banner-pagina'>"
        f"<div class='orn-mini glifo'>⚜ {simbolo} ⚜</div>"
        f"<div class='titulo-pagina'>{html.escape(titulo)}</div>"
        f"<div class='sub-pagina'>{html.escape(subtitulo)}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def _html_portada(marca, compacta=False):
    inicial = _obtener_frase_dinamica()
    resto = [f for f in FRASES_LECTORES if f != inicial]
    random.shuffle(resto)
    frases = [inicial] + resto
    n, seg = len(frases), 8
    tramo = 100 / n
    css_ciclo = (
        f"@keyframes fraseciclo{{0%{{opacity:0}}2%{{opacity:1}}{tramo - 2:.2f}%{{opacity:1}}"
        f"{tramo:.2f}%{{opacity:0}}100%{{opacity:0}}}}"
    )
    items = "".join(
        f"<div class='frase-item' style='animation-duration:{n * seg}s; animation-delay:{i * seg}s'>«{html.escape(f)}»</div>"
        for i, f in enumerate(frases)
    )
    clase = "portada-reino compacta" if compacta else "portada-reino"
    return (
        f"<div class='{clase}'>"
        f"<div class='orn-linea glifo'>⚔︎ ⚜ 𓃗 ♖ 𓃗 ⚜ ⚔︎</div>"
        f"<div class='titulo-livelie'>LIVÉLIE</div>"
        f"<div class='caballo glifo'>♞</div>"
        f"<style>{css_ciclo}</style><div class='frase-dinamica'>{items}</div>"
        f"</div>"
    )


def _render_cabecera_estanteria(nombre_lectora):
    st.markdown(
        _html_portada(f"Biblioteca de {html.escape(nombre_lectora)}"),
        unsafe_allow_html=True,
    )
    st.markdown("<div class='pista-bajar'>▼ &nbsp; DESLIZA &nbsp; ▼</div>", unsafe_allow_html=True)


def _render_estanteria_principal(agente):
    q_leer = agente.ejecutar("estanteria", estado="quiero_leer")
    leyendo = agente.ejecutar("estanteria", estado="leyendo")
    terminados = agente.ejecutar("estanteria", estado="terminado")

    _render_cabecera_estanteria(agente.nombre)

    st.markdown("<div class='titulo-seccion'>La Estantería</div>", unsafe_allow_html=True)

    # MUEBLE PRINCIPAL QUE ENCIERRA LOS 4 TOMOS, LA REPISA Y LOS CONTADORES
    with st.container(border=True, key="panel_home"):
        cols = st.columns(4, gap="large")
        for col, tomo in zip(cols, TOMOS_MENU):
            with col:
                img_svg = _portada_ornamental_svg(
                    tomo["linea1"],
                    tomo["linea2"],
                    tomo["subtitulo"],
                    tomo["fondo"],
                    tomo["oro"],
                )
                st.markdown(
                    f"<div class='nicho-libro'>"
                    f"<img src='{img_svg}' width='185' alt='{html.escape(tomo['boton'])}'/>"
                    f"<div class='rol-skill'>{html.escape(tomo['rol'])}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                if st.button(
                    tomo["boton"],
                    key=f"tomo_btn_{tomo['vista']}",
                    use_container_width=True,
                ):
                    _cambiar_frase_dinamica()
                    st.session_state.vista_actual = tomo["vista"]
                    st.rerun()

        st.markdown("<div class='repisa-madera'></div>", unsafe_allow_html=True)

        m1, m2, m3 = st.columns(3, gap="medium")
        with m1:
            st.markdown(
                f"<div class='stat-caja'><div class='stat-num'>{len(leyendo)}</div>"
                "<div class='stat-txt'>Leyendo ahora</div></div>",
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown(
                f"<div class='stat-caja'><div class='stat-num'>{len(q_leer)}</div>"
                "<div class='stat-txt'>Quiero leer</div></div>",
                unsafe_allow_html=True,
            )
        with m3:
            st.markdown(
                f"<div class='stat-caja'><div class='stat-num'>{len(terminados)}</div>"
                "<div class='stat-txt'>Terminados</div></div>",
                unsafe_allow_html=True,
            )


def _sinopsis_corta(texto, limite=260):
    texto = (texto or "").strip()
    if len(texto) <= limite:
        return texto, False
    corte = texto[:limite].rsplit(" ", 1)[0].rstrip(",.;:—- ")
    return corte + "…", True


def ficha(libro, clave):
    agente = st.session_state.agente
    with st.container(border=True, key=f"panel_ficha_{clave}"):
        c1, c2 = st.columns([1, 1.9], gap="large")
        with c1:
            if libro["portada"]:
                st.image(libro["portada"], width=280)
            else:
                st.caption("El catálogo no tiene una portada para este libro.")
        with c2:
            fecha = str(libro.get("fecha") or "")
            anio = fecha[:4] if fecha[:4].isdigit() else fecha
            if libro["calificacion"]:
                cal = f"★ {libro['calificacion']}/5 ({libro['num_calificaciones']} opiniones)"
            else:
                cal = "Sin calificaciones"
            meta = " · ".join(x for x in [str(libro.get("genero") or ""), anio, cal] if x)

            st.markdown(
                f"<div class='ficha-titulo'>{html.escape(str(libro['titulo']))}</div>"
                f"<div class='ficha-autor'>por {html.escape(str(libro['autor']))}</div>"
                f"<div class='ficha-meta'>{html.escape(meta)}</div>",
                unsafe_allow_html=True,
            )

            st.markdown("<div class='ficha-label'>Guardar en mi estantería</div>", unsafe_allow_html=True)
            botones = st.columns(3)
            for col, (estado, etiqueta) in zip(botones, db.ESTADOS.items()):
                if col.button(etiqueta, key=f"{clave}_{estado}", use_container_width=True):
                    agente.ejecutar("guardar", libro=libro, estado=estado)
                    st.toast(f"Guardado en: {etiqueta}")

            st.markdown("<div class='ficha-label'>Dónde comprarlo</div>", unsafe_allow_html=True)
            cols = st.columns(2)
            enlaces = books_api.enlaces_compra(libro["titulo"], libro["autor"])
            for col, (tienda, url) in zip(cols, enlaces.items()):
                col.link_button(tienda, url, use_container_width=True)

            corta, hay_mas = _sinopsis_corta(libro["sinopsis"])
            st.markdown("<div class='ficha-label'>Sinopsis</div>", unsafe_allow_html=True)
            completa = hay_mas and st.checkbox("Leer sinopsis completa", key=f"{clave}_sinopsis")
            st.write(libro["sinopsis"] if completa else corta)
            if libro.get("sinopsis_fuente"):
                st.caption(f"Sinopsis tomada de {libro['sinopsis_fuente']}.")


def _dibujar_guia_libro(frame, texto_estado="Centra la portada dentro del marco"):
    vista = frame.copy()
    alto, ancho = vista.shape[:2]
    y1, y2 = int(alto * 0.08), int(alto * 0.92)
    x1, x2 = int(ancho * 0.22), int(ancho * 0.78)

    oscura = (vista * 0.55).astype(np.uint8)
    oscura[y1:y2, x1:x2] = vista[y1:y2, x1:x2]
    vista = oscura

    color = (201, 183, 247)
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
        st.error("No pude abrir la cámara. Ciérrala en otras apps e intenta de nuevo.")
        return

    visor, estado = st.empty(), st.empty()
    estado.info("Cámara activa. Encuadra toda la portada dentro del marco.")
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
                    estado.info(f"Mantén la portada dentro del marco... escaneando en {restante:.1f} s")
                else:
                    visor.image(
                        cv2.cvtColor(_dibujar_guia_libro(frame, "Capturando..."), cv2.COLOR_BGR2RGB),
                        channels="RGB",
                        width=620,
                    )
                    estado.info("Leyendo título y autor...")
                    inicio_api = time.perf_counter()
                    with st.spinner("Identificando portada y rellenando ficha..."):
                        libro = agente.ejecutar("reconocer", frame=frame, usar_vision=True)
                    duracion = time.perf_counter() - inicio_api

                    if libro:
                        estado.success(
                            f"Detectado ({libro.get('fuente_reconocimiento', 'IA')}): "
                            f"{libro['titulo']} — {libro['autor']} ({duracion:.1f} s)"
                        )
                        st.session_state.libro_vivo = libro
                        break
                    else:
                        estado.warning(
                            "No pude leer bien la portada. Mejora la luz o acerca el libro al marco."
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
                estado.info("Cámara activa. Coloca la portada completa dentro del marco y mantenla quieta 5 s.")

            time.sleep(0.04)
    finally:
        cam.release()

    if st.session_state.get("libro_vivo"):
        st.rerun()


def _render_vista_estanteria_detalle(agente):
    _banner_pagina("Mi Estantería", "Organiza tus repisas y registra en qué página vas", "♖")

    listas = {est: agente.ejecutar("estanteria", estado=est) for est in db.ESTADOS}
    tabs_labels = [f"{db.ESTADOS[est]} ({len(listas[est])})" for est in db.ESTADOS]
    estados = list(db.ESTADOS)

    for tab, estado in zip(st.tabs(tabs_labels), estados):
        with tab:
            libros = listas[estado]
            if not libros:
                st.info(f"Aún no hay ejemplares en «{db.ESTADOS[estado]}».")
                continue

            with st.container(border=True, key=f"panel_repisa_{estado}"):
                for inicio in range(0, len(libros), 4):
                    fila = libros[inicio : inicio + 4]
                    cols = st.columns(4, gap="medium")
                    for col, l in zip(cols, fila):
                        with col:
                            titulo_corto = (
                                l["titulo"] if len(l["titulo"]) <= 26 else l["titulo"][:24] + "…"
                            )
                            sub_info = ""
                            if estado == "leyendo":
                                pct = _porcentaje_lectura(
                                    l.get("pagina_actual", 0), l.get("paginas_total", 300)
                                )
                                sub_info = f"Pág. {l.get('pagina_actual', 0)} · {pct}%"
                            img_tag = (
                                f"<img src='{html.escape(l['portada_url'])}' width='135'/>"
                                if l.get("portada_url")
                                else ""
                            )
                            st.markdown(
                                f"<div class='nicho-libro'>{img_tag}"
                                f"<div style='font-weight:700; font-size:1.1rem; margin-top:0.5rem; color:#3B2A22;'>{html.escape(titulo_corto)}</div>"
                                f"<div style='font-size:0.95rem; color:#6B4E40;'>{html.escape(sub_info)}</div>"
                                f"</div>",
                                unsafe_allow_html=True,
                            )
                    st.markdown("<div class='repisa-madera'></div>", unsafe_allow_html=True)

            for l in libros:
                with st.container(border=True, key=f"panel_libro_{estado}_{l['id']}"):
                    c1, c2, c3 = st.columns([1, 3.2, 1.5], gap="large")
                    with c1:
                        if l.get("portada_url"):
                            st.image(l["portada_url"], width=120)
                    with c2:
                        st.markdown(f"### {l['titulo']}")
                        st.write(f"**{l['autor']}** · *{l.get('genero') or 'Literatura'}*")
                        if estado == "leyendo":
                            pag_actual = int(l.get("pagina_actual") or 0)
                            pag_total = max(1, int(l.get("paginas_total") or 300))
                            st.markdown(
                                _barra_progreso_html(pag_actual, pag_total),
                                unsafe_allow_html=True,
                            )
                            p1, p2, p3 = st.columns([1, 1, 1.2])
                            nueva_pag = p1.number_input(
                                "Página actual",
                                min_value=0,
                                max_value=5000,
                                value=pag_actual,
                                step=1,
                                key=f"pag_act_{l['id']}",
                            )
                            nuevo_total = p2.number_input(
                                "Total páginas",
                                min_value=1,
                                max_value=5000,
                                value=pag_total,
                                step=5,
                                key=f"pag_tot_{l['id']}",
                            )
                            nota_actual = st.text_input(
                                "Marcapáginas o nota personal",
                                value=l.get("nota_lectura") or "",
                                placeholder="Capítulo o frase donde te quedaste...",
                                key=f"nota_{l['id']}",
                            )
                            if p3.button(
                                "Guardar avance",
                                key=f"save_prog_{l['id']}",
                                use_container_width=True,
                            ):
                                db.actualizar_progreso(
                                    agente.usuario_id,
                                    l["id"],
                                    nueva_pag,
                                    nuevo_total,
                                    nota_actual,
                                )
                                if nueva_pag >= nuevo_total:
                                    agente.ejecutar(
                                        "mover", libro_id=l["id"], estado="terminado"
                                    )
                                    st.toast("Libro completado y movido a Terminado.")
                                else:
                                    st.toast(f"Avance guardado en página {nueva_pag}.")
                                st.rerun()
                        elif estado == "terminado" and l.get("nota_lectura"):
                            st.info(f"Nota guardada: «{l['nota_lectura']}»")

                    with c3:
                        if estado == "quiero_leer":
                            if st.button(
                                "Empezar lectura",
                                key=f"start_{l['id']}",
                                use_container_width=True,
                            ):
                                agente.ejecutar("mover", libro_id=l["id"], estado="leyendo")
                                st.rerun()
                        elif estado == "leyendo":
                            if st.button(
                                "Marcar terminado",
                                key=f"finish_{l['id']}",
                                use_container_width=True,
                            ):
                                agente.ejecutar("mover", libro_id=l["id"], estado="terminado")
                                st.rerun()

                        nuevo = st.selectbox(
                            "Mover a",
                            estados,
                            index=estados.index(estado),
                            format_func=db.ESTADOS.get,
                            key=f"mv_{estado}_{l['id']}",
                        )
                        if nuevo != estado:
                            agente.ejecutar("mover", libro_id=l["id"], estado=nuevo)
                            st.rerun()

                        if st.button(
                            "Quitar",
                            key=f"rm_{estado}_{l['id']}",
                            use_container_width=True,
                        ):
                            agente.ejecutar("quitar", libro_id=l["id"])
                            st.rerun()


def pantalla_bienvenida():
    st.markdown(_html_portada("Estudio literario", compacta=True), unsafe_allow_html=True)
    _, centro, _ = st.columns([1, 2, 1])
    with centro:
        with st.container(border=True, key="panel_bienvenida"):
            st.markdown("<div class='titulo-seccion' style='margin:0.2rem 0 0.8rem 0; font-size:1.6rem;'>Tu estantería personal</div>", unsafe_allow_html=True)
            nombre = st.text_input("¿Cómo te llamas?")
            if st.button("Entrar a mi estantería", use_container_width=True) and nombre.strip():
                st.session_state.agente = LibreriaAgent(nombre)
                st.session_state.vista_actual = "inicio"
                st.rerun()


if "agente" not in st.session_state:
    pantalla_bienvenida()
    st.stop()

agente = st.session_state.agente
if "vista_actual" not in st.session_state:
    st.session_state.vista_actual = "inicio"

if st.session_state.vista_actual != "inicio":
    top_izq, top_der = st.columns([3.2, 1.5])
    with top_izq:
        st.caption(f"Estantería de {agente.nombre}")
    with top_der:
        if st.button("Volver a la Estantería Principal", use_container_width=True):
            _cambiar_frase_dinamica()
            st.session_state.vista_actual = "inicio"
            st.rerun()

st.sidebar.markdown(f"## {agente.nombre}")
if st.sidebar.button("Estantería Principal", use_container_width=True):
    st.session_state.vista_actual = "inicio"
    st.rerun()
for tomo in TOMOS_MENU:
    if st.sidebar.button(tomo["boton"], key=f"sb_{tomo['vista']}", use_container_width=True):
        st.session_state.vista_actual = tomo["vista"]
        st.rerun()
if st.sidebar.button("Cambiar de lectora", use_container_width=True):
    st.session_state.clear()
    st.rerun()

vista = st.session_state.vista_actual

if vista == "inicio":
    _render_estanteria_principal(agente)

elif vista == "estanteria":
    _render_vista_estanteria_detalle(agente)

elif vista == "recomendador":
    _banner_pagina("Oráculo Literario", "Tres lecturas elegidas según tus géneros", "♗")
    generos = st.multiselect("¿Qué géneros te gustan?", GENEROS)
    if st.button("Recomiéndame 3 libros"):
        if not generos:
            st.warning("Elige al menos un género.")
        else:
            with st.spinner("Seleccionando 3 ejemplares para ti..."):
                st.session_state.recs = agente.ejecutar(
                    "recomendar", generos=generos
                )
            if not st.session_state.recs:
                st.warning("No pude verificar libros ahora. Intenta de nuevo.")

    for i, libro in enumerate(st.session_state.get("recs", [])):
        ficha(libro, f"rec{i}")

elif vista == "reconocedor":
    _banner_pagina("Espejo de Portadas", "Reconocedor en vivo con cámara", "♘")
    if st.session_state.pop("subir_pagina", False):
        components.html(
            f"<!-- {time.time()} --><script>"
            "const d = window.parent.document;"
            "['section[data-testid=\"stMain\"]','section.main','div[data-testid=\"stAppViewContainer\"]'].forEach(function(q){"
            "var e = d.querySelector(q); if (e) e.scrollTo({top: 0, behavior: 'smooth'});});"
            "window.parent.scrollTo({top: 0, behavior: 'smooth'});"
            "</script>",
            height=0,
        )

    _, centro, _ = st.columns([0.5, 3, 0.5])
    with centro:
        st.markdown(
            "<div style='text-align:center; font-size:1.2rem; color:#EBD3C3; margin-bottom:0.8rem;'>"
            "Muestra la portada de un libro dentro del marco y mantenla quieta 5 segundos.</div>",
            unsafe_allow_html=True,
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

        activar = st.toggle("Activar cámara", key="toggle_camara")
        if st.session_state.get("libro_vivo"):
            st.markdown(
                f"<div style='text-align:center; font-size:1.05rem; color:#EBD3C3;'>Libro detectado con "
                f"{html.escape(str(st.session_state.libro_vivo.get('fuente_reconocimiento', 'IA')))}</div>",
                unsafe_allow_html=True,
            )
            ficha(st.session_state.libro_vivo, "vivo")
            _, col_otro, _ = st.columns([1, 1.2, 1])
            with col_otro:
                if st.button("Escanear otro libro", use_container_width=True):
                    st.session_state.libro_vivo = None
                    st.session_state.subir_pagina = True
                    st.rerun()
        elif activar:
            escanear()
        else:
            st.info("Activa la cámara para escanear un libro.")

elif vista == "bitacora":
    _banner_pagina("Bitácora del Lector", "Guía y resumen del librero", "♕")
    with st.container(border=True, key="panel_bitacora"):
        st.write(agente.ejecutar("bienvenida"))