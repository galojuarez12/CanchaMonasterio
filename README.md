# El Monasterio del Fútbol

Sistema de escritorio para gestionar las reservas de un complejo de canchas de **fútbol 5**.
Trabajo de Prácticas de Laboratorio · Tecnicatura en Programación de Computadoras.

- **Lenguaje:** Python 3.9 o superior
- **Interfaz gráfica:** Tkinter (incluida con Python)
- **Base de datos:** MySQL 5.7+ / 8.x (conector `mysql-connector-python`)
- **Metodología:** desarrollo incremental, con pruebas automáticas (unittest)

## Qué hace

- Grilla de turnos por día, cancha y horario (libre / pendiente / señada / pagada).
- Reservas con **seña opcional**, pagos posteriores, modificación y cancelación.
- La base de datos **impide dos reservas vigentes en el mismo turno**, aun con dos usuarios a la vez.
- Clientes (alta, edición, baja lógica, historial) y canchas con **tarifas por franja horaria**.
- Reportes: reservas del día, ocupación por cancha y por franja, ingresos por día y medio de pago; exportación a CSV (Excel).
- Dos roles: **Administrador** (todo) y **Recepción** (reservas, clientes, listado del día).

## Instalación

1. Instalar **Python 3.9+** (en Windows, marcar *Add Python to PATH*; Tkinter viene incluido).
   En Linux puede hacer falta `sudo apt install python3-tk`.
2. Instalar **MySQL Server** (y opcionalmente MySQL Workbench) y dejarlo iniciado.
3. Instalar la dependencia:
   ```
   pip install -r requirements.txt
   ```
4. Copiar `config.ini.example` como `config.ini` y completar usuario y contraseña de MySQL.
5. Crear la base de datos, de **una** de estas dos formas:
   - Desde la consola: `python scripts/crear_base.py`
   - O desde MySQL Workbench: abrir y ejecutar `sql/01_esquema.sql` y luego `sql/02_datos_demo.sql`.
6. (Opcional) cargar reservas de ejemplo para hoy y los próximos días: `python scripts/cargar_demo.py`
7. Iniciar el sistema: `python main.py`

La primera vez se crean los usuarios `admin / admin123` y `recepcion / recepcion123`.
**Cambiá las contraseñas** con el botón *Cambiar contraseña* (o `python scripts/crear_usuario.py clave admin NUEVA`).

## Uso rápido

| Quiero... | Cómo |
|---|---|
| Reservar | Pestaña **Reservas** → clic en un turno verde → elegir cliente (o *+ Nuevo cliente*), seña opcional → *Reservar* |
| Cobrar / ver / cancelar | Clic en un turno ocupado → *Registrar pago*, *Modificar turno* o *Cancelar reserva* |
| Cambiar de día | Flechas ◀ ▶, o escribir la fecha (DD/MM/AAAA) y *Ir* |
| Cargar canchas y precios | (Administrador) pestaña **Canchas y tarifas** |
| Sacar un reporte | Pestaña **Reportes** → elegir tipo y fechas → *Generar* → *Exportar a CSV* |

Reglas principales: los turnos son de 1 hora (por defecto de 14:00 a 24:00, configurable en `config.ini`);
no se reserva un turno que ya empezó; el precio sale de la tarifa de la franja horaria; la seña no puede superar el precio;
al cancelar, lo ya cobrado queda registrado (la devolución se gestiona fuera del sistema).

## Pruebas

```
python -m unittest discover -s tests -t . -v
```

- `tests/test_unitarias.py`: reglas de negocio, formatos y seguridad (no necesitan MySQL).
- `tests/test_integracion.py`: servicios + MySQL reales. Usan una base aparte (`monasterio_test`) que crean y
  borran solas; nunca tocan los datos reales. Si no hay MySQL disponible, se omiten.

## Estructura

```
main.py                 punto de entrada
config.ini.example      plantilla de configuración
sql/                    01_esquema.sql, 02_datos_demo.sql
app/
  config.py db.py       configuración y acceso a MySQL (transacciones)
  modelos.py reglas.py  clases de dominio y reglas de negocio puras
  formatos.py seguridad.py errores.py
  repositorios/         todo el SQL (consultas parametrizadas)
  servicios/            lógica de negocio, permisos por rol, transacciones
  ui/                   interfaz Tkinter (login, pestañas, diálogos)
scripts/                crear_base, cargar_demo, crear_usuario
tests/                  pruebas unitarias y de integración
docs/                   diagramas (.mmd + .png) y capturas
```

## Problemas frecuentes

- *"No se pudo conectar con el servidor MySQL"*: el servicio no está iniciado o los datos de `config.ini` son incorrectos.
- *"La base de datos no existe"*: falta el paso 5.
- `ModuleNotFoundError: mysql`: falta `pip install -r requirements.txt`.
- Los errores inesperados se registran en `monasterio.log`.
