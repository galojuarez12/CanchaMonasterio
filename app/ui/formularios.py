"""Formularios concretos (cada uno arma sus campos y llama al servicio correspondiente)."""
from __future__ import annotations

from ..formatos import formatear_fecha, formatear_dinero, hora_texto, parsear_fecha, parsear_monto
from ..modelos import MEDIOS_PAGO, TIPOS_PISO, Cancha, Cliente, Reserva, Tarifa
from ..servicios import Servicios
from .dialogos import Campo, DialogoFormulario

MEDIOS = list(MEDIOS_PAGO.items())
PISOS = list(TIPOS_PISO.items())


def formulario_cliente(padre, svc: Servicios, cliente: Cliente | None = None) -> Cliente | None:
    """Alta (cliente=None) o edición. Devuelve el cliente guardado, o None si se canceló."""
    guardado: dict = {}

    def guardar(v: dict) -> None:
        if cliente is None:
            guardado["c"] = svc.clientes.crear(v["nombre"], v["apellido"], v["dni"], v["telefono"], v["email"])
        else:
            guardado["c"] = svc.clientes.actualizar(cliente.id_cliente, v["nombre"], v["apellido"], v["dni"],
                                                    v["telefono"], v["email"], v.get("activo", True))

    c = cliente
    campos = [
        Campo("nombre", "Nombre *", valor=c and c.nombre),
        Campo("apellido", "Apellido *", valor=c and c.apellido),
        Campo("dni", "DNI *", valor=c and c.dni),
        Campo("telefono", "Teléfono *", valor=c and c.telefono),
        Campo("email", "Email", valor=c and c.email),
    ]
    if c is not None:
        campos.append(Campo("activo", "Cliente activo", "check", valor=c.activo))
    dlg = DialogoFormulario(padre, "Nuevo cliente" if c is None else "Editar cliente", campos, guardar)
    return guardado.get("c") if dlg.mostrar() else None


def formulario_cancha(padre, svc: Servicios, cancha: Cancha | None = None) -> bool:
    def guardar(v: dict) -> None:
        if cancha is None:
            svc.canchas.crear(v["nombre"], v["tipo_piso"], v["techada"])
        else:
            svc.canchas.actualizar(cancha.id_cancha, v["nombre"], v["tipo_piso"], v["techada"], v["activa"])

    c = cancha
    campos = [
        Campo("nombre", "Nombre *", valor=c and c.nombre),
        Campo("tipo_piso", "Tipo de piso", "combo", valor=(c.tipo_piso if c else "SINTETICO"), opciones=PISOS),
        Campo("techada", "Techada", "check", valor=c and c.techada),
    ]
    if c is not None:
        campos.append(Campo("activa", "Cancha activa", "check", valor=c.activa))
    return DialogoFormulario(padre, "Nueva cancha" if c is None else "Editar cancha", campos, guardar).mostrar()


def formulario_tarifa(padre, svc: Servicios, id_cancha: int, tarifa: Tarifa | None = None) -> bool:
    def guardar(v: dict) -> None:
        svc.canchas.guardar_tarifa(id_cancha, v["desde"], v["hasta"], parsear_monto(v["precio"]),
                                   tarifa.id_tarifa if tarifa else None)

    desde = [(h, hora_texto(h)) for h in range(0, 24)]
    hasta = [(h, hora_texto(h)) for h in range(1, 25)]
    t = tarifa
    campos = [
        Campo("desde", "Desde las", "combo", valor=(t.hora_desde if t else 14), opciones=desde, ancho=12),
        Campo("hasta", "Hasta las", "combo", valor=(t.hora_hasta if t else 18), opciones=hasta, ancho=12),
        Campo("precio", "Precio del turno ($)", valor=t and f"{t.precio:.2f}".replace(".", ","), ancho=16),
    ]
    return DialogoFormulario(padre, "Nueva tarifa" if t is None else "Editar tarifa", campos, guardar,
                             intro="Precio de un turno de 1 hora que empieza dentro de esta franja.").mostrar()


def formulario_pago(padre, svc: Servicios, reserva: Reserva) -> bool:
    def guardar(v: dict) -> None:
        svc.reservas.registrar_pago(reserva.id_reserva, parsear_monto(v["monto"]), v["medio"])

    intro = (f"Total {formatear_dinero(reserva.precio_total)} · pagado {formatear_dinero(reserva.pagado)} · "
             f"saldo {formatear_dinero(reserva.saldo)}")
    campos = [
        Campo("monto", "Monto a cobrar ($)", valor=f"{reserva.saldo:.2f}".replace(".", ","), ancho=16),
        Campo("medio", "Medio de pago", "combo", valor="EFECTIVO", opciones=MEDIOS, ancho=18),
    ]
    return DialogoFormulario(padre, "Registrar pago", campos, guardar, texto_aceptar="Cobrar", intro=intro).mostrar()


def formulario_modificar_reserva(padre, svc: Servicios, reserva: Reserva) -> bool:
    def guardar(v: dict) -> None:
        svc.reservas.modificar(reserva.id_reserva, v["cancha"], parsear_fecha(v["fecha"]), v["hora"],
                               v["observaciones"])

    canchas = [(c.id_cancha, c.nombre) for c in svc.canchas.listar(solo_activas=True)]
    horas = [(h, hora_texto(h)) for h in svc.reservas.horarios()]
    campos = [
        Campo("cancha", "Cancha", "combo", valor=reserva.id_cancha, opciones=canchas),
        Campo("fecha", "Día (DD/MM/AAAA)", valor=formatear_fecha(reserva.fecha), ancho=16),
        Campo("hora", "Horario", "combo", valor=reserva.hora_inicio, opciones=horas, ancho=12),
        Campo("observaciones", "Observaciones", valor=reserva.observaciones),
    ]
    intro = "Se recalcula el precio según la franja del nuevo turno. Lo ya pagado se conserva."
    return DialogoFormulario(padre, "Modificar reserva", campos, guardar, intro=intro).mostrar()


def formulario_password(padre, auth, sesion) -> bool:
    def guardar(v: dict) -> None:
        if v["nueva"] != v["repetir"]:
            from ..errores import ErrorValidacion
            raise ErrorValidacion("Las contraseñas nuevas no coinciden.")
        auth.cambiar_password_propia(sesion, v["actual"], v["nueva"])

    campos = [
        Campo("actual", "Contraseña actual", "password", ancho=24),
        Campo("nueva", "Contraseña nueva", "password", ancho=24),
        Campo("repetir", "Repetir la nueva", "password", ancho=24),
    ]
    return DialogoFormulario(padre, "Cambiar contraseña", campos, guardar,
                             intro="La contraseña nueva debe tener al menos 6 caracteres.").mostrar()
