"""Pruebas unitarias: reglas de negocio, formatos y seguridad. No necesitan MySQL."""
import unittest
from datetime import date, datetime, timedelta, time
from decimal import Decimal

from app import reglas
from app.config import ConfigComplejo
from app.db import dividir_script, hora_a_sql, sql_a_hora
from app.errores import ErrorReglaNegocio, ErrorValidacion
from app.formatos import (
    formatear_dinero, formatear_porcentaje, parsear_fecha, parsear_monto,
)
from app.modelos import Reserva, Tarifa
from app.seguridad import hashear_password, verificar_password

D = Decimal


class PruebasEstadoYPagos(unittest.TestCase):
    def test_sin_pagos_es_pendiente(self):
        self.assertEqual(reglas.calcular_estado(D("30000"), D("0")), "PENDIENTE")

    def test_pago_parcial_es_senada(self):
        self.assertEqual(reglas.calcular_estado(D("30000"), D("10000")), "SENADA")

    def test_pago_total_es_pagada(self):
        self.assertEqual(reglas.calcular_estado(D("30000"), D("30000")), "PAGADA")

    def test_cancelada_tiene_prioridad(self):
        self.assertEqual(reglas.calcular_estado(D("30000"), D("30000"), cancelada=True), "CANCELADA")

    def test_primer_pago_parcial_es_sena(self):
        self.assertEqual(reglas.tipo_de_pago(D("0"), D("10000"), D("30000")), "SENA")

    def test_segundo_pago_es_saldo(self):
        self.assertEqual(reglas.tipo_de_pago(D("10000"), D("20000"), D("30000")), "SALDO")

    def test_monto_cero_o_negativo_invalido(self):
        for m in (D("0"), D("-5")):
            with self.assertRaises(ErrorValidacion):
                reglas.validar_monto_pago(m, D("100"))

    def test_monto_mayor_al_saldo_invalido(self):
        with self.assertRaises(ErrorReglaNegocio):
            reglas.validar_monto_pago(D("100.01"), D("100"))

    def test_monto_igual_al_saldo_valido(self):
        reglas.validar_monto_pago(D("100"), D("100"))

    def test_saldo_de_reserva(self):
        r = Reserva(1, 1, 1, 1, date(2030, 1, 1), 20, D("42000"), pagado=D("12000"))
        self.assertEqual(r.saldo, D("30000"))
        self.assertEqual(r.hora_fin, 21)


class PruebasTurnos(unittest.TestCase):
    AHORA = datetime(2030, 6, 10, 15, 30)

    def test_horarios_del_dia(self):
        self.assertEqual(reglas.horarios_del_dia(14, 24), list(range(14, 24)))

    def test_turno_futuro_valido(self):
        reglas.validar_turno_reservable(date(2030, 6, 10), 20, self.AHORA, 14, 24)

    def test_turno_ya_comenzo(self):
        with self.assertRaises(ErrorReglaNegocio):
            reglas.validar_turno_reservable(date(2030, 6, 10), 15, self.AHORA, 14, 24)

    def test_turno_justo_en_este_momento_no_se_puede(self):
        with self.assertRaises(ErrorReglaNegocio):
            reglas.validar_turno_reservable(date(2030, 6, 10), 15, datetime(2030, 6, 10, 15, 0), 14, 24)

    def test_fecha_pasada(self):
        with self.assertRaises(ErrorReglaNegocio):
            reglas.validar_turno_reservable(date(2030, 6, 9), 20, self.AHORA, 14, 24)

    def test_fuera_de_horario(self):
        for hora in (13, 24, 3):
            with self.assertRaises(ErrorValidacion):
                reglas.validar_turno_reservable(date(2030, 6, 11), hora, self.AHORA, 14, 24)

    def test_config_complejo_invalida(self):
        for apertura, cierre in ((20, 20), (22, 10), (-1, 10), (10, 25)):
            with self.assertRaises(ValueError):
                ConfigComplejo(hora_apertura=apertura, hora_cierre=cierre)


class PruebasTarifas(unittest.TestCase):
    EXISTENTES = [Tarifa(1, 1, 14, 18, D("30000")), Tarifa(2, 1, 18, 24, D("42000"))]

    def test_franjas_contiguas_no_se_superponen(self):
        reglas.validar_franja(8, 14, D("20000"), self.EXISTENTES)

    def test_superposicion_parcial(self):
        with self.assertRaises(ErrorReglaNegocio):
            reglas.validar_franja(17, 19, D("1"), self.EXISTENTES)

    def test_superposicion_total(self):
        with self.assertRaises(ErrorReglaNegocio):
            reglas.validar_franja(15, 16, D("1"), self.EXISTENTES)

    def test_editar_la_misma_franja_es_valido(self):
        reglas.validar_franja(14, 17, D("31000"), self.EXISTENTES, excluir_id=1)

    def test_rangos_invalidos(self):
        for desde, hasta in ((18, 18), (20, 10), (-1, 5), (10, 25)):
            with self.assertRaises(ErrorValidacion):
                reglas.validar_franja(desde, hasta, D("100"), [])

    def test_precio_invalido(self):
        with self.assertRaises(ErrorValidacion):
            reglas.validar_franja(8, 10, D("0"), [])


