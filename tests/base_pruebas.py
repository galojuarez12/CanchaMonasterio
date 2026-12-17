"""Soporte para las pruebas de integración: crea una base de pruebas aparte
(monasterio_test) con el mismo esquema, así nunca se tocan los datos reales.

Usa la conexión de config.ini / variables MONASTERIO_DB_*. Si no se puede
conectar a MySQL, las pruebas de integración se omiten (no fallan).
"""
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from app.config import cargar_config
from app.db import Base, ejecutar_script_sql
from app.errores import ErrorBD
from app.modelos import ROL_ADMIN, ROL_RECEPCION
from app.servicios import crear_servicios
from app.servicios.auth import ServicioAuth
from app.servicios.sesion import Sesion

SQL = Path(__file__).resolve().parent.parent / "sql"
BASE_PRUEBAS = "monasterio_test"


class Reloj:
    """Reloj controlable para probar fechas sin depender de la hora real."""

    def __init__(self, ahora: datetime):
        self.ahora = ahora

    def __call__(self) -> datetime:
        return self.ahora


class PruebaConBD(unittest.TestCase):
    AHORA = datetime(2030, 6, 10, 12, 0)   # lunes 10/06/2030, mediodía
    cfg = None
    db = None

    @classmethod
    def setUpClass(cls):
        bd, cls.complejo = cargar_config()
        cls.cfg = replace(bd, base=BASE_PRUEBAS)
        try:
            ejecutar_script_sql(cls.cfg, f"DROP DATABASE IF EXISTS {BASE_PRUEBAS}")
            for nombre in ("01_esquema.sql", "02_datos_demo.sql"):
                texto = (SQL / nombre).read_text(encoding="utf-8").replace("monasterio_futbol", BASE_PRUEBAS)
                ejecutar_script_sql(cls.cfg, texto)
            cls.db = Base(cls.cfg)
            cls.db.probar_conexion()
        except ErrorBD as e:
            raise unittest.SkipTest(f"No hay MySQL disponible para pruebas de integración: {e}")
        auth = ServicioAuth(cls.db)
        auth.asegurar_usuarios_iniciales()
        cls.sesion_admin = auth.iniciar_sesion("admin", "admin123")
        cls.sesion_recep = auth.iniciar_sesion("recepcion", "recepcion123")

    @classmethod
    def tearDownClass(cls):
        if cls.db:
            cls.db.cerrar()
            ejecutar_script_sql(cls.cfg, f"DROP DATABASE IF EXISTS {BASE_PRUEBAS}")

    def setUp(self):
        # Cada prueba parte de los datos demo originales (4 canchas, 6 clientes).
        for sql in ("DELETE FROM pagos", "DELETE FROM reservas",
                    "DELETE FROM tarifas WHERE id_cancha > 4", "DELETE FROM canchas WHERE id_cancha > 4",
                    "DELETE FROM clientes WHERE id_cliente > 6",
                    "UPDATE clientes SET activo = 1", "UPDATE canchas SET activa = 1"):
            self.db.modificar(sql)
        self.reloj = Reloj(self.AHORA)
        self.admin = crear_servicios(self.db, self.sesion_admin, self.complejo, self.reloj)
        self.recep = crear_servicios(self.db, self.sesion_recep, self.complejo, self.reloj)
        self.cancha1 = self.admin.canchas.listar(True)[0]      # 'Cancha 1 - Catedral'
        self.cliente = self.admin.clientes.buscar("Gómez")[0]
