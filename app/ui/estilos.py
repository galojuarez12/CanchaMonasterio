"""Colores y estilos de la interfaz (tema inspirado en un monasterio: verde profundo y dorado)."""
from __future__ import annotations

import tkinter.font as tkfont
from tkinter import ttk

COLOR = {
    "fondo": "#f5f2e9",
    "verde": "#1f4d2b",
    "verde_medio": "#2e6b3e",
    "dorado": "#c9a227",
    "texto": "#222222",
    "texto_claro": "#f5f2e9",
    "gris": "#e4e1d8",
    "gris_texto": "#8a8a80",
    "libre": "#cfe8cf",
    "libre_hover": "#b6dbb6",
    "pasado": "#e4e1d8",
    "PENDIENTE": "#ffcc80",
    "SENADA": "#fff08a",
    "PAGADA": "#9ccaf2",
}


def configurar_estilos(root) -> None:
    root.configure(bg=COLOR["fondo"])
    for nombre in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
        tkfont.nametofont(nombre).configure(size=10)

    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure(".", background=COLOR["fondo"], foreground=COLOR["texto"])
    st.configure("TFrame", background=COLOR["fondo"])
    st.configure("TLabel", background=COLOR["fondo"])
    st.configure("TLabelframe", background=COLOR["fondo"])
    st.configure("TLabelframe.Label", background=COLOR["fondo"], foreground=COLOR["verde"],
                 font=("TkDefaultFont", 10, "bold"))
    st.configure("TCheckbutton", background=COLOR["fondo"])
    st.configure("TButton", padding=(10, 5), background=COLOR["gris"])
    st.map("TButton", background=[("active", "#d4d0c3")])
    st.configure("Principal.TButton", background=COLOR["verde"], foreground=COLOR["texto_claro"],
                 font=("TkDefaultFont", 10, "bold"))
    st.map("Principal.TButton", background=[("active", COLOR["verde_medio"])])
    st.configure("Peligro.TButton", foreground="#8a1c1c")

    st.configure("Titulo.TLabel", font=("TkDefaultFont", 16, "bold"), foreground=COLOR["verde"])
    st.configure("Subtitulo.TLabel", font=("TkDefaultFont", 10), foreground=COLOR["gris_texto"])
    st.configure("Dato.TLabel", font=("TkDefaultFont", 11, "bold"))

    st.configure("TNotebook", background=COLOR["fondo"], borderwidth=0)
    st.configure("TNotebook.Tab", padding=(18, 8), background=COLOR["gris"], font=("TkDefaultFont", 10, "bold"))
    st.map("TNotebook.Tab", background=[("selected", COLOR["verde"])],
           foreground=[("selected", COLOR["texto_claro"])])

    st.configure("Treeview", rowheight=26, background="white", fieldbackground="white")
    st.configure("Treeview.Heading", background=COLOR["verde"], foreground=COLOR["texto_claro"],
                 font=("TkDefaultFont", 10, "bold"), padding=6)
    st.map("Treeview.Heading", background=[("active", COLOR["verde_medio"])])
    st.map("Treeview", background=[("selected", COLOR["dorado"])], foreground=[("selected", "black")])
