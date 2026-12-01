-- 0001_inicial: las 12 tablas del Anexo B3 de la ERS según D41 (ERS viva, revisión 231).
--
-- Convenciones (docs/plan-prototipo-ci.md, P1; sección 10):
-- * El ejecutor de migraciones (db/migraciones.py) envuelve este archivo en BEGIN ... COMMIT y
--   fija PRAGMA user_version = 1 en la misma transacción. No pongas BEGIN, COMMIT ni
--   PRAGMA user_version aquí.
-- * Horas: texto ISO 8601 en la hora local del servidor, con milisegundos y desfase
--   (2026-11-30T21:42:43.123-03:00). Las escribe db/tiempo.py. B3: "hora local del servidor".
-- * Posiciones: latitud y longitud WGS-84 (D36: UTM solo al mostrar y exportar).
-- * Perfiles (SW-UI-02, sin contraseña): 'ci', 'ayudante_general', 'operador_rf'.
-- * Tablas STRICT: SQLite rechaza un valor del tipo equivocado en vez de convertirlo.
-- * El clima manual y las posiciones del PM y de la infraestructura llegan con una migración de P7 (D41).

-- Personas. El nombre es texto libre que se escribe al enlazar (SW-ASG-02).
CREATE TABLE bombero (
    id      INTEGER PRIMARY KEY,
    nombre  TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    rol     TEXT,
    activo  INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
) STRICT;

-- Equipos. La clave es la etiqueta impresa en la carcasa (D27); el node_id de Meshtastic es un
-- dato que cambia. node_id guarda el número de nodo (uint32 de Meshtastic), no el texto "!xxxxxxxx".
CREATE TABLE dispositivo (
    id          TEXT    PRIMARY KEY CHECK (length(trim(id)) > 0),
    node_id     INTEGER UNIQUE CHECK (node_id BETWEEN 0 AND 4294967295),
    tipo        TEXT    NOT NULL CHECK (tipo IN ('wearable', 'rit', 'repetidor', 'gateway')),
    hw_version  TEXT
) STRICT;

-- Historial de node_id por equipo (D27). hasta vacío = node_id vigente.
CREATE TABLE nodo_historial (
    id              INTEGER PRIMARY KEY,
    dispositivo_id  TEXT    NOT NULL REFERENCES dispositivo (id),
    node_id         INTEGER NOT NULL CHECK (node_id BETWEEN 0 AND 4294967295),
    desde           TEXT    NOT NULL,
    hasta           TEXT
) STRICT;
CREATE UNIQUE INDEX nodo_historial_vigente_por_dispositivo
    ON nodo_historial (dispositivo_id) WHERE hasta IS NULL;
CREATE UNIQUE INDEX nodo_historial_vigente_por_node_id
    ON nodo_historial (node_id) WHERE hasta IS NULL;

-- Incidente. modo_sombra se fija al abrirlo y no cambia (A3, SIS-SEG-01): lo impide un trigger.
-- t_rastro toma uno de los valores de [incidente].t_rastro_opciones de config/parametros.toml;
-- lo valida la API, porque las opciones son parámetros y no van fijas en el esquema.
CREATE TABLE incidente (
    id           INTEGER PRIMARY KEY,
    nombre       TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    tipo         TEXT    NOT NULL CHECK (tipo IN ('forestal', 'estructural', 'entrenamiento')),
    inicio       TEXT    NOT NULL,
    fin          TEXT,
    modo_sombra  INTEGER NOT NULL CHECK (modo_sombra IN (0, 1)),
    t_zona_min   INTEGER NOT NULL CHECK (t_zona_min > 0),
    t_rastro     TEXT    NOT NULL CHECK (length(trim(t_rastro)) > 0)
) STRICT;
-- A lo más un incidente abierto a la vez (A4, SW-UI-08).
CREATE UNIQUE INDEX incidente_un_solo_abierto ON incidente ((1)) WHERE fin IS NULL;

CREATE TRIGGER incidente_modo_sombra_fijo
BEFORE UPDATE OF modo_sombra ON incidente
WHEN NEW.modo_sombra IS NOT OLD.modo_sombra
BEGIN
    SELECT RAISE(ABORT, 'modo_sombra no cambia durante el incidente (A3)');
END;

