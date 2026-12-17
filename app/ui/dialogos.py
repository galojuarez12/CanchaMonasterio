"""Diálogo genérico de formulario, reutilizado por clientes, canchas, tarifas, pagos, etc."""
from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass, field
from tkinter import messagebox, ttk
from typing import Any, Callable

from ..errores import ErrorAplicacion
from .utiles import mostrar_error


@dataclass
class Campo:
    clave: str
    etiqueta: str
    tipo: str = "texto"                      # texto | password | combo | check
    valor: Any = None
    opciones: list = field(default_factory=list)   # combo: [(clave, texto), ...]
    ancho: int = 32


def centrar(ventana: tk.Toplevel, padre) -> None:
    ventana.update_idletasks()
    w, h = ventana.winfo_reqwidth(), ventana.winfo_reqheight()
    px, py = padre.winfo_rootx(), padre.winfo_rooty()
    pw, ph = padre.winfo_width(), padre.winfo_height()
    x = max(0, px + (pw - w) // 2)
    y = max(0, py + (ph - h) // 3)
    ventana.geometry(f"+{x}+{y}")


class DialogoFormulario(tk.Toplevel):
    """Muestra campos, y al aceptar llama a `al_aceptar(valores)`.

    Si al_aceptar lanza un error de la aplicación, se muestra y el diálogo sigue abierto
    para que el usuario corrija. Si termina bien, el diálogo se cierra.
    """

    def __init__(self, padre, titulo: str, campos: list[Campo], al_aceptar: Callable[[dict], None],
                 texto_aceptar: str = "Guardar", intro: str | None = None):
        super().__init__(padre)
        self.title(titulo)
        self.transient(padre.winfo_toplevel())
        self.resizable(False, False)
        self.configure(padx=18, pady=14, bg=padre.winfo_toplevel().cget("bg"))
        self.campos, self.al_aceptar = campos, al_aceptar
        self.vars: dict[str, tk.Variable] = {}
        self.resultado = False

        fila = 0
        if intro:
            ttk.Label(self, text=intro, wraplength=380, justify="left").grid(
                row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
            fila = 1
        primero = None
        for c in campos:
            ttk.Label(self, text=c.etiqueta).grid(row=fila, column=0, sticky="w", padx=(0, 12), pady=5)
            if c.tipo == "combo":
                textos = [t for _, t in c.opciones]
                inicial = next((t for k, t in c.opciones if k == c.valor), textos[0] if textos else "")
                var = tk.StringVar(value=inicial)
                w = ttk.Combobox(self, textvariable=var, values=textos, state="readonly", width=c.ancho - 3)
            elif c.tipo == "check":
                var = tk.BooleanVar(value=bool(c.valor))
                w = ttk.Checkbutton(self, variable=var)
            else:
                var = tk.StringVar(value="" if c.valor is None else str(c.valor))
                w = ttk.Entry(self, textvariable=var, width=c.ancho, show="•" if c.tipo == "password" else "")
            w.grid(row=fila, column=1, sticky="w", pady=5)
            self.vars[c.clave] = var
            primero = primero or w
            fila += 1

        botones = ttk.Frame(self)
        botones.grid(row=fila, column=0, columnspan=2, sticky="e", pady=(14, 0))
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(botones, text=texto_aceptar, style="Principal.TButton", command=self._aceptar).pack(side="right")

        self.bind("<Return>", lambda e: self._aceptar())
        self.bind("<Escape>", lambda e: self.destroy())
        centrar(self, padre.winfo_toplevel())
        self.grab_set()
        if primero is not None:
            primero.focus_set()

    def valores(self) -> dict:
        res = {}
        for c in self.campos:
            v = self.vars[c.clave].get()
            if c.tipo == "combo":
                v = next((k for k, t in c.opciones if t == v), None)
            res[c.clave] = v
        return res

    def _aceptar(self) -> None:
        try:
            self.al_aceptar(self.valores())
        except ErrorAplicacion as e:
            messagebox.showwarning("Atención", str(e), parent=self)
            return
        except Exception as e:  # noqa: BLE001
            mostrar_error(self, e, "en un formulario")
            return
        self.resultado = True
        self.destroy()

    def mostrar(self) -> bool:
        """Espera a que se cierre. True si se guardó."""
        self.wait_window(self)
        return self.resultado
