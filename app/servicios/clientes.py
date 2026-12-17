from __future__ import annotations

from ..db import Base
from ..errores import ErrorReglaNegocio, ErrorValidacion
from ..modelos import Cliente, Reserva
from ..reglas import validar_cliente
from ..repositorios.clientes import RepoClientes
from ..repositorios.reservas import RepoReservas


class ServicioClientes:
    def __init__(self, db: Base):
        self.repo = RepoClientes(db)
        self.repo_reservas = RepoReservas(db)

    def buscar(self, texto: str = "", incluir_inactivos: bool = False) -> list[Cliente]:
        return self.repo.listar(texto.strip(), incluir_inactivos)

    def obtener(self, id_cliente: int) -> Cliente:
        c = self.repo.obtener(id_cliente)
        if c is None:
            raise ErrorValidacion("El cliente no existe.")
        return c

    def crear(self, nombre, apellido, dni, telefono, email=None) -> Cliente:
        d = validar_cliente(nombre, apellido, dni, telefono, email)
        if self.repo.existe_dni(d["dni"]):
            raise ErrorReglaNegocio("Ya existe un cliente con ese DNI.")
        cliente = Cliente(None, **d)
        cliente.id_cliente = self.repo.crear(cliente)
        return cliente

    def actualizar(self, id_cliente, nombre, apellido, dni, telefono, email=None, activo=True) -> Cliente:
        self.obtener(id_cliente)
        d = validar_cliente(nombre, apellido, dni, telefono, email)
        if self.repo.existe_dni(d["dni"], excluir_id=id_cliente):
            raise ErrorReglaNegocio("Ya existe otro cliente con ese DNI.")
        cliente = Cliente(id_cliente, activo=activo, **d)
        self.repo.actualizar(cliente)
        return cliente

    def dar_de_baja(self, id_cliente: int) -> None:
        """Baja lógica: el cliente deja de aparecer pero se conserva su historial."""
        self.obtener(id_cliente)
        self.repo.cambiar_activo(id_cliente, False)

    def historial(self, id_cliente: int) -> list[Reserva]:
        return self.repo_reservas.listar_por_cliente(id_cliente)
