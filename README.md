<div align="center">

# 📖 LIVÉLIE

### Estudio literario y biblioteca personal interactiva

**Estantería personal**, recomendaciones por género, búsqueda por título y reconocimiento de portadas en **Streamlit**.

<br>

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Rama](https://img.shields.io/badge/Rama-diseno--estanterias-8F5B5E?style=for-the-badge)

<br>

<img src="capturas/livelie_inicio.png" alt="LIVÉLIE · Estudio Literario" width="85%">

</div>

---

## ✨ ¿Qué es LIVÉLIE?

Una aplicación web editorial construida con **Streamlit** para organizar lecturas personales, explorar recomendaciones por género, consultar fichas literarias con enlaces de compra, buscar libros por título y escanear portadas[cite: 1, 2, 4].

## 🎯 Módulos y funciones

| | Módulo | Función principal |
|:---:|:---|:---|
| 📚 | **Mi Estantería** | Repisas de *Quiero leer*, *Leyendo* y *Terminados*, avance por páginas, porcentaje y notas |
| 🔮 | **Oráculo Literario** | Selección múltiple de géneros para obtener recomendaciones con ficha completa[cite: 2] |
| 📷 | **Espejo de Portadas** | Escáner con guía de encuadre (`OpenCV` + `NumPy` + visión/OCR) para identificar portadas |
| 🔎 | **Archivo Literario** | Búsqueda por título con portada, autor, calificaciones, sinopsis traducida al español y tiendas |
| 🕯️ | **Ambiente Editorial** | Estética suave en tonos cacao y rosa palo, video/niebla cálida y rotación automática de frases[cite: 2, 4] |

Además:

- 🔐 Autenticación de usuarios y persistencia de biblioteca con SQLite (`bookagent/db.py`)[cite: 2]
- 🌐 Traducción automática de sinopsis al español con caché para evitar repetir peticiones
- ⏱️ Rotación automática de frases literarias cada `SEGUNDOS_FRASE` segundos sin recargar toda la página[cite: 2]
- 🔑 Claves y APIs separadas del código mediante variables de entorno o `st.secrets`

## 📸 Captura

<div align="center">

### 🏛️ Vista del estudio literario
<img src="capturas/livelie_inicio.png" alt="Captura de LIVÉLIE" width="85%">

</div>

---

## 🛠️ Tecnologías

| Capa | Tecnología |
|:---|:---|
| Interfaz web | Python · Streamlit (`@st.fragment`, `st.form`, `components.html`) |
| Visión y cómputo | OpenCV (`cv2`) · NumPy |
| Persistencia | SQLite (`bookagent/db.py`)[cite: 2] |
| Agente y catálogos | `bookagent` · APIs de libros y modelos configurables |

## 🚀 Instalación

### 1. Clonar el repositorio y cambiar de rama

```bash
git clone [https://github.com/AreR9/livelie-bookagent.git](https://github.com/AreR9/livelie-bookagent.git)
cd livelie-bookagent
git checkout diseno-estanterias
