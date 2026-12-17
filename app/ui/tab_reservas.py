"""Pestaña Reservas: grilla de turnos por cancha y horario para un día."""
from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk

from ..formatos import formatear_fecha, hora_texto, nombre_dia, parsear_fecha
from ..modelos import NOMBRES_ESTADO
from ..servicios import Servicios
from .dialogos_reserva import DialogoDetalleReserva, DialogoNuevaReserva
from .estilos import COLOR, TEXTO_ESTADO, f
from .utiles import con_errores

LEYENDA = [("libre", "Libre"), ("PENDIENTE", "Pendiente de pago"), ("SENADA", "Señada"), ("PAGADA", "Pagada")]


class TabReservas(ttk.Frame):
    def __init__(self, padre, svc: Servicios):
        super().__init__(padre)
        self.svc = svc
        self.fecha = date.today()

        barra = ttk.Frame(self)
        barra.pack(fill="x", padx=4, pady=(6, 6))
        ttk.Button(barra, text="◀", width=3, command=lambda: self.mover(-1)).pack(side="left")
        self.var_fecha = tk.StringVar()
        entrada = ttk.Entry(barra, textvariable=self.var_fecha, width=12, justify="center")
        entrada.pack(side="left", padx=6)
        entrada.bind("<Return>", lambda e: self.ir_a_fecha())
        ttk.Button(barra, text="▶", width=3, command=lambda: self.mover(1)).pack(side="left")
        ttk.Button(barra, text="Ir", command=self.ir_a_fecha).pack(side="left", padx=(6, 0))
        ttk.Button(barra, text="Hoy", command=self.ir_a_hoy).pack(side="left", padx=6)
        self.lbl_dia = ttk.Label(barra, style="Titulo.TLabel")
        self.lbl_dia.pack(side="left", padx=14)

        for clave, texto in reversed(LEYENDA):
            ttk.Label(barra, text=texto, style="Subtitulo.TLabel").pack(side="right", padx=(6, 12))
            tk.Label(barra, bg=COLOR[clave], width=2, bd=0, highlightthickness=1,
                     highlightbackground=TEXTO_ESTADO[clave]).pack(side="right")

        ttk.Label(self, text="Hacé clic en un turno libre para reservarlo, o en uno ocupado para ver su detalle.",
                  style="Subtitulo.TLabel").pack(anchor="w", padx=4)
        self.grilla = ttk.Frame(self)
        self.grilla.pack(fill="both", expand=True, padx=4, pady=(10, 8))
        self.refrescar()

    # --- navegación ---
    def mover(self, dias: int) -> None:
        self.fecha += timedelta(days=dias)
        self.refrescar()

    def ir_a_hoy(self) -> None:
        self.fecha = date.today()
        self.refrescar()

    @con_errores
    def ir_a_fecha(self) -> None:
        self.fecha = parsear_fecha(self.var_fecha.get())
        self.refrescar()

    # --- dibujo ---
    @con_errores
    def refrescar(self) -> None:
        self.var_fecha.set(formatear_fecha(self.fecha))
        self.lbl_dia.configure(text=nombre_dia(self.fecha).capitalize())
        for w in self.grilla.winfo_children():
            w.destroy()
        g = self.svc.reservas.grilla(self.fecha)
        if not g.canchas:
            ttk.Label(self.grilla, text="No hay canchas activas. Cargalas en la pestaña Canchas.").pack(pady=30)
            return

        self.grilla.grid_columnconfigure(0, weight=0)
        for col, cancha in enumerate(g.canchas, start=1):
            self.grilla.grid_columnconfigure(col, weight=1, uniform="cancha")
            cab = tk.Frame(self.grilla, bg=COLOR["superficie"], highlightthickness=1,
                           highlightbackground=COLOR["borde"])
            cab.grid(row=0, column=col, sticky="nsew", padx=3, pady=(0, 6))
            tk.Frame(cab, bg=COLOR["verde_medio"], height=3).pack(fill="x")
            tk.Label(cab, text=cancha.nombre, bg=COLOR["superficie"], fg=COLOR["verde"],
                     font=f(11, True)).pack(pady=(7, 0))
            tk.Label(cab, text=cancha.descripcion, bg=COLOR["superficie"], fg=COLOR["gris_texto"],
                     font=f(9)).pack(pady=(0, 7))

        for fila, hora in enumerate(g.horarios, start=1):
            self.grilla.grid_rowconfigure(fila, weight=1)
            tk.Label(self.grilla, text=hora_texto(hora), bg=COLOR["fondo"], fg=COLOR["gris_texto"],
                     font=f(10, True), width=7).grid(row=fila, column=0, sticky="ns")
            for col, cancha in enumerate(g.canchas, start=1):
                self._celda(fila, col, cancha, hora, g.reservas.get((cancha.id_cancha, hora)))

    def _celda(self, fila, col, cancha, hora, reserva) -> None:
        if reserva is not None:
            clave = reserva.estado
            color, texto = COLOR[clave], f"{reserva.cliente_nombre}\n{NOMBRES_ESTADO[clave]}"
            accion = lambda e, r=reserva: self.abrir_detalle(r.id_reserva)  # noqa: E731
        elif self.svc.reservas.es_pasado(self.fecha, hora):
            clave = "pasado"
            color, texto, accion = COLOR[clave], "—", None
        else:
            clave = "libre"
            color, texto = COLOR[clave], "Libre"
            accion = lambda e, c=cancha, h=hora: self.abrir_nueva(c, h)  # noqa: E731
        celda = tk.Label(self.grilla, text=texto, bg=color, fg=TEXTO_ESTADO[clave], relief="flat", bd=0,
                         font=f(9, reserva is not None), wraplength=180, justify="center", pady=7)
        celda.grid(row=fila, column=col, sticky="nsew", padx=3, pady=2)
        if accion:
            celda.configure(cursor="hand2")
            celda.bind("<Button-1>", accion)
            if reserva is None:
                celda.bind("<Enter>", lambda e, w=celda: w.configure(bg=COLOR["libre_hover"]))
                celda.bind("<Leave>", lambda e, w=celda: w.configure(bg=COLOR["libre"]))

    # --- acciones ---
    @con_errores
    def abrir_nueva(self, cancha, hora) -> None:
        if DialogoNuevaReserva(self, self.svc, cancha, self.fecha, hora).mostrar():
            self.refrescar()

    @con_errores
    def abrir_detalle(self, id_reserva: int) -> None:
        if DialogoDetalleReserva(self, self.svc, id_reserva).mostrar():
            self.refrescar()
