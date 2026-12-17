"""El Monasterio del Fútbol - punto de entrada.

Uso:   python main.py
"""
from __future__ import annotations

import logging
import sys
import tkinter as tk
from tkinter import messagebox

from app.config import RAIZ, cargar_config
from app.db import Base
from app.errores import ErrorBD
from app.servicios.auth import ServicioAuth
from app.ui.app import Aplicacion


def main() -> int:
    logging.basicConfig(
        filename=RAIZ / "monasterio.log", level=logging.INFO, encoding="utf-8",
        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    try:
        cfg_bd, complejo = cargar_config()
    except ValueError as e:
        return _fallar(f"El archivo config.ini tiene un valor inválido:\n{e}")

    db = Base(cfg_bd)
    try:
        db.probar_conexion()
        creados = ServicioAuth(db).asegurar_usuarios_iniciales()
    except ErrorBD as e:
        logging.error("No se pudo iniciar: %s", e)
        return _fallar(f"{e}\n\nRevisá el archivo config.ini (host, usuario, contraseña y base).")

    Aplicacion(db, complejo, mostrar_ayuda_login=creados).mainloop()
    return 0


def _fallar(mensaje: str) -> int:
    raiz = tk.Tk()
    raiz.withdraw()
    messagebox.showerror("El Monasterio del Fútbol", mensaje)
    raiz.destroy()
    return 1


if __name__ == "__main__":
    sys.exit(main())
