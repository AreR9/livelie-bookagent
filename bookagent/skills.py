import random
import re
from difflib import SequenceMatcher
from . import books_api, db, llm, vision

SYSTEM_REC = (
    "Eres un librero y otaku experto en novedades editoriales, manga japonés, manhwa coreano y cómics (2020-2026). "
    "Recomienda obras reales, famosas y ACTUALES publicadas o en auge entre 2020 y 2026. "
    "PROHIBIDO recomendar clásicos antiguos anteriores a 2018. "
    "Si entre los géneros está 'Cómics y manga', DEBES recomendar exclusivamente mangas japoneses o manhwas coreanos "
    "famosos y modernos (ej. Dandadan, Chainsaw Man, Jujutsu Kaisen, Kaiju No. 8, Frieren, Sakamoto Days, "
    "Solo Leveling, Gachiakuta, Kagurabachi, Oshi no Ko, Spy x Family, etc.) adaptados a los demás géneros elegidos. "
    'Responde SOLO con JSON válido: {"libros": [{"titulo": "...", "autor": "..."}]}. Sin texto extra.'
)

SYSTEM_FICHA = (
    "Eres un bibliotecario experto en literatura, cine y novelizaciones oficiales. "
    "Completa TODOS los campos obligatorios de la ficha bibliográfica del libro indicado, "
    "siempre redactados en ESPAÑOL. "
    "NUNCA pongas 'Desconocido', 'Información no disponible' ni dejes campos vacíos. "
    "Responde SOLO con JSON válido con estas claves exactas: "
    '{"titulo": "...", "titulo_original": "título original exacto", '
    '"autor": "...", "genero": "género en español", "fecha": "YYYY", '
    '"calificacion": 4.2, "num_calificaciones": 120, '
    '"sinopsis": "sinopsis fiel en español de 3 a 4 líneas"}.'
)

SYSTEM_TRADUCIR = (
    "Eres un traductor literario profesional. Traduce al ESPAÑOL neutro, natural y fluido "
    "la siguiente sinopsis de libro. Conserva los nombres propios y devuelve SOLO con JSON: "
    '{"sinopsis_es": "..."}.'
)

