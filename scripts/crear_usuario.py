"""Crea un usuario o cambia una contraseña desde la consola.

Uso:
    python scripts/crear_usuario.py crear   <usuario> <contraseña> <rol: ADMIN|RECEPCION> "<Nombre completo>"
    python scripts/crear_usuario.py clave   <usuario> <contraseña nueva>
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import cargar_config  # noqa: E402
from app.db import Base  # noqa: E402
from app.errores import ErrorAplicacion  # noqa: E402
from app.servicios.auth import ServicioAuth  # noqa: E402


def main(args: list[str]) -> int:
    cfg, _ = cargar_config()
    auth = ServicioAuth(Base(cfg))
    try:
        if len(args) == 5 and args[0] == "crear":
            auth.crear_usuario(args[1], args[2], args[4], args[3].upper())
            print(f"Usuario '{args[1]}' creado.")
        elif len(args) == 3 and args[0] == "clave":
            auth.cambiar_password(args[1], args[2])
            print(f"Contraseña de '{args[1]}' actualizada.")
        else:
            print(__doc__)
            return 2
    except ErrorAplicacion as e:
        print(f"ERROR: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
