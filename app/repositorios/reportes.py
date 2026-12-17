"""Consultas agregadas para los reportes."""
from __future__ import annotations

from datetime import date

from ..db import Base


class RepoReportes:
    def __init__(self, db: Base):
        self.db = db

    def reservas_por_cancha(self, desde: date, hasta: date) -> list[dict]:
        """Turnos vigentes (no cancelados) por cada cancha activa."""
        return self.db.consultar(
            "SELECT ca.id_cancha, ca.nombre, COUNT(r.id_reserva) AS reservados "
            "FROM canchas ca LEFT JOIN reservas r ON r.id_cancha = ca.id_cancha "
            "AND r.fecha BETWEEN %s AND %s AND r.estado <> 'CANCELADA' "
            "WHERE ca.activa = 1 GROUP BY ca.id_cancha, ca.nombre ORDER BY ca.nombre", (desde, hasta))

    def reservas_por_hora(self, desde: date, hasta: date) -> list[dict]:
        return self.db.consultar(
            "SELECT TIME_TO_SEC(hora_inicio) DIV 3600 AS hora, COUNT(*) AS reservados "
            "FROM reservas WHERE fecha BETWEEN %s AND %s AND estado <> 'CANCELADA' "
            "GROUP BY hora ORDER BY hora", (desde, hasta))

    def contar_canchas_activas(self) -> int:
        return self.db.consultar("SELECT COUNT(*) AS n FROM canchas WHERE activa = 1")[0]["n"]

    def ingresos_por_dia(self, desde: date, hasta: date) -> list[dict]:
        return self.db.consultar(
            "SELECT DATE(fecha_pago) AS dia, COUNT(*) AS cantidad, SUM(monto) AS total "
            "FROM pagos WHERE DATE(fecha_pago) BETWEEN %s AND %s GROUP BY dia ORDER BY dia", (desde, hasta))

    def ingresos_por_medio(self, desde: date, hasta: date) -> list[dict]:
        return self.db.consultar(
            "SELECT medio, COUNT(*) AS cantidad, SUM(monto) AS total "
            "FROM pagos WHERE DATE(fecha_pago) BETWEEN %s AND %s GROUP BY medio ORDER BY medio", (desde, hasta))