class PruebasValidacionCliente(unittest.TestCase):
    def test_datos_validos_se_normalizan(self):
        d = reglas.validar_cliente("  martín ", "gómez", "30.123.456", "11 5555-0101", " a@b.com ")
        self.assertEqual(d["nombre"], "Martín")
        self.assertEqual(d["apellido"], "Gómez")
        self.assertEqual(d["dni"], "30123456")
        self.assertEqual(d["email"], "a@b.com")

    def test_email_vacio_es_none(self):
        self.assertIsNone(reglas.validar_cliente("A", "B", "1234567", "123456", "")["email"])

    def test_campos_invalidos(self):
        casos = [
            ("", "B", "1234567", "123456", None),
            ("A", "", "1234567", "123456", None),
            ("A", "B", "123", "123456", None),
            ("A", "B", "12345678901", "123456", None),
            ("A", "B", "abcdefgh", "123456", None),
            ("A", "B", "1234567", "", None),
            ("A", "B", "1234567", "abc", None),
            ("A", "B", "1234567", "123456", "sin-arroba"),
            ("A" * 51, "B", "1234567", "123456", None),
        ]
        for caso in casos:
            with self.subTest(caso=caso), self.assertRaises(ErrorValidacion):
                reglas.validar_cliente(*caso)


class PruebasFormatos(unittest.TestCase):
    def test_parsear_monto(self):
        casos = {"1500": "1500.00", "1500,5": "1500.50", "1.500,50": "1500.50", "1.500": "1500.00",
                 "$ 42.000": "42000.00", "1500.50": "1500.50", " 12.000.000 ": "12000000.00"}
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(parsear_monto(texto), D(esperado))

    def test_parsear_monto_invalido(self):
        for texto in ("", "abc", "12,345", "NaN", "Infinity", "1,5,5"):
            with self.subTest(texto=texto), self.assertRaises(ErrorValidacion):
                parsear_monto(texto)

    def test_formatear_dinero(self):
        self.assertEqual(formatear_dinero(D("1500.5")), "$ 1.500,50")
        self.assertEqual(formatear_dinero(0), "$ 0,00")
        self.assertEqual(formatear_dinero(D("1234567.89")), "$ 1.234.567,89")
        self.assertEqual(formatear_dinero(D("-50")), "$ -50,00")

    def test_parsear_fecha(self):
        self.assertEqual(parsear_fecha("25/12/2026"), date(2026, 12, 25))
        self.assertEqual(parsear_fecha(" 5-1-2027 "), date(2027, 1, 5))

    def test_parsear_fecha_invalida(self):
        for texto in ("", "31/02/2026", "2026-12-25", "hola"):
            with self.subTest(texto=texto), self.assertRaises(ErrorValidacion):
                parsear_fecha(texto)

    def test_porcentaje(self):
        self.assertEqual(formatear_porcentaje(45.0), "45,0 %")


class PruebasSeguridad(unittest.TestCase):
    def test_hash_y_verificacion(self):
        h = hashear_password("secreto123", iteraciones=1000)
        self.assertTrue(verificar_password("secreto123", h))
        self.assertFalse(verificar_password("otra", h))

    def test_no_guarda_texto_plano(self):
        self.assertNotIn("secreto123", hashear_password("secreto123", iteraciones=1000))

    def test_misma_clave_distinto_hash(self):
        self.assertNotEqual(hashear_password("x", 1000), hashear_password("x", 1000))

    def test_hash_corrupto_no_verifica(self):
        for basura in ("", "texto", "a$b$c$d", "pbkdf2_sha256$x$zz$yy"):
            self.assertFalse(verificar_password("x", basura))


class PruebasDb(unittest.TestCase):
    def test_conversion_de_horas(self):
        self.assertEqual(hora_a_sql(9), "09:00:00")
        self.assertEqual(hora_a_sql(24), "24:00:00")
        self.assertEqual(sql_a_hora(timedelta(hours=20)), 20)
        self.assertEqual(sql_a_hora(timedelta(hours=24)), 24)
        self.assertEqual(sql_a_hora(time(7, 0)), 7)
        self.assertEqual(sql_a_hora("18:00:00"), 18)

    def test_dividir_script(self):
        texto = "-- comentario\nCREATE TABLE a (x INT);\n\n-- otro\nINSERT INTO a VALUES (1);\n"
        self.assertEqual(dividir_script(texto), ["CREATE TABLE a (x INT)", "INSERT INTO a VALUES (1)"])


if __name__ == "__main__":
    unittest.main()
