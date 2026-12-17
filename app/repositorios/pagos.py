from __future__ import annotations

from decimal import Decimal

from ..db import Base
from ..modelos import Pago


class RepoPagos:
    def __init__(self, db: Base):
        self.db = db

    def crear(self, p: Pago) -> int:
        return self.db.insertar(
            "INSERT INTO pagos (id_reserva, id_usuario, monto, tipo, medio, fecha_pago) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (p.id_reserva, p.id_usuario, p.monto, p.tipo, p.medio, p.fecha_pago))

    def listar_por_reserva(self, id_reserva: int) -> list[Pago]:
        filas = self.db.consultar(
            "SELECT id_pago, id_reserva, id_usuario, monto, tipo, medio, fecha_pago "
            "FROM pagos WHERE id_reserva = %s ORDER BY fecha_pago, id_pago", (id_reserva,))
        return [Pago(f["id_pago"], f["id_reserva"], f["id_usuario"], Decimal(f["monto"]),
                     f["tipo"], f["medio"], f["fecha_pago"]) for f in filas]

    def total_pagado(self, id_reserva: int) -> Decimal:
        fila = self.db.consultar(
            "SELECT COALESCE(SUM(monto), 0) AS total FROM pagos WHERE id_reserva = %s", (id_reserva,))
        return Decimal(fila[0]["total"])
