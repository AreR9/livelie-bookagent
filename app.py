import base64
import html
import json
import random
import sys
import time
import urllib.parse
import urllib.request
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
    page_title="LIVÉLIE · Estudio Literario",
    page_icon="L",
    layout="wide",
    initial_sidebar_state="collapsed",
)

SEGUNDOS_FRASE = 12

FRASES_LECTORES = [
    "Un lector vive mil vidas antes de morir; quien nunca lee vive solo una.",
    "Siempre imaginé que el Paraíso sería algún tipo de biblioteca.",
    "Los libros son una magia única y portátil que cabe entre tus manos.",
    "No hay mejor refugio que una taza tibia y un capítulo más antes de dormir.",
    "Cada libro en esta repisa guarda una conversación esperando ser abierta.",
    "Leer es viajar sin mover los pies y volver siendo alguien distinto.",
    "Entre página y página siempre cabe un instante de calma.",
]

# --- ESTILO EDITORIAL MINIMALISTA CON NIEBLA CÁLIDA SOBRE VIDEO DE FONDO ---
ESTILO_MINIMAL = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --bg-papel: rgba(255, 253, 252, 0.88);
    --rosa-palo: #C88A8E;
    --rosa-suave: #F3E5E4;
    --cacao: #3B2824;
    --cacao-suave: #694D47;
    --linea: #E5D2CE;
}

html, body {
    background-color: #F6ECEA !important;
}

