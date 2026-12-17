-- ============================================================================
--  El Monasterio del Fútbol
--  Script 2 de 2: datos iniciales de ejemplo (canchas, tarifas y clientes)
--
--  Ejecutarlo UNA sola vez, después de 01_esquema.sql.
--  Los usuarios (admin / recepcion) los crea la aplicación la primera vez
--  que se inicia, porque la contraseña se guarda con hash.
-- ============================================================================

USE monasterio_futbol;

INSERT INTO canchas (nombre, tipo_piso, techada) VALUES
    ('Cancha 1 - Catedral',  'SINTETICO', 1),
    ('Cancha 2 - Claustro',  'SINTETICO', 1),
    ('Cancha 3 - Huerto',    'SINTETICO', 0),
    ('Cancha 4 - Capilla',   'CEMENTO',   0);

-- Franja diurna (14 a 18 h) y nocturna (18 a 24 h) para cada cancha
INSERT INTO tarifas (id_cancha, hora_desde, hora_hasta, precio)
SELECT id_cancha, '14:00:00', '18:00:00',
       CASE WHEN techada = 1 THEN 30000.00 ELSE 26000.00 END
FROM canchas;

INSERT INTO tarifas (id_cancha, hora_desde, hora_hasta, precio)
SELECT id_cancha, '18:00:00', '24:00:00',
       CASE WHEN techada = 1 THEN 42000.00 ELSE 36000.00 END
FROM canchas;

INSERT INTO clientes (nombre, apellido, dni, telefono, email) VALUES
    ('Martín',  'Gómez',     '30123456', '11 5555-0101', 'martin.gomez@example.com'),
    ('Lucía',   'Fernández', '32987654', '11 5555-0102', NULL),
    ('Julián',  'Rodríguez', '28456789', '11 5555-0103', 'julian.rod@example.com'),
    ('Camila',  'Sosa',      '35111222', '11 5555-0104', NULL),
    ('Facundo', 'Pereyra',   '33222111', '11 5555-0105', 'facu.pereyra@example.com'),
    ('Valeria', 'Acosta',    '31555777', '11 5555-0106', NULL);
