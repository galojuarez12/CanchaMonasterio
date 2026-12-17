"""Ventana principal: encabezado + pestañas según el rol del usuario."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from ..servicios import Servicios
from ..servicios.auth import ServicioAuth
from .estilos import COLOR, f
from .formularios import formulario_password
from .tab_canchas import TabCanchas
from .tab_clientes import TabClientes
from .tab_reportes import TabReportes
from .tab_reservas import TabReservas
from .utiles import con_errores


class VentanaPrincipal(ttk.Frame):
    def __init__(self, padre, svc: Servicios, auth: ServicioAuth, al_salir: Callable[[], None]):
        super().__init__(padre)
        self.svc, self.auth, self.al_salir = svc, auth, al_salir

        cab = tk.Frame(self, bg=COLOR["verde"])
        cab.pack(fill="x")
        tk.Label(cab, text="⚽  " + svc.complejo.nombre, bg=COLOR["verde"], fg=COLOR["texto_claro"],
                 font=f(16, True)).pack(side="left", padx=22, pady=14)
        u = svc.sesion.usuario
        tk.Button(cab, text="Cerrar sesión", command=self.cerrar_sesion, relief="flat", bd=0, bg="white",
                  fg=COLOR["verde"], activebackground="#E2E8F0", activeforeground=COLOR["verde"], font=f(10, True),
                  padx=14, pady=6, cursor="hand2").pack(side="right", padx=(8, 22))
        tk.Button(cab, text="Cambiar contraseña", command=self.cambiar_password, relief="flat", bd=0,
                  bg="#14584A", fg=COLOR["texto_claro"], activebackground="#1B6E5C",
                  activeforeground=COLOR["texto_claro"], font=f(10), padx=14, pady=6,
                  cursor="hand2").pack(side="right")
        rol = "Administrador" if u.es_admin else "Recepción"
        tk.Label(cab, text=f"{u.nombre_completo}  ·  {rol}", bg=COLOR["verde"], fg="#A7F3D0",
                 font=f(10, True)).pack(side="right", padx=16)

        self.libro = ttk.Notebook(self)
        self.libro.pack(fill="both", expand=True, padx=14, pady=(10, 12))
        self.tab_reservas = TabReservas(self.libro, svc)
        self.tab_clientes = TabClientes(self.libro, svc)
        self.libro.add(self.tab_reservas, text="  Reservas  ")
        self.libro.add(self.tab_clientes, text="  Clientes  ")
        if u.es_admin:
            self.tab_canchas = TabCanchas(self.libro, svc)
            self.libro.add(self.tab_canchas, text="  Canchas y tarifas  ")
        self.libro.add(TabReportes(self.libro, svc), text="  Reportes  ")
        self.libro.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    def _al_cambiar_pestana(self, _evento) -> None:
        """Al volver a una pestaña, se recargan sus datos (pudieron cambiar en otra)."""
        actual = self.nametowidget(self.libro.select())
        if isinstance(actual, (TabReservas, TabClientes)):
            actual.refrescar()

    @con_errores
    def cambiar_password(self) -> None:
        if formulario_password(self, self.auth, self.svc.sesion):
            messagebox.showinfo("Contraseña", "La contraseña se cambió correctamente.", parent=self)

    def cerrar_sesion(self) -> None:
        if messagebox.askyesno("Cerrar sesión", "¿Cerrar la sesión actual?", parent=self):
            self.al_salir()
