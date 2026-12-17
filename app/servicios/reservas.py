"""Servicio de reservas y pagos: las operaciones críticas del sistema."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from .. import reglas
from ..config import ConfigComplejo
from ..db import Base
from ..errores import ErrorBD, ErrorReglaNegocio, ErrorValidacion
from ..formatos import formatear_dinero
from ..modelos import (
    ESTADO_CANCELADA, MEDIOS_PAGO, Cancha, Pago, Reserva,
)
from ..repositorios.canchas import RepoCanchas
from ..repositorios.clientes import RepoClientes
from ..repositorios.pagos import RepoPagos
from ..repositorios.reservas import RepoReservas
from .sesion import Sesion

MSG_TURNO_OCUPADO = "Ese turno ya está reservado en esa cancha."


@dataclass
class Grilla:
    """Estado de todos los turnos de un día: canchas x horarios."""
    fecha: date
    canchas: list[Cancha]
    horarios: list[int]
    reservas: dict[tuple[int, int], Reserva]  # (id_cancha, hora) -> reserva vigente


class ServicioReservas:
    def __init__(self, db: Base, sesion: Sesion, complejo: ConfigComplejo, reloj=datetime.now):
        self.db = db
        self.sesion = sesion
        self.complejo = complejo
        self.reloj = reloj
        self.repo = RepoReservas(db)
        self.repo_canchas = RepoCanchas(db)
        self.repo_clientes = RepoClientes(db)
        self.repo_pagos = RepoPagos(db)

    # ------------------------------------------------------------------ consultas
    def horarios(self) -> list[int]:
        return reglas.horarios_del_dia(self.complejo.hora_apertura, self.complejo.hora_cierre)

    def es_pasado(self, fecha: date, hora: int) -> bool:
        return reglas.turno_ya_comenzo(fecha, hora, self.reloj())

    def grilla(self, fecha: date) -> Grilla:
        vigentes = {
            (r.id_cancha, r.hora_inicio): r
            for r in self.repo.listar_por_fecha(fecha) if r.estado != ESTADO_CANCELADA
        }
        return Grilla(fecha, self.repo_canchas.listar(solo_activas=True), self.horarios(), vigentes)

    def obtener(self, id_reserva: int) -> Reserva:
        r = self.repo.obtener(id_reserva)
        if r is None:
            raise ErrorValidacion("La reserva no existe.")
        return r

    def pagos_de(self, id_reserva: int) -> list[Pago]:
        return self.repo_pagos.listar_por_reserva(id_reserva)

    def reservas_del_dia(self, fecha: date) -> list[Reserva]:
        return self.repo.listar_por_fecha(fecha)

    # ------------------------------------------------------------------ helpers
    def _cancha_activa(self, id_cancha: int) -> Cancha:
        cancha = self.repo_canchas.obtener(id_cancha)
        if cancha is None or not cancha.activa:
            raise ErrorReglaNegocio("La cancha no existe o está dada de baja.")
        return cancha

    def _precio(self, id_cancha: int, hora: int) -> Decimal:
        precio = self.repo_canchas.precio_para(id_cancha, hora)
        if precio is None:
            raise ErrorReglaNegocio(
                f"La cancha no tiene una tarifa cargada para las {hora:02d}:00. Cargala en la pestaña Canchas.")
        return precio

    @staticmethod
    def _observaciones(texto: str | None) -> str | None:
        texto = (texto or "").strip()
        if len(texto) > 200:
            raise ErrorValidacion("Las observaciones admiten hasta 200 caracteres.")
        return texto or None

    @staticmethod
    def _validar_medio(medio: str | None) -> str:
        if medio not in MEDIOS_PAGO:
            raise ErrorValidacion("Elegí un medio de pago válido.")
        return medio

    def _asentar_pago(self, reserva: Reserva, monto: Decimal, medio: str) -> None:
        """Registra un pago y actualiza el estado de la reserva. Llamar dentro de una transacción."""
        reglas.validar_monto_pago(monto, reserva.saldo)
        pago = Pago(None, reserva.id_reserva, self.sesion.usuario.id_usuario, monto,
                    reglas.tipo_de_pago(reserva.pagado, monto, reserva.precio_total), medio, self.reloj())
        self.repo_pagos.crear(pago)
        pagado = self.repo_pagos.total_pagado(reserva.id_reserva)
        self.repo.actualizar_estado(reserva.id_reserva, reglas.calcular_estado(reserva.precio_total, pagado))

    # ------------------------------------------------------------------ operaciones
    def crear(self, id_cancha: int, id_cliente: int, fecha: date, hora: int,
              sena: Decimal = Decimal("0"), medio: str | None = None,
              observaciones: str | None = None) -> int:
        """Crea una reserva (y su seña, si se cobra). Devuelve el id de la reserva."""
        reglas.validar_turno_reservable(fecha, hora, self.reloj(),
                                        self.complejo.hora_apertura, self.complejo.hora_cierre)
        self._cancha_activa(id_cancha)
        cliente = self.repo_clientes.obtener(id_cliente)
        if cliente is None or not cliente.activo:
            raise ErrorReglaNegocio("El cliente no existe o está dado de baja.")
        precio = self._precio(id_cancha, hora)
        if sena < 0:
            raise ErrorValidacion("La seña no puede ser negativa.")
        if sena > precio:
            raise ErrorReglaNegocio(f"La seña no puede superar el precio del turno ({formatear_dinero(precio)}).")
        if sena > 0:
            self._validar_medio(medio)
        obs = self._observaciones(observaciones)

        try:
            with self.db.transaccion():
                # Verificación explícita (para dar un mensaje claro)...
                if self.repo.existe_turno_activo(id_cancha, fecha, hora, bloquear=True):
                    raise ErrorReglaNegocio(MSG_TURNO_OCUPADO)
                reserva = Reserva(None, id_cancha, id_cliente, self.sesion.usuario.id_usuario,
                                  fecha, hora, precio, observaciones=obs)
                reserva.id_reserva = self.repo.crear(reserva)
                if sena > 0:
                    self._asentar_pago(reserva, sena, medio)
                return reserva.id_reserva
        except ErrorBD as e:
            # ...y la base de datos es la garantía final ante dos reservas simultáneas.
            if e.codigo == 1062:
                raise ErrorReglaNegocio(MSG_TURNO_OCUPADO) from e
            raise

    def registrar_pago(self, id_reserva: int, monto: Decimal, medio: str) -> None:
        self._validar_medio(medio)
        with self.db.transaccion():
            reserva = self.repo.obtener(id_reserva, bloquear=True)
            if reserva is None:
                raise ErrorValidacion("La reserva no existe.")
            if reserva.estado == ESTADO_CANCELADA:
                raise ErrorReglaNegocio("No se pueden registrar pagos en una reserva cancelada.")
            self._asentar_pago(reserva, monto, medio)

    def cancelar(self, id_reserva: int) -> Decimal:
        """Cancela la reserva. Devuelve lo que ya se había pagado (queda registrado, no se devuelve solo)."""
        with self.db.transaccion():
            reserva = self.repo.obtener(id_reserva, bloquear=True)
            if reserva is None:
                raise ErrorValidacion("La reserva no existe.")
            if reserva.estado == ESTADO_CANCELADA:
                raise ErrorReglaNegocio("La reserva ya estaba cancelada.")
            if reglas.turno_ya_comenzo(reserva.fecha, reserva.hora_inicio, self.reloj()):
                raise ErrorReglaNegocio("No se puede cancelar un turno que ya comenzó o ya pasó.")
            self.repo.actualizar_estado(id_reserva, ESTADO_CANCELADA)
            return reserva.pagado

    def modificar(self, id_reserva: int, id_cancha: int, fecha: date, hora: int,
                  observaciones: str | None = None) -> None:
        """Cambia cancha / día / horario / observaciones de una reserva vigente."""
        ahora = self.reloj()
        reglas.validar_turno_reservable(fecha, hora, ahora,
                                        self.complejo.hora_apertura, self.complejo.hora_cierre)
        self._cancha_activa(id_cancha)
        precio = self._precio(id_cancha, hora)
        obs = self._observaciones(observaciones)
        try:
            with self.db.transaccion():
                actual = self.repo.obtener(id_reserva, bloquear=True)
                if actual is None:
                    raise ErrorValidacion("La reserva no existe.")
                if actual.estado == ESTADO_CANCELADA:
                    raise ErrorReglaNegocio("No se puede modificar una reserva cancelada.")
                if reglas.turno_ya_comenzo(actual.fecha, actual.hora_inicio, ahora):
                    raise ErrorReglaNegocio("No se puede modificar un turno que ya comenzó o ya pasó.")
                if actual.pagado > precio:
                    raise ErrorReglaNegocio(
                        f"Ya se pagó {formatear_dinero(actual.pagado)}, más que el precio del nuevo turno "
                        f"({formatear_dinero(precio)}). Elegí otro turno.")
                if self.repo.existe_turno_activo(id_cancha, fecha, hora, excluir_id=id_reserva, bloquear=True):
                    raise ErrorReglaNegocio(MSG_TURNO_OCUPADO)
                estado = reglas.calcular_estado(precio, actual.pagado)
                self.repo.actualizar_turno(id_reserva, id_cancha, fecha, hora, precio, estado, obs)
        except ErrorBD as e:
            if e.codigo == 1062:
                raise ErrorReglaNegocio(MSG_TURNO_OCUPADO) from e
            raise
