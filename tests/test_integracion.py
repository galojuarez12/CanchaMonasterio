"""Pruebas de integración: servicios + repositorios + MySQL reales."""
import threading
import unittest
from datetime import date
from decimal import Decimal

from app.db import Base
from app.errores import (
    ErrorAutenticacion, ErrorBD, ErrorPermiso, ErrorReglaNegocio, ErrorValidacion,
)
from app.modelos import Reserva
from app.servicios import crear_servicios
from app.servicios.auth import ServicioAuth
from tests.base_pruebas import PruebaConBD

D = Decimal
MANIANA = date(2030, 6, 11)   # el reloj de las pruebas marca el 10/06/2030 12:00


class PruebasReservas(PruebaConBD):
    def reservar(self, hora=20, sena=D("0"), medio=None, cancha=None, fecha=MANIANA, svc=None):
        svc = svc or self.recep
        return svc.reservas.crear((cancha or self.cancha1).id_cancha, self.cliente.id_cliente,
                                  fecha, hora, sena, medio)

    # --- alta ---
    def test_reserva_sin_sena_queda_pendiente_con_precio_de_la_franja(self):
        r = self.recep.reservas.obtener(self.reservar(hora=20))     # nocturna, techada
        self.assertEqual(r.estado, "PENDIENTE")
        self.assertEqual(r.precio_total, D("42000.00"))
        self.assertEqual(r.pagado, 0)
        self.assertEqual(r.hora_fin, 21)

    def test_precio_diurno(self):
        self.assertEqual(self.recep.reservas.obtener(self.reservar(hora=15)).precio_total, D("30000.00"))

    def test_reserva_con_sena_parcial_queda_senada(self):
        r = self.recep.reservas.obtener(self.reservar(sena=D("10000"), medio="EFECTIVO"))
        self.assertEqual(r.estado, "SENADA")
        self.assertEqual(r.pagado, D("10000.00"))
        pagos = self.recep.reservas.pagos_de(r.id_reserva)
        self.assertEqual([(p.tipo, p.monto) for p in pagos], [("SENA", D("10000.00"))])

    def test_reserva_pagada_por_adelantado(self):
        r = self.recep.reservas.obtener(self.reservar(sena=D("42000"), medio="TARJETA"))
        self.assertEqual(r.estado, "PAGADA")

    def test_sena_mayor_al_precio_rechazada(self):
        with self.assertRaises(ErrorReglaNegocio):
            self.reservar(sena=D("42000.01"), medio="EFECTIVO")
        self.assertEqual(self.recep.reservas.reservas_del_dia(MANIANA), [])

    def test_sena_sin_medio_de_pago_rechazada(self):
        with self.assertRaises(ErrorValidacion):
            self.reservar(sena=D("1000"), medio=None)

    def test_turno_ocupado_rechazado(self):
        self.reservar(hora=20)
        with self.assertRaisesRegex(ErrorReglaNegocio, "ya está reservado"):
            self.reservar(hora=20)

    def test_mismo_horario_en_otra_cancha_o_otro_dia_es_posible(self):
        self.reservar(hora=20)
        otra = self.recep.canchas.listar(True)[1]
        self.reservar(hora=20, cancha=otra)
        self.reservar(hora=20, fecha=date(2030, 6, 12))
        self.assertEqual(len(self.recep.reservas.reservas_del_dia(MANIANA)), 2)

    def test_turno_cancelado_puede_volver_a_reservarse(self):
        id1 = self.reservar(hora=20)
        self.recep.reservas.cancelar(id1)
        id2 = self.reservar(hora=20)
        self.assertNotEqual(id1, id2)

    def test_la_base_impide_la_doble_reserva_aunque_falle_la_verificacion(self):
        """Garantía final: la clave única de MySQL, sin pasar por la validación del servicio."""
        self.reservar(hora=21)
        duplicada = Reserva(None, self.cancha1.id_cancha, self.cliente.id_cliente,
                            self.sesion_recep.usuario.id_usuario, MANIANA, 21, D("42000"))
        with self.assertRaises(ErrorBD) as ctx:
            self.recep.reservas.repo.crear(duplicada)
        self.assertEqual(ctx.exception.codigo, 1062)

    def test_dos_recepcionistas_reservando_a_la_vez_solo_uno_gana(self):
        resultados, barrera = [], threading.Barrier(2)

        def intentar():
            db = Base(self.cfg)          # cada hilo, su propia conexión
            try:
                svc = crear_servicios(db, self.sesion_recep, self.complejo, self.reloj)
                barrera.wait()
                svc.reservas.crear(self.cancha1.id_cancha, self.cliente.id_cliente, MANIANA, 22)
                resultados.append("ok")
            except ErrorReglaNegocio:
                resultados.append("ocupado")
            except ErrorBD as e:          # deadlock detectado por InnoDB: tampoco se duplicó
                resultados.append(f"bd{e.codigo}")
            finally:
                db.cerrar()

        hilos = [threading.Thread(target=intentar) for _ in range(2)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(resultados.count("ok"), 1, resultados)
        self.assertEqual(len(self.recep.reservas.reservas_del_dia(MANIANA)), 1)

    # --- validaciones de turno ---
    def test_fuera_del_horario_del_complejo(self):
        for hora in (10, 13, 24):
            with self.assertRaises(ErrorValidacion):
                self.reservar(hora=hora)

    def test_turno_pasado_rechazado(self):
        with self.assertRaises(ErrorReglaNegocio):
            self.reservar(hora=20, fecha=date(2030, 6, 9))     # ayer
        self.reservar(hora=15, fecha=date(2030, 6, 10))        # hoy a las 15 (son las 12): válido

    def test_turno_de_hoy_ya_comenzado_rechazado(self):
        self.reloj.ahora = self.reloj.ahora.replace(hour=16, minute=30)
        with self.assertRaises(ErrorReglaNegocio):
            self.reservar(hora=16, fecha=date(2030, 6, 10))
        self.reservar(hora=17, fecha=date(2030, 6, 10))        # el siguiente sí

    def test_cancha_dada_de_baja_rechazada(self):
        nueva = self.admin.canchas.crear("Cancha Temporal", "SINTETICO", False)
        self.admin.canchas.guardar_tarifa(nueva.id_cancha, 14, 24, D("20000"))
        self.admin.canchas.dar_de_baja(nueva.id_cancha)
        with self.assertRaises(ErrorReglaNegocio):
            self.reservar(cancha=nueva)

    def test_cancha_sin_tarifa_para_ese_horario(self):
        nueva = self.admin.canchas.crear("Cancha Sin Tarifa", "CEMENTO", False)
        with self.assertRaisesRegex(ErrorReglaNegocio, "tarifa"):
            self.reservar(cancha=nueva)

    def test_cliente_dado_de_baja_rechazado(self):
        c = self.admin.clientes.crear("Baja", "Prueba", "20111222", "1155550000")
        self.admin.clientes.dar_de_baja(c.id_cliente)
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.reservas.crear(self.cancha1.id_cancha, c.id_cliente, MANIANA, 20)

    # --- atomicidad ---
    def test_si_falla_el_pago_no_queda_la_reserva(self):
        def explotar(_):
            raise ErrorBD("falla simulada")
        self.recep.reservas.repo_pagos.crear = explotar
        with self.assertRaises(ErrorBD):
            self.reservar(sena=D("1000"), medio="EFECTIVO")
        self.assertEqual(self.recep.reservas.reservas_del_dia(MANIANA), [])

    # --- pagos ---
    def test_flujo_completo_de_pagos(self):
        rid = self.reservar(hora=20, sena=D("10000"), medio="EFECTIVO")
        self.recep.reservas.registrar_pago(rid, D("12000"), "TRANSFERENCIA")
        self.assertEqual(self.recep.reservas.obtener(rid).estado, "SENADA")
        self.recep.reservas.registrar_pago(rid, D("20000"), "EFECTIVO")
        r = self.recep.reservas.obtener(rid)
        self.assertEqual((r.estado, r.pagado, r.saldo), ("PAGADA", D("42000.00"), D("0.00")))
        self.assertEqual([p.tipo for p in self.recep.reservas.pagos_de(rid)], ["SENA", "SALDO", "SALDO"])

    def test_pago_mayor_al_saldo_rechazado_y_no_se_registra(self):
        rid = self.reservar(hora=20, sena=D("40000"), medio="EFECTIVO")
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.reservas.registrar_pago(rid, D("2000.01"), "EFECTIVO")
        self.assertEqual(self.recep.reservas.obtener(rid).pagado, D("40000.00"))

    def test_pago_en_reserva_pagada_o_cancelada_rechazado(self):
        rid = self.reservar(hora=20, sena=D("42000"), medio="EFECTIVO")
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.reservas.registrar_pago(rid, D("1"), "EFECTIVO")
        rid2 = self.reservar(hora=21)
        self.recep.reservas.cancelar(rid2)
        with self.assertRaisesRegex(ErrorReglaNegocio, "cancelada"):
            self.recep.reservas.registrar_pago(rid2, D("1"), "EFECTIVO")

    # --- cancelación ---
    def test_cancelar_conserva_lo_pagado_y_libera_el_turno(self):
        rid = self.reservar(hora=20, sena=D("10000"), medio="EFECTIVO")
        self.assertEqual(self.recep.reservas.cancelar(rid), D("10000.00"))
        self.assertEqual(self.recep.reservas.obtener(rid).estado, "CANCELADA")
        self.assertEqual(self.recep.reservas.obtener(rid).pagado, D("10000.00"))
        self.assertNotIn((self.cancha1.id_cancha, 20), self.recep.reservas.grilla(MANIANA).reservas)

    def test_no_se_cancela_dos_veces(self):
        rid = self.reservar()
        self.recep.reservas.cancelar(rid)
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.reservas.cancelar(rid)

    def test_no_se_cancela_un_turno_ya_comenzado(self):
        rid = self.reservar(hora=20)
        self.reloj.ahora = self.reloj.ahora.replace(day=11, hour=20, minute=5)
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.reservas.cancelar(rid)

    # --- modificación ---
    def test_modificar_a_turno_libre_recalcula_precio_y_estado(self):
        rid = self.reservar(hora=15, sena=D("30000"), medio="EFECTIVO")       # 30.000 diurno: PAGADA
        self.assertEqual(self.recep.reservas.obtener(rid).estado, "PAGADA")
        self.recep.reservas.modificar(rid, self.cancha1.id_cancha, MANIANA, 20, "Cambio de horario")
        r = self.recep.reservas.obtener(rid)
        self.assertEqual((r.hora_inicio, r.precio_total, r.estado), (20, D("42000.00"), "SENADA"))
        self.assertEqual(r.observaciones, "Cambio de horario")

    def test_modificar_a_turno_ocupado_rechazado_y_no_cambia_nada(self):
        self.reservar(hora=21)
        rid = self.reservar(hora=20)
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.reservas.modificar(rid, self.cancha1.id_cancha, MANIANA, 21)
        self.assertEqual(self.recep.reservas.obtener(rid).hora_inicio, 20)

    def test_modificar_dejando_el_mismo_turno_solo_cambia_observaciones(self):
        rid = self.reservar(hora=20)
        self.recep.reservas.modificar(rid, self.cancha1.id_cancha, MANIANA, 20, "Trae pelota")
        self.assertEqual(self.recep.reservas.obtener(rid).observaciones, "Trae pelota")

    def test_no_se_modifica_si_lo_pagado_supera_el_nuevo_precio(self):
        rid = self.reservar(hora=20, sena=D("40000"), medio="EFECTIVO")       # pagado 40.000
        with self.assertRaisesRegex(ErrorReglaNegocio, "más que el precio"):
            self.recep.reservas.modificar(rid, self.cancha1.id_cancha, MANIANA, 15)  # 30.000

    def test_no_se_modifica_una_cancelada(self):
        rid = self.reservar()
        self.recep.reservas.cancelar(rid)
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.reservas.modificar(rid, self.cancha1.id_cancha, MANIANA, 21)

    def test_observaciones_demasiado_largas(self):
        with self.assertRaises(ErrorValidacion):
            self.recep.reservas.crear(self.cancha1.id_cancha, self.cliente.id_cliente, MANIANA, 20,
                                      observaciones="x" * 201)

    # --- grilla ---
    def test_grilla_marca_solo_reservas_vigentes(self):
        self.reservar(hora=20)
        rid = self.reservar(hora=21)
        self.recep.reservas.cancelar(rid)
        g = self.recep.reservas.grilla(MANIANA)
        self.assertEqual(g.horarios, list(range(14, 24)))
        self.assertEqual(len(g.canchas), 4)
        self.assertEqual(list(g.reservas), [(self.cancha1.id_cancha, 20)])


class PruebasClientes(PruebaConBD):
    def test_crear_y_buscar(self):
        c = self.recep.clientes.crear("ana", "lópez", "40.111.222", "11 5555 9999", "ana@mail.com")
        self.assertEqual((c.nombre, c.apellido, c.dni), ("Ana", "López", "40111222"))
        self.assertEqual([x.dni for x in self.recep.clientes.buscar("lópez")], ["40111222"])
        self.assertEqual(len(self.recep.clientes.buscar("40111")), 1)
        self.assertEqual(len(self.recep.clientes.buscar("5555 9999")), 1)

    def test_dni_duplicado(self):
        with self.assertRaisesRegex(ErrorReglaNegocio, "DNI"):
            self.recep.clientes.crear("Otro", "Gómez", "30123456", "1155551111")

    def test_actualizar_y_dni_duplicado_con_otro(self):
        c = self.recep.clientes.crear("Ana", "López", "40111222", "1155559999")
        self.recep.clientes.actualizar(c.id_cliente, "Ana", "López Díaz", "40111222", "1155559999")
        self.assertEqual(self.recep.clientes.obtener(c.id_cliente).apellido, "López Díaz")
        with self.assertRaises(ErrorReglaNegocio):
            self.recep.clientes.actualizar(c.id_cliente, "Ana", "López", "30123456", "1155559999")

    def test_baja_logica_conserva_historial(self):
        cli = self.recep.clientes.buscar("Gómez")[0]
        rid = self.recep.reservas.crear(1, cli.id_cliente, MANIANA, 20)
        self.recep.clientes.dar_de_baja(cli.id_cliente)
        self.assertEqual(self.recep.clientes.buscar("Gómez"), [])
        self.assertEqual(len(self.recep.clientes.buscar("Gómez", incluir_inactivos=True)), 1)
        self.assertEqual([r.id_reserva for r in self.recep.clientes.historial(cli.id_cliente)], [rid])

    def test_inyeccion_sql_en_busqueda_no_rompe_ni_filtra(self):
        self.assertEqual(self.recep.clientes.buscar("' OR '1'='1"), [])
        self.assertEqual(len(self.recep.clientes.buscar("")), 6)     # la tabla sigue intacta


class PruebasCanchas(PruebaConBD):
    def test_recepcionista_no_puede_modificar_canchas_ni_tarifas(self):
        with self.assertRaises(ErrorPermiso):
            self.recep.canchas.crear("X", "SINTETICO", False)
        with self.assertRaises(ErrorPermiso):
            self.recep.canchas.guardar_tarifa(1, 8, 10, D("100"))
        with self.assertRaises(ErrorPermiso):
            self.recep.canchas.dar_de_baja(1)

    def test_admin_crea_cancha_y_tarifas(self):
        c = self.admin.canchas.crear("Cancha 5", "PARQUET", True)
        self.admin.canchas.guardar_tarifa(c.id_cancha, 14, 18, D("25000"))
        tid = self.admin.canchas.guardar_tarifa(c.id_cancha, 18, 24, D("35000"))
        self.assertEqual([(t.hora_desde, t.hora_hasta, t.precio) for t in self.admin.canchas.tarifas(c.id_cancha)],
                         [(14, 18, D("25000.00")), (18, 24, D("35000.00"))])
        self.admin.canchas.guardar_tarifa(c.id_cancha, 18, 24, D("36000"), id_tarifa=tid)
        self.assertEqual(self.admin.canchas.precio_para(c.id_cancha, 23), D("36000.00"))
        self.assertIsNone(self.admin.canchas.precio_para(c.id_cancha, 10))
        self.admin.canchas.eliminar_tarifa(tid)
        self.assertIsNone(self.admin.canchas.precio_para(c.id_cancha, 23))

    def test_franja_superpuesta_rechazada(self):
        c = self.admin.canchas.listar(True)[0]
        with self.assertRaises(ErrorReglaNegocio):
            self.admin.canchas.guardar_tarifa(c.id_cancha, 17, 19, D("1000"))

    def test_nombre_de_cancha_duplicado(self):
        with self.assertRaises(ErrorReglaNegocio):
            self.admin.canchas.crear("Cancha 1 - Catedral", "SINTETICO", False)

    def test_no_se_da_de_baja_una_cancha_con_reservas_futuras(self):
        c = self.admin.canchas.listar(True)[0]
        self.admin.reservas.crear(c.id_cancha, self.admin.clientes.buscar("Gómez")[0].id_cliente, MANIANA, 20)
        with self.assertRaisesRegex(ErrorReglaNegocio, "reserva"):
            self.admin.canchas.dar_de_baja(c.id_cancha)


class PruebasAutenticacion(PruebaConBD):
    def setUp(self):
        super().setUp()
        self.auth = ServicioAuth(self.db)

    def test_login_correcto_y_roles(self):
        self.assertTrue(self.auth.iniciar_sesion("admin", "admin123").usuario.es_admin)
        self.assertFalse(self.auth.iniciar_sesion("recepcion", "recepcion123").usuario.es_admin)

    def test_login_incorrecto_mismo_mensaje_para_usuario_o_clave(self):
        with self.assertRaises(ErrorAutenticacion) as a:
            self.auth.iniciar_sesion("admin", "mala")
        with self.assertRaises(ErrorAutenticacion) as b:
            self.auth.iniciar_sesion("noexiste", "admin123")
        self.assertEqual(str(a.exception), str(b.exception))

    def test_campos_vacios(self):
        with self.assertRaises(ErrorValidacion):
            self.auth.iniciar_sesion("", "")

    def test_password_guardada_con_hash(self):
        guardado = self.db.consultar("SELECT password_hash FROM usuarios WHERE nombre_usuario='admin'")[0]
        self.assertNotIn("admin123", guardado["password_hash"])
        self.assertTrue(guardado["password_hash"].startswith("pbkdf2_sha256$"))

    def test_usuarios_iniciales_solo_se_crean_una_vez(self):
        self.assertFalse(self.auth.asegurar_usuarios_iniciales())

    def test_cambiar_password_propia_exige_la_actual(self):
        sesion = self.auth.iniciar_sesion("recepcion", "recepcion123")
        with self.assertRaisesRegex(ErrorAutenticacion, "actual"):
            self.auth.cambiar_password_propia(sesion, "equivocada", "nueva-clave")
        with self.assertRaises(ErrorValidacion):
            self.auth.cambiar_password_propia(sesion, "recepcion123", "corta")
        self.auth.cambiar_password_propia(sesion, "recepcion123", "nueva-clave")
        self.auth.iniciar_sesion("recepcion", "nueva-clave")
        self.auth.cambiar_password("recepcion", "recepcion123")

    def test_cambiar_password(self):
        self.auth.cambiar_password("recepcion", "nueva-clave")
        self.auth.iniciar_sesion("recepcion", "nueva-clave")
        with self.assertRaises(ErrorAutenticacion):
            self.auth.iniciar_sesion("recepcion", "recepcion123")
        self.auth.cambiar_password("recepcion", "recepcion123")


class PruebasReportes(PruebaConBD):
    def setUp(self):
        super().setUp()
        cli = self.admin.clientes.buscar("Gómez")[0].id_cliente
        c1, c2 = self.admin.canchas.listar(True)[:2]
        self.r1 = self.admin.reservas.crear(c1.id_cancha, cli, MANIANA, 20, D("10000"), "EFECTIVO")
        self.admin.reservas.crear(c1.id_cancha, cli, MANIANA, 21, D("42000"), "TARJETA")
        self.admin.reservas.crear(c2.id_cancha, cli, MANIANA, 15)
        cancelada = self.admin.reservas.crear(c2.id_cancha, cli, MANIANA, 16)
        self.admin.reservas.cancelar(cancelada)

    def test_reservas_del_dia(self):
        enc, filas = self.recep.reportes.reservas_del_dia(MANIANA)
        self.assertEqual(len(filas), 4)
        self.assertEqual(filas[0][:2], ["15:00", "Cancha 2 - Claustro"])
        self.assertEqual(enc[0], "Hora")

    def test_ocupacion_por_cancha_no_cuenta_canceladas(self):
        _, filas = self.admin.reportes.ocupacion_por_cancha(MANIANA, MANIANA)
        por_cancha = {f[0]: f[1] for f in filas}
        self.assertEqual(por_cancha["Cancha 1 - Catedral"], "2")
        self.assertEqual(por_cancha["Cancha 2 - Claustro"], "1")
        self.assertEqual(por_cancha["Cancha 3 - Huerto"], "0")
        self.assertEqual(filas[0][2:], ["10", "20,0 %"])           # 10 turnos por día, 2 reservados

    def test_ocupacion_por_franja(self):
        _, filas = self.admin.reportes.ocupacion_por_franja(MANIANA, MANIANA)
        self.assertEqual(len(filas), 10)
        por_franja = {f[0]: f[1] for f in filas}
        self.assertEqual((por_franja["20:00 a 21:00"], por_franja["16:00 a 17:00"]), ("1", "0"))

    def test_ingresos_por_dia_y_medio(self):
        _, filas = self.admin.reportes.ingresos_por_dia(date(2030, 6, 1), date(2030, 6, 30))
        self.assertEqual(filas[0][1:], ["2", "$ 52.000,00"])
        self.assertEqual(filas[1][0], "TOTAL DEL PERÍODO")
        medios = {f[0].strip(): f[2] for f in filas[2:]}
        self.assertEqual(medios, {"Efectivo": "$ 10.000,00", "Tarjeta": "$ 42.000,00"})

    def test_reportes_de_gestion_solo_admin(self):
        for metodo in ("ocupacion_por_cancha", "ocupacion_por_franja", "ingresos_por_dia"):
            with self.assertRaises(ErrorPermiso):
                getattr(self.recep.reportes, metodo)(MANIANA, MANIANA)

    def test_rango_de_fechas_invalido(self):
        with self.assertRaises(ErrorValidacion):
            self.admin.reportes.ingresos_por_dia(date(2030, 6, 30), date(2030, 6, 1))
        with self.assertRaises(ErrorValidacion):
            self.admin.reportes.ingresos_por_dia(date(2029, 1, 1), date(2030, 12, 31))

    def test_exportar_csv(self):
        import tempfile, os
        enc, filas = self.recep.reportes.reservas_del_dia(MANIANA)
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "r.csv")
            self.recep.reportes.exportar_csv(ruta, enc, filas)
            with open(ruta, encoding="utf-8-sig") as f:
                contenido = f.read().splitlines()
        self.assertEqual(contenido[0], "Hora;Cancha;Cliente;Teléfono;Estado;Total;Pagado;Saldo")
        self.assertEqual(len(contenido), 5)


if __name__ == "__main__":
    unittest.main()
