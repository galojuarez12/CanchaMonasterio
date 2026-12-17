"""Pantalla de inicio de sesión."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from ..config import ConfigComplejo
from ..servicios.auth import ServicioAuth, USUARIOS_INICIALES
from ..servicios.sesion import Sesion
from .estilos import COLOR, f
from .utiles import con_errores


class PantallaLogin(ttk.Frame):
    def __init__(self, padre, auth: ServicioAuth, complejo: ConfigComplejo,
                 al_ingresar: Callable[[Sesion], None], mostrar_ayuda: bool = False):
        super().__init__(padre, style="Login.TFrame")
        self.auth, self.al_ingresar = auth, al_ingresar

        tarjeta = tk.Frame(self, bg="white")
        tarjeta.place(relx=0.5, rely=0.46, anchor="center")
        tk.Frame(tarjeta, bg=COLOR["verde_medio"], height=6).pack(fill="x")
        interior = tk.Frame(tarjeta, bg="white", padx=52, pady=38)
        interior.pack()

        tk.Label(interior, text="Universidad de Belgrano", bg="white", fg=COLOR["verde"],
                 font=f(24, True)).pack()
        tk.Label(interior, text="Práctica de Laboratorio", bg="white", fg=COLOR["gris_texto"],
                 font=f(13)).pack(pady=(4, 28))

        self.var_usuario, self.var_clave = tk.StringVar(), tk.StringVar()
        tk.Label(interior, text="Usuario", bg="white", fg=COLOR["gris_texto"], font=f(9, True),
                 anchor="w").pack(fill="x")
        self.entrada_usuario = ttk.Entry(interior, textvariable=self.var_usuario, width=32)
        self.entrada_usuario.pack(fill="x", pady=(4, 14))
        tk.Label(interior, text="Contraseña", bg="white", fg=COLOR["gris_texto"], font=f(9, True),
                 anchor="w").pack(fill="x")
        entrada_clave = ttk.Entry(interior, textvariable=self.var_clave, width=32, show="•")
        entrada_clave.pack(fill="x", pady=(4, 14))
        # Enter en "Usuario" pasa a la contraseña; Enter en la contraseña ingresa.
        self.entrada_usuario.bind("<Return>", lambda ev: entrada_clave.focus_set())
        entrada_clave.bind("<Return>", lambda ev: self.ingresar())

        ttk.Button(interior, text="Ingresar", style="Principal.TButton", command=self.ingresar).pack(fill="x", pady=(10, 0), ipady=4)
        if mostrar_ayuda:
            ayuda = "Primer inicio — usuarios creados:\n" + "\n".join(f"{u}  /  {p}" for u, p, _, _ in USUARIOS_INICIALES)
            tk.Label(interior, text=ayuda + "\n(cambiá las contraseñas después de ingresar)", bg="white",
                     fg=COLOR["gris_texto"], font=f(9), justify="center").pack(pady=(18, 0))
        self.entrada_usuario.focus_set()

    @con_errores
    def ingresar(self) -> None:
        sesion = self.auth.iniciar_sesion(self.var_usuario.get(), self.var_clave.get())
        self.var_clave.set("")
        self.al_ingresar(sesion)
