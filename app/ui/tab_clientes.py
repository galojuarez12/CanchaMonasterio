"""Pestaña Clientes: búsqueda, alta, edición, baja e historial."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..errores import ErrorValidacion
from ..formatos import formatear_dinero, formatear_fecha, hora_texto
from ..modelos import NOMBRES_ESTADO
from ..servicios import Servicios
from .dialogos import centrar
from .estilos import COLOR
from .formularios import formulario_cliente
from .utiles import con_errores, crear_tabla, id_seleccionado


class TabClientes(ttk.Frame):
    def __init__(self, padre, svc: Servicios):
        super().__init__(padre)
        self.svc = svc

        barra = ttk.Frame(self)
        barra.pack(fill="x", padx=12, pady=(12, 6))
        ttk.Label(barra, text="Buscar:").pack(side="left")
        self.var_buscar = tk.StringVar()
        entrada = ttk.Entry(barra, textvariable=self.var_buscar, width=34)
        entrada.pack(side="left", padx=6)
        entrada.bind("<KeyRelease>", lambda e: self.refrescar())
        self.var_inactivos = tk.BooleanVar(value=False)
        ttk.Checkbutton(barra, text="Mostrar dados de baja", variable=self.var_inactivos,
                        command=self.refrescar).pack(side="left", padx=12)
        ttk.Button(barra, text="+ Nuevo cliente", style="Principal.TButton", command=self.nuevo).pack(side="right")

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, padx=12)
        self.tabla = crear_tabla(cuerpo, [("apellido", "Apellido", 160), ("nombre", "Nombre", 150),
                                          ("dni", "DNI", 100), ("telefono", "Teléfono", 130),
                                          ("email", "Email", 230), ("estado", "Estado", 80)], altura=12)
        self.tabla.bind("<Double-1>", lambda e: self.editar())

        pie = ttk.Frame(self)
        pie.pack(side="bottom", fill="x", padx=12, pady=10)
        ttk.Button(pie, text="Editar", command=self.editar).pack(side="left")
        ttk.Button(pie, text="Ver historial de reservas", command=self.historial).pack(side="left", padx=8)
        ttk.Button(pie, text="Dar de baja", style="Peligro.TButton", command=self.baja).pack(side="left")
        self.lbl_total = ttk.Label(pie, style="Subtitulo.TLabel")
        self.lbl_total.pack(side="right")
        self.refrescar()

    @con_errores
    def refrescar(self) -> None:
        clientes = self.svc.clientes.buscar(self.var_buscar.get(), self.var_inactivos.get())
        self.tabla.delete(*self.tabla.get_children())
        for c in clientes:
            self.tabla.insert("", "end", iid=str(c.id_cliente),
                              values=(c.apellido, c.nombre, c.dni, c.telefono, c.email or "",
                                      "Activo" if c.activo else "De baja"))
        self.lbl_total.configure(text=f"{len(clientes)} cliente(s)")

    def _seleccionado(self) -> int:
        id_cliente = id_seleccionado(self.tabla)
        if id_cliente is None:
            raise ErrorValidacion("Seleccioná un cliente de la lista.")
        return id_cliente

    @con_errores
    def nuevo(self) -> None:
        if formulario_cliente(self, self.svc):
            self.refrescar()

    @con_errores
    def editar(self) -> None:
        cliente = self.svc.clientes.obtener(self._seleccionado())
        if formulario_cliente(self, self.svc, cliente):
            self.refrescar()

    @con_errores
    def baja(self) -> None:
        cliente = self.svc.clientes.obtener(self._seleccionado())
        if messagebox.askyesno("Dar de baja", f"¿Dar de baja a {cliente.nombre_completo}?\n"
                               "Se conserva su historial de reservas.", parent=self):
            self.svc.clientes.dar_de_baja(cliente.id_cliente)
            self.refrescar()

    @con_errores
    def historial(self) -> None:
        cliente = self.svc.clientes.obtener(self._seleccionado())
        ventana = tk.Toplevel(self)
        ventana.title(f"Historial de {cliente.nombre_completo}")
        ventana.transient(self.winfo_toplevel())
        ventana.configure(padx=14, pady=12, bg=COLOR["fondo"])
        ttk.Label(ventana, text=cliente.nombre_completo, style="Titulo.TLabel").pack(anchor="w")
        tabla = crear_tabla(ventana, [("fecha", "Fecha", 100), ("hora", "Hora", 60), ("cancha", "Cancha", 190),
                                      ("estado", "Estado", 130), ("total", "Total", 110), ("pagado", "Pagado", 110)],
                            altura=10, pady=8)
        reservas = self.svc.clientes.historial(cliente.id_cliente)
        for r in reservas:
            tabla.insert("", "end", values=(formatear_fecha(r.fecha), hora_texto(r.hora_inicio), r.cancha_nombre,
                                            NOMBRES_ESTADO[r.estado], formatear_dinero(r.precio_total),
                                            formatear_dinero(r.pagado)))
        if not reservas:
            ttk.Label(ventana, text="Este cliente todavía no tiene reservas.", style="Subtitulo.TLabel").pack()
        ttk.Button(ventana, text="Cerrar", command=ventana.destroy).pack(anchor="e", pady=(8, 0))
        centrar(ventana, self.winfo_toplevel())
