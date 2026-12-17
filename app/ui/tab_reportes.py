"""Pestaña Reportes: listado del día (todos) y reportes de gestión (solo administrador)."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from ..errores import ErrorValidacion
from ..formatos import formatear_fecha, parsear_fecha
from ..servicios import Servicios
from .estilos import f
from .utiles import con_errores


class TabReportes(ttk.Frame):
    def __init__(self, padre, svc: Servicios):
        super().__init__(padre)
        self.svc = svc
        self.encabezados, self.filas = [], []

        self.tipos = [("dia", "Reservas del día", False)]
        if svc.sesion.usuario.es_admin:
            self.tipos += [("cancha", "Ocupación por cancha", True), ("franja", "Ocupación por franja horaria", True),
                           ("ingresos", "Ingresos por día", True)]

        barra = ttk.Frame(self)
        barra.pack(fill="x", padx=12, pady=(12, 6))
        ttk.Label(barra, text="Reporte:").pack(side="left")
        self.var_tipo = tk.StringVar(value=self.tipos[0][1])
        combo = ttk.Combobox(barra, textvariable=self.var_tipo, values=[t[1] for t in self.tipos],
                             state="readonly", width=30)
        combo.pack(side="left", padx=6)
        combo.bind("<<ComboboxSelected>>", lambda e: self._cambio_tipo())

        self.lbl_desde = ttk.Label(barra, text="Día:")
        self.lbl_desde.pack(side="left", padx=(14, 4))
        hoy = date.today()
        self.var_desde = tk.StringVar(value=formatear_fecha(hoy))
        ttk.Entry(barra, textvariable=self.var_desde, width=12, justify="center").pack(side="left")
        self.lbl_hasta = ttk.Label(barra, text="Hasta:")
        self.var_hasta = tk.StringVar(value=formatear_fecha(hoy))
        self.entrada_hasta = ttk.Entry(barra, textvariable=self.var_hasta, width=12, justify="center")
        self.entrada_hasta.state(["disabled"])
        self.lbl_hasta.pack(side="left", padx=(10, 4))
        self.entrada_hasta.pack(side="left")
        ttk.Button(barra, text="Generar", style="Principal.TButton", command=self.generar).pack(side="left", padx=14)
        ttk.Button(barra, text="Exportar a CSV", command=self.exportar).pack(side="right")

        marco = ttk.Frame(self)
        marco.pack(fill="both", expand=True, padx=12, pady=6)
        self.tabla = ttk.Treeview(marco, show="headings", selectmode="browse")
        scroll = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tabla.tag_configure("total", background="#ECFDF5", font=f(10, True))
        self.lbl_info = ttk.Label(self, style="Subtitulo.TLabel")
        self.lbl_info.pack(anchor="w", padx=12, pady=(0, 10))
        self._cambio_tipo()
        self.generar()

    def _clave(self) -> tuple[str, bool]:
        sel = self.var_tipo.get()
        return next((c, rango) for c, t, rango in self.tipos if t == sel)

    def _cambio_tipo(self) -> None:
        _, rango = self._clave()
        self.lbl_desde.configure(text="Desde:" if rango else "Día:")
        if rango:
            self.entrada_hasta.state(["!disabled"])
            hoy = date.today()
            self.var_desde.set(formatear_fecha(hoy.replace(day=1)))
            self.var_hasta.set(formatear_fecha(hoy))
        else:
            self.entrada_hasta.state(["disabled"])

    @con_errores
    def generar(self) -> None:
        clave, rango = self._clave()
        desde = parsear_fecha(self.var_desde.get())
        hasta = parsear_fecha(self.var_hasta.get()) if rango else desde
        r = self.svc.reportes
        self.encabezados, self.filas = {
            "dia": lambda: r.reservas_del_dia(desde),
            "cancha": lambda: r.ocupacion_por_cancha(desde, hasta),
            "franja": lambda: r.ocupacion_por_franja(desde, hasta),
            "ingresos": lambda: r.ingresos_por_dia(desde, hasta),
        }[clave]()
        self.tabla.delete(*self.tabla.get_children())
        self.tabla.configure(columns=self.encabezados)
        ancho = max(90, 900 // len(self.encabezados))
        for i, h in enumerate(self.encabezados):
            self.tabla.heading(h, text=h)
            self.tabla.column(h, width=ancho, anchor="w" if i == 0 else "center")
        for fila in self.filas:
            self.tabla.insert("", "end", values=fila, tags=("total",) if fila[0].startswith("TOTAL") else ())
        self.lbl_info.configure(text=f"{len(self.filas)} fila(s)")

    @con_errores
    def exportar(self) -> None:
        if not self.filas:
            raise ErrorValidacion("Primero generá un reporte con datos.")
        ruta = filedialog.asksaveasfilename(
            parent=self, title="Exportar reporte", defaultextension=".csv",
            initialfile=f"reporte_{date.today():%Y%m%d}.csv", filetypes=[("Archivo CSV (Excel)", "*.csv")])
        if ruta:
            self.svc.reportes.exportar_csv(ruta, self.encabezados, self.filas)
            messagebox.showinfo("Exportado", f"Reporte guardado en:\n{ruta}", parent=self)