# --- CATÁLOGO CURADO INSTANTÁNEO POR GÉNERO (4 TÍTULOS ACTUALES POR CADA UNO DE LOS 12 GÉNEROS) ---
CATALOGO_POR_GENERO = {
    "Fantasía": [
        {
            "titulo": "Alas de sangre (Empíreo 1)",
            "autor": "Rebecca Yarros",
            "fecha": "2023",
            "calificacion": 4.7,
            "num_calificaciones": 14200,
            "isbn": "9781649374042",
            "sinopsis": (
                "Violet Sorrengail esperaba pasar su vida entre libros en el Cuadrante de los Escribas, pero su madre, "
                "la comandante general, la obliga a entrar en el letal Colegio de Guerra de Basgiath para convertirse en "
                "jinete de dragones, donde solo los más astutos sobreviven."
            ),
        },
        {
            "titulo": "La vida invisible de Addie LaRue",
            "autor": "V. E. Schwab",
            "fecha": "2020",
            "calificacion": 4.6,
            "num_calificaciones": 12800,
            "isbn": "9780765387561",
            "sinopsis": (
                "En la Francia del siglo XVIII, una joven hace un pacto desesperado para vivir para siempre, pero con una "
                "maldición: nadie que conozca podrá recordarla jamás. Todo cambia trescientos años después cuando un "
                "librero en Nueva York pronuncia su nombre."
            ),
        },
        {
            "titulo": "El priorato del naranjo",
            "autor": "Samantha Shannon",
            "fecha": "2020",
            "calificacion": 4.6,
            "num_calificaciones": 8300,
            "isbn": "9781635570298",
            "sinopsis": (
                "Un mundo dividido entre Oriente y Occidente enfrenta el despertar de dragones ancestrales que escupen "
                "fuego. Tres mujeres desde reinos opuestos deberán unir secretos mágicos prohibidos para evitar la "
                "destrucción total de la humanidad."
            ),
        },
        {
            "titulo": "Trenza del Mar Esmeralda",
            "autor": "Brandon Sanderson",
            "fecha": "2023",
            "calificacion": 4.8,
            "num_calificaciones": 7600,
            "isbn": "9781250899651",
            "sinopsis": (
                "En un planeta donde los océanos están hechos de esporas mortales que estallan al contacto con el agua, "
                "una joven llamada Trenza abandona su tranquila isla como polizona en un barco pirata para rescatar "
                "a su amigo capturado por una hechicera."
            ),
        },
    ],
    "Ciencia ficción": [
        {
            "titulo": "Proyecto Hail Mary",
            "autor": "Andy Weir",
            "fecha": "2021",
            "calificacion": 4.8,
            "num_calificaciones": 11800,
            "isbn": "9780593135204",
            "sinopsis": (
                "Ryland Grace despierta solo en una nave espacial a años luz de la Tierra sin recordar su nombre ni su misión. "
                "Poco a poco descubre que es el único superviviente de una expedición desesperada para salvar al Sol de "
                "una extinción inminente, apoyado por un aliado alienígena inesperado."
            ),
        },
        {
            "titulo": "Klara y el Sol",
            "autor": "Kazuo Ishiguro",
            "fecha": "2021",
            "calificacion": 4.4,
            "num_calificaciones": 9500,
            "isbn": "9780593318171",
            "sinopsis": (
                "Desde el escaparate de una tienda, Klara, una Amiga Artificial con una extraordinaria capacidad de "
                "observación, espera ser elegida por un niño mientras analiza el comportamiento humano y el significado "
                "del amor y la lealtad."
            ),
        },
        {
            "titulo": "El Ministerio del Futuro",
            "autor": "Kim Stanley Robinson",
            "fecha": "2020",
            "calificacion": 4.3,
            "num_calificaciones": 6100,
            "isbn": "9780316300131",
            "sinopsis": (
                "Una organización internacional creada bajo el Acuerdo de París lucha por defender los derechos de las "
                "generaciones futuras frente a una crisis climática que transforma la geopolítica, la economía y la "
                "tecnología de la Tierra."
            ),
        },
        {
            "titulo": "Un salmo por los salvajes",
            "autor": "Becky Chambers",
            "fecha": "2021",
            "calificacion": 4.5,
            "num_calificaciones": 5400,
            "isbn": "9781250236210",
            "sinopsis": (
                "Siglos después de que los robots de la luna Panga cobraran conciencia y se retiraran a los bosques, "
                "un monje del té recibe la visita inesperada de un robot que regresa con una sola pregunta: ¿qué "
                "necesitan realmente los seres humanos?"
            ),
        },
    ],
    "Misterio": [
        {
            "titulo": "El club del crimen de los jueves",
            "autor": "Richard Osman",
            "fecha": "2020",
            "calificacion": 4.5,
            "num_calificaciones": 13900,
            "isbn": "9781984880963",
            "sinopsis": (
                "En una tranquila residencia de jubilados en Inglaterra, cuatro amigos septuagenarios se reúnen cada jueves "
                "para investigar crímenes sin resolver, hasta que un asesinato real ocurre frente a su propia puerta."
            ),
        },
        {
            "titulo": "Una familia nada normal",
            "autor": "Mattias Edvardsson",
            "fecha": "2020",
            "calificacion": 4.4,
            "num_calificaciones": 5900,
            "isbn": "9781250204455",
            "sinopsis": (
                "La vida perfecta de un pastor, una abogada y su hija adolescente se derrumba cuando la joven es acusada "
                "de asesinato. Cada miembro de la familia oculta su propia versión de lo ocurrido aquella noche."
            ),
        },
        {
            "titulo": "La lista de invitados",
            "autor": "Lucy Foley",
            "fecha": "2020",
            "calificacion": 4.4,
            "num_calificaciones": 11200,
            "isbn": "9780062868930",
            "sinopsis": (
                "En una remota isla frente a la costa de Irlanda se celebra una boda de ensueño. Cuando una tormenta "
                "aisla a los asistentes y aparece un cadáver, todos los invitados pasan a ser sospechosos."
            ),
        },
        {
            "titulo": "La paciente silenciosa",
            "autor": "Alex Michaelides",
            "fecha": "2020",
            "calificacion": 4.6,
            "num_calificaciones": 17400,
            "isbn": "9781250301697",
            "sinopsis": (
                "Alicia Berenson dispara cinco veces contra su marido y nunca vuelve a pronunciar una palabra. Un "
                "psicoterapeuta forense se obsesiona con descubrir qué ocurrió realmente esa noche y hacerla hablar."
            ),
        },
    ],
    "Terror": [
        {
            "titulo": "El instituto",
            "autor": "Stephen King",
            "fecha": "2020",
            "calificacion": 4.5,
            "num_calificaciones": 8900,
            "isbn": "9781982110567",
            "sinopsis": (
                "En mitad de la noche, unos intrusos asesinan a los padres de Luke Ellis y lo secuestran hacia una instalación "
                "secreta en Maine donde recluyen a niños con habilidades telepáticas y telequinéticas."
            ),
        },
        {
            "titulo": "Gótico",
            "autor": "Silvia Moreno-Garcia",
            "fecha": "2020",
            "calificacion": 4.4,
            "num_calificaciones": 10300,
            "isbn": "9780525620785",
            "sinopsis": (
                "En el México de los años cincuenta, Noemí Taboada viaja a una aislada mansión en las montañas de Hidalgo "
                "tras recibir una carta inquietante de su prima recién casada, descubriendo una casa viva llena de secretos."
            ),
        },
        {
            "titulo": "Nuestra parte de noche",
            "autor": "Mariana Enríquez",
            "fecha": "2020",
            "calificacion": 4.7,
            "num_calificaciones": 7800,
            "isbn": "9788433998859",
            "sinopsis": (
                "Un padre y su hijo cruzan Argentina por carretera huyendo de una poderosa secta secreta que utiliza al "
                "padre como médium para invocar una entidad oscura y alcanzar la inmortalidad."
            ),
        },
        {
            "titulo": "La casa en el fin de la calle Needless",
            "autor": "Catriona Ward",
            "fecha": "2021",
            "calificacion": 4.4,
            "num_calificaciones": 6400,
            "isbn": "9781250812681",
            "sinopsis": (
                "En una casa tapiada al borde del bosque viven Ted, su hija Lauren y su gata Olivia. Nadie en el vecindario "
                "imagina lo que se esconde detrás de las ventanas clavadas ni el vínculo con la desaparición de una niña."
            ),
        },
    ],
    "Romance": [
        {
            "titulo": "La hipótesis del amor",
            "autor": "Ali Hazelwood",
            "fecha": "2021",
            "calificacion": 4.5,
            "num_calificaciones": 13400,
            "isbn": "9780593336823",
            "sinopsis": (
                "Olive Smith, doctoranda en biología en Stanford, finge un noviazgo con Adam Carlsen, un joven y temido "
                "profesor conocido por su carácter implacable en el laboratorio, desatando una química inesperada."
            ),
        },
        {
            "titulo": "Gente que conocemos en vacaciones",
            "autor": "Emily Henry",
            "fecha": "2021",
            "calificacion": 4.5,
            "num_calificaciones": 12100,
            "isbn": "9781984806758",
            "sinopsis": (
                "Poppy y Alex son mejores amigos desde la universidad a pesar de ser polos opuestos. Tras dos años sin "
                "hablarse por un viaje que salió mal, deciden hacer una última escapada juntos para arreglarlo todo."
            ),
        },
        {
            "titulo": "Nosotros en la luna",
            "autor": "Alice Kellen",
            "fecha": "2020",
            "calificacion": 4.7,
            "num_calificaciones": 10900,
            "isbn": "9788408222156",
            "sinopsis": (
                "Rhys y Ginger se conocen una noche mágica en París. Aunque regresan a ciudades distintas, comienzan a "
                "intercambiar correos electrónicos que transforman sus vidas y ponen a prueba el destino."
            ),
        },
        {
            "titulo": "Romper el círculo",
            "autor": "Colleen Hoover",
            "fecha": "2021",
            "calificacion": 4.6,
            "num_calificaciones": 18200,
            "isbn": "9781501110368",
            "sinopsis": (
                "Lily Bloom abre su propia floristería en Boston y conoce a Ryle, un neurocirujano brillante. Todo parece "
                "idílico hasta que reaparece su primer amor y Lily debe tomar la decisión más difícil de su vida."
            ),
        },
    ],
    "Autoayuda": [
        {
            "titulo": "Hábitos atómicos",
            "autor": "James Clear",
            "fecha": "2020",
            "calificacion": 4.8,
            "num_calificaciones": 19800,
            "isbn": "9780735211292",
            "sinopsis": (
                "Un método práctico y respaldado por la ciencia para construir buenos hábitos y romper los malos mediante "
                "pequeños cambios diarios del 1 % que, acumulados con el tiempo, transforman tus resultados."
            ),
        },
        {
            "titulo": "Encuentra tu persona vitamina",
            "autor": "Marian Rojas Estapé",
            "fecha": "2021",
            "calificacion": 4.7,
            "num_calificaciones": 11500,
            "isbn": "9788467062212",
            "sinopsis": (
                "La psiquiatra Marian Rojas Estapé explica cómo funciona el apego, la oxitocina y los vínculos afectivos "
                "para aprender a rodearnos de personas que suman bienestar emocional a nuestra vida."
            ),
        },
        {
            "titulo": "El club de las 5 de la mañana",
            "autor": "Robin Sharma",
            "fecha": "2020",
            "calificacion": 4.5,
            "num_calificaciones": 9700,
            "isbn": "9781443456623",
            "sinopsis": (
                "A través de una fábula inspiradora, el autor presenta una rutina matinal diseñada para multiplicar la "
                "concentración, la energía física y la claridad mental antes de empezar la jornada."
            ),
        },
        {
            "titulo": "La montaña eres tú",
            "autor": "Brianna Wiest",
            "fecha": "2020",
            "calificacion": 4.6,
            "num_calificaciones": 8400,
            "isbn": "9781949759228",
            "sinopsis": (
                "Una guía profunda sobre cómo identificar el autosabotaje emocional, sanar bloqueos internos y convertir "
                "nuestros miedos más profundos en impulso para el crecimiento personal."
            ),
        },
    ],
    "Novela histórica": [
        {
            "titulo": "El infinito en un junco",
            "autor": "Irene Vallejo",
            "fecha": "2020",
            "calificacion": 4.8,
            "num_calificaciones": 9400,
            "isbn": "9788417860790",
            "sinopsis": (
                "Un recorrido fascinante por la invención de los libros en el mundo antiguo, desde las bibliotecas de "
                "Alejandría hasta los copistas que salvaron el conocimiento humano frente a guerras e incendios."
            ),
        },
        {
            "titulo": "Violeta",
            "autor": "Isabel Allende",
            "fecha": "2022",
            "calificacion": 4.6,
            "num_calificaciones": 10200,
            "isbn": "9780593490297",
            "sinopsis": (
                "Nacida en 1920 durante la gripe española, Violeta narra en una larga carta cien años de historia "
                "marcados por pasiones, crisis económicas, dictaduras y lucha por la libertad en Sudamérica."
            ),
        },
        {
            "titulo": "Los cuatro vientos",
            "autor": "Kristin Hannah",
            "fecha": "2021",
            "calificacion": 4.7,
            "num_calificaciones": 11600,
            "isbn": "9781250178602",
            "sinopsis": (
                "Ambientada en la Gran Depresión y las tormentas de polvo de Texas en 1934, sigue a Elsa Martinelli en "
                "su viaje hacia California para salvar a su familia y defender su dignidad."
            ),
        },
        {
            "titulo": "Hamnet",
            "autor": "Maggie O'Farrell",
            "fecha": "2020",
            "calificacion": 4.6,
            "num_calificaciones": 8900,
            "isbn": "9780525657606",
            "sinopsis": (
                "En la Inglaterra del siglo XVI, la muerte por peste del joven hijo de William Shakespeare transforma "
                "el duelo de su familia en el origen de una de las obras teatrales más universales."
            ),
        },
    ],
    "Thriller": [
        {
            "titulo": "La asistenta",
            "autor": "Freida McFadden",
            "fecha": "2022",
            "calificacion": 4.6,
            "num_calificaciones": 16500,
            "isbn": "9781538742570",
            "sinopsis": (
                "Millie acepta trabajar como empleada doméstica interna en la lujosa mansión de los Winchester, pero "
                "pronto descubre que las puertas de su cuarto solo se cierran por fuera y los secretos son mortales."
            ),
        },
        {
            "titulo": "La chica de nieve",
            "autor": "Javier Castillo",
            "fecha": "2020",
            "calificacion": 4.5,
            "num_calificaciones": 12400,
            "isbn": "9788491293545",
            "sinopsis": (
                "Durante el desfile de Acción de Gracias en Nueva York, una niña desaparece entre la multitud. Años "
                "después, una periodista recibe una cinta de vídeo que reabre el caso por completo."
            ),
        },
        {
            "titulo": "Verity: La sombra de un engaño",
            "autor": "Colleen Hoover",
            "fecha": "2021",
            "calificacion": 4.6,
            "num_calificaciones": 15800,
            "isbn": "9781538724736",
            "sinopsis": (
                "Una escritora contratada para terminar la saga de una autora accidentada encuentra una autobiografía "
                "oculta llena de confesiones escalofriantes sobre la familia."
            ),
        },
        {
            "titulo": "El cuco de cristal",
            "autor": "Javier Castillo",
            "fecha": "2023",
            "calificacion": 4.5,
            "num_calificaciones": 9100,
            "isbn": "9788491293569",
            "sinopsis": (
                "Tras recibir un trasplante de corazón, Cora viaja al pueblo de su donante y descubre una comunidad "
                "envuelta en desapariciones sin resolver durante décadas."
            ),
        },
    ],
    "Aventura": [
        {
            "titulo": "La ciudad de las bestias negras",
            "autor": "Arturo Pérez-Reverte",
            "fecha": "2021",
            "calificacion": 4.5,
            "num_calificaciones": 6700,
            "isbn": "9788420454603",
            "sinopsis": (
                "Una expedición a través de territorios inexplorados pone a prueba la astucia, el valor y la lealtad "
                "de un grupo de viajeros frente a peligros naturales y traiciones."
            ),
        },
        {
            "titulo": "El camino de los reyes (Edición ilustrada)",
            "autor": "Brandon Sanderson",
            "fecha": "2020",
            "calificacion": 4.9,
            "num_calificaciones": 14100,
            "isbn": "9780765365279",
            "sinopsis": (
                "En un mundo azotado por tormentas colosales, un esclavo lanza en mano, un noble visionario y una joven "
                "erudita emprenden travesías épicas que cambiarán el destino de Roshar."
            ),
        },
        {
            "titulo": "Piranesi",
            "autor": "Susanna Clarke",
            "fecha": "2020",
            "calificacion": 4.6,
            "num_calificaciones": 9300,
            "isbn": "9781635575637",
            "sinopsis": (
                "Piranesi explora un laberinto infinito de salas de mármol, estatuas gigantes y mareas interiores hasta "
                "que descubre pistas de otro visitante que revela una verdad oculta."
            ),
        },
        {
            "titulo": "La isla de los árboles desaparecidos",
            "autor": "Elif Shafak",
            "fecha": "2021",
            "calificacion": 4.6,
            "num_calificaciones": 7200,
            "isbn": "9781635578591",
            "sinopsis": (
                "Una historia de búsqueda, memoria y naturaleza entre Chipre y Londres narrada a través del viaje de una "
                "joven por reconstruir las raíces secretas de su familia."
            ),
        },
    ],
    "Biografía": [
        {
            "titulo": "En la sombra",
            "autor": "Príncipe Harry",
            "fecha": "2023",
            "calificacion": 4.3,
            "num_calificaciones": 11400,
            "isbn": "9780593593806",
            "sinopsis": (
                "Memorias íntimas en las que el duque de Sussex relata su infancia bajo el escrutinio público, la pérdida "
                "de su madre y su decisión de abrir un camino propio."
            ),
        },
        {
            "titulo": "Me alegro de que mi madre haya muerto",
            "autor": "Jennette McCurdy",
            "fecha": "2022",
            "calificacion": 4.7,
            "num_calificaciones": 15200,
            "isbn": "9781982185824",
            "sinopsis": (
                "Con humor mordaz y franqueza desgarradora, la exestrella juvenil relata su infancia en Hollywood, "
                "la presión familiar y su proceso de recuperación personal."
            ),
        },
        {
            "titulo": "Una tierra prometida",
            "autor": "Barack Obama",
            "fecha": "2020",
            "calificacion": 4.7,
            "num_calificaciones": 13600,
            "isbn": "9781524763169",
            "sinopsis": (
                "El expresidente estadounidense narra en primera persona su trayectoria política, los desafíos históricos "
                "en la Casa Blanca y el costado humano detrás de las decisiones globales."
            ),
        },
        {
            "titulo": "Luz en la oscuridad",
            "autor": "Michelle Obama",
            "fecha": "2022",
            "calificacion": 4.7,
            "num_calificaciones": 10800,
            "isbn": "9780593237465",
            "sinopsis": (
                "Reflexiones personales y herramientas prácticas sobre cómo mantener el equilibrio, superar la ansiedad "
                "y construir vínculos sólidos en tiempos de incertidumbre."
            ),
        },
    ],
    "Poesía": [
        {
            "titulo": "Home Body (En casa)",
            "autor": "Rupi Kaur",
            "fecha": "2020",
            "calificacion": 4.5,
            "num_calificaciones": 9800,
            "isbn": "9781449486808",
            "sinopsis": (
                "Una colección ilustrada de poemas íntimos sobre la aceptación propia, la salud mental, el descanso y "
                "el reencuentro con nuestro propio cuerpo como hogar."
            ),
        },
        {
            "titulo": "La colina que ascendemos",
            "autor": "Amanda Gorman",
            "fecha": "2021",
            "calificacion": 4.7,
            "num_calificaciones": 7500,
            "isbn": "9780593465271",
            "sinopsis": (
                "El célebre poema inaugural presentado en edición bilingüe y cuidada, un canto luminoso a la esperanza, "
                "la memoria colectiva y la reconciliación."
            ),
        },
        {
            "titulo": "El sol y sus flores",
            "autor": "Rupi Kaur",
            "fecha": "2020",
            "calificacion": 4.6,
            "num_calificaciones": 11200,
            "isbn": "9781449486792",
            "sinopsis": (
                "Versos divididos en cinco etapas —marchitarse, caer, enraizar, crecer y florecer— que exploran el "
                "desamor, las raíces familiares y el renacimiento emocional."
            ),
        },
        {
            "titulo": "Antología poética contemporánea",
            "autor": "Elvira Sastre",
            "fecha": "2021",
            "calificacion": 4.7,
            "num_calificaciones": 6900,
            "isbn": "9788432238925",
            "sinopsis": (
                "Selección de poemas cercanos y emotivos sobre el amor cotidiano, la nostalgia, las despedidas y la "
                "fuerza de la palabra escrita."
            ),
        },
    ],
    "Cómics y manga": [
        {
            "titulo": "Dandadan",
            "autor": "Yukinobu Tatsu",
            "fecha": "2021",
            "calificacion": 4.8,
            "num_calificaciones": 4820,
            "isbn": "9781974734634",
            "sinopsis": (
                "Momo Ayase cree en los fantasmas pero no en los extraterrestres, mientras que Okarun cree en los aliens "
                "pero niega lo paranormal. Juntos desatan una frenética aventura sobrenatural llena de acción y humor."
            ),
        },
        {
            "titulo": "Solo Leveling",
            "autor": "Chugong · DUBU",
            "fecha": "2021",
            "calificacion": 4.9,
            "num_calificaciones": 9150,
            "isbn": "9781975319434",
            "sinopsis": (
                "Sung Jinwoo, conocido como el cazador más débil de la humanidad, sobrevive a una mazmorra doble oculta "
                "y despierta un misterioso sistema que le permite subir de nivel sin límites."
            ),
        },
        {
            "titulo": "Frieren: Tras finalizar el viaje",
            "autor": "Kanehito Yamada · Tsukasa Abe",
            "fecha": "2020",
            "calificacion": 4.9,
            "num_calificaciones": 6430,
            "isbn": "9781974725762",
            "sinopsis": (
                "Tras derrotar al Rey Demonio, la maga elfa Frieren emprende un nuevo viaje por el mundo para comprender "
                "el valor del tiempo fugaz y los recuerdos junto a sus antiguos compañeros."
            ),
        },
        {
            "titulo": "Kaiju No. 8",
            "autor": "Naoya Matsumoto",
            "fecha": "2020",
            "calificacion": 4.7,
            "num_calificaciones": 5120,
            "isbn": "9781974725984",
            "sinopsis": (
                "Kafka Hibino trabaja limpiando restos de monstruos gigantes hasta que una criatura parasitaria lo "
                "transforma en un poderoso kaiju humanoide justo cuando intenta unirse a las Fuerzas de Defensa."
            ),
        },
        {
            "titulo": "Chainsaw Man",
            "autor": "Tatsuki Fujimoto",
            "fecha": "2020",
            "calificacion": 4.8,
            "num_calificaciones": 8740,
            "isbn": "9781974709939",
            "sinopsis": (
                "Denji sobrevive cazando demonios junto a Pochita, su demonio motosierra. Tras ser traicionado, ambos se "
                "fusionan en un híbrido imparable reclutado por Seguridad Pública en Tokio."
            ),
        },
    ],
}