-- Enlace equipo–bombero en un incidente. A lo más una asignación abierta por dispositivo en cada
-- incidente (D41); cambiar el wearable de bombero cierra la anterior y conserva el historial.
CREATE TABLE asignacion (
    id              INTEGER PRIMARY KEY,
    incidente_id    INTEGER NOT NULL REFERENCES incidente (id),
    bombero_id      INTEGER NOT NULL REFERENCES bombero (id),
    dispositivo_id  TEXT    NOT NULL REFERENCES dispositivo (id),
    desde           TEXT    NOT NULL,
    hasta           TEXT
) STRICT;
CREATE UNIQUE INDEX asignacion_abierta_por_dispositivo
    ON asignacion (incidente_id, dispositivo_id) WHERE hasta IS NULL;
CREATE INDEX asignacion_por_bombero ON asignacion (bombero_id);

-- Cada paquete recibido, tal como llegó (SIS-DAT-03, SW-DAT-01). Tipos según B2 (D41).
-- incidente_id vacío si no hay incidente abierto. ts_rx: hora local de recepción en el servidor;
-- ts_tx: hora de envío que informa el nodo. hops = saltos recorridos (hop_start - hop_limit).
-- extra: JSON con lo que no tiene columna (en telemetría, channel_utilization y air_util_tx).
-- node_id: el número de nodo de origen, tal como llegó. dispositivo_id: el equipo que tenía ese
-- node_id al recibirlo; vacío si el node_id no estaba registrado (nodo no identificado: el paquete
-- se guarda igual y el CI lo identifica después, D47).
-- No se modifica: dos triggers impiden UPDATE, salvo completar una sola vez el dispositivo_id
-- vacío al identificar el nodo. Solo la política de retención borra (SIS-DAT-01, P7).
CREATE TABLE evento (
    id              INTEGER PRIMARY KEY,
    incidente_id    INTEGER REFERENCES incidente (id),
    node_id         INTEGER NOT NULL CHECK (node_id BETWEEN 0 AND 4294967295),
    dispositivo_id  TEXT    REFERENCES dispositivo (id),
    tipo            TEXT    NOT NULL CHECK (tipo IN
                        ('pos', 'latido', 'mayday', 'cancelacion', 'inmovil', 'termica', 'telemetria')),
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

-- Registro manual de entrada y salida de estructuras (V2, D38). Columnas tal como B3.
CREATE TABLE acceso (
    id          INTEGER PRIMARY KEY,
    bombero_id  INTEGER NOT NULL REFERENCES bombero (id),
    acceso      TEXT    NOT NULL CHECK (length(trim(acceso)) > 0),
    sentido     TEXT    NOT NULL CHECK (sentido IN ('entrada', 'salida')),
    ts          TEXT    NOT NULL,
    perfil      TEXT    NOT NULL CHECK (perfil IN ('ci', 'ayudante_general', 'operador_rf'))
) STRICT;

-- Alarmas (mayday). Ciclo de D31: activa → reconocida (SIS-CON-09) y/o cancelada por el bombero
-- (SIS-CON-10) → cerrada solo con "Confirmado por" (SIS-CON-11). Los CHECK impiden un cierre sin
-- vía de confirmación, "otro" sin texto, y horas sin su perfil o equipo.
-- incidente_id vacío: mayday recibido sin incidente abierto; se acepta y se muestra igual (D48).
-- node_id: origen del mayday. dispositivo_id vacío mientras el nodo no esté identificado (D47).
-- mayday_id: id aleatorio de 32 bits que el wearable genera en cada activación y repite en todas
-- las copias y en la cancelación (D50). (node_id, mayday_id) identifica un mayday: una copia
-- repetida no crea otra alarma ni reabre una cerrada, y una cancelación solo afecta a su mayday.
-- cancelado_por: node_id del equipo que envió la cancelación (SIS-CON-10), tal como llegó.
CREATE TABLE alarma (
    id                INTEGER PRIMARY KEY,
    incidente_id      INTEGER REFERENCES incidente (id),
    node_id           INTEGER NOT NULL CHECK (node_id BETWEEN 0 AND 4294967295),
    mayday_id         INTEGER NOT NULL CHECK (mayday_id BETWEEN 0 AND 4294967295),
    dispositivo_id    TEXT    REFERENCES dispositivo (id),
    tipo              TEXT    NOT NULL CHECK (length(trim(tipo)) > 0),
    ts_inicio         TEXT    NOT NULL,
    ts_ack            TEXT,
    ack_por           TEXT    CHECK (ack_por IN ('ci', 'ayudante_general', 'operador_rf')),
    ts_cancelacion    TEXT,
    cancelado_por     INTEGER CHECK (cancelado_por BETWEEN 0 AND 4294967295),
    ts_cierre         TEXT,
    cierre_por        TEXT    CHECK (cierre_por IN ('ci', 'ayudante_general', 'operador_rf')),
    confirmado_por    TEXT    CHECK (confirmado_por IN ('radiofrecuencia', 'visual', 'companero', 'otro')),
    confirmado_texto  TEXT,
    CHECK ((ts_ack IS NULL) = (ack_por IS NULL)),
    CHECK ((ts_cancelacion IS NULL) = (cancelado_por IS NULL)),
    CHECK ((ts_cierre IS NULL) = (cierre_por IS NULL)),
    CHECK ((ts_cierre IS NULL) = (confirmado_por IS NULL)),
    CHECK (confirmado_por IS NOT 'otro' OR length(trim(coalesce(confirmado_texto, ''))) > 0)
) STRICT;
CREATE INDEX alarma_abierta ON alarma (incidente_id) WHERE ts_cierre IS NULL;
CREATE UNIQUE INDEX alarma_por_mayday ON alarma (node_id, mayday_id);

-- No se cierra un incidente con maydays sin cerrar, incluidos los reconocidos y los cancelados
-- por el bombero (D49). El repositorio exige además que no quede ninguno sin incidente (D48).
CREATE TRIGGER incidente_no_cierra_con_alarmas
BEFORE UPDATE OF fin ON incidente
WHEN NEW.fin IS NOT NULL
 AND EXISTS (SELECT 1 FROM alarma WHERE incidente_id = NEW.id AND ts_cierre IS NULL)
BEGIN
    SELECT RAISE(ABORT, 'no se cierra un incidente con maydays sin cerrar (D49)');
END;

-- Cuadrillas (SW-ASG-01). El líder vigente está aquí; sus cambios quedan en la bitácora (SW-ASG-04).
CREATE TABLE cuadrilla (
    id                INTEGER PRIMARY KEY,
    incidente_id      INTEGER NOT NULL REFERENCES incidente (id),
    nombre            TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    lider_bombero_id  INTEGER REFERENCES bombero (id),
    unidad_sci        TEXT,
    creada            TEXT    NOT NULL,
    disuelta          TEXT
) STRICT;
CREATE INDEX cuadrilla_por_incidente ON cuadrilla (incidente_id);

-- Pertenencia con historial (SW-ASG-03): un bombero está a lo más en una cuadrilla a la vez.
CREATE TABLE miembro_cuadrilla (
    id            INTEGER PRIMARY KEY,
    cuadrilla_id  INTEGER NOT NULL REFERENCES cuadrilla (id),
    bombero_id    INTEGER NOT NULL REFERENCES bombero (id),
    desde         TEXT    NOT NULL,
    hasta         TEXT
) STRICT;
CREATE UNIQUE INDEX miembro_vigente_por_bombero
    ON miembro_cuadrilla (bombero_id) WHERE hasta IS NULL;
CREATE INDEX miembro_por_cuadrilla ON miembro_cuadrilla (cuadrilla_id);

-- Tarea en texto libre (SW-ASG-01, SW-ASG-02). Cada cambio es una fila nueva; la vigente es la última.
CREATE TABLE tarea (
    id            INTEGER PRIMARY KEY,
    cuadrilla_id  INTEGER NOT NULL REFERENCES cuadrilla (id),
    texto         TEXT    NOT NULL,
    desde         TEXT    NOT NULL,
    perfil        TEXT    NOT NULL CHECK (perfil IN ('ci', 'ayudante_general', 'operador_rf'))
) STRICT;
CREATE INDEX tarea_por_cuadrilla ON tarea (cuadrilla_id, id);

-- Bitácora de acciones de los operadores con hora y perfil (D41, SIS-CON-09, SW-ASG-04).
-- detalle: JSON. No se modifica: un trigger impide UPDATE.
CREATE TABLE bitacora (
    id            INTEGER PRIMARY KEY,
    incidente_id  INTEGER REFERENCES incidente (id),
    ts            TEXT    NOT NULL,
    perfil        TEXT    NOT NULL CHECK (perfil IN ('ci', 'ayudante_general', 'operador_rf')),
    tipo          TEXT    NOT NULL CHECK (length(trim(tipo)) > 0),
    detalle       TEXT    CHECK (detalle IS NULL OR json_valid(detalle))
) STRICT;
CREATE INDEX bitacora_por_incidente ON bitacora (incidente_id, id);

CREATE TRIGGER bitacora_sin_modificar
BEFORE UPDATE ON bitacora
BEGIN
    SELECT RAISE(ABORT, 'la bitácora no se modifica');
END;
