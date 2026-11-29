# LIVÉLIE · Estudio Literario

Tu rincón digital de lectura: una aplicación web en **Streamlit** pensada para organizar tu biblioteca personal, descubrir lecturas según tu estado de ánimo y consultar fichas literarias con calidez editorial[cite: 1, 2, 4].

## ¿Qué puedes hacer en LIVÉLIE?

* **Mi Estantería:** Organiza tus libros en *Quiero leer*, *Leyendo* y *Terminados*, lleva el control de página actual, total de páginas y porcentaje de avance, y guarda tus notas o marcapáginas[cite: 2].
* **Oráculo Literario:** Elige uno o varios géneros literarios y recibe recomendaciones de libros con su ficha completa[cite: 2].
* **Espejo de Portadas:** Escáner con guía de encuadre apoyado en *OpenCV*, *NumPy*, visión y OCR para reconocer portadas (ideal al ejecutarlo en local con cámara conectada).
* **Archivo Literario:** Busca un libro por título y consulta su ficha con portada, autor, género, año, calificaciones, sinopsis traducida automáticamente al español con caché y enlaces para conseguirlo.
* **Ambiente editorial:** Paleta suave en tonos cacao y rosa palo, tipografías *Cormorant Garamond* y *Plus Jakarta Sans*, fondo con niebla cálida y frases literarias que cambian solas cada cierto tiempo (`SEGUNDOS_FRASE`)[cite: 2, 4].

## Estructura del proyecto

```text
LIVÉLIE/
├── app.py              # Interfaz en Streamlit, estilos editoriales, rotador de frases y vistas
├── bookagent/          # Agente literario, consultas de catálogo, APIs y base de datos (db.py)
├── fondo.mp4           # Video de fondo opcional para la capa de niebla cálida
└── requirements.txt    # Dependencias del entorno Python
