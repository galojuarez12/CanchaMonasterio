from __future__ import annotations

from datetime import date
from decimal import Decimal

from ..db import Base, hora_a_sql
from ..modelos import Reserva

_SELECT = ("SELECT id_reserva, id_cancha, cancha_nombre, id_cliente, cliente_nombre, cliente_telefono, "
           "id_usuario, fecha, hora_inicio, precio_total, estado, observaciones, pagado "
           "FROM v_reservas_detalle")


def _a_reserva(f: dict) -> Reserva:
    return Reserva(
        id_reserva=f["id_reserva"], id_cancha=f["id_cancha"], id_cliente=f["id_cliente"],
        id_usuario=f["id_usuario"], fecha=f["fecha"], hora_inicio=int(f["hora_inicio"]),
        precio_total=Decimal(f["precio_total"]), estado=f["estado"], observaciones=f["observaciones"],
        pagado=Decimal(f["pagado"]), cancha_nombre=f["cancha_nombre"],
        cliente_nombre=f["cliente_nombre"], cliente_telefono=f["cliente_telefono"])


class RepoReservas:
    def __init__(self, db: Base):
        self.db = db

    def listar_por_fecha(self, fecha: date) -> list[Reserva]:
        filas = self.db.consultar(f"{_SELECT} WHERE fecha = %s ORDER BY hora_inicio, cancha_nombre", (fecha,))
        return [_a_reserva(f) for f in filas]

    def listar_por_cliente(self, id_cliente: int) -> list[Reserva]:
        filas = self.db.consultar(
            f"{_SELECT} WHERE id_cliente = %s ORDER BY fecha DESC, hora_inicio DESC", (id_cliente,))
        return [_a_reserva(f) for f in filas]

    def obtener(self, id_reserva: int, bloquear: bool = False) -> Reserva | None:
        """Con bloquear=True se bloquea la fila hasta terminar la transacción."""
        if bloquear:
            self.db.consultar("SELECT id_reserva FROM reservas WHERE id_reserva = %s FOR UPDATE", (id_reserva,))
        filas = self.db.consultar(f"{_SELECT} WHERE id_reserva = %s", (id_reserva,))
        return _a_reserva(filas[0]) if filas else None

    def existe_turno_activo(self, id_cancha: int, fecha: date, hora: int,
                            excluir_id: int | None = None, bloquear: bool = False) -> bool:
        sql = ("SELECT id_reserva FROM reservas WHERE id_cancha = %s AND fecha = %s AND hora_inicio = %s "
               "AND estado <> 'CANCELADA' AND id_reserva <> %s")
        if bloquear:
            sql += " FOR UPDATE"
        return bool(self.db.consultar(sql, (id_cancha, fecha, hora_a_sql(hora), excluir_id or 0)))

    def crear(self, r: Reserva) -> int:
        return self.db.insertar(
            "INSERT INTO reservas (id_cancha, id_cliente, id_usuario, fecha, hora_inicio, hora_fin, "
            "precio_total, estado, observaciones) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (r.id_cancha, r.id_cliente, r.id_usuario, r.fecha, hora_a_sql(r.hora_inicio),
             hora_a_sql(r.hora_fin), r.precio_total, r.estado, r.observaciones))

    def actualizar_turno(self, id_reserva: int, id_cancha: int, fecha: date, hora: int,
                         precio_total: Decimal, estado: str, observaciones: str | None) -> None:
        self.db.modificar(
            "UPDATE reservas SET id_cancha=%s, fecha=%s, hora_inicio=%s, hora_fin=%s, precio_total=%s, "
            "estado=%s, observaciones=%s WHERE id_reserva=%s",
            (id_cancha, fecha, hora_a_sql(hora), hora_a_sql(hora + 1), precio_total, estado,
             observaciones, id_reserva))

    def actualizar_estado(self, id_reserva: int, estado: str) -> None:
        self.db.modificar("UPDATE reservas SET estado=%s WHERE id_reserva=%s", (estado, id_reserva))

    def contar_futuras_de_cancha(self, id_cancha: int, desde_fecha: date, desde_hora: int) -> int:
        fila = self.db.consultar(
            "SELECT COUNT(*) AS n FROM reservas WHERE id_cancha = %s AND estado <> 'CANCELADA' "
            "AND (fecha > %s OR (fecha = %s AND hora_inicio >= %s))",
            (id_cancha, desde_fecha, desde_fecha, hora_a_sql(desde_hora)))
        return fila[0]["n"]
