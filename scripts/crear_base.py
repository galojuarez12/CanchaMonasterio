"""Crea la base de datos ejecutando los scripts de la carpeta sql/ (alternativa a MySQL Workbench).

Uso:
    python scripts/crear_base.py            # esquema + datos de ejemplo
    python scripts/crear_base.py --sin-demo # solo el esquema (base vacía)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import RAIZ, cargar_config  # noqa: E402
from app.db import ejecutar_script_sql  # noqa: E402
from app.errores import ErrorBD  # noqa: E402


def main() -> int:
    con_demo = "--sin-demo" not in sys.argv
    cfg, _ = cargar_config()
    archivos = ["01_esquema.sql"] + (["02_datos_demo.sql"] if con_demo else [])
    try:
        for nombre in archivos:
            texto = (RAIZ / "sql" / nombre).read_text(encoding="utf-8")
            texto = texto.replace("monasterio_futbol", cfg.base)  # respeta el nombre de config.ini
            ejecutar_script_sql(cfg, texto)
            print(f"OK  {nombre}")
    except ErrorBD as e:
        print(f"ERROR: {e}")
        return 1
    print(f"Base '{cfg.base}' lista. Ahora podés ejecutar:  python main.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
