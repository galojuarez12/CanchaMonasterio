-- ============================================================================
--  El Monasterio del Fútbol - Sistema de reservas de canchas de fútbol 5
--  Script 1 de 2: esquema de la base de datos (MySQL 5.7+ / 8.x)
--
--  Es seguro ejecutarlo más de una vez: no borra datos existentes.
--  No usa DELIMITER ni procedimientos, para poder correrlo tanto desde
--  MySQL Workbench como desde scripts/crear_base.py.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS monasterio_futbol
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE monasterio_futbol;

-- ----------------------------------------------------------------------------
--  usuarios: quienes operan el sistema (administrador / recepcionista)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario      INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    nombre_usuario  VARCHAR(30)   NOT NULL,
    password_hash   VARCHAR(255)  NOT NULL,
    nombre_completo VARCHAR(80)   NOT NULL,
    rol             ENUM('ADMIN','RECEPCION') NOT NULL DEFAULT 'RECEPCION',
    activo          TINYINT(1)    NOT NULL DEFAULT 1,
    PRIMARY KEY (id_usuario),
    CONSTRAINT uq_usuarios_nombre UNIQUE (nombre_usuario)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
--  clientes: quienes reservan
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clientes (
    id_cliente  INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    nombre      VARCHAR(50)   NOT NULL,
    apellido    VARCHAR(50)   NOT NULL,
    dni         VARCHAR(10)   NOT NULL,
    telefono    VARCHAR(20)   NOT NULL,
    email       VARCHAR(100)  NULL,
    fecha_alta  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    activo      TINYINT(1)    NOT NULL DEFAULT 1,
    PRIMARY KEY (id_cliente),
    CONSTRAINT uq_clientes_dni UNIQUE (dni),
    INDEX idx_clientes_apellido (apellido, nombre)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
--  canchas: las canchas de fútbol 5 del complejo
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS canchas (
    id_cancha   INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    nombre      VARCHAR(40)   NOT NULL,
    tipo_piso   ENUM('SINTETICO','CEMENTO','PARQUET') NOT NULL DEFAULT 'SINTETICO',
    techada     TINYINT(1)    NOT NULL DEFAULT 0,
    activa      TINYINT(1)    NOT NULL DEFAULT 1,
    PRIMARY KEY (id_cancha),
    CONSTRAINT uq_canchas_nombre UNIQUE (nombre)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
--  tarifas: precio del turno de una cancha según franja horaria
--  [hora_desde, hora_hasta)  -> hora_hasta es exclusiva (24:00:00 = medianoche)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tarifas (
    id_tarifa   INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    id_cancha   INT UNSIGNED  NOT NULL,
    hora_desde  TIME          NOT NULL,
    hora_hasta  TIME          NOT NULL,
    precio      DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (id_tarifa),
    CONSTRAINT fk_tarifas_cancha FOREIGN KEY (id_cancha) REFERENCES canchas (id_cancha),
    CONSTRAINT uq_tarifas_franja UNIQUE (id_cancha, hora_desde),
    CONSTRAINT ck_tarifas_horas  CHECK (hora_hasta > hora_desde),
    CONSTRAINT ck_tarifas_precio CHECK (precio > 0)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
--  reservas: un turno de 1 hora en una cancha, para un cliente
--
--  turno_activo vale 1 mientras la reserva NO esté cancelada y NULL cuando se
--  cancela. La clave única uq_turno_activo (cancha, fecha, hora, turno_activo)
--  hace que la propia base impida dos reservas vigentes en el mismo turno,
--  aunque dos recepcionistas reserven a la vez (los NULL no chocan entre sí,
--  así que un turno cancelado puede volver a reservarse).
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reservas (
    id_reserva     INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    id_cancha      INT UNSIGNED  NOT NULL,
    id_cliente     INT UNSIGNED  NOT NULL,
    id_usuario     INT UNSIGNED  NOT NULL,
    fecha          DATE          NOT NULL,
    hora_inicio    TIME          NOT NULL,
    hora_fin       TIME          NOT NULL,
    precio_total   DECIMAL(10,2) NOT NULL,
    estado         ENUM('PENDIENTE','SENADA','PAGADA','CANCELADA') NOT NULL DEFAULT 'PENDIENTE',
    observaciones  VARCHAR(200)  NULL,
    fecha_creacion DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    turno_activo   TINYINT GENERATED ALWAYS AS (IF(estado = 'CANCELADA', NULL, 1)) VIRTUAL,
    PRIMARY KEY (id_reserva),
    CONSTRAINT fk_reservas_cancha  FOREIGN KEY (id_cancha)  REFERENCES canchas  (id_cancha),
    CONSTRAINT fk_reservas_cliente FOREIGN KEY (id_cliente) REFERENCES clientes (id_cliente),
    CONSTRAINT fk_reservas_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario),
    CONSTRAINT uq_turno_activo UNIQUE (id_cancha, fecha, hora_inicio, turno_activo),
    CONSTRAINT ck_reservas_horas  CHECK (hora_fin > hora_inicio),
    CONSTRAINT ck_reservas_precio CHECK (precio_total > 0),
    INDEX idx_reservas_fecha (fecha),
    INDEX idx_reservas_cliente (id_cliente)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
--  pagos: señas y saldos cobrados de cada reserva
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pagos (
    id_pago     INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    id_reserva  INT UNSIGNED  NOT NULL,
    id_usuario  INT UNSIGNED  NOT NULL,
    monto       DECIMAL(10,2) NOT NULL,
    tipo        ENUM('SENA','SALDO') NOT NULL,
    medio       ENUM('EFECTIVO','TRANSFERENCIA','TARJETA') NOT NULL DEFAULT 'EFECTIVO',
    fecha_pago  DATETIME      NOT NULL,
    PRIMARY KEY (id_pago),
    CONSTRAINT fk_pagos_reserva FOREIGN KEY (id_reserva) REFERENCES reservas (id_reserva),
    CONSTRAINT fk_pagos_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario),
    CONSTRAINT ck_pagos_monto CHECK (monto > 0),
    INDEX idx_pagos_fecha (fecha_pago),
    INDEX idx_pagos_reserva (id_reserva)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
--  Vista que la aplicación usa para listar reservas con sus datos asociados
--  y el total pagado hasta el momento.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_reservas_detalle AS
SELECT  r.id_reserva,
        r.id_cancha,
        ca.nombre                              AS cancha_nombre,
        r.id_cliente,
        CONCAT(cl.apellido, ', ', cl.nombre)   AS cliente_nombre,
        cl.telefono                            AS cliente_telefono,
        r.id_usuario,
        r.fecha,
        TIME_TO_SEC(r.hora_inicio) DIV 3600    AS hora_inicio,
        r.precio_total,
        r.estado,
        r.observaciones,
        COALESCE((SELECT SUM(p.monto) FROM pagos p WHERE p.id_reserva = r.id_reserva), 0) AS pagado
FROM    reservas r
JOIN    canchas  ca ON ca.id_cancha  = r.id_cancha
JOIN    clientes cl ON cl.id_cliente = r.id_cliente;
