"""Servicios: reglas de negocio. Cada sesión de usuario obtiene su propio conjunto."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..config import ConfigComplejo
from ..db import Base
from .canchas import ServicioCanchas
from .clientes import ServicioClientes
from .reportes import ServicioReportes
from .reservas import ServicioReservas
from .sesion import Sesion


@dataclass
class Servicios:
    sesion: Sesion
    complejo: ConfigComplejo
    clientes: ServicioClientes
    canchas: ServicioCanchas
    reservas: ServicioReservas
    reportes: ServicioReportes


def crear_servicios(db: Base, sesion: Sesion, complejo: ConfigComplejo, reloj=datetime.now) -> Servicios:
    return Servicios(
        sesion=sesion,
        complejo=complejo,
        clientes=ServicioClientes(db),
        canchas=ServicioCanchas(db, sesion, reloj),
        reservas=ServicioReservas(db, sesion, complejo, reloj),
        reportes=ServicioReportes(db, sesion, complejo),
    )
