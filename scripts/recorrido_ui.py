"""Recorrido automático de la interfaz real (login, reserva, cobro, cancelación, roles) con capturas.

Necesita una pantalla (en Linux sin monitor: `xvfb-run -a python scripts/recorrido_ui.py`), la base ya creada
con datos demo y ImageMagick (`import`) para las capturas. Deja las imágenes en docs/capturas/.
Modifica datos de la base (crea y cancela una reserva), así que usarlo solo con datos de ejemplo.
"""
import os, subprocess, sys, tkinter as tk
from tkinter import messagebox
from datetime import date
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
OUT = os.path.join(RAIZ, "docs", "capturas")
os.makedirs(OUT, exist_ok=True)

mensajes = []
messagebox.showwarning = lambda t, m, **k: mensajes.append(("warn", m))
messagebox.showerror   = lambda t, m, **k: mensajes.append(("error", m))
messagebox.showinfo    = lambda t, m, **k: mensajes.append(("info", m))
messagebox.askyesno    = lambda t, m, **k: True

from app.config import cargar_config
from app.db import Base
from app.ui.app import Aplicacion
from app.ui.dialogos_reserva import DialogoNuevaReserva, DialogoDetalleReserva
from app.ui.formularios import MEDIOS

cfg, complejo = cargar_config()
db = Base(cfg)
app = Aplicacion(db, complejo, mostrar_ayuda_login=True)

def foto(nombre, ventana=None):
    (ventana or app).update_idletasks(); (ventana or app).update()
    subprocess.run(["import", "-window", "root", f"{OUT}/{nombre}.png"], check=True)
    print("captura", nombre)

app.update(); foto("01_login")
# login incorrecto -> mensaje, sigue en login
l = app.pantalla; l.var_usuario.set("admin"); l.var_clave.set("mal"); l.ingresar()
assert mensajes[-1] == ("warn", "Usuario o contraseña incorrectos."), mensajes
# login correcto
l.var_usuario.set("admin"); l.var_clave.set("admin123"); l.ingresar(); app.update()
p = app.pantalla
assert [p.libro.tab(i, "text").strip() for i in range(p.libro.index("end"))] == \
       ["Reservas", "Clientes", "Canchas y tarifas", "Reportes"]
foto("02_reservas")

# Nueva reserva por la UI (turno libre mañana)
from datetime import timedelta
tr = p.tab_reservas; tr.fecha = date.today() + timedelta(days=3); tr.refrescar()
cancha = p.svc.canchas.listar(True)[0]
d = DialogoNuevaReserva(tr, p.svc, cancha, tr.fecha, 20); d.update()
d._reservar()                                    # sin cliente -> aviso
assert "Elegí un cliente" in mensajes[-1][1], mensajes[-1]
d.var_busqueda.set("Fern"); d._buscar(); d.lista.selection_set(0)
d.var_sena.set("12.000,50"); d.var_medio.set("Transferencia"); d.var_obs.set("Trae pelota")
foto("03_nueva_reserva", d)
d._reservar(); assert d.creada
tr.refrescar(); tr.update(); foto("04_reservas_dia")
g = p.svc.reservas.grilla(tr.fecha); r = g.reservas[(cancha.id_cancha, 20)]
assert (r.estado, str(r.pagado)) == ("SENADA", "12000.50"), r

# Mismo turno otra vez -> aviso de ocupado
d2 = DialogoNuevaReserva(tr, p.svc, cancha, tr.fecha, 20); d2.update()
d2.var_busqueda.set("Gómez"); d2._buscar(); d2.lista.selection_set(0); d2._reservar()
assert "ya está reservado" in mensajes[-1][1], mensajes[-1]; d2.destroy()

# Detalle: cobrar saldo con el formulario y cancelar
det = DialogoDetalleReserva(tr, p.svc, r.id_reserva); det.update(); foto("05_detalle_reserva", det)
p.svc.reservas.registrar_pago(r.id_reserva, p.svc.reservas.obtener(r.id_reserva).saldo, "EFECTIVO")
det._recargar(); det.update()
assert p.svc.reservas.obtener(r.id_reserva).estado == "PAGADA" and "disabled" in det.b_pago.state()
det._cancelar()                                   # askyesno -> True
assert p.svc.reservas.obtener(r.id_reserva).estado == "CANCELADA"
assert "queda registrado" in mensajes[-1][1], mensajes[-1]

# Clientes
p.libro.select(1); app.update(); p.tab_clientes.var_buscar.set("a"); p.tab_clientes.refrescar(); foto("06_clientes")
# Canchas y tarifas
p.libro.select(2); app.update(); foto("07_canchas")
# Reportes de gestión
p.libro.select(3); app.update()
tab = p.libro.nametowidget(p.libro.select())
tab.var_tipo.set("Ocupación por cancha"); tab._cambio_tipo()
tab.var_desde.set(f"{date.today():%d/%m/%Y}"); tab.generar(); foto("08_reporte_ocupacion")
tab.var_tipo.set("Ingresos por día"); tab._cambio_tipo(); tab.generar(); foto("09_reporte_ingresos")
assert any(f[0] == "TOTAL DEL PERÍODO" for f in tab.filas)

# Sesión de recepción: sin pestaña Canchas y sin reportes de gestión
p.al_salir(); app.update()
l = app.pantalla; l.var_usuario.set("recepcion"); l.var_clave.set("recepcion123"); l.ingresar(); app.update()
p2 = app.pantalla
nombres = [p2.libro.tab(i, "text").strip() for i in range(p2.libro.index("end"))]
assert nombres == ["Reservas", "Clientes", "Reportes"], nombres
p2.libro.select(2); app.update()
tab2 = p2.libro.nametowidget(p2.libro.select())
assert [t[1] for t in tab2.tipos] == ["Reservas del día"]
p2.libro.select(0); app.update(); foto("10_recepcion")

errores = [m for m in mensajes if m[0] == "error"]
assert not errores, errores
print("UI OK; avisos mostrados:", [m[1][:45] for m in mensajes if m[0] == "warn"])
app.destroy()
