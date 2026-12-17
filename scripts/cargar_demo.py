"""Carga reservas de ejemplo para hoy y los próximos días (útil para la defensa del TP).

Requiere que la base y los datos demo (sql/02_datos_demo.sql) ya existan.
"""
from __future__ import annotations

import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import cargar_config  # noqa: E402
from app.db import Base  # noqa: E402
from app.errores import ErrorAplicacion  # noqa: E402
from app.servicios import crear_servicios  # noqa: E402
from app.servicios.auth import ServicioAuth  # noqa: E402


def main() -> int:
    cfg, complejo = cargar_config()
    db = Base(cfg)
    auth = ServicioAuth(db)
    auth.asegurar_usuarios_iniciales()
    try:
        # El reloj se adelanta para poder cargar también turnos de la mañana de hoy sin que "ya hayan pasado".
        svc = crear_servicios(db, auth.iniciar_sesion("recepcion", "recepcion123"), complejo,
                              reloj=lambda: datetime.combine(date.today(), datetime.min.time()))
    except ErrorAplicacion:
        print("No se pudo iniciar sesión como 'recepcion' (¿cambiaste su contraseña?). Usá otro usuario.")
        return 1

    canchas, clientes = svc.canchas.listar(True), svc.clientes.buscar()
    if not canchas or not clientes:
        print("Faltan canchas o clientes: ejecutá primero sql/02_datos_demo.sql")
        return 1
    hoy = date.today()
    plan = [  # (días desde hoy, índice de cancha, hora, índice de cliente, seña, medio)
        (0, 0, 18, 0, "42000", "EFECTIVO"), (0, 0, 20, 1, "20000", "TRANSFERENCIA"), (0, 1, 19, 2, "0", None),
        (0, 1, 21, 3, "42000", "TARJETA"), (0, 2, 18, 4, "10000", "EFECTIVO"), (0, 3, 20, 5, "0", None),
        (0, 2, 22, 0, "20000", "EFECTIVO"), (1, 0, 19, 2, "15000", "EFECTIVO"), (1, 1, 20, 1, "0", None),
        (1, 3, 21, 4, "36000", "TRANSFERENCIA"), (2, 0, 20, 3, "0", None),
    ]
    creadas = 0
    for dias, ic, hora, icl, sena, medio in plan:
        try:
            svc.reservas.crear(canchas[ic % len(canchas)].id_cancha, clientes[icl % len(clientes)].id_cliente,
                               hoy + timedelta(days=dias), hora, Decimal(sena), medio)
            creadas += 1
        except ErrorAplicacion as e:
            print(f"  (se omite una reserva: {e})")
    print(f"{creadas} reserva(s) de ejemplo cargadas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
