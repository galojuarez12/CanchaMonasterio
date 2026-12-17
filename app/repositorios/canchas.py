from __future__ import annotations

from decimal import Decimal

from ..db import Base, hora_a_sql, sql_a_hora
from ..modelos import Cancha, Tarifa


def _a_cancha(f: dict) -> Cancha:
    return Cancha(f["id_cancha"], f["nombre"], f["tipo_piso"], bool(f["techada"]), bool(f["activa"]))


def _a_tarifa(f: dict) -> Tarifa:
    return Tarifa(f["id_tarifa"], f["id_cancha"], sql_a_hora(f["hora_desde"]),
                  sql_a_hora(f["hora_hasta"]), Decimal(f["precio"]))


class RepoCanchas:
    def __init__(self, db: Base):
        self.db = db

    # --- canchas ---
    def listar(self, solo_activas: bool = False) -> list[Cancha]:
        where = "WHERE activa = 1" if solo_activas else ""
        filas = self.db.consultar(
            f"SELECT id_cancha, nombre, tipo_piso, techada, activa FROM canchas {where} ORDER BY nombre")
        return [_a_cancha(f) for f in filas]

    def obtener(self, id_cancha: int) -> Cancha | None:
        filas = self.db.consultar(
            "SELECT id_cancha, nombre, tipo_piso, techada, activa FROM canchas WHERE id_cancha = %s", (id_cancha,))
        return _a_cancha(filas[0]) if filas else None

    def existe_nombre(self, nombre: str, excluir_id: int | None = None) -> bool:
        return bool(self.db.consultar(
            "SELECT id_cancha FROM canchas WHERE nombre = %s AND id_cancha <> %s", (nombre, excluir_id or 0)))

    def crear(self, c: Cancha) -> int:
        return self.db.insertar(
            "INSERT INTO canchas (nombre, tipo_piso, techada, activa) VALUES (%s, %s, %s, %s)",
            (c.nombre, c.tipo_piso, int(c.techada), int(c.activa)))

    def actualizar(self, c: Cancha) -> None:
        self.db.modificar(
            "UPDATE canchas SET nombre=%s, tipo_piso=%s, techada=%s, activa=%s WHERE id_cancha=%s",
            (c.nombre, c.tipo_piso, int(c.techada), int(c.activa), c.id_cancha))

    # --- tarifas ---
    def listar_tarifas(self, id_cancha: int) -> list[Tarifa]:
        filas = self.db.consultar(
            "SELECT id_tarifa, id_cancha, hora_desde, hora_hasta, precio FROM tarifas "
            "WHERE id_cancha = %s ORDER BY hora_desde", (id_cancha,))
        return [_a_tarifa(f) for f in filas]

    def crear_tarifa(self, t: Tarifa) -> int:
        return self.db.insertar(
            "INSERT INTO tarifas (id_cancha, hora_desde, hora_hasta, precio) VALUES (%s, %s, %s, %s)",
            (t.id_cancha, hora_a_sql(t.hora_desde), hora_a_sql(t.hora_hasta), t.precio))

    def actualizar_tarifa(self, t: Tarifa) -> None:
        self.db.modificar(
            "UPDATE tarifas SET hora_desde=%s, hora_hasta=%s, precio=%s WHERE id_tarifa=%s",
            (hora_a_sql(t.hora_desde), hora_a_sql(t.hora_hasta), t.precio, t.id_tarifa))

    def eliminar_tarifa(self, id_tarifa: int) -> None:
        self.db.modificar("DELETE FROM tarifas WHERE id_tarifa = %s", (id_tarifa,))

    def precio_para(self, id_cancha: int, hora: int) -> Decimal | None:
        """Precio del turno que empieza a `hora`, o None si no hay tarifa para esa hora."""
        h = hora_a_sql(hora)
        filas = self.db.consultar(
            "SELECT precio FROM tarifas WHERE id_cancha = %s AND hora_desde <= %s AND hora_hasta > %s",
            (id_cancha, h, h))
        return Decimal(filas[0]["precio"]) if filas else None
