-- D125 y D126: el aviso "apagado térmico" del firmware pasa a ser un tipo de evento. SQLite no cambia
-- un CHECK con ALTER, así que se reconstruye `evento` copiando todas sus filas (SW-DAT-02). 'termica'
-- queda permitido para las filas de antes de D125.
CREATE TABLE evento_nueva (
    id              INTEGER PRIMARY KEY,
    incidente_id    INTEGER REFERENCES incidente (id),
    node_id         INTEGER NOT NULL CHECK (node_id BETWEEN 0 AND 4294967295),
    dispositivo_id  TEXT    REFERENCES dispositivo (id),
    tipo            TEXT    NOT NULL CHECK (tipo IN
                        ('pos', 'latido', 'mayday', 'cancelacion', 'inmovil', 'termica', 'telemetria',
                         'apagado_termico')),
    ts_rx           TEXT    NOT NULL,
    ts_tx           TEXT,
    lat             REAL    CHECK (lat BETWEEN -90 AND 90),
    lon             REAL    CHECK (lon BETWEEN -180 AND 180),
    alt_m           REAL,
    presion_hpa     REAL,
    temp_c          REAL,
    bat_pct         INTEGER CHECK (bat_pct >= 0),
    rssi            INTEGER,
    snr             REAL,
    hops            INTEGER CHECK (hops >= 0),
    extra           TEXT    CHECK (extra IS NULL OR json_valid(extra)),
    CHECK ((lat IS NULL) = (lon IS NULL))
) STRICT;

INSERT INTO evento_nueva (id, incidente_id, node_id, dispositivo_id, tipo, ts_rx, ts_tx, lat, lon, alt_m,
                          presion_hpa, temp_c, bat_pct, rssi, snr, hops, extra)
SELECT id, incidente_id, node_id, dispositivo_id, tipo, ts_rx, ts_tx, lat, lon, alt_m,
       presion_hpa, temp_c, bat_pct, rssi, snr, hops, extra
FROM evento;

DROP TABLE evento;
ALTER TABLE evento_nueva RENAME TO evento;

CREATE INDEX evento_por_incidente ON evento (incidente_id, dispositivo_id, id);
CREATE INDEX evento_por_dispositivo ON evento (dispositivo_id, id);
CREATE INDEX evento_por_node_id ON evento (node_id, id);

CREATE TRIGGER evento_sin_modificar
BEFORE UPDATE OF id, incidente_id, node_id, tipo, ts_rx, ts_tx, lat, lon, alt_m, presion_hpa,
                 temp_c, bat_pct, rssi, snr, hops, extra ON evento
BEGIN
    SELECT RAISE(ABORT, 'evento es un registro de lo recibido y no se modifica (SIS-DAT-03)');
END;

CREATE TRIGGER evento_identificar_una_vez
BEFORE UPDATE OF dispositivo_id ON evento
WHEN OLD.dispositivo_id IS NOT NULL OR NEW.dispositivo_id IS NULL
BEGIN
    SELECT RAISE(ABORT, 'evento no se modifica: solo se completa una vez el dispositivo de un nodo no identificado');
END;
