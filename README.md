# LIVÉLIE · Estudio Literario

Aplicación web editorial desarrollada con **Streamlit** para gestionar una biblioteca personal, explorar recomendaciones por género, consultar fichas literarias con enlaces de compra, buscar libros por título y reconocer portadas[cite: 1, 2, 4].

## Funcionalidades

* **Mi Estantería:** Organiza tus lecturas en *Quiero leer*, *Leyendo* y *Terminados*, con registro de página actual, total de páginas, porcentaje de avance, notas y marcapáginas[cite: 2].
* **Oráculo Literario:** Selección múltiple de géneros literarios para obtener recomendaciones de libros con ficha completa[cite: 2].
* **Espejo de Portadas:** Escáner con cámara (`OpenCV` y `NumPy`) y apoyo de visión/OCR con guía de encuadre para identificar portadas (pensado principalmente para ejecución local con cámara conectada)[cite: 2, 4].
* **Archivo Literario:** Búsqueda directa de libros por título y visualización de portada, autor, género, año, calificación, sinopsis (con traducción automática al español y caché) y enlaces de compra.
* **Estética y experiencia:** Interfaz minimalista con tipografías *Cormorant Garamond* y *Plus Jakarta Sans*, fondo de biblioteca con niebla cálida y rotación automática de frases literarias (`SEGUNDOS_FRASE`)[cite: 2, 4].

## Estructura del proyecto

```text
LIVÉLIE/
├── app.py              # Interfaz en Streamlit, estilos, rotador de frases, escáner y vistas
├── bookagent/          # Agente, consultas de libros, integración con APIs y persistencia (db.py)
├── fondo.mp4           # Video de fondo opcional para la capa de niebla cálida
└── requirements.txt    # Dependencias de Python
