"""Reglas del negocio puras (no tocan la base de datos, por eso se prueban solas)."""
from __future__ import annotations

import re
from datetime import date, datetime, time
from decimal import Decimal

from .errores import ErrorReglaNegocio, ErrorValidacion
from .formatos import franja_texto, hora_texto
from .modelos import (
    ESTADO_CANCELADA, ESTADO_PAGADA, ESTADO_PENDIENTE, ESTADO_SENADA,
    PAGO_SALDO, PAGO_SENA, Tarifa,
)


# --- turnos -----------------------------------------------------------------
def horarios_del_dia(apertura: int, cierre: int) -> list[int]:
    """Horas de inicio de los turnos de 1 hora. (14, 24) -> [14, 15, ..., 23]."""
    return list(range(apertura, cierre))


def inicio_turno(fecha: date, hora: int) -> datetime:
    return datetime.combine(fecha, time(hora))


def turno_ya_comenzo(fecha: date, hora: int, ahora: datetime) -> bool:
    return inicio_turno(fecha, hora) <= ahora


def validar_turno_reservable(fecha: date, hora: int, ahora: datetime, apertura: int, cierre: int) -> None:
    if hora not in horarios_del_dia(apertura, cierre):
        raise ErrorValidacion(
            f"El complejo atiende de {hora_texto(apertura)} a {hora_texto(cierre)}: "
            f"el turno de las {hora_texto(hora)} no existe."
        )
    if turno_ya_comenzo(fecha, hora, ahora):
        raise ErrorReglaNegocio("No se puede reservar un turno que ya comenzó o ya pasó.")


# --- pagos ------------------------------------------------------------------
def calcular_estado(total: Decimal, pagado: Decimal, cancelada: bool = False) -> str:
    if cancelada:
        return ESTADO_CANCELADA
    if pagado <= 0:
        return ESTADO_PENDIENTE
    if pagado >= total:
        return ESTADO_PAGADA
    return ESTADO_SENADA


def tipo_de_pago(pagado_previo: Decimal, monto: Decimal, total: Decimal) -> str:
    """El primer pago que no cubre el total es una seña; cualquier otro, saldo."""
    return PAGO_SENA if pagado_previo <= 0 and monto < total else PAGO_SALDO


def validar_monto_pago(monto: Decimal, saldo: Decimal) -> None:
    if monto <= 0:
        raise ErrorValidacion("El monto debe ser mayor a cero.")
    if monto > saldo:
        raise ErrorReglaNegocio("El monto supera el saldo pendiente de la reserva.")


# --- tarifas ----------------------------------------------------------------
def validar_franja(desde: int, hasta: int, precio: Decimal, existentes: list[Tarifa],
                   excluir_id: int | None = None) -> None:
    if not (0 <= desde < hasta <= 24):
        raise ErrorValidacion("La franja horaria es inválida: 'desde' debe ser menor que 'hasta' (0 a 24).")
    if precio <= 0:
        raise ErrorValidacion("El precio debe ser mayor a cero.")
    for t in existentes:
        if t.id_tarifa == excluir_id:
            continue
        if desde < t.hora_hasta and t.hora_desde < hasta:
            raise ErrorReglaNegocio(
                f"La franja se superpone con otra ya cargada ({franja_texto(t.hora_desde, t.hora_hasta)})."
            )


# --- validación de datos de clientes ----------------------------------------
_RE_DNI = re.compile(r"\d{7,8}")
_RE_TEL = re.compile(r"[0-9+\-\s()]{6,20}")
_RE_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def validar_cliente(nombre: str, apellido: str, dni: str, telefono: str, email: str | None) -> dict:
    """Limpia y valida los datos de un cliente. Devuelve los valores normalizados."""
    nombre, apellido = (nombre or "").strip(), (apellido or "").strip()
    dni = (dni or "").strip().replace(".", "")
    telefono, email = (telefono or "").strip(), (email or "").strip()
    if not nombre:
        raise ErrorValidacion("El nombre es obligatorio.")
    if not apellido:
        raise ErrorValidacion("El apellido es obligatorio.")
    if len(nombre) > 50 or len(apellido) > 50:
        raise ErrorValidacion("Nombre y apellido admiten hasta 50 caracteres.")
    if not _RE_DNI.fullmatch(dni):
        raise ErrorValidacion("El DNI debe tener 7 u 8 números.")
    if not _RE_TEL.fullmatch(telefono):
        raise ErrorValidacion("El teléfono es obligatorio y solo admite números, espacios, + - ( ).")
    if email and (len(email) > 100 or not _RE_EMAIL.fullmatch(email)):
        raise ErrorValidacion("El email no tiene un formato válido.")
    return {"nombre": nombre.title(), "apellido": apellido.title(), "dni": dni,
            "telefono": telefono, "email": email or None}
