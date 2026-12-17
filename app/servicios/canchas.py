from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from ..db import Base
from ..errores import ErrorReglaNegocio, ErrorValidacion
from ..modelos import TIPOS_PISO, Cancha, Tarifa
from ..reglas import validar_franja
from ..repositorios.canchas import RepoCanchas
from ..repositorios.reservas import RepoReservas
from .sesion import Sesion


class ServicioCanchas:
    def __init__(self, db: Base, sesion: Sesion, reloj=datetime.now):
        self.repo = RepoCanchas(db)
        self.repo_reservas = RepoReservas(db)
        self.sesion = sesion
        self.reloj = reloj

    # --- consulta (cualquier usuario) ---
    def listar(self, solo_activas: bool = False) -> list[Cancha]:
        return self.repo.listar(solo_activas)

    def obtener(self, id_cancha: int) -> Cancha:
        c = self.repo.obtener(id_cancha)
        if c is None:
            raise ErrorValidacion("La cancha no existe.")
        return c

    def tarifas(self, id_cancha: int) -> list[Tarifa]:
        return self.repo.listar_tarifas(id_cancha)

    def precio_para(self, id_cancha: int, hora: int) -> Decimal | None:
        return self.repo.precio_para(id_cancha, hora)

    # --- modificación (solo administrador) ---
    def _validar(self, nombre: str, tipo_piso: str, excluir_id=None) -> str:
        nombre = (nombre or "").strip()
        if not nombre or len(nombre) > 40:
            raise ErrorValidacion("El nombre de la cancha es obligatorio (hasta 40 caracteres).")
        if tipo_piso not in TIPOS_PISO:
            raise ErrorValidacion("Tipo de piso inválido.")
        if self.repo.existe_nombre(nombre, excluir_id):
            raise ErrorReglaNegocio("Ya existe una cancha con ese nombre.")
        return nombre

    def crear(self, nombre: str, tipo_piso: str, techada: bool) -> Cancha:
        self.sesion.requerir_admin()
        nombre = self._validar(nombre, tipo_piso)
        c = Cancha(None, nombre, tipo_piso, techada, True)
        c.id_cancha = self.repo.crear(c)
        return c

    def actualizar(self, id_cancha: int, nombre: str, tipo_piso: str, techada: bool, activa: bool) -> Cancha:
        self.sesion.requerir_admin()
        self.obtener(id_cancha)
        nombre = self._validar(nombre, tipo_piso, excluir_id=id_cancha)
        if not activa:
            self._verificar_sin_reservas_futuras(id_cancha)
        c = Cancha(id_cancha, nombre, tipo_piso, techada, activa)
        self.repo.actualizar(c)
        return c

    def dar_de_baja(self, id_cancha: int) -> None:
        self.sesion.requerir_admin()
        c = self.obtener(id_cancha)
        self._verificar_sin_reservas_futuras(id_cancha)
        c.activa = False
        self.repo.actualizar(c)

    def _verificar_sin_reservas_futuras(self, id_cancha: int) -> None:
        ahora = self.reloj()
        n = self.repo_reservas.contar_futuras_de_cancha(id_cancha, ahora.date(), ahora.hour)
        if n > 0:
            raise ErrorReglaNegocio(
                f"No se puede dar de baja: la cancha tiene {n} reserva(s) futura(s). Cancelalas o movelas primero.")

    # --- tarifas ---
    def guardar_tarifa(self, id_cancha: int, hora_desde: int, hora_hasta: int, precio: Decimal,
                       id_tarifa: int | None = None) -> int:
        self.sesion.requerir_admin()
        self.obtener(id_cancha)
        validar_franja(hora_desde, hora_hasta, precio, self.repo.listar_tarifas(id_cancha), excluir_id=id_tarifa)
        t = Tarifa(id_tarifa, id_cancha, hora_desde, hora_hasta, precio)
        if id_tarifa is None:
            return self.repo.crear_tarifa(t)
        self.repo.actualizar_tarifa(t)
        return id_tarifa

    def eliminar_tarifa(self, id_tarifa: int) -> None:
        self.sesion.requerir_admin()
        self.repo.eliminar_tarifa(id_tarifa)
