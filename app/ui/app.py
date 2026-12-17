"""Ventana raíz: alterna entre la pantalla de login y la ventana principal."""
from __future__ import annotations

import tkinter as tk

from ..config import ConfigComplejo
from ..db import Base
from ..servicios import crear_servicios
from ..servicios.auth import ServicioAuth
from ..servicios.sesion import Sesion
from .estilos import configurar_estilos
from .login import PantallaLogin
from .principal import VentanaPrincipal


class Aplicacion(tk.Tk):
    def __init__(self, db: Base, complejo: ConfigComplejo, mostrar_ayuda_login: bool = False):
        super().__init__()
        self.db, self.complejo = db, complejo
        self.auth = ServicioAuth(db)
        self._ayuda = mostrar_ayuda_login
        self.title(complejo.nombre)
        self.geometry("1180x760")
        self.minsize(960, 640)
        configurar_estilos(self)
        self.pantalla = None
        self.mostrar_login()

    def _cambiar_pantalla(self, nueva) -> None:
        if self.pantalla is not None:
            self.pantalla.destroy()
        self.pantalla = nueva
        nueva.pack(fill="both", expand=True)

    def mostrar_login(self) -> None:
        self._cambiar_pantalla(PantallaLogin(self, self.auth, self.complejo, self.iniciar, self._ayuda))

    def iniciar(self, sesion: Sesion) -> None:
        svc = crear_servicios(self.db, sesion, self.complejo)
        self._cambiar_pantalla(VentanaPrincipal(self, svc, self.auth, self.mostrar_login))

    def destroy(self) -> None:
        self.db.cerrar()
        super().destroy()
