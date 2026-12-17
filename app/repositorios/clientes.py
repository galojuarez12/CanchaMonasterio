from __future__ import annotations

from ..db import Base
from ..modelos import Cliente

_COLS = "id_cliente, nombre, apellido, dni, telefono, email, activo"


def _a_cliente(f: dict) -> Cliente:
    return Cliente(f["id_cliente"], f["nombre"], f["apellido"], f["dni"], f["telefono"], f["email"], bool(f["activo"]))


class RepoClientes:
    def __init__(self, db: Base):
        self.db = db

    def listar(self, texto: str = "", incluir_inactivos: bool = False, limite: int = 500) -> list[Cliente]:
        condiciones, params = [], []
        if texto:
            like = f"%{texto}%"
            condiciones.append("(apellido LIKE %s OR nombre LIKE %s OR dni LIKE %s OR telefono LIKE %s)")
            params += [like, like, like, like]
        if not incluir_inactivos:
            condiciones.append("activo = 1")
        where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
        filas = self.db.consultar(
            f"SELECT {_COLS} FROM clientes {where} ORDER BY apellido, nombre LIMIT %s", (*params, limite))
        return [_a_cliente(f) for f in filas]

    def obtener(self, id_cliente: int) -> Cliente | None:
        filas = self.db.consultar(f"SELECT {_COLS} FROM clientes WHERE id_cliente = %s", (id_cliente,))
        return _a_cliente(filas[0]) if filas else None

    def existe_dni(self, dni: str, excluir_id: int | None = None) -> bool:
        filas = self.db.consultar(
            "SELECT id_cliente FROM clientes WHERE dni = %s AND id_cliente <> %s", (dni, excluir_id or 0))
        return bool(filas)

    def crear(self, c: Cliente) -> int:
        return self.db.insertar(
            "INSERT INTO clientes (nombre, apellido, dni, telefono, email, activo) VALUES (%s, %s, %s, %s, %s, %s)",
            (c.nombre, c.apellido, c.dni, c.telefono, c.email, int(c.activo)))

    def actualizar(self, c: Cliente) -> None:
        self.db.modificar(
            "UPDATE clientes SET nombre=%s, apellido=%s, dni=%s, telefono=%s, email=%s, activo=%s "
            "WHERE id_cliente=%s",
            (c.nombre, c.apellido, c.dni, c.telefono, c.email, int(c.activo), c.id_cliente))

    def cambiar_activo(self, id_cliente: int, activo: bool) -> None:
        self.db.modificar("UPDATE clientes SET activo=%s WHERE id_cliente=%s", (int(activo), id_cliente))