# agarra un libro guardado en la lista fija y le arma su tarjeta con link de portada y de compra
def _construir_ficha_catalogo(item, genero_nombre):
    """Convierte un registro del catálogo curado en una ficha lista con portada y enlaces."""
    titulo = item["titulo"]
    autor = item["autor"]
    isbn = item.get("isbn", "")
    portada = f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg?default=false" if isbn else ""
    return {
        "titulo": titulo,
        "autor": autor,
        "sinopsis": item["sinopsis"],
        "sinopsis_fuente": "Curaduría LIVÉLIE",
        "fecha": item["fecha"],
        "genero": genero_nombre,
        "calificacion": item["calificacion"],
        "num_calificaciones": item["num_calificaciones"],
        "portada": portada,
        "isbn": isbn,
        "compra": books_api.enlaces_compra(titulo, autor, isbn),
    }


# escoge al azar 3 libros de los generos que pediste sin repetir los que ya viste
def recomendar_instantaneo(generos=None, excluir=(), limite=3):
    """Devuelve al instante 3 recomendaciones exactas del género o combinación elegida."""
    excluir_set = {t.strip().lower() for t in (excluir or []) if t}
    candidatos = []

    if generos:
        for gen in generos:
            lista_gen = CATALOGO_POR_GENERO.get(gen, [])
            for item in lista_gen:
                candidatos.append(_construir_ficha_catalogo(item, gen))
    else:
        for gen, lista_gen in CATALOGO_POR_GENERO.items():
            for item in lista_gen:
                candidatos.append(_construir_ficha_catalogo(item, gen))

    # Filtrar los ya mostrados para que al volver a picar salgan distintos
    no_vistos = [c for c in candidatos if c["titulo"].lower() not in excluir_set]
    pool = no_vistos if len(no_vistos) >= limite else candidatos

    # Si eligió varios géneros, repartir equilibradamente entre ellos
    if generos and len(generos) > 1:
        seleccion = []
        vistos_local = set()
        random.shuffle(pool)
        # Primero toma 1 de cada género elegido
        for gen in generos:
            for c in pool:
                if c["genero"] == gen and c["titulo"] not in vistos_local:
                    seleccion.append(c)
                    vistos_local.add(c["titulo"])
                    break
            if len(seleccion) >= limite:
                break
        # Completa hasta llegar a 3
        for c in pool:
            if len(seleccion) >= limite:
                break
            if c["titulo"] not in vistos_local:
                seleccion.append(c)
                vistos_local.add(c["titulo"])
        return seleccion[:limite]

    random.shuffle(pool)
    unicos = []
    vistos_local = set()
    for c in pool:
        if c["titulo"] not in vistos_local:
            unicos.append(c)
            vistos_local.add(c["titulo"])
        if len(unicos) >= limite:
            break
    return unicos


