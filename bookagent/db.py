import sqlite3
from contextlib import contextmanager
from . import config

ESTADOS = {
    "quiero_leer": "Quiero leer",
    "leyendo": "Leyendo",
    "terminado": "Terminado",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS libros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    autor TEXT NOT NULL,
    sinopsis TEXT,
    fecha_publicacion TEXT,
    genero TEXT,
    calificacion REAL,
    portada_url TEXT,
    isbn TEXT,
    UNIQUE (titulo, autor)
);

CREATE TABLE IF NOT EXISTS estanterias (
    usuario_id INTEGER NOT NULL REFERENCES usuarios (id) ON DELETE CASCADE,
    libro_id INTEGER NOT NULL REFERENCES libros (id) ON DELETE CASCADE,
    estado TEXT NOT NULL CHECK (estado IN ('quiero_leer', 'leyendo', 'terminado')),
    pagina_actual INTEGER NOT NULL DEFAULT 0,
    paginas_total INTEGER NOT NULL DEFAULT 300,
    nota_lectura TEXT NOT NULL DEFAULT '',
    fecha_agregado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (usuario_id, libro_id)
);
"""


@contextmanager
def conexion():
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db():
    with conexion() as con:
        con.executescript(SCHEMA)
        columnas = {
            row["name"]
            for row in con.execute("PRAGMA table_info(estanterias)").fetchall()
        }
        if "pagina_actual" not in columnas:
            con.execute(
                "ALTER TABLE estanterias ADD COLUMN pagina_actual INTEGER NOT NULL DEFAULT 0"
            )
        if "paginas_total" not in columnas:
            con.execute(
                "ALTER TABLE estanterias ADD COLUMN paginas_total INTEGER NOT NULL DEFAULT 300"
            )
        if "nota_lectura" not in columnas:
            con.execute(
                "ALTER TABLE estanterias ADD COLUMN nota_lectura TEXT NOT NULL DEFAULT ''"
            )


def obtener_o_crear_usuario(nombre):
    with conexion() as con:
        con.execute("INSERT OR IGNORE INTO usuarios (nombre) VALUES (?)", (nombre,))
        return con.execute(
            "SELECT id FROM usuarios WHERE nombre = ?", (nombre,)
        ).fetchone()["id"]


def guardar_libro(libro):
    with conexion() as con:
        con.execute(
            """
            INSERT OR IGNORE INTO libros 
            (titulo, autor, sinopsis, fecha_publicacion, genero, calificacion, portada_url, isbn) 
            VALUES (?,?,?,?,?,?,?,?)
            """,
            (
                libro["titulo"],
                libro["autor"],
                libro["sinopsis"],
                libro["fecha"],
                libro["genero"],
                libro["calificacion"],
                libro["portada"],
                libro["isbn"],
            ),
        )
        return con.execute(
            "SELECT id FROM libros WHERE titulo = ? AND autor = ?",
            (libro["titulo"], libro["autor"]),
        ).fetchone()["id"]


def agregar_a_estanteria(usuario_id, libro, estado):
    libro_id = guardar_libro(libro)
    with conexion() as con:
        con.execute(
            """
            INSERT INTO estanterias (usuario_id, libro_id, estado) 
            VALUES (?,?,?)
            ON CONFLICT (usuario_id, libro_id) DO UPDATE SET estado = excluded.estado
            """,
            (usuario_id, libro_id, estado),
        )


def actualizar_progreso(usuario_id, libro_id, pagina_actual, paginas_total, nota_lectura=""):
    total = max(1, int(paginas_total or 1))
    actual = max(0, min(int(pagina_actual or 0), total))
    with conexion() as con:
        con.execute(
            """
            UPDATE estanterias
            SET pagina_actual = ?, paginas_total = ?, nota_lectura = ?
            WHERE usuario_id = ? AND libro_id = ?
            """,
            (actual, total, nota_lectura or "", usuario_id, libro_id),
        )


def mover(usuario_id, libro_id, estado):
    with conexion() as con:
        if estado == "terminado":
            con.execute(
                """
                UPDATE estanterias
                SET estado = ?, pagina_actual = paginas_total
                WHERE usuario_id = ? AND libro_id = ?
                """,
                (estado, usuario_id, libro_id),
            )
        else:
            con.execute(
                "UPDATE estanterias SET estado = ? WHERE usuario_id = ? AND libro_id = ?",
                (estado, usuario_id, libro_id),
            )


def quitar(usuario_id, libro_id):
    with conexion() as con:
        con.execute(
            "DELETE FROM estanterias WHERE usuario_id = ? AND libro_id = ?",
            (usuario_id, libro_id),
        )


def listar(usuario_id, estado):
    with conexion() as con:
        filas = con.execute(
            """
            SELECT l.*, e.estado, e.pagina_actual, e.paginas_total, e.nota_lectura
            FROM estanterias e 
            JOIN libros l ON l.id = e.libro_id
            WHERE e.usuario_id = ? AND e.estado = ? 
            ORDER BY e.fecha_agregado DESC
            """,
            (usuario_id, estado),
        ).fetchall()
        return [dict(f) for f in filas]