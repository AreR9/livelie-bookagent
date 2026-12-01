from . import db
from .skills import SKILL_CATALOG

#aqui usamsos la clase libreriagent 
class LibreriaAgent:
    def __init__(self, nombre):
        db.init_db()
        self.nombre = nombre.strip()
        self.usuario_id = db.obtener_o_crear_usuario(self.nombre)

    def ejecutar(self, skill, **kwargs):
        if skill not in SKILL_CATALOG:
            raise ValueError(f"La skill '{skill}' no existe en el catálogo.")
        return SKILL_CATALOG[skill]["funcion"](self, **kwargs)