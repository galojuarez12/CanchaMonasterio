from __future__ import annotations

from ..db import Base
from ..errores import ErrorAutenticacion, ErrorValidacion
from ..modelos import ROL_ADMIN, ROL_RECEPCION
from ..repositorios.usuarios import RepoUsuarios
from ..seguridad import hashear_password, verificar_password
from .sesion import Sesion

# Usuarios que se crean automáticamente la primera vez (cambiar las contraseñas después).
USUARIOS_INICIALES = [
    ("admin", "admin123", "Dueño del complejo", ROL_ADMIN),
    ("recepcion", "recepcion123", "Personal de turno", ROL_RECEPCION),
]


class ServicioAuth:
    def __init__(self, db: Base):
        self.repo = RepoUsuarios(db)

    def asegurar_usuarios_iniciales(self) -> bool:
        """Si no hay ningún usuario, crea admin y recepcion. Devuelve True si los creó."""
        if self.repo.contar() > 0:
            return False
        for nombre, password, completo, rol in USUARIOS_INICIALES:
            self.repo.crear(nombre, hashear_password(password), completo, rol)
        return True

    def iniciar_sesion(self, nombre_usuario: str, password: str) -> Sesion:
        nombre_usuario = (nombre_usuario or "").strip()
        if not nombre_usuario or not password:
            raise ErrorValidacion("Ingresá usuario y contraseña.")
        encontrado = self.repo.obtener_con_hash(nombre_usuario)
        # Mismo mensaje si falla el usuario o la contraseña: no se revela cuál fue.
        if not encontrado or not verificar_password(password, encontrado[1]) or not encontrado[0].activo:
            raise ErrorAutenticacion("Usuario o contraseña incorrectos.")
        return Sesion(encontrado[0])

    def crear_usuario(self, nombre_usuario: str, password: str, nombre_completo: str, rol: str) -> int:
        if rol not in (ROL_ADMIN, ROL_RECEPCION):
            raise ErrorValidacion("Rol inválido.")
        if len(nombre_usuario.strip()) < 3 or len(password) < 6:
            raise ErrorValidacion("El usuario necesita 3+ caracteres y la contraseña 6+.")
        return self.repo.crear(nombre_usuario.strip(), hashear_password(password), nombre_completo.strip(), rol)

    def cambiar_password_propia(self, sesion: Sesion, actual: str, nueva: str) -> None:
        """Cambio desde la interfaz: exige la contraseña actual."""
        encontrado = self.repo.obtener_con_hash(sesion.usuario.nombre_usuario)
        if not encontrado or not verificar_password(actual or "", encontrado[1]):
            raise ErrorAutenticacion("La contraseña actual es incorrecta.")
        self.cambiar_password(sesion.usuario.nombre_usuario, nueva)

    def cambiar_password(self, nombre_usuario: str, nueva: str) -> None:
        if len(nueva) < 6:
            raise ErrorValidacion("La contraseña debe tener al menos 6 caracteres.")
        if not self.repo.actualizar_password(nombre_usuario, hashear_password(nueva)):
            raise ErrorValidacion("No existe ese usuario.")
