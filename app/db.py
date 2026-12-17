"""Acceso a MySQL: una conexión, consultas parametrizadas y transacciones.

Todas las consultas del sistema usan parámetros (%s), nunca se arma SQL
concatenando texto del usuario, para evitar inyección SQL.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import time, timedelta

import mysql.connector

from .config import ConfigBD
from .errores import ErrorBD


def hora_a_sql(hora: int) -> str:
    """14 -> '14:00:00' (24 -> '24:00:00', válido en TIME de MySQL)."""
    return f"{hora:02d}:00:00"


def sql_a_hora(valor) -> int:
    """Convierte un TIME de MySQL (timedelta / time / str) a hora entera."""
    if isinstance(valor, timedelta):
        return int(valor.total_seconds() // 3600)
    if isinstance(valor, time):
        return valor.hour
    return int(str(valor).split(":")[0])


def dividir_script(texto: str) -> list[str]:
    """Separa un script .sql en sentencias (sin DELIMITER ni procedimientos)."""
    sin_comentarios = "\n".join(
        linea for linea in texto.splitlines() if not linea.strip().startswith("--")
    )
    return [s.strip() for s in sin_comentarios.split(";") if s.strip()]


def _traducir(error: mysql.connector.Error, contexto: str = "") -> ErrorBD:
    codigo = getattr(error, "errno", None)
    if codigo in (2003, 2002, 2006, 2013):
        msg = "No se pudo conectar con el servidor MySQL. Verificá que esté iniciado y los datos de config.ini."
    elif codigo == 1045:
        msg = "MySQL rechazó el usuario o la contraseña de config.ini."
    elif codigo == 1049:
        msg = "La base de datos no existe. Ejecutá primero los scripts de la carpeta sql/ (o scripts/crear_base.py)."
    elif codigo == 1062:
        msg = "Ya existe un registro con esos datos."
    elif codigo == 1451:
        msg = "No se puede eliminar: hay otros registros que dependen de este."
    else:
        msg = f"Error de base de datos: {error.msg if hasattr(error, 'msg') else error}"
    return ErrorBD(msg + (f" ({contexto})" if contexto else ""), codigo)


class Base:
    """Envoltorio de la conexión MySQL."""

    def __init__(self, cfg: ConfigBD):
        self.cfg = cfg
        self._con = None
        self._cur_tx = None  # cursor de la transacción en curso, si hay

    # --- conexión -----------------------------------------------------------
    def _conexion(self):
        if self._con is None or not self._con.is_connected():
            try:
                self._con = mysql.connector.connect(
                    host=self.cfg.host,
                    port=self.cfg.puerto,
                    user=self.cfg.usuario,
                    password=self.cfg.password,
                    database=self.cfg.base,
                    charset="utf8mb4",
                    autocommit=True,
                    connection_timeout=5,
                )
            except mysql.connector.Error as e:
                raise _traducir(e) from e
        return self._con

    def probar_conexion(self) -> None:
        self._conexion()

    def cerrar(self) -> None:
        if self._con is not None and self._con.is_connected():
            self._con.close()
        self._con = None

    # --- consultas ----------------------------------------------------------
    def _correr(self, sql: str, params, modo: str):
        propio = self._cur_tx is None
        try:
            cur = self._cur_tx or self._conexion().cursor(dictionary=True)
            try:
                cur.execute(sql, params)
                if modo == "filas":
                    return cur.fetchall()
                if modo == "id":
                    return cur.lastrowid
                return cur.rowcount
            finally:
                if propio:
                    cur.close()
        except mysql.connector.Error as e:
            raise _traducir(e) from e

    def consultar(self, sql: str, params=()) -> list[dict]:
        """SELECT: devuelve una lista de diccionarios."""
        return self._correr(sql, params, "filas")

    def insertar(self, sql: str, params=()) -> int:
        """INSERT: devuelve el id autogenerado."""
        return self._correr(sql, params, "id")

    def modificar(self, sql: str, params=()) -> int:
        """UPDATE / DELETE: devuelve la cantidad de filas afectadas."""
        return self._correr(sql, params, "filas_afectadas")

    @contextmanager
    def transaccion(self):
        """Agrupa varias operaciones: todas se confirman o ninguna.

        Si ya hay una transacción abierta, se une a ella.
        """
        if self._cur_tx is not None:
            yield self._cur_tx
            return
        try:
            con = self._conexion()
            con.start_transaction()
            self._cur_tx = con.cursor(dictionary=True)
        except mysql.connector.Error as e:
            raise _traducir(e) from e
        try:
            yield self._cur_tx
            con.commit()
        except BaseException:
            try:
                con.rollback()
            except mysql.connector.Error:
                pass
            raise
        finally:
            self._cur_tx.close()
            self._cur_tx = None


def ejecutar_script_sql(cfg: ConfigBD, texto: str) -> None:
    """Corre un script completo (conexión sin base elegida: el script hace USE)."""
    try:
        con = mysql.connector.connect(
            host=cfg.host, port=cfg.puerto, user=cfg.usuario,
            password=cfg.password, charset="utf8mb4", autocommit=True,
            connection_timeout=5,
        )
    except mysql.connector.Error as e:
        raise _traducir(e) from e
    try:
        cur = con.cursor()
        for sentencia in dividir_script(texto):
            cur.execute(sentencia)
            if cur.with_rows:
                cur.fetchall()
        cur.close()
    except mysql.connector.Error as e:
        raise _traducir(e, contexto=sentencia[:60]) from e
    finally:
        con.close()