# arma el saludo inicial con el nombre del usuario y explica que hace la app
def bienvenida(agente):
    return (
        f"¡Hola, {agente.nombre}! Soy tu agente de librería. Puedo recomendarte "
        "3 libros reales según tus géneros favoritos, guardar tu estantería (quiero leer, "
        "leyendo y terminado) y reconocer en vivo cualquier libro con tu cámara."
    )


# pide 3 libros recomendados usando la lista rapida
def recomendar(agente, generos, excluir=()):
    """Devuelve al instante 3 libros curados exactos para los géneros elegidos."""
    return recomendar_instantaneo(generos=generos, excluir=excluir, limite=3)


# manda guardar el libro en la repisa que elegiste dentro de la base de datos
def guardar(agente, libro, estado):
    db.agregar_a_estanteria(agente.usuario_id, libro, estado)


# busca un libro por su nombre en internet y si le faltan datos los rellena
def buscar_por_titulo(agente, titulo):
    titulo = titulo.strip()
    if not titulo:
        return None
    libro = books_api.buscar_libro(titulo=titulo, min_similitud=0.25)
    return _completar_ficha_obligatoria(libro, titulo, "")


# saca la lista de los libros que tienes guardados en una repisa
def estanteria(agente, estado):
    return db.listar(agente.usuario_id, estado)


