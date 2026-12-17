from __future__ import annotations

from dataclasses import dataclass

from ..errores import ErrorPermiso
from ..modelos import Usuario


@dataclass
class Sesion:
    """Usuario que inició sesión. Los servicios la consultan para controlar permisos."""
    usuario: Usuario

    def requerir_admin(self) -> None:
        if not self.usuario.es_admin:
            raise ErrorPermiso("Esta operación solo está disponible para el administrador.")