.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main {
    background: transparent !important;
    color: var(--cacao) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

/* Evita que Streamlit atenúe la pantalla al interactuar */
[data-stale="true"] {
    opacity: 1 !important;
    transition: none !important;
}

/* SÍMBOLO DE ESPADA FINO EN EL BOTÓN DEL SIDEBAR (SIN EMOJI) */
[data-testid="stIconMaterial"],
[data-testid="stSidebarCollapseButton"] span,
[data-testid="stSidebarExpandButton"] span {
    font-size: 0 !important;
    color: transparent !important;
    overflow: hidden !important;
    max-width: 24px !important;
    min-width: 24px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    position: relative !important;
}

[data-testid="stIconMaterial"]::after,
[data-testid="stSidebarCollapseButton"] span::after,
[data-testid="stSidebarExpandButton"] span::after {
    content: "";
    display: inline-block;
    width: 18px;
    height: 18px;
    background-color: #5C3A36;
    -webkit-mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M14.5 17.5L3 6V3h3l11.5 11.5'/><path d='M13 19l6-6'/><path d='M16 16l4 4'/><path d='M19 21l2-2'/></svg>") no-repeat center / contain;
    mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M14.5 17.5L3 6V3h3l11.5 11.5'/><path d='M13 19l6-6'/><path d='M16 16l4 4'/><path d='M19 21l2-2'/></svg>") no-repeat center / contain;
}

/* Ocultar el iframe auxiliar del video/rotador para no dejar espacio en blanco */
iframe[title="streamlit_components_v1.html"] {
    height: 0 !important;
    min-height: 0 !important;
    border: none !important;
    position: fixed !important;
    pointer-events: none !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
}

.block-container {
    max-width: 1180px !important;
    padding-top: 2rem !important;
    padding-bottom: 4rem !important;
    background: transparent !important;
}

/* SIDEBAR FINO Y EDITORIAL */
section[data-testid="stSidebar"] {
    background: rgba(251, 243, 241, 0.90) !important;
    backdrop-filter: blur(12px) !important;
    border-right: 1px solid var(--linea) !important;
    padding-top: 1.5rem !important;
}

section[data-testid="stSidebar"] * {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

section[data-testid="stSidebar"] h3 {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    font-size: 1.75rem !important;
    font-weight: 600 !important;
    color: var(--cacao) !important;
    padding-bottom: 0.6rem !important;
    border-bottom: 1px solid var(--linea) !important;
    margin-bottom: 1rem !important;
}

section[data-testid="stSidebar"] .stButton > button {
    background: rgba(255, 252, 250, 0.85) !important;
    border: 1px solid #DEC7C2 !important;
    border-radius: 999px !important;
    padding: 0.48rem 1.15rem !important;
    min-height: 40px !important;
    margin-bottom: 0.35rem !important;
    box-shadow: none !important;
    white-space: nowrap !important;
}

section[data-testid="stSidebar"] .stButton > button p,
section[data-testid="stSidebar"] .stButton > button span {
    color: #3B2824 !important;
    font-size: 0.95rem !important;
    font-weight: 500 !important;
}

section[data-testid="stSidebar"] .stButton > button:hover {
    background: #F3E5E4 !important;
    border-color: #C88A8E !important;
    transform: none !important;
}

h1, h2, h3, .stSubheader {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    color: var(--cacao) !important;
    font-weight: 600 !important;
    letter-spacing: -0.01em !important;
}

p, label, li, .stMarkdown, .stCaption {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.1rem !important;
    line-height: 1.7 !important;
    color: var(--cacao) !important;
}

.stCaption, small {
    color: #4D3530 !important;
    font-size: 1rem !important;
    font-weight: 500 !important;
}

/* CABECERA MINIMALISTA CENTRADA */
.hero-minimal {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 1.2rem 1rem 1.6rem 1rem;
    max-width: 840px;
    margin: 0 auto;
    width: 100%;
}

.kicker-minimal {
    display: inline-block;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.86rem;
    font-weight: 700;
    letter-spacing: 0.24em;
    text-transform: uppercase;
    color: #5C3A36;
    background: rgba(255, 252, 250, 0.82);
    padding: 0.34rem 1rem;
    border-radius: 999px;
    margin-bottom: 0.65rem;
    box-shadow: 0 4px 14px rgba(59, 40, 36, 0.06);
}

.titulo-livelie {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-weight: 600;
    font-size: clamp(3.5rem, 6.5vw, 5.2rem);
    letter-spacing: 0.22em;
    line-height: 1.1;
    color: var(--cacao);
    text-shadow: 0 2px 22px rgba(255, 253, 252, 0.95), 0 0 8px rgba(255, 253, 252, 0.9);
    margin: 0.2rem 0 1rem 0;
    padding-left: 0.22em;
    text-align: center;
}

.linea-fina {
    width: 68px;
    height: 2px;
    background-color: var(--rosa-palo);
    margin: 0 auto 1.15rem auto;
}

.frase-editorial {
    display: inline-block;
    max-width: 100%;
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-style: italic;
    font-weight: 600;
    font-size: 1.65rem;
    line-height: 1.45;
    color: #3B2824;
    background: rgba(255, 252, 250, 0.82);
    padding: 0.42rem 1.4rem;
    border-radius: 20px;
    text-shadow: 0 1px 12px rgba(255, 253, 252, 0.9);
    margin: 0 auto;
    text-align: center;
    transition: opacity 0.45s ease;
}

/* TARJETAS DE CRISTAL ESMERILADO SUAVE */
[class*="st-key-panel"] {
    background: var(--bg-papel) !important;
    backdrop-filter: blur(12px) !important;
    border: 1px solid var(--linea) !important;
    border-radius: 32px !important;
    padding: 2.3rem 2.5rem !important;
    box-shadow: 0 20px 48px rgba(59, 40, 36, 0.1) !important;
    margin-bottom: 1.8rem !important;
}

/* TARJETA ESPECIAL DEL LOGIN */
[class*="st-key-panel_bienvenida"] {
    background: rgba(255, 252, 250, 0.92) !important;
    border: 1px solid #DEC7C2 !important;
    border-radius: 34px !important;
    padding: 2.2rem 2.4rem !important;
    box-shadow: 0 24px 56px rgba(59, 40, 36, 0.14) !important;
}

div[data-testid="stForm"] {
    background: rgba(253, 249, 248, 0.92) !important;
    border: 1px solid var(--linea) !important;
    border-radius: 26px !important;
    padding: 1.5rem 1.7rem !important;
}

.repisa-minimal {
    height: 10px;
    width: 100%;
    background: linear-gradient(90deg, #E8D5D1 0%, #CFAFA9 50%, #E8D5D1 100%);
    border-radius: 999px;
    margin: 1rem 0 1.8rem 0;
    box-shadow: 0 8px 18px rgba(59, 40, 36, 0.1);
}

.nicho-libro {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-start;
    text-align: center;
    padding: 0.3rem;
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}

.nicho-libro:hover {
    transform: translateY(-6px);
}

.nicho-libro img {
    display: block;
    margin: 0 auto;
    border-radius: 14px !important;
    box-shadow: 0 14px 28px rgba(59, 40, 36, 0.16);
}

.rol-skill {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.82rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--cacao-suave);
    margin: 0.9rem 0 0.45rem 0;
    min-height: 2.4rem;
    display: flex;
    align-items: center;
    justify-content: center;
}

/* BOTONES PÍLDORA MÁS GRANDES, ALINEADOS Y SIN CORTES */
.stButton > button, .stLinkButton > a, div[data-testid="stFormSubmitButton"] > button {
    background: var(--cacao) !important;
    color: #FFFDFC !important;
    border: 1px solid var(--cacao) !important;
    border-radius: 999px !important;
    padding: 0.82rem 1.45rem !important;
    min-height: 54px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.04rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    box-shadow: 0 8px 20px rgba(59, 40, 36, 0.15) !important;
    transition: all 0.22s ease !important;
    white-space: nowrap !important;
}

.stButton > button p, .stLinkButton > a p, .stButton > button span, .stLinkButton > a span,
div[data-testid="stFormSubmitButton"] > button p {
    color: #FFFDFC !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.04rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}

.stButton > button:hover, .stLinkButton > a:hover, div[data-testid="stFormSubmitButton"] > button:hover {
    background: #8F5B5E !important;
    border-color: #8F5B5E !important;
    transform: translateY(-1px) !important;
}

button[kind="secondary"] {
    background: rgba(252, 245, 244, 0.96) !important;
    color: var(--cacao) !important;
    border: 1px solid #D9BEB9 !important;
    box-shadow: 0 4px 12px rgba(59, 40, 36, 0.06) !important;
}
button[kind="secondary"] p {
    color: var(--cacao) !important;
}
button[kind="secondary"]:hover {
    background: var(--rosa-suave) !important;
    border-color: var(--rosa-palo) !important;
}

[class*="st-key-tomo_btn_"] > button {
    padding: 0.82rem 0.9rem !important;
    font-size: 0.98rem !important;
}
[class*="st-key-tomo_btn_"] > button p {
    font-size: 0.98rem !important;
}

.st-key-tomo_btn_estanteria button { background: #8F5B5E !important; border-color: #8F5B5E !important; }
.st-key-tomo_btn_recomendador button { background: #9C7263 !important; border-color: #9C7263 !important; }
.st-key-tomo_btn_reconocedor button { background: #7D5A63 !important; border-color: #7D5A63 !important; }
.st-key-tomo_btn_buscador button { background: #5A413B !important; border-color: #5A413B !important; }

/* CAMPOS DE TEXTO MÁS CÓMODOS */
.stTextInput > div > div > input, .stNumberInput > div > div > input, .stTextArea textarea,
.stMultiSelect > div > div, .stSelectbox > div > div {
    background-color: #FFFFFF !important;
    border: 1px solid #DEC7C2 !important;
    border-radius: 20px !important;
    padding: 0.72rem 1rem !important;
    min-height: 48px !important;
    color: var(--cacao) !important;
    font-size: 1.08rem !important;
}

.stTextInput > div > div > input:focus, .stTextArea textarea:focus {
    border-color: #8F5B5E !important;
    box-shadow: 0 0 0 3px rgba(200, 138, 142, 0.22) !important;
}

.stat-caja {
    background: rgba(252, 248, 247, 0.9);
    border: 1px solid var(--linea);
    border-radius: 22px;
    padding: 1.1rem 0.8rem;
    text-align: center;
}
.stat-num {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 2.6rem;
    font-weight: 600;
    color: var(--cacao);
    line-height: 1.05;
}
.stat-txt {
    font-size: 0.94rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    color: var(--cacao-suave);
    margin-top: 0.25rem;
}

.progreso-caja {
    background: #FCF8F7;
    border: 1px solid var(--linea);
    border-radius: 18px;
    padding: 0.85rem 1.1rem;
    margin: 0.6rem 0 1rem 0;
}
.progreso-fondo {
    width: 100%;
    height: 8px;
    background: #EADAD7;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 0.45rem;
}
.progreso-relleno {
    height: 100%;
    background: linear-gradient(90deg, #C88A8E 0%, #8F5B5E 100%);
    border-radius: 999px;
}

button[data-baseweb="tab"] {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1.02rem !important;
    font-weight: 600 !important;
    color: var(--cacao-suave) !important;
    background: rgba(255, 255, 255, 0.92) !important;
    border: 1px solid var(--linea) !important;
    border-radius: 999px !important;
    padding: 0.62rem 1.45rem !important;
    margin-right: 8px;
}
button[data-baseweb="tab"][aria-selected="true"] {
    background: var(--cacao) !important;
    border-color: var(--cacao) !important;
    color: #FFFDFC !important;
}
button[data-baseweb="tab"][aria-selected="true"] p {
    color: #FFFDFC !important;
}

div[data-testid="stAlert"] {
    background: rgba(255, 255, 255, 0.92) !important;
    border: 1px solid var(--rosa-palo) !important;
    border-radius: 20px !important;
}

div[data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.9) !important;
    border: 1px solid var(--linea) !important;
    border-radius: 22px !important;
}

.ficha-titulo {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-weight: 600;
    font-size: 2.4rem;
    line-height: 1.15;
    color: var(--cacao);
}
.ficha-autor {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-style: italic;
    font-size: 1.42rem;
    color: var(--cacao-suave);
    margin-top: 0.15rem;
}
.ficha-meta {
    font-size: 1rem;
    color: var(--cacao-suave);
    margin: 0.35rem 0 1rem 0;
}
.ficha-label {
    font-size: 0.86rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #8F5B5E;
    margin: 1rem 0 0.4rem 0;
}

.stLinkButton > a {
    background: rgba(255, 253, 252, 0.92) !important;
    color: var(--cacao) !important;
    border: 1px solid var(--linea) !important;
    box-shadow: none !important;
}
.stLinkButton > a p, .stLinkButton > a span {
    color: var(--cacao) !important;
}
.stLinkButton > a:hover {
    background: var(--rosa-suave) !important;
    border-color: var(--rosa-palo) !important;
}

div[data-testid="stImage"], div[data-testid="stToggle"] {
    display: flex;
    justify-content: center;
}
img {
    border-radius: 14px !important;
}
</style>
"""
st.markdown(ESTILO_MINIMAL, unsafe_allow_html=True)

# --- VIDEO DE FONDO PERSISTENTE + ROTACIÓN AUTOMÁTICA DE FRASES ---
VIDEO_FONDO = Path(__file__).with_name("fondo.mp4")


@st.cache_resource(show_spinner=False)
def _video_base64():
    try:
        return base64.b64encode(VIDEO_FONDO.read_bytes()).decode("utf-8")
    except OSError:
        return None


def _montar_fondo_y_rotador_frases(segundos=12):
    """Inyecta el video una sola vez y cambia la frase sola cada N segundos sin recargar."""
    b64 = _video_base64()
    src_js = json.dumps(f"data:video/mp4;base64,{b64}") if b64 else "null"
    frases_js = json.dumps(FRASES_LECTORES, ensure_ascii=False)
    intervalo_ms = max(2, int(segundos)) * 1000
    components.html(
        f"""
        <script>
        (function() {{
            const doc = window.parent.document;
            const win = window.parent;

            if (!doc.getElementById('livelie-bg-layer')) {{
                const wrap = doc.createElement('div');
                wrap.id = 'livelie-bg-layer';
                wrap.style.cssText = 'position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden;';

                const videoSrc = {src_js};
                if (videoSrc) {{
                    const vid = doc.createElement('video');
                    vid.src = videoSrc;
                    vid.autoplay = true;
                    vid.muted = true;
                    vid.loop = true;
                    vid.playsInline = true;
                    vid.style.cssText = 'width:100vw;height:100vh;object-fit:cover;filter:saturate(0.95) brightness(1.0);';
                    wrap.appendChild(vid);
                }}

                const niebla = doc.createElement('div');
                niebla.style.cssText =
                    'position:fixed;inset:0;' +
                    'background:radial-gradient(circle at 50% 30%, rgba(252,246,244,0.22) 0%, rgba(247,236,233,0.34) 60%, rgba(238,220,217,0.46) 100%);' +
                    'backdrop-filter:blur(2.5px);' +
                    '-webkit-backdrop-filter:blur(2.5px);';
                wrap.appendChild(niebla);

                doc.body.prepend(wrap);
            }}

            win.__livelieFrases = {frases_js};
            if (win.__livelieFraseTimer) {{
                win.clearInterval(win.__livelieFraseTimer);
            }}
            win.__livelieFraseTimer = win.setInterval(function() {{
                const lista = win.__livelieFrases || [];
                if (!lista.length) return;
                const els = doc.querySelectorAll('.frase-editorial');
                if (!els.length) return;
                const actualTexto = (els[0].textContent || '').replace(/^[«“]|[»”]$/g, '').trim();
                const idxActual = lista.indexOf(actualTexto);
                const siguiente = lista[(idxActual + 1 + lista.length) % lista.length];
                els.forEach(function(el) {{
                    el.style.opacity = '0';
                    win.setTimeout(function() {{
                        el.textContent = '«' + siguiente + '»';
                        el.style.opacity = '1';
                    }}, 320);
                }});
            }}, {intervalo_ms});
        }})();
        </script>
        """,
        height=0,
    )


_montar_fondo_y_rotador_frases(segundos=SEGUNDOS_FRASE)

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


def _obtener_frase_inicial():
    if "frase_inicial" not in st.session_state:
        st.session_state.frase_inicial = random.choice(FRASES_LECTORES)
    return st.session_state.frase_inicial


def _portada_editorial_svg(titulo_linea1, titulo_linea2, subtitulo, fondo, acento):
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="215" height="295" viewBox="0 0 215 295">
      <rect x="4" y="4" width="207" height="287" rx="16" fill="{fondo}"/>
      <rect x="4" y="4" width="14" height="287" rx="8" fill="#000000" opacity="0.14"/>
      <rect x="28" y="18" width="169" height="259" rx="10" fill="none" stroke="{acento}" stroke-width="1" opacity="0.7"/>
      <ellipse cx="112" cy="146" rx="58" ry="78" fill="none" stroke="{acento}" stroke-width="1" opacity="0.55"/>
      <text x="112" y="46" text-anchor="middle" fill="{acento}" font-family="sans-serif" font-size="8" letter-spacing="3.5" opacity="0.85">LIVÉLIE</text>
      <text x="112" y="138" text-anchor="middle" fill="#FFFDFC" font-family="Georgia, serif" font-size="16.5" font-weight="normal" letter-spacing="1">{html.escape(titulo_linea1)}</text>
      <text x="112" y="161" text-anchor="middle" fill="#FFFDFC" font-family="Georgia, serif" font-size="16.5" font-weight="normal" letter-spacing="1">{html.escape(titulo_linea2)}</text>
      <line x1="92" y1="176" x2="132" y2="176" stroke="{acento}" stroke-width="0.9" opacity="0.8"/>
      <text x="112" y="196" text-anchor="middle" fill="{acento}" font-family="Georgia, serif" font-size="10.5" font-style="italic">{html.escape(subtitulo)}</text>
      <text x="112" y="256" text-anchor="middle" fill="{acento}" font-family="sans-serif" font-size="7.5" letter-spacing="2.5" opacity="0.75">COLECCIÓN</text>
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
        "linea2": "ESTANTERÍA",
        "subtitulo": "Repisas y progreso",
        "fondo": "#8F5B5E",
        "acento": "#F7E6E4",
    },
    {
        "vista": "recomendador",
        "rol": "Curaduría por género",
        "boton": "Recomendador",
        "linea1": "ORÁCULO",
        "linea2": "LITERARIO",
        "subtitulo": "Tres lecturas para ti",
        "fondo": "#9C7263",
        "acento": "#F7EBE6",
    },
    {
        "vista": "reconocedor",
        "rol": "Cámara y catálogo",
        "boton": "Reconocedor",
        "linea1": "ESPEJO DE",
        "linea2": "PORTADAS",
        "subtitulo": "Escáner en vivo",
        "fondo": "#7D5A63",
        "acento": "#F5E6EA",
    },
    {
        "vista": "buscador",
        "rol": "Título y ficha",
        "boton": "Buscador",
        "linea1": "ARCHIVO",
        "linea2": "LITERARIO",
        "subtitulo": "Busca y abre su ficha",
        "fondo": "#5A413B",
        "acento": "#EFE3DF",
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
        f"<div style='display:flex; justify-content:space-between; font-size:0.95rem; font-weight:600; color:#3B2824;'>"
        f"<span>Marcapáginas · Página {actual} de {total}</span>"
        f"<span style='color:#8F5B5E;'>{pct}%</span>"
        f"</div>"
        f"<div class='progreso-fondo'>"
        f"<div class='progreso-relleno' style='width:{pct}%;'></div>"
        f"</div>"
        f"</div>"
    )


def _banner_pagina(titulo, subtitulo):
    st.markdown(
        f"<div class='hero-minimal' style='padding:0.4rem 1rem 1.4rem 1rem;'>"
        f"<div class='kicker-minimal'>LIVÉLIE · ESTUDIO LITERARIO</div>"
        f"<h1 style='font-size:3.15rem; margin:0.2rem 0 0.5rem 0; text-shadow: 0 2px 18px rgba(255,253,252,0.92);'>{html.escape(titulo)}</h1>"
        f"<div class='linea-fina'></div>"
        f"<div class='frase-editorial' style='font-size:1.4rem;'>{html.escape(subtitulo)}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_estanteria_principal(agente):
    q_leer = agente.ejecutar("estanteria", estado="quiero_leer")
    leyendo = agente.ejecutar("estanteria", estado="leyendo")
    terminados = agente.ejecutar("estanteria", estado="terminado")

    frase = _obtener_frase_inicial()
    st.markdown(
        f"<div class='hero-minimal'>"
        f"<div class='kicker-minimal'>BIBLIOTECA DE {html.escape(agente.nombre.upper())}</div>"
        f"<div class='titulo-livelie'>LIVÉLIE</div>"
        f"<div class='linea-fina'></div>"
        f"<div class='frase-editorial'>«{html.escape(frase)}»</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    with st.container(border=True, key="panel_home"):
        cols = st.columns(4, gap="large")
        for col, tomo in zip(cols, TOMOS_MENU):
            with col:
                img_svg = _portada_editorial_svg(
                    tomo["linea1"],
                    tomo["linea2"],
                    tomo["subtitulo"],
                    tomo["fondo"],
                    tomo["acento"],
                )
                st.markdown(
                    f"<div class='nicho-libro'>"
                    f"<img src='{img_svg}' width='180' alt='{html.escape(tomo['boton'])}'/>"
                    f"<div class='rol-skill'>{html.escape(tomo['rol'])}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                if st.button(
                    tomo["boton"],
                    key=f"tomo_btn_{tomo['vista']}",
                    use_container_width=True,
                ):
                    st.session_state.vista_actual = tomo["vista"]
                    st.rerun()

        st.markdown("<div class='repisa-minimal'></div>", unsafe_allow_html=True)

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


def _parece_espanol(texto):
    t = (texto or "").lower().strip()
    if not t:
        return True
    palabras_es = {
        " el ", " la ", " los ", " las ", " un ", " una ", " de ", " del ",
        " en ", " por ", " para ", " con ", " que ", " y ", " su ", " sus ",
        " historia ", " novela ", " mundo ", " vida ", " capítulo ",
    }
    padded = f" {t} "
    aciertos = sum(1 for p in palabras_es if p in padded)
    caracteres_es = sum(1 for c in t if c in "áéíóúñ¿¡")
    return aciertos >= 3 or caracteres_es >= 2


@st.cache_data(show_spinner=False)
def _traducir_sinopsis_es(texto):
    limpio = (texto or "").strip()
    if not limpio or _parece_espanol(limpio):
        return limpio

    try:
        trozos = [limpio[i : i + 450] for i in range(0, len(limpio), 450)]
        partes_traducidas = []
        for trozo in trozos[:4]:
            url = (
                "https://api.mymemory.translated.net/get?q="
                + urllib.parse.quote(trozo)
                + "&langpair=en|es"
            )
            req = urllib.request.Request(url, headers={"User-Agent": "LIVELIE/1.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            trad = ((data.get("responseData") or {}).get("translatedText") or "").strip()
            if trad and "MYMEMORY WARNING" not in trad.upper():
                partes_traducidas.append(trad)
            else:
                partes_traducidas.append(trozo)
        resultado = " ".join(partes_traducidas).strip()
        if resultado:
            return resultado
    except Exception:
        pass

    return limpio


def _sinopsis_corta(texto, limite=260):
    texto = (texto or "").strip()
    if len(texto) <= limite:
        return texto, False
    corte = texto[:limite].rsplit(" ", 1)[0].rstrip(",.;:—- ")
    return corte + "…", True


def _libro_guardado_a_ficha(l):
    """Adapta un registro de SQLite al formato esperado por ficha()."""
    return {
        "titulo": l.get("titulo") or "Sin título",
        "autor": l.get("autor") or "Autor desconocido",
        "sinopsis": l.get("sinopsis") or "Sin sinopsis registrada.",
        "fecha": l.get("fecha_publicacion") or "",
        "genero": l.get("genero") or "Literatura",
        "calificacion": l.get("calificacion"),
        "num_calificaciones": l.get("num_calificaciones") or 0,
        "portada": l.get("portada_url") or "",
        "isbn": l.get("isbn") or "",
        "sinopsis_fuente": "catálogo guardado",
    }


def ficha(libro, clave):
    agente = st.session_state.agente
    with st.container(border=True, key=f"panel_ficha_{clave}"):
        c1, c2 = st.columns([1, 2], gap="large")
        with c1:
            if libro["portada"]:
                st.image(libro["portada"], width=250)
            else:
                st.caption("Sin portada disponible.")
        with c2:
            fecha = str(libro.get("fecha") or "")
            anio = fecha[:4] if fecha[:4].isdigit() else fecha
            cal = (
                f"{libro['calificacion']}/5 ({libro['num_calificaciones']} opiniones)"
                if libro["calificacion"]
                else "Sin calificaciones"
            )
            meta = " · ".join(x for x in [str(libro.get("genero") or ""), anio, cal] if x)

            st.markdown(
                f"<div class='ficha-titulo'>{html.escape(str(libro['titulo']))}</div>"
                f"<div class='ficha-autor'>por {html.escape(str(libro['autor']))}</div>"
                f"<div class='ficha-meta'>{html.escape(meta)}</div>",
                unsafe_allow_html=True,
            )

            st.markdown("<div class='ficha-label'>Guardar en estantería</div>", unsafe_allow_html=True)
            botones = st.columns(3)
            for col, (estado, etiqueta) in zip(botones, db.ESTADOS.items()):
                if col.button(etiqueta, key=f"{clave}_{estado}", use_container_width=True):
                    agente.ejecutar("guardar", libro=libro, estado=estado)
                    st.toast(f"Guardado en {etiqueta}")

            st.markdown("<div class='ficha-label'>Dónde conseguirlo</div>", unsafe_allow_html=True)
            cols = st.columns(2)
            enlaces = books_api.enlaces_compra(libro["titulo"], libro["autor"])
            for col, (tienda, url) in zip(cols, enlaces.items()):
                col.link_button(tienda, url, use_container_width=True)

            sinopsis_raw = (libro.get("sinopsis") or "").strip()
            sinopsis_es = _traducir_sinopsis_es(sinopsis_raw)
            fue_traducida = bool(sinopsis_raw and sinopsis_es and sinopsis_es != sinopsis_raw)

            corta, hay_mas = _sinopsis_corta(sinopsis_es)
            st.markdown("<div class='ficha-label'>Sinopsis</div>", unsafe_allow_html=True)
            completa = hay_mas and st.checkbox("Leer sinopsis completa", key=f"{clave}_sinopsis")
            st.write(sinopsis_es if completa else corta)

            if fue_traducida:
                st.caption("Traducción automática al español.")
            if libro.get("sinopsis_fuente"):
                st.caption(f"Fuente: {libro['sinopsis_fuente']}")


def _dibujar_guia_libro(frame, texto_estado="Centra la portada dentro del marco"):
    vista = frame.copy()
    alto, ancho = vista.shape[:2]
    y1, y2 = int(alto * 0.08), int(alto * 0.92)
    x1, x2 = int(ancho * 0.22), int(ancho * 0.78)

    oscura = (vista * 0.55).astype(np.uint8)
    oscura[y1:y2, x1:x2] = vista[y1:y2, x1:x2]
    vista = oscura

    color = (210, 185, 225)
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
        (248, 240, 242),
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
                    estado.info(f"Mantén la portada quieta dentro del marco ({restante:.1f} s)")
                else:
                    visor.image(
                        cv2.cvtColor(_dibujar_guia_libro(frame, "Capturando..."), cv2.COLOR_BGR2RGB),
                        channels="RGB",
                        width=620,
                    )
                    estado.info("Leyendo título y autor...")
                    inicio_api = time.perf_counter()
                    with st.spinner("Identificando portada y completando ficha..."):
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
                        _dibujar_guia_libro(frame, "Encuadra titulo y autor"),
                        cv2.COLOR_BGR2RGB,
                    ),
                    channels="RGB",
                    width=620,
                )
                estado.info("Cámara activa. Coloca la portada dentro del marco y mantenla quieta 5 s.")

            time.sleep(0.04)
    finally:
        cam.release()

    if st.session_state.get("libro_vivo"):
        st.rerun()


@st.fragment
def _tarjeta_libro_estanteria(agente, l, estado, estados):
    ficha_abierta_id = st.session_state.get("ficha_guardada_id")
    esta_abierta = ficha_abierta_id == l["id"]

    with st.container(border=True, key=f"panel_libro_{estado}_{l['id']}"):
        c1, c2, c3 = st.columns([1, 3.2, 1.5], gap="large")
        with c1:
            if l.get("portada_url"):
                st.image(l["portada_url"], width=125)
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
                with st.form(key=f"form_avance_{l['id']}"):
                    p1, p2 = st.columns(2)
                    nueva_pag = p1.number_input(
                        "Página actual",
                        min_value=0,
                        max_value=5000,
                        value=pag_actual,
                        step=1,
                    )
                    nuevo_total = p2.number_input(
                        "Total páginas",
                        min_value=1,
                        max_value=5000,
                        value=pag_total,
                        step=5,
                    )
                    nota_actual = st.text_input(
                        "Marcapáginas o nota personal",
                        value=l.get("nota_lectura") or "",
                        placeholder="Capítulo o frase donde te quedaste...",
                    )
                    if st.form_submit_button("Guardar avance", use_container_width=True):
                        db.actualizar_progreso(
                            agente.usuario_id,
                            l["id"],
                            nueva_pag,
                            nuevo_total,
                            nota_actual,
                        )
                        if nueva_pag >= nuevo_total:
                            agente.ejecutar("mover", libro_id=l["id"], estado="terminado")
                            st.toast("Libro completado y movido a Terminado.")
                            st.rerun(scope="app")
                        else:
                            st.toast(f"Avance guardado en página {nueva_pag}.")
                            st.rerun(scope="fragment")

            elif estado == "terminado" and l.get("nota_lectura"):
                st.info(f"Nota guardada: «{l['nota_lectura']}»")

        with c3:
            etiqueta_ficha = "Ocultar ficha" if esta_abierta else "Ver ficha"
            if st.button(
                etiqueta_ficha,
                key=f"ficha_btn_{estado}_{l['id']}",
                type="primary" if esta_abierta else "secondary",
                use_container_width=True,
            ):
                st.session_state.ficha_guardada_id = None if esta_abierta else l["id"]
                st.rerun(scope="fragment")

            if estado == "quiero_leer":
                if st.button(
                    "Empezar lectura",
                    key=f"start_{l['id']}",
                    use_container_width=True,
                ):
                    agente.ejecutar("mover", libro_id=l["id"], estado="leyendo")
                    st.rerun(scope="app")
            elif estado == "leyendo":
                if st.button(
                    "Marcar terminado",
                    key=f"finish_{l['id']}",
                    use_container_width=True,
                ):
                    agente.ejecutar("mover", libro_id=l["id"], estado="terminado")
                    st.rerun(scope="app")

            nuevo = st.selectbox(
                "Mover a",
                estados,
                index=estados.index(estado),
                format_func=db.ESTADOS.get,
                key=f"mv_{estado}_{l['id']}",
            )
            if nuevo != estado:
                agente.ejecutar("mover", libro_id=l["id"], estado=nuevo)
                st.rerun(scope="app")

            if st.button(
                "Quitar",
                key=f"rm_{estado}_{l['id']}",
                use_container_width=True,
            ):
                if st.session_state.get("ficha_guardada_id") == l["id"]:
                    st.session_state.ficha_guardada_id = None
                agente.ejecutar("quitar", libro_id=l["id"])
                st.rerun(scope="app")

        if esta_abierta:
            st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
            ficha(_libro_guardado_a_ficha(l), f"guardado_{estado}_{l['id']}")


def _render_vista_estanteria_detalle(agente):
    _banner_pagina("Mi Estantería", "Organiza tus repisas, abre fichas y registra tu avance")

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
                                f"<div style='font-weight:700; font-size:1rem; margin-top:0.55rem; color:#3B2824;'>{html.escape(titulo_corto)}</div>"
                                f"<div style='font-size:0.88rem; color:#755852;'>{html.escape(sub_info)}</div>"
                                f"</div>",
                                unsafe_allow_html=True,
                            )
                            abierta = st.session_state.get("ficha_guardada_id") == l["id"]
                            if col.button(
                                "Ocultar ficha" if abierta else "Ver ficha",
                                key=f"nicho_ficha_{estado}_{l['id']}",
                                type="secondary",
                                use_container_width=True,
                            ):
                                st.session_state.ficha_guardada_id = None if abierta else l["id"]
                                st.rerun()
                    st.markdown("<div class='repisa-minimal'></div>", unsafe_allow_html=True)

            for l in libros:
                _tarjeta_libro_estanteria(agente, l, estado, estados)


@st.fragment
def _render_recomendador_interactivo(agente):
    _banner_pagina("Oráculo Literario", "Tres lecturas elegidas según tus géneros")

    if "generos_elegidos" not in st.session_state:
        st.session_state.generos_elegidos = []

    with st.container(border=True, key="panel_recomendador"):
        st.markdown(
            "<div class='ficha-label' style='margin-top:0;'>Elige los géneros que te apetecen hoy</div>",
            unsafe_allow_html=True,
        )
        for fila_idx in range(0, len(GENEROS), 4):
            fila = GENEROS[fila_idx : fila_idx + 4]
            cols = st.columns(4, gap="medium")
            for col, gen in zip(cols, fila):
                activo = gen in st.session_state.generos_elegidos
                etiqueta = f"✓ {gen}" if activo else gen
                tipo = "primary" if activo else "secondary"
                if col.button(
                    etiqueta,
                    key=f"btn_gen_{gen}",
                    type=tipo,
                    use_container_width=True,
                ):
                    if activo:
                        st.session_state.generos_elegidos.remove(gen)
                    else:
                        st.session_state.generos_elegidos.append(gen)
                    st.rerun(scope="fragment")

        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
        elegidos = st.session_state.generos_elegidos
        if elegidos:
            st.write(f"**Seleccionados:** {', '.join(elegidos)}")
        else:
            st.caption("Toca uno o varios botones para armar tu selección.")

        c_buscar, c_limpiar = st.columns([2.4, 1])
        if c_buscar.button("Recomiéndame 3 libros", type="primary", use_container_width=True):
            if not elegidos:
                st.warning("Selecciona al menos un género tocando su botón.")
            else:
                with st.spinner("Seleccionando 3 ejemplares para ti..."):
                    st.session_state.recs = agente.ejecutar(
                        "recomendar", generos=elegidos
                    )
                if not st.session_state.recs:
                    st.warning("No pude verificar libros ahora. Intenta de nuevo.")
        if elegidos and c_limpiar.button("Limpiar", type="secondary", use_container_width=True):
            st.session_state.generos_elegidos = []
            st.session_state.recs = []
            st.rerun(scope="fragment")

    for i, libro in enumerate(st.session_state.get("recs", [])):
        ficha(libro, f"rec{i}")


def pantalla_bienvenida():
    db.init_db()
    st.markdown(
        f"<div class='hero-minimal' style='padding-bottom:1.2rem;'>"
        f"<div class='kicker-minimal'>ESTUDIO LITERARIO</div>"
        f"<div class='titulo-livelie'>LIVÉLIE</div>"
        f"<div class='linea-fina'></div>"
        f"<div class='frase-editorial'>«{html.escape(_obtener_frase_inicial())}»</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    _, centro, _ = st.columns([0.75, 2.2, 0.75])
    with centro:
        with st.container(border=True, key="panel_bienvenida"):
            st.markdown(
                "<div style='text-align:center; margin-bottom:1.1rem;'>"
                "<div class='ficha-label' style='margin:0 0 0.25rem 0;'>Bienvenida a tu rincón de lectura</div>"
                "<div style='font-family:\"Cormorant Garamond\", Georgia, serif; font-size:2rem; font-weight:600; color:#3B2824;'>Tu estantería personal</div>"
                "</div>",
                unsafe_allow_html=True,
            )
            tab_iniciar, tab_crear = st.tabs(["Iniciar sesión", "Crear cuenta"])

            with tab_iniciar:
                with st.form("form_login"):
                    usuario = st.text_input("Nombre de lectora", placeholder="Tu usuario")
                    clave = st.text_input("Contraseña", type="password", placeholder="Tu contraseña")
                    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                    if st.form_submit_button("Entrar a mi estantería", use_container_width=True):
                        ok, nombre_real, msg = db.autenticar_usuario(usuario, clave)
                        if ok:
                            st.session_state.agente = LibreriaAgent(nombre_real)
                            st.session_state.vista_actual = "inicio"
                            st.rerun()
                        else:
                            st.error(msg)

            with tab_crear:
                with st.form("form_registro"):
                    nuevo_usr = st.text_input("Elige tu nombre de lectora", placeholder="Ej. Areli")
                    nueva_clave = st.text_input("Crea una contraseña", type="password", placeholder="Mínimo 4 caracteres")
                    conf_clave = st.text_input("Confirma tu contraseña", type="password", placeholder="Repite tu contraseña")
                    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                    if st.form_submit_button("Crear cuenta y entrar", use_container_width=True):
                        if nueva_clave != conf_clave:
                            st.error("Las contraseñas no coinciden.")
                        else:
                            ok, msg = db.registrar_usuario(nuevo_usr, nueva_clave)
                            if ok:
                                st.session_state.agente = LibreriaAgent(nuevo_usr.strip())
                                st.session_state.vista_actual = "inicio"
                                st.toast(msg)
                                st.rerun()
                            else:
                                st.error(msg)


if "agente" not in st.session_state:
    pantalla_bienvenida()
    st.stop()

agente = st.session_state.agente
if "vista_actual" not in st.session_state:
    st.session_state.vista_actual = "inicio"

if st.session_state.vista_actual != "inicio":
    top_izq, top_der = st.columns([2.7, 1.8], vertical_alignment="center")
    with top_izq:
        st.markdown(
            f"<span class='kicker-minimal' style='margin:0; font-size:0.84rem; letter-spacing:0.16em;'>"
            f"Estantería de {html.escape(agente.nombre)}</span>",
            unsafe_allow_html=True,
        )
    with top_der:
        if st.button("Volver a La Estantería", use_container_width=True):
            st.session_state.vista_actual = "inicio"
            st.rerun()

st.sidebar.markdown(f"### {agente.nombre}")
if st.sidebar.button("La Estantería", use_container_width=True):
    st.session_state.vista_actual = "inicio"
    st.rerun()
for tomo in TOMOS_MENU:
    if st.sidebar.button(tomo["boton"], key=f"sb_{tomo['vista']}", use_container_width=True):
        st.session_state.vista_actual = tomo["vista"]
        st.rerun()
if st.sidebar.button("Cerrar sesión", use_container_width=True):
    st.session_state.clear()
    st.rerun()

vista = st.session_state.vista_actual

if vista == "inicio":
    _render_estanteria_principal(agente)

elif vista == "estanteria":
    _render_vista_estanteria_detalle(agente)

elif vista == "recomendador":
    _render_recomendador_interactivo(agente)

elif vista == "reconocedor":
    _banner_pagina("Espejo de Portadas", "Reconocedor en vivo con cámara")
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
        activar = st.toggle("Activar cámara", key="toggle_camara")
        if st.session_state.get("libro_vivo"):
            st.caption(
                f"Libro detectado con {st.session_state.libro_vivo.get('fuente_reconocimiento', 'IA')}"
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

elif vista == "buscador":
    _banner_pagina("Archivo Literario", "Busca un libro por título y consulta su ficha completa")
    with st.container(border=True, key="panel_buscador"):
        with st.form("form_buscador_catalogo"):
            titulo_busqueda = st.text_input(
                "Título del libro",
                placeholder="Ej. Orgullo y prejuicio, La sombra del viento...",
            )
            if st.form_submit_button("Buscar libro", use_container_width=True):
                if not titulo_busqueda.strip():
                    st.warning("Escribe el título del libro que deseas buscar.")
                else:
                    with st.spinner("Buscando ficha en el catálogo..."):
                        st.session_state.libro_buscado = agente.ejecutar(
                            "buscar_por_titulo", titulo=titulo_busqueda
                        )
                    if not st.session_state.libro_buscado:
                        st.warning("No encontré ese libro en el catálogo.")

    if st.session_state.get("libro_buscado"):
        ficha(st.session_state.libro_buscado, "buscador_ficha")