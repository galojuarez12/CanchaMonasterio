from __future__ import annotations

from ..db import Base
from ..modelos import Usuario


class RepoUsuarios:
    def __init__(self, db: Base):
        self.db = db

    def obtener_con_hash(self, nombre_usuario: str) -> tuple[Usuario, str] | None:
        filas = self.db.consultar(
            "SELECT id_usuario, nombre_usuario, password_hash, nombre_completo, rol, activo "
            "FROM usuarios WHERE nombre_usuario = %s", (nombre_usuario,))
        if not filas:
            return None
        f = filas[0]
        usuario = Usuario(f["id_usuario"], f["nombre_usuario"], f["nombre_completo"], f["rol"], bool(f["activo"]))
        return usuario, f["password_hash"]

    def contar(self) -> int:
        return self.db.consultar("SELECT COUNT(*) AS n FROM usuarios")[0]["n"]

    def crear(self, nombre_usuario: str, password_hash: str, nombre_completo: str, rol: str) -> int:
        return self.db.insertar(
            "INSERT INTO usuarios (nombre_usuario, password_hash, nombre_completo, rol) VALUES (%s, %s, %s, %s)",
            (nombre_usuario, password_hash, nombre_completo, rol))

    def actualizar_password(self, nombre_usuario: str, password_hash: str) -> bool:
        return self.db.modificar(
            "UPDATE usuarios SET password_hash = %s WHERE nombre_usuario = %s",
            (password_hash, nombre_usuario)) > 0
