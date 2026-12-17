"""Contraseñas: se guardan con hash PBKDF2-HMAC-SHA256 y sal aleatoria.

Solo se usa la biblioteca estándar. Formato guardado:
    pbkdf2_sha256$<iteraciones>$<sal hex>$<hash hex>
"""
from __future__ import annotations

import hashlib
import hmac
import secrets

ITERACIONES = 200_000
ALGORITMO = "pbkdf2_sha256"


def hashear_password(password: str, iteraciones: int = ITERACIONES) -> str:
    sal = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(sal), iteraciones)
    return f"{ALGORITMO}${iteraciones}${sal}${h.hex()}"


def verificar_password(password: str, guardado: str) -> bool:
    try:
        algoritmo, iteraciones, sal, esperado = guardado.split("$")
        if algoritmo != ALGORITMO:
            return False
        h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(sal), int(iteraciones))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(h.hex(), esperado)
