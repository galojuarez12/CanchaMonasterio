"""Aspecto visual de la interfaz: paleta, tipografía y estilos de los componentes ttk.

Para cambiar los colores de todo el sistema alcanza con editar el diccionario COLOR.
"""
from __future__ import annotations

import tkinter.font as tkfont
from tkinter import ttk

COLOR = {
    # base
    "fondo": "#F4F6F8",        # fondo general de la aplicación
    "superficie": "#FFFFFF",   # tarjetas, tablas, campos
    "borde": "#E2E8F0",
    "texto": "#0F172A",
    "gris_texto": "#64748B",   # textos secundarios
    "texto_claro": "#FFFFFF",
    # marca
    "verde": "#0B3B2E",        # encabezado y títulos
    "verde_medio": "#047857",  # botones principales y acentos
    "verde_hover": "#065F46",
    "verde_suave": "#D1FAE5",  # selección en listas y tablas
    "dorado": "#FBBF24",       # detalles
    # estados de los turnos (fondo) y su texto
    "libre": "#E7F6EC",
    "libre_hover": "#CDEED9",
    "PENDIENTE": "#FFEBD0",
    "SENADA": "#FEF3B8",
    "PAGADA": "#D6E6FD",
    "pasado": "#EEF1F4",
}
TEXTO_ESTADO = {
    "libre": "#166534",
    "PENDIENTE": "#9A3412",
    "SENADA": "#854D0E",
    "PAGADA": "#1E40AF",
    "pasado": "#94A3B8",
}

FAMILIA = "TkDefaultFont"


def f(tamano: int = 10, negrita: bool = False) -> tuple:
    """Fuente de la aplicación: f(12, True) -> (familia, 12, 'bold')."""
    return (FAMILIA, tamano, "bold") if negrita else (FAMILIA, tamano)


def _elegir_familia(root) -> str:
    disponibles = set(tkfont.families(root))
    for nombre in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "Roboto", "Noto Sans", "DejaVu Sans"):
        if nombre in disponibles:
            return nombre
    return tkfont.nametofont("TkDefaultFont").actual("family")


def configurar_estilos(root) -> None:
    global FAMILIA
    FAMILIA = _elegir_familia(root)
    root.configure(bg=COLOR["fondo"])
    for nombre in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(nombre).configure(family=FAMILIA, size=10)

    C = COLOR
    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure(".", background=C["fondo"], foreground=C["texto"], font=f(10),
                 bordercolor=C["borde"], focuscolor=C["fondo"])
    st.configure("TFrame", background=C["fondo"])
    st.configure("Login.TFrame", background=C["verde"])
    st.configure("TLabel", background=C["fondo"])
    st.configure("TCheckbutton", background=C["fondo"])
    st.map("TCheckbutton", background=[("active", C["fondo"])])

    st.configure("TLabelframe", background=C["fondo"], bordercolor=C["borde"], borderwidth=1, relief="solid")
    st.configure("TLabelframe.Label", background=C["fondo"], foreground=C["verde"], font=f(10, True))

    # Botones
    st.configure("TButton", padding=(14, 7), background=C["superficie"], foreground=C["texto"],
                 bordercolor="#CBD5E1", lightcolor=C["superficie"], darkcolor=C["superficie"],
                 borderwidth=1, relief="flat", focusthickness=0)
    st.map("TButton", background=[("disabled", C["fondo"]), ("active", "#EEF2F6")],
           foreground=[("disabled", "#A0AEC0")], bordercolor=[("active", "#94A3B8")])
    st.configure("Principal.TButton", background=C["verde_medio"], foreground=C["texto_claro"],
                 bordercolor=C["verde_medio"], lightcolor=C["verde_medio"], darkcolor=C["verde_medio"],
                 font=f(10, True))
    st.map("Principal.TButton",
           background=[("disabled", "#9FD6C2"), ("active", C["verde_hover"])],
           foreground=[("disabled", "#FFFFFF")],
           bordercolor=[("active", C["verde_hover"])], lightcolor=[("active", C["verde_hover"])],
           darkcolor=[("active", C["verde_hover"])])
    st.configure("Peligro.TButton", foreground="#B91C1C")
    st.map("Peligro.TButton", background=[("active", "#FEF2F2")], bordercolor=[("active", "#FCA5A5")])

    # Campos de texto y listas desplegables
    st.configure("TEntry", fieldbackground=C["superficie"], padding=(8, 6), bordercolor=C["borde"],
                 lightcolor=C["borde"], darkcolor=C["borde"], insertcolor=C["texto"])
    st.map("TEntry", bordercolor=[("focus", C["verde_medio"])], lightcolor=[("focus", C["verde_medio"])],
           darkcolor=[("focus", C["verde_medio"])])
    st.configure("TCombobox", fieldbackground=C["superficie"], background=C["superficie"], padding=(8, 6),
                 bordercolor=C["borde"], lightcolor=C["borde"], darkcolor=C["borde"],
                 arrowcolor=C["gris_texto"], selectbackground=C["superficie"], selectforeground=C["texto"])
    st.map("TCombobox", fieldbackground=[("readonly", C["superficie"])],
           bordercolor=[("focus", C["verde_medio"])], lightcolor=[("focus", C["verde_medio"])],
           darkcolor=[("focus", C["verde_medio"])])
    root.option_add("*TCombobox*Listbox.font", f(10))
    root.option_add("*TCombobox*Listbox.selectBackground", C["verde_suave"])
    root.option_add("*TCombobox*Listbox.selectForeground", C["verde"])

    # Etiquetas con jerarquía
    st.configure("Titulo.TLabel", font=f(18, True), foreground=C["verde"])
    st.configure("Subtitulo.TLabel", font=f(10), foreground=C["gris_texto"])
    st.configure("Dato.TLabel", font=f(11, True))

    # Pestañas
    st.configure("TNotebook", background=C["fondo"], borderwidth=0, tabmargins=(0, 0, 0, 0))
    st.configure("TNotebook.Tab", padding=(22, 11), background="#E5EAF0", foreground=C["gris_texto"],
                 font=f(10, True), borderwidth=0)
    st.map("TNotebook.Tab", background=[("selected", C["fondo"]), ("active", "#D9E0E8")],
           foreground=[("selected", C["verde_medio"])])

    # Tablas
    st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])   # sin borde interior
    st.configure("Treeview", rowheight=32, background=C["superficie"], fieldbackground=C["superficie"],
                 foreground=C["texto"], borderwidth=0, font=f(10))
    st.configure("Treeview.Heading", background="#EEF2F6", foreground="#475569", font=f(10, True),
                 padding=(8, 9), relief="flat", borderwidth=0)
    st.map("Treeview.Heading", background=[("active", "#E2E8F0")])
    st.map("Treeview", background=[("selected", C["verde_suave"])], foreground=[("selected", C["verde"])])

    # Barras de desplazamiento discretas
    for orient in ("Vertical", "Horizontal"):
        st.configure(f"{orient}.TScrollbar", background="#CBD5E1", troughcolor=C["fondo"],
                     bordercolor=C["fondo"], lightcolor="#CBD5E1", darkcolor="#CBD5E1",
                     arrowcolor=C["gris_texto"], relief="flat", gripcount=0)
        st.map(f"{orient}.TScrollbar", background=[("active", "#94A3B8")])
