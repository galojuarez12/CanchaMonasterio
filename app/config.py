"""Configuración: conexión a MySQL y datos del complejo.

Se lee de config.ini (copiar config.ini.example). Las variables de entorno
MONASTERIO_DB_HOST / _PORT / _USER / _PASSWORD / _NAME, si existen, tienen
prioridad; sirven sobre todo para las pruebas automáticas.
"""
from __future__ import annotations

import configparser
import os
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA_CONFIG = RAIZ / "config.ini"


@dataclass(frozen=True)
class ConfigBD:
    host: str = "localhost"
    puerto: int = 3306
    usuario: str = "root"
    password: str = ""
    base: str = "monasterio_futbol"


@dataclass(frozen=True)
class ConfigComplejo:
    nombre: str = "El Monasterio del Fútbol"
    hora_apertura: int = 14  # primer turno empieza a esta hora
    hora_cierre: int = 24    # el complejo cierra a esta hora (último turno: cierre-1)

    def __post_init__(self):
        if not (0 <= self.hora_apertura < self.hora_cierre <= 24):
            raise ValueError("Horario del complejo inválido: debe cumplirse 0 <= apertura < cierre <= 24")


def cargar_config(ruta: Path | str | None = None) -> tuple[ConfigBD, ConfigComplejo]:
    parser = configparser.ConfigParser()
    ruta = Path(ruta) if ruta else RUTA_CONFIG
    if ruta.exists():
        parser.read(ruta, encoding="utf-8")

    def leer(seccion, clave, defecto):
        return parser.get(seccion, clave, fallback=defecto)

    bd = ConfigBD(
        host=os.environ.get("MONASTERIO_DB_HOST", leer("mysql", "host", "localhost")),
        puerto=int(os.environ.get("MONASTERIO_DB_PORT", leer("mysql", "puerto", "3306"))),
        usuario=os.environ.get("MONASTERIO_DB_USER", leer("mysql", "usuario", "root")),
        password=os.environ.get("MONASTERIO_DB_PASSWORD", leer("mysql", "password", "")),
        base=os.environ.get("MONASTERIO_DB_NAME", leer("mysql", "base", "monasterio_futbol")),
    )
    complejo = ConfigComplejo(
        nombre=leer("complejo", "nombre", "El Monasterio del Fútbol"),
        hora_apertura=int(leer("complejo", "hora_apertura", "14")),
        hora_cierre=int(leer("complejo", "hora_cierre", "24")),
    )
    return bd, complejo
