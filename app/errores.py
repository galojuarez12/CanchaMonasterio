"""Errores propios de la aplicación.

Todos los que heredan de ErrorAplicacion tienen un mensaje pensado para
mostrarse tal cual al usuario. Cualquier otra excepción se considera un
error inesperado (bug) y la interfaz lo registra en el log.
"""
from __future__ import annotations


class ErrorAplicacion(Exception):
    """Base de los errores esperables."""


class ErrorValidacion(ErrorAplicacion):
    """Un dato ingresado no es válido (formato, rango, campo obligatorio)."""


class ErrorReglaNegocio(ErrorAplicacion):
    """La operación viola una regla del negocio (turno ocupado, pago excedido...)."""


class ErrorAutenticacion(ErrorAplicacion):
    """Usuario o contraseña incorrectos."""


class ErrorPermiso(ErrorAplicacion):
    """El usuario no tiene permiso para la operación."""


class ErrorBD(ErrorAplicacion):
    """Falla al hablar con MySQL. `codigo` es el errno de MySQL, si existe."""

    def __init__(self, mensaje: str, codigo: int | None = None):
        super().__init__(mensaje)
        self.codigo = codigo
