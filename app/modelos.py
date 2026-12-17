"""Clases de dominio. Las horas se manejan como enteros (14 = 14:00)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

# Valores permitidos (coinciden con los ENUM de MySQL)
ROL_ADMIN = "ADMIN"
ROL_RECEPCION = "RECEPCION"

ESTADO_PENDIENTE = "PENDIENTE"
ESTADO_SENADA = "SENADA"
ESTADO_PAGADA = "PAGADA"
ESTADO_CANCELADA = "CANCELADA"

PAGO_SENA = "SENA"
PAGO_SALDO = "SALDO"

MEDIOS_PAGO = {"EFECTIVO": "Efectivo", "TRANSFERENCIA": "Transferencia", "TARJETA": "Tarjeta"}
TIPOS_PISO = {"SINTETICO": "Sintético", "CEMENTO": "Cemento", "PARQUET": "Parquet"}
NOMBRES_ESTADO = {
    ESTADO_PENDIENTE: "Pendiente de pago",
    ESTADO_SENADA: "Señada",
    ESTADO_PAGADA: "Pagada",
    ESTADO_CANCELADA: "Cancelada",
}


@dataclass
class Usuario:
    id_usuario: int
    nombre_usuario: str
    nombre_completo: str
    rol: str
    activo: bool = True

    @property
    def es_admin(self) -> bool:
        return self.rol == ROL_ADMIN


@dataclass
class Cliente:
    id_cliente: int | None
    nombre: str
    apellido: str
    dni: str
    telefono: str
    email: str | None = None
    activo: bool = True

    @property
    def nombre_completo(self) -> str:
        return f"{self.apellido}, {self.nombre}"


@dataclass
class Cancha:
    id_cancha: int | None
    nombre: str
    tipo_piso: str = "SINTETICO"
    techada: bool = False
    activa: bool = True

    @property
    def descripcion(self) -> str:
        techo = "techada" if self.techada else "descubierta"
        return f"{TIPOS_PISO.get(self.tipo_piso, self.tipo_piso)}, {techo}"


@dataclass
class Tarifa:
    id_tarifa: int | None
    id_cancha: int
    hora_desde: int
    hora_hasta: int  # exclusiva
    precio: Decimal


@dataclass
class Reserva:
    id_reserva: int | None
    id_cancha: int
    id_cliente: int
    id_usuario: int
    fecha: date
    hora_inicio: int
    precio_total: Decimal
    estado: str = ESTADO_PENDIENTE
    observaciones: str | None = None
    pagado: Decimal = Decimal("0")
    cancha_nombre: str = ""
    cliente_nombre: str = ""
    cliente_telefono: str = ""

    @property
    def hora_fin(self) -> int:
        return self.hora_inicio + 1

    @property
    def saldo(self) -> Decimal:
        return self.precio_total - self.pagado


@dataclass
class Pago:
    id_pago: int | None
    id_reserva: int
    id_usuario: int
    monto: Decimal
    tipo: str
    medio: str
    fecha_pago: datetime
