"""Pestaña Canchas (solo administrador): canchas y sus tarifas por franja horaria."""
from __future__ import annotations

from tkinter import messagebox, ttk

from ..errores import ErrorValidacion
from ..formatos import formatear_dinero, franja_texto
from ..modelos import TIPOS_PISO
from ..servicios import Servicios
from .formularios import formulario_cancha, formulario_tarifa
from .utiles import con_errores, crear_tabla, id_seleccionado


class TabCanchas(ttk.Frame):
    def __init__(self, padre, svc: Servicios):
        super().__init__(padre)
        self.svc = svc

        arriba = ttk.LabelFrame(self, text="Canchas", padding=8)
        arriba.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        self.tabla = crear_tabla(arriba, [("nombre", "Nombre", 260), ("piso", "Piso", 120),
                                          ("techada", "Techada", 90), ("estado", "Estado", 90)], altura=6)
        self.tabla.bind("<<TreeviewSelect>>", lambda e: self.refrescar_tarifas())
        self.tabla.bind("<Double-1>", lambda e: self.editar())
        botones = ttk.Frame(arriba)
        botones.pack(fill="x", pady=(8, 0))
        ttk.Button(botones, text="+ Nueva cancha", style="Principal.TButton", command=self.nueva).pack(side="left")
        ttk.Button(botones, text="Editar", command=self.editar).pack(side="left", padx=8)
        ttk.Button(botones, text="Dar de baja", style="Peligro.TButton", command=self.baja).pack(side="left")

        abajo = ttk.LabelFrame(self, text="Tarifas de la cancha seleccionada (precio por turno de 1 hora)", padding=8)
        abajo.pack(fill="both", expand=True, padx=12, pady=(6, 12))
        self.tabla_tarifas = crear_tabla(abajo, [("franja", "Franja horaria", 220), ("precio", "Precio del turno", 160)],
                                         altura=5)
        botones2 = ttk.Frame(abajo)
        botones2.pack(fill="x", pady=(8, 0))
        ttk.Button(botones2, text="+ Agregar tarifa", command=self.nueva_tarifa).pack(side="left")
        ttk.Button(botones2, text="Editar", command=self.editar_tarifa).pack(side="left", padx=8)
        ttk.Button(botones2, text="Quitar", style="Peligro.TButton", command=self.quitar_tarifa).pack(side="left")
        self.refrescar()

    @con_errores
    def refrescar(self) -> None:
        previa = id_seleccionado(self.tabla)
        self.tabla.delete(*self.tabla.get_children())
        for c in self.svc.canchas.listar():
            self.tabla.insert("", "end", iid=str(c.id_cancha),
                              values=(c.nombre, TIPOS_PISO[c.tipo_piso], "Sí" if c.techada else "No",
                                      "Activa" if c.activa else "De baja"))
        hijos = self.tabla.get_children()
        if hijos:
            self.tabla.selection_set(str(previa) if previa and str(previa) in hijos else hijos[0])
        self.refrescar_tarifas()

    def _cancha(self) -> int:
        id_cancha = id_seleccionado(self.tabla)
        if id_cancha is None:
            raise ErrorValidacion("Seleccioná una cancha.")
        return id_cancha

    @con_errores
    def refrescar_tarifas(self) -> None:
        self.tabla_tarifas.delete(*self.tabla_tarifas.get_children())
        id_cancha = id_seleccionado(self.tabla)
        if id_cancha is None:
            return
        for t in self.svc.canchas.tarifas(id_cancha):
            self.tabla_tarifas.insert("", "end", iid=str(t.id_tarifa),
                                      values=(franja_texto(t.hora_desde, t.hora_hasta), formatear_dinero(t.precio)))

    @con_errores
    def nueva(self) -> None:
        if formulario_cancha(self, self.svc):
            self.refrescar()

    @con_errores
    def editar(self) -> None:
        if formulario_cancha(self, self.svc, self.svc.canchas.obtener(self._cancha())):
            self.refrescar()

    @con_errores
    def baja(self) -> None:
        cancha = self.svc.canchas.obtener(self._cancha())
        if messagebox.askyesno("Dar de baja", f"¿Dar de baja «{cancha.nombre}»? Dejará de ofrecerse para reservar.",
                               parent=self):
            self.svc.canchas.dar_de_baja(cancha.id_cancha)
            self.refrescar()

    @con_errores
    def nueva_tarifa(self) -> None:
        if formulario_tarifa(self, self.svc, self._cancha()):
            self.refrescar_tarifas()

    def _tarifa_seleccionada(self):
        id_tarifa = id_seleccionado(self.tabla_tarifas)
        if id_tarifa is None:
            raise ErrorValidacion("Seleccioná una tarifa.")
        return next(t for t in self.svc.canchas.tarifas(self._cancha()) if t.id_tarifa == id_tarifa)

    @con_errores
    def editar_tarifa(self) -> None:
        if formulario_tarifa(self, self.svc, self._cancha(), self._tarifa_seleccionada()):
            self.refrescar_tarifas()

    @con_errores
    def quitar_tarifa(self) -> None:
        t = self._tarifa_seleccionada()
        if messagebox.askyesno("Quitar tarifa", f"¿Quitar la tarifa de {franja_texto(t.hora_desde, t.hora_hasta)}?\n"
                               "Los turnos de esa franja no podrán reservarse hasta cargar otra.", parent=self):
            self.svc.canchas.eliminar_tarifa(t.id_tarifa)
            self.refrescar_tarifas()