# cambia un libro de una repisa a otra
def mover(agente, libro_id, estado):
    db.mover(agente.usuario_id, libro_id, estado)


# borra un libro de tu estanteria
def quitar(agente, libro_id):
    db.quitar(agente.usuario_id, libro_id)


# revisa si un dato viene vacio o dice desconocido para saber que hay que rellenarlo
def _es_invalido(valor):
    texto = str(valor or "").strip().lower()
    return texto in (
        "",
        "none",
        "null",
        "desconocido",
        "autor desconocido",
        "sin género",
        "sin genero",
        "fecha no disponible",
        "sin sinopsis disponible.",
        "información no disponible.",
        "informacion no disponible.",
    )


# cuenta palabras comunes en ingles y español para adivinar en que idioma esta el resumen
def _esta_en_ingles(texto):
    t = f" {(texto or '').lower()} "
    if not t.strip():
        return False
    pistas_en = (
        " the ", " and ", " of ", " with ", " his ", " her ",
        " from ", " into ", " when ", " that ", " which ", " story ", " novel ",
    )
    pistas_es = (
        " el ", " la ", " los ", " las ", " de ", " del ",
        " que ", " una ", " para ", " con ", " historia ", " novela ",
    )
    score_en = sum(1 for p in pistas_en if p in t)
    score_es = sum(1 for p in pistas_es if p in t)
    return score_en >= 3 and score_en > score_es


