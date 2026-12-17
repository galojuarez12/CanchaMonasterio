"""Conversión entre texto y valores (fechas, dinero, horas) con formato argentino."""
from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .errores import ErrorValidacion

DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def formatear_fecha(f: date) -> str:
    return f.strftime("%d/%m/%Y")


def formatear_fecha_hora(f: datetime) -> str:
    return f.strftime("%d/%m/%Y %H:%M")


def nombre_dia(f: date) -> str:
    return DIAS_SEMANA[f.weekday()]


def parsear_fecha(texto: str) -> date:
    """Acepta DD/MM/AAAA (también con - o .)."""
    t = (texto or "").strip().replace("-", "/").replace(".", "/")
    try:
        return datetime.strptime(t, "%d/%m/%Y").date()
    except ValueError:
        raise ErrorValidacion("Fecha inválida. Usá el formato DD/MM/AAAA (por ejemplo 25/12/2026).") from None


def hora_texto(hora: int) -> str:
    return f"{hora:02d}:00"


def franja_texto(desde: int, hasta: int) -> str:
    return f"{hora_texto(desde)} a {hora_texto(hasta)}"


def formatear_dinero(valor) -> str:
    """Decimal('1500.5') -> '$ 1.500,50'."""
    v = Decimal(valor).quantize(Decimal("0.01"))
    texto = f"{abs(v):,.2f}"                       # 1,500.50
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"$ {'-' if v < 0 else ''}{texto}"


def parsear_monto(texto: str) -> Decimal:
    """'1.500,50' / '1500,5' / '1500.50' / '$ 1500' -> Decimal con 2 decimales."""
    t = (texto or "").strip().replace("$", "").replace(" ", "")
    if not t:
        raise ErrorValidacion("Ingresá un monto.")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):    # 1.500 / 12.000.000 -> miles
        t = t.replace(".", "")
    try:
        valor = Decimal(t)
    except InvalidOperation:
        raise ErrorValidacion("Monto inválido. Ejemplo: 1500 o 1500,50.") from None
    if not valor.is_finite():
        raise ErrorValidacion("Monto inválido.")
    if valor != valor.quantize(Decimal("0.01")):
        raise ErrorValidacion("El monto admite como máximo 2 decimales.")
    return valor.quantize(Decimal("0.01"))


def formatear_porcentaje(valor: float) -> str:
    return f"{valor:.1f} %".replace(".", ",")
