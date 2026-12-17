"""Reportes: devuelven (encabezados, filas) listos para mostrar en una tabla o exportar a CSV."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import List, Tuple

from ..config import ConfigComplejo
from ..db import Base
from ..errores import ErrorValidacion
from ..formatos import (
    formatear_dinero, formatear_fecha, formatear_porcentaje, hora_texto, nombre_dia,
)
from ..modelos import NOMBRES_ESTADO, MEDIOS_PAGO
from ..reglas import horarios_del_dia
from ..repositorios.reportes import RepoReportes
from ..repositorios.reservas import RepoReservas
from .sesion import Sesion

Tabla = Tuple[List[str], List[List[str]]]
MAX_DIAS = 366


class ServicioReportes:
    def __init__(self, db: Base, sesion: Sesion, complejo: ConfigComplejo):
        self.repo = RepoReportes(db)
        self.repo_reservas = RepoReservas(db)
        self.sesion = sesion
        self.complejo = complejo

    @staticmethod
    def _dias(desde: date, hasta: date) -> int:
        if hasta < desde:
            raise ErrorValidacion("La fecha 'Hasta' no puede ser anterior a 'Desde'.")
        dias = (hasta - desde).days + 1
        if dias > MAX_DIAS:
            raise ErrorValidacion(f"El período no puede superar {MAX_DIAS} días.")
        return dias

    # Disponible para ambos roles
    def reservas_del_dia(self, fecha: date) -> Tabla:
        reservas = self.repo_reservas.listar_por_fecha(fecha)
        filas = [[hora_texto(r.hora_inicio), r.cancha_nombre, r.cliente_nombre, r.cliente_telefono,
                  NOMBRES_ESTADO[r.estado], formatear_dinero(r.precio_total), formatear_dinero(r.pagado),
                  formatear_dinero(r.saldo if r.estado != "CANCELADA" else 0)] for r in reservas]
        return (["Hora", "Cancha", "Cliente", "Teléfono", "Estado", "Total", "Pagado", "Saldo"], filas)

    # Solo administrador
    def ocupacion_por_cancha(self, desde: date, hasta: date) -> Tabla:
        self.sesion.requerir_admin()
        dias = self._dias(desde, hasta)
        por_dia = len(horarios_del_dia(self.complejo.hora_apertura, self.complejo.hora_cierre))
        disponibles = dias * por_dia
        filas = []
        for f in self.repo.reservas_por_cancha(desde, hasta):
            pct = f["reservados"] * 100 / disponibles if disponibles else 0
            filas.append([f["nombre"], str(f["reservados"]), str(disponibles), formatear_porcentaje(pct)])
        return (["Cancha", "Turnos reservados", "Turnos disponibles", "Ocupación"], filas)

    def ocupacion_por_franja(self, desde: date, hasta: date) -> Tabla:
        self.sesion.requerir_admin()
        dias = self._dias(desde, hasta)
        disponibles = dias * self.repo.contar_canchas_activas()
        por_hora = {int(f["hora"]): f["reservados"] for f in self.repo.reservas_por_hora(desde, hasta)}
        filas = []
        for h in horarios_del_dia(self.complejo.hora_apertura, self.complejo.hora_cierre):
            n = por_hora.get(h, 0)
            pct = n * 100 / disponibles if disponibles else 0
            filas.append([f"{hora_texto(h)} a {hora_texto(h + 1)}", str(n), str(disponibles), formatear_porcentaje(pct)])
        return (["Franja horaria", "Turnos reservados", "Turnos disponibles", "Ocupación"], filas)

    def ingresos_por_dia(self, desde: date, hasta: date) -> Tabla:
        self.sesion.requerir_admin()
        self._dias(desde, hasta)
        filas, total, cantidad = [], 0, 0
        for f in self.repo.ingresos_por_dia(desde, hasta):
            filas.append([f"{formatear_fecha(f['dia'])} ({nombre_dia(f['dia'])})", str(f["cantidad"]),
                          formatear_dinero(f["total"])])
            total += f["total"]
            cantidad += f["cantidad"]
        filas.append(["TOTAL DEL PERÍODO", str(cantidad), formatear_dinero(total)])
        for f in self.repo.ingresos_por_medio(desde, hasta):
            filas.append([f"   {MEDIOS_PAGO.get(f['medio'], f['medio'])}", str(f["cantidad"]),
                          formatear_dinero(f["total"])])
        return (["Día / medio de pago", "Cantidad de pagos", "Importe"], filas)

    @staticmethod
    def exportar_csv(ruta: str | Path, encabezados: list[str], filas: list[list[str]]) -> None:
        """CSV con ';' y UTF-8 con BOM: se abre bien en Excel en español."""
        with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
            escritor = csv.writer(archivo, delimiter=";")
            escritor.writerow(encabezados)
            escritor.writerows(filas)
