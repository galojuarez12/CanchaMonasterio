"""Diálogos de la pestaña Reservas: nueva reserva y detalle de una reserva existente."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..errores import ErrorValidacion
from ..formatos import (
    formatear_dinero, formatear_fecha, formatear_fecha_hora, franja_texto, nombre_dia, parsear_monto,
)
from ..modelos import ESTADO_CANCELADA, ESTADO_PAGADA, MEDIOS_PAGO, NOMBRES_ESTADO, PAGO_SENA
from ..servicios import Servicios
from .dialogos import centrar
from .estilos import COLOR, f
from .formularios import MEDIOS, formulario_cliente, formulario_modificar_reserva, formulario_pago
from .utiles import con_errores, crear_tabla


class DialogoNuevaReserva(tk.Toplevel):
    def __init__(self, padre, svc: Servicios, cancha, fecha, hora):
        super().__init__(padre)
        self.title("Nueva reserva")
        self.transient(padre.winfo_toplevel())
        self.resizable(False, False)
        self.configure(padx=18, pady=14, bg=COLOR["fondo"])
        self.svc, self.cancha, self.fecha, self.hora = svc, cancha, fecha, hora
        self.creada = False
        self._clientes = []

        precio = svc.canchas.precio_para(cancha.id_cancha, hora)
        ttk.Label(self, text=cancha.nombre, style="Titulo.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(self, text=f"{cancha.descripcion} · {nombre_dia(fecha)} {formatear_fecha(fecha)} · "
                             f"{franja_texto(hora, hora + 1)}", style="Subtitulo.TLabel"
                  ).grid(row=1, column=0, columnspan=2, sticky="w")
        ttk.Label(self, text="Precio del turno: " + (formatear_dinero(precio) if precio else "SIN TARIFA CARGADA"),
                  style="Dato.TLabel").grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 10))

        ttk.Label(self, text="Cliente (buscá por apellido, nombre, DNI o teléfono)").grid(
            row=3, column=0, columnspan=2, sticky="w")
        self.var_busqueda = tk.StringVar()
        entrada = ttk.Entry(self, textvariable=self.var_busqueda, width=44)
        entrada.grid(row=4, column=0, sticky="we", pady=4)
        entrada.bind("<KeyRelease>", lambda e: self._buscar())
        ttk.Button(self, text="+ Nuevo cliente", command=self._nuevo_cliente).grid(row=4, column=1, padx=(8, 0))
        self.lista = tk.Listbox(self, height=6, width=60, exportselection=False, activestyle="none",
                                selectbackground=COLOR["verde_suave"], selectforeground=COLOR["verde"],
                                relief="flat", highlightthickness=1, highlightbackground=COLOR["borde"],
                                highlightcolor=COLOR["verde_medio"], font=f(10), bg="white")
        self.lista.grid(row=5, column=0, columnspan=2, sticky="we")

        pago = ttk.LabelFrame(self, text="Seña (opcional)", padding=8)
        pago.grid(row=6, column=0, columnspan=2, sticky="we", pady=(12, 4))
        self.var_sena = tk.StringVar(value="0")
        ttk.Label(pago, text="Monto ($)").grid(row=0, column=0, sticky="w")
        ttk.Entry(pago, textvariable=self.var_sena, width=14).grid(row=0, column=1, padx=(6, 18))
        ttk.Label(pago, text="Medio").grid(row=0, column=2, sticky="w")
        self.var_medio = tk.StringVar(value=MEDIOS[0][1])
        ttk.Combobox(pago, textvariable=self.var_medio, values=[t for _, t in MEDIOS], state="readonly",
                     width=16).grid(row=0, column=3, padx=6)

        ttk.Label(self, text="Observaciones").grid(row=7, column=0, sticky="w", pady=(6, 0))
        self.var_obs = tk.StringVar()
        ttk.Entry(self, textvariable=self.var_obs, width=60).grid(row=8, column=0, columnspan=2, sticky="we")

        botones = ttk.Frame(self)
        botones.grid(row=9, column=0, columnspan=2, sticky="e", pady=(14, 0))
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(botones, text="Reservar", style="Principal.TButton", command=self._reservar).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())

        self._buscar()
        centrar(self, padre.winfo_toplevel())
        self.grab_set()
        entrada.focus_set()

    @con_errores
    def _buscar(self):
        self._clientes = self.svc.clientes.buscar(self.var_busqueda.get())[:40]
        self.lista.delete(0, "end")
        for c in self._clientes:
            self.lista.insert("end", f"{c.nombre_completo}   ·   DNI {c.dni}   ·   {c.telefono}")

    @con_errores
    def _nuevo_cliente(self):
        nuevo = formulario_cliente(self, self.svc)
        if nuevo:
            self.var_busqueda.set(nuevo.dni)
            self._buscar()
            self.lista.selection_set(0)

    @con_errores
    def _reservar(self):
        sel = self.lista.curselection()
        if not sel:
            raise ErrorValidacion("Elegí un cliente de la lista (o creá uno nuevo).")
        texto_sena = self.var_sena.get().strip() or "0"
        medio = next((k for k, t in MEDIOS if t == self.var_medio.get()), None)
        self.svc.reservas.crear(self.cancha.id_cancha, self._clientes[sel[0]].id_cliente, self.fecha, self.hora,
                                parsear_monto(texto_sena), medio, self.var_obs.get())
        self.creada = True
        self.destroy()

    def mostrar(self) -> bool:
        self.wait_window(self)
        return self.creada


class DialogoDetalleReserva(tk.Toplevel):
    def __init__(self, padre, svc: Servicios, id_reserva: int):
        super().__init__(padre)
        self.title("Detalle de la reserva")
        self.transient(padre.winfo_toplevel())
        self.configure(padx=18, pady=14, bg=COLOR["fondo"])
        self.svc, self.id_reserva = svc, id_reserva
        self.hubo_cambios = False

        self.cabecera = ttk.Frame(self)
        self.cabecera.pack(fill="x")
        ttk.Label(self, text="Pagos registrados", style="Dato.TLabel").pack(anchor="w", pady=(12, 4))
        self.tabla = crear_tabla(self, [("fecha", "Fecha", 130), ("tipo", "Tipo", 70),
                                        ("medio", "Medio", 110), ("monto", "Monto", 110)], altura=4)
        botones = ttk.Frame(self)
        botones.pack(fill="x", pady=(14, 0))
        self.b_pago = ttk.Button(botones, text="Registrar pago", style="Principal.TButton", command=self._pagar)
        self.b_mod = ttk.Button(botones, text="Modificar turno", command=self._modificar)
        self.b_cancel = ttk.Button(botones, text="Cancelar reserva", style="Peligro.TButton", command=self._cancelar)
        for b in (self.b_pago, self.b_mod, self.b_cancel):
            b.pack(side="left", padx=(0, 8))
        ttk.Button(botones, text="Cerrar", command=self.destroy).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())

        self._recargar()
        centrar(self, padre.winfo_toplevel())
        self.grab_set()

    def _recargar(self):
        r = self.svc.reservas.obtener(self.id_reserva)
        self.reserva = r
        for w in self.cabecera.winfo_children():
            w.destroy()
        ttk.Label(self.cabecera, text=f"{r.cancha_nombre} · {franja_texto(r.hora_inicio, r.hora_fin)}",
                  style="Titulo.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(self.cabecera, text=f"{nombre_dia(r.fecha).capitalize()} {formatear_fecha(r.fecha)}",
                  style="Subtitulo.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))
        filas = [("Cliente", r.cliente_nombre), ("Teléfono", r.cliente_telefono),
                 ("Estado", NOMBRES_ESTADO[r.estado]), ("Precio total", formatear_dinero(r.precio_total)),
                 ("Pagado", formatear_dinero(r.pagado)),
                 ("Saldo", formatear_dinero(r.saldo if r.estado != ESTADO_CANCELADA else 0)),
                 ("Observaciones", r.observaciones or "—")]
        for i, (k, v) in enumerate(filas, start=2):
            ttk.Label(self.cabecera, text=k + ":").grid(row=i, column=0, sticky="w", padx=(0, 14), pady=1)
            ttk.Label(self.cabecera, text=v, style="Dato.TLabel").grid(row=i, column=1, sticky="w", pady=1)
        self.tabla.delete(*self.tabla.get_children())
        for p in self.svc.reservas.pagos_de(self.id_reserva):
            self.tabla.insert("", "end", values=(formatear_fecha_hora(p.fecha_pago),
                                                 "Seña" if p.tipo == PAGO_SENA else "Saldo",
                                                 MEDIOS_PAGO[p.medio], formatear_dinero(p.monto)))
        vigente = r.estado != ESTADO_CANCELADA
        self.b_pago.state(["!disabled"] if vigente and r.estado != ESTADO_PAGADA else ["disabled"])
        self.b_mod.state(["!disabled"] if vigente else ["disabled"])
        self.b_cancel.state(["!disabled"] if vigente else ["disabled"])

    @con_errores
    def _pagar(self):
        if formulario_pago(self, self.svc, self.reserva):
            self.hubo_cambios = True
            self._recargar()

    @con_errores
    def _modificar(self):
        if formulario_modificar_reserva(self, self.svc, self.reserva):
            self.hubo_cambios = True
            self._recargar()

    @con_errores
    def _cancelar(self):
        if not messagebox.askyesno("Cancelar reserva", "¿Cancelar esta reserva y liberar el turno?", parent=self):
            return
        pagado = self.svc.reservas.cancelar(self.id_reserva)
        self.hubo_cambios = True
        if pagado > 0:
            messagebox.showinfo(
                "Reserva cancelada",
                f"La reserva se canceló. Ya se había cobrado {formatear_dinero(pagado)}: el pago queda "
                f"registrado y cualquier devolución se gestiona por fuera del sistema.", parent=self)
        self.destroy()

    def mostrar(self) -> bool:
        self.wait_window(self)
        return self.hubo_cambios