# si el resumen del libro salio en ingles le pide a la ia que lo traduzca al español
def _asegurar_espanol(sinopsis):
    if _es_invalido(sinopsis):
        return ""
    if not _esta_en_ingles(sinopsis):
        return sinopsis
    try:
        datos = llm.extraer_json(
            llm.chat(
                [
                    {"role": "system", "content": SYSTEM_TRADUCIR},
                    {"role": "user", "content": sinopsis},
                ],
                temperature=0.1,
                max_tokens=1500,
            )
        )
        trad = (datos.get("sinopsis_es") or "").strip()
        if trad:
            return trad
    except Exception:
        pass
    return sinopsis


# revisa si el nombre del autor que salio en internet se parece al autor que buscabas
def _autores_compatibles(autor_esperado, autor_api):
    if not autor_esperado or _es_invalido(autor_api):
        return True
    a1 = autor_esperado.lower()
    a2 = autor_api.lower()
    if a1 in a2 or a2 in a1:
        return True
    palabras1 = {p for p in a1.replace(",", " ").split() if len(p) > 2}
    palabras2 = {p for p in a2.replace(",", " ").split() if len(p) > 2}
    if palabras1 & palabras2:
        return True
    return SequenceMatcher(None, a1, a2).ratio() >= 0.55


# si al libro le falta portada resumen año o autor le pide ayuda a la ia y a internet para que no quede nada vacio
def _completar_ficha_obligatoria(
    libro, titulo, autor, autor_impreso="", preferir_portada_exacta=False
):
    titulo_base = (libro or {}).get("titulo") or titulo or "Obra literaria"
    autor_base = (libro or {}).get("autor") or autor

    falta_algo = (
        not libro
        or not libro.get("portada")
        or _es_invalido(libro.get("autor"))
        or _es_invalido(libro.get("genero"))
        or _es_invalido(libro.get("fecha"))
        or _es_invalido(libro.get("sinopsis"))
        or not libro.get("calificacion")
    )

    datos_ia = {}
    if falta_algo:
        try:
            datos_ia = llm.extraer_json(
                llm.chat(
                    [
                        {"role": "system", "content": SYSTEM_FICHA},
                        {
                            "role": "user",
                            "content": (
                                f"Libro: {titulo_base}\n"
                                f"Autor: {autor_base or autor_impreso or 'Deduce el autor real'}"
                            ),
                        },
                    ],
                    temperature=0.1,
                    max_tokens=1500,
                )
            )
        except Exception:
            datos_ia = {}

    titulo_original = (datos_ia.get("titulo_original") or "").strip()

    if not libro:
        titulo_final = datos_ia.get("titulo") or titulo_base
        autor_final = (
            autor_impreso
            or datos_ia.get("autor")
            or autor_base
            or "Autor contemporáneo"
        )
        portada_web = books_api.buscar_portada_extra(
            titulo_final,
            autor_final,
            titulo_alternativo=titulo_original or titulo,
            autor_impreso=autor_impreso,
            preferir_exacta=True,
        )
        sinopsis_es = _asegurar_espanol(datos_ia.get("sinopsis"))
        if _es_invalido(sinopsis_es):
            sinopsis_es = (
                f"Obra literaria titulada '{titulo_final}', escrita por {autor_final}."
            )
        return {
            "titulo": titulo_final,
            "autor": autor_final,
            "sinopsis": sinopsis_es,
            "sinopsis_fuente": "Agente IA",
            "fecha": (
                str(datos_ia.get("fecha"))
                if not _es_invalido(datos_ia.get("fecha"))
                else "2024"
            ),
            "genero": (
                datos_ia.get("genero")
                if not _es_invalido(datos_ia.get("genero"))
                else "Ficción contemporánea"
            ),
            "calificacion": float(datos_ia.get("calificacion") or 4.3),
            "num_calificaciones": int(datos_ia.get("num_calificaciones") or 240),
            "portada": portada_web,
            "isbn": "",
            "compra": books_api.enlaces_compra(titulo_final, autor_final),
        }

    if _es_invalido(libro.get("autor")):
        libro["autor"] = (
            autor_impreso
            or datos_ia.get("autor")
            or autor_base
            or "Autor contemporáneo"
        )

    if _es_invalido(libro.get("genero")):
        libro["genero"] = (
            datos_ia.get("genero")
            if not _es_invalido(datos_ia.get("genero"))
            else "Ficción contemporánea"
        )

    if _es_invalido(libro.get("fecha")):
        libro["fecha"] = (
            str(datos_ia.get("fecha"))
            if not _es_invalido(datos_ia.get("fecha"))
            else "2024"
        )

    if _es_invalido(libro.get("sinopsis")):
        libro["sinopsis"] = (
            datos_ia.get("sinopsis")
            if not _es_invalido(datos_ia.get("sinopsis"))
            else f"Obra literaria titulada '{libro['titulo']}', escrita por {libro['autor']}."
        )
        libro["sinopsis_fuente"] = "Agente IA"

    libro["sinopsis"] = _asegurar_espanol(libro["sinopsis"])

    if not libro.get("calificacion"):
        libro["calificacion"] = float(datos_ia.get("calificacion") or 4.3)
        libro["num_calificaciones"] = int(datos_ia.get("num_calificaciones") or 240)

    if not libro.get("portada") or preferir_portada_exacta:
        portada_exacta = books_api.buscar_portada_extra(
            libro["titulo"],
            libro["autor"],
            titulo_alternativo=titulo_original or titulo,
            autor_impreso=autor_impreso,
            preferir_exacta=preferir_portada_exacta,
        )
        if portada_exacta:
            libro["portada"] = portada_exacta

    libro["compra"] = books_api.enlaces_compra(
        libro["titulo"], libro["autor"], libro.get("isbn", "")
    )
    return libro


