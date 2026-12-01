import hashlib
import os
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
    nombre TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL DEFAULT '',
    salt TEXT NOT NULL DEFAULT ''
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


# abre la base de datos guarda los cambios al terminar y la cierra solita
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


# crea las tablas si no existen y agrega las columnas nuevas si faltan
def init_db():
    with conexion() as con:
        con.executescript(SCHEMA)
        cols_usr = {
            row["name"]
            for row in con.execute("PRAGMA table_info(usuarios)").fetchall()
        }
        if "password_hash" not in cols_usr:
            con.execute(
                "ALTER TABLE usuarios ADD COLUMN password_hash TEXT NOT NULL DEFAULT ''"
            )
        if "salt" not in cols_usr:
            con.execute(
                "ALTER TABLE usuarios ADD COLUMN salt TEXT NOT NULL DEFAULT ''"
            )

        cols_est = {
            row["name"]
            for row in con.execute("PRAGMA table_info(estanterias)").fetchall()
        }
        if "pagina_actual" not in cols_est:
            con.execute(
                "ALTER TABLE estanterias ADD COLUMN pagina_actual INTEGER NOT NULL DEFAULT 0"
            )
        if "paginas_total" not in cols_est:
            con.execute(
                "ALTER TABLE estanterias ADD COLUMN paginas_total INTEGER NOT NULL DEFAULT 300"
            )
        if "nota_lectura" not in cols_est:
            con.execute(
                "ALTER TABLE estanterias ADD COLUMN nota_lectura TEXT NOT NULL DEFAULT ''"
            )


# revuelve la contraseña con un codigo secreto para que nadie la pueda leer
def _hash_password(password: str, salt_hex: str) -> str:
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        120_000,
    )
    return dk.hex()


# crea una cuenta nueva revisa que el nombre y contraseña sirvan y los guarda
def registrar_usuario(nombre: str, password: str):
    nombre_limpio = nombre.strip()
    if len(nombre_limpio) < 2:
        return False, "El nombre de usuario debe tener al menos 2 caracteres."
    if len(password) < 4:
        return False, "La contraseña debe tener al menos 4 caracteres."

    init_db()
    with conexion() as con:
        existente = con.execute(
            "SELECT id, password_hash FROM usuarios WHERE LOWER(nombre) = LOWER(?)",
            (nombre_limpio,),
        ).fetchone()

        salt_hex = os.urandom(16).hex()
        pwd_hash = _hash_password(password, salt_hex)

        if existente:
            if not existente["password_hash"]:
                con.execute(
                    "UPDATE usuarios SET password_hash = ?, salt = ? WHERE id = ?",
                    (pwd_hash, salt_hex, existente["id"]),
                )
                return True, "Contraseña configurada para tu estantería existente."
            return False, "Ese nombre de lectora ya está registrado. Inicia sesión."

        con.execute(
            "INSERT INTO usuarios (nombre, password_hash, salt) VALUES (?, ?, ?)",
            (nombre_limpio, pwd_hash, salt_hex),
        )
        return True, "Cuenta creada con éxito."


# revisa si el usuario existe y si su contraseña coincide para dejarlo entrar
def autenticar_usuario(nombre: str, password: str):
    nombre_limpio = nombre.strip()
    if not nombre_limpio or not password:
        return False, "", "Ingresa tu usuario y contraseña."

    init_db()
    with conexion() as con:
        fila = con.execute(
            "SELECT id, nombre, password_hash, salt FROM usuarios WHERE LOWER(nombre) = LOWER(?)",
            (nombre_limpio,),
        ).fetchone()

        if not fila:
            return False, "", "No existe una cuenta con ese nombre. Regístrate primero."

        if not fila["password_hash"]:
            salt_hex = os.urandom(16).hex()
            pwd_hash = _hash_password(password, salt_hex)
            con.execute(
                "UPDATE usuarios SET password_hash = ?, salt = ? WHERE id = ?",
                (pwd_hash, salt_hex, fila["id"]),
            )
            return True, fila["nombre"], "Contraseña vinculada a tu cuenta."

        esperado = _hash_password(password, fila["salt"])
        if esperado != fila["password_hash"]:
            return False, "", "Contraseña incorrecta."

        return True, fila["nombre"], "Bienvenida de nuevo."


# busca el numero de id del usuario o lo crea sin contraseña si no existia
def obtener_o_crear_usuario(nombre):
    with conexion() as con:
        con.execute("INSERT OR IGNORE INTO usuarios (nombre) VALUES (?)", (nombre,))
        return con.execute(
            "SELECT id FROM usuarios WHERE nombre = ?", (nombre,)
        ).fetchone()["id"]


# mete el libro a la base de datos si no estaba y te regresa su numero de id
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


# guarda el libro en la estanteria del usuario o le cambia el estado si ya lo tenia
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


# guarda en que pagina vas el total de paginas y tu nota del libro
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


# cambia el libro de repisa y si ya lo terminaste llena las paginas al maximo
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


# borra el libro de la estanteria del usuario
def quitar(usuario_id, libro_id):
    with conexion() as con:
        con.execute(
            "DELETE FROM estanterias WHERE usuario_id = ? AND libro_id = ?",
            (usuario_id, libro_id),
        )


# saca la lista de todos los libros que el usuario tiene en una repisa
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