from __future__ import annotations

import functools
import logging
from tkinter import messagebox, ttk

from ..errores import ErrorAplicacion

log = logging.getLogger("monasterio")


def mostrar_error(widget, excepcion: Exception, donde: str = "") -> None:
    """Errores esperables: se le muestran al usuario. Inesperados: se registran en el log."""
    padre = widget.winfo_toplevel()
    if isinstance(excepcion, ErrorAplicacion):
        messagebox.showwarning("Atención", str(excepcion), parent=padre)
    else:
        log.exception("Error inesperado %s", donde, exc_info=excepcion)
        messagebox.showerror(
            "Error inesperado",
            "Ocurrió un error inesperado. El detalle quedó registrado en monasterio.log.",
            parent=padre)


def con_errores(func):
    """Decorador para manejadores de eventos: evita que un error cierre la aplicación."""
    @functools.wraps(func)
    def envoltura(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as e:  # noqa: BLE001 - es justamente el último recurso de la interfaz
            mostrar_error(self, e, f"en {func.__name__}")
    return envoltura


def crear_tabla(parent, columnas: list[tuple[str, str, int]], altura: int = 10, **kw) -> ttk.Treeview:
    """columnas: [(clave, título, ancho)]. Devuelve un Treeview con scroll vertical, ya empaquetado."""
    marco = ttk.Frame(parent)
    marco.pack(fill="both", expand=True, **kw)
    tabla = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings",
                         height=altura, selectmode="browse")
    for clave, titulo, ancho in columnas:
        tabla.heading(clave, text=titulo)
        tabla.column(clave, width=ancho, anchor="w")
    scroll = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
    tabla.configure(yscrollcommand=scroll.set)
    tabla.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return tabla


def id_seleccionado(tabla: ttk.Treeview) -> int | None:
    sel = tabla.selection()
    return int(sel[0]) if sel else None