# mira la foto de la camara lee el codigo de barras o la portada busca el libro y arma su ficha completa
def reconocer(agente, frame, usar_vision=True):
    if not usar_vision:
        return None

    isbn = vision.leer_isbn(frame)
    datos = vision.identificar_portada(frame)

    if not datos and not isbn:
        return None

    fuente = (datos or {}).get("fuente", "OCR + Groq")
    titulo = (datos or {}).get("titulo", "").strip()
    autor = (datos or {}).get("autor", "").strip()
    es_edicion_especial = bool((datos or {}).get("es_edicion_especial", False))

    libro = None
    if isbn:
        libro = books_api.buscar_libro(isbn=isbn, min_similitud=0.35)

    if not libro and titulo:
        candidato = books_api.buscar_libro(titulo=titulo, autor=autor, min_similitud=0.3)
        if candidato and _autores_compatibles(autor, candidato.get("autor")):
            libro = candidato

    if not libro and titulo:
        candidato = books_api.buscar_libro(titulo=titulo, min_similitud=0.35)
        if candidato and _autores_compatibles(autor, candidato.get("autor")):
            libro = candidato

    libro = _completar_ficha_obligatoria(
        libro,
        titulo,
        autor,
        autor_impreso=autor,
        preferir_portada_exacta=es_edicion_especial or (libro is None),
    )
    if libro:
        libro["fuente_reconocimiento"] = fuente
        return libro

    return None


SKILL_CATALOG = {
    "bienvenida": {
        "nombre": "Bienvenida",
        "descripcion": "Saluda y explica qué puede hacer el agente.",
        "funcion": bienvenida,
    },
    "recomendar": {
        "nombre": "Recomendador",
        "descripcion": "3 libros reales según tus géneros.",
        "funcion": recomendar,
    },
    "guardar": {
        "nombre": "Guardar libro",
        "descripcion": "Agrega un libro a tu estantería.",
        "funcion": guardar,
    },
    "buscar_por_titulo": {
        "nombre": "Buscar por título",
        "descripcion": "Busca la ficha bibliográfica de un libro por su título.",
        "funcion": buscar_por_titulo,
    },
    "estanteria": {
        "nombre": "Estantería",
        "descripcion": "Lista tus libros por estado.",
        "funcion": estanteria,
    },
    "mover": {
        "nombre": "Mover libro",
        "descripcion": "Cambia el estado de un libro.",
        "funcion": mover,
    },
    "quitar": {
        "nombre": "Quitar libro",
        "descripcion": "Elimina un libro de tu estantería.",
        "funcion": quitar,
    },
    "reconocer": {
        "nombre": "Reconocedor",
        "descripcion": "Identifica un libro desde un frame de cámara.",
        "funcion": reconocer,
    },
}