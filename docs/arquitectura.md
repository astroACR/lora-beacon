# Arquitectura del Sistema — LoRa Beacon (V1 Forestal)

Documento de referencia arquitectónica (basado en C4 + ER). La especificación maestra de requisitos vive en la **ERS Viva (`LB-SRS`)** en Notion.

---

## 1. Diagrama de Contexto (C4 — Nivel 1)

```mermaid
flowchart LR
    B["Bombero en terreno\n(Wearable autónomo)"]
    CI["Comandante del Incidente / Ayudante\n(Tablet Android / Laptop)"]
    RF["Operador de RF\n(Laptop / Vista RF)"]

    subgraph Campo["Red LoRa 915–928 MHz (ANZ, ShortSlow SF8/BW250, PSK privado)"]
        W["Nodos Wearables\n(RAK4631 + GNSS + LIS3DH · CLIENT_MUTE)"]
        R["Repetidores de campo\n(Modo Infraestructura · ROUTER ALL)"]
        G["Nodo Gateway\n(Modo Infraestructura, USB datos)"]
    end

    subgraph PM["Puesto de Mando (100% Offline, WiFi local)"]
        S["Servidor Local\n(Python FastAPI + SQLite WAL)"]
        UI["Interfaz Web / APK Capacitor\n(Svelte 5 + MapLibre + PMTiles)"]
    end

    B -- "Botón Mayday / movimiento" --> W
    W -- "LoRa puerto 300 + Posición + Telemetría" --> R
    W -- "LoRa directo (want_ack) + difusión" --> G
    R -- "Rebroadcast ALL (puerto 300)" --> G
    G -- "USB Serie (protobuf Meshtastic)" --> S
    S -- "SSE (tiempo real) + REST + PMTiles" --> UI
    UI -- "Acciones con X-Perfil (REST)" --> S
    CI --> UI
    RF --> UI
```

---

## 2. Diagrama de Contenedores y Flujo de Ingesta (C4 — Nivel 2)

Toda la lógica de cálculo de estados vive en el servidor (`engine/motor.py`); la interfaz nunca deriva ni fuerza estados.

```mermaid
flowchart TD
    subgraph Fuentes["Fuentes de eventos (server/lora_beacon/ingest/)"]
        F1["serial_meshtastic.py\n(Hilo pypubsub → asyncio)"]
        F2["simulador.py\n(Modo --demo)"]
        F3["gateway_virtual.py\n(Pruebas P8a sin hardware)"]
    end

    PP["puerto_privado.py\n(Decodificador Protobuf puerto 300, Formato 3 + compat F1 y F2)"]
    Q["asyncio.Queue\n(EventoRadio normalizado)"]
    PROC["procesador.py\n(Persistencia + Reglas D50/D51 + Tick 1 s)"]
    DB[("SQLite WAL\ndata/lora_beacon.db\n(21 tablas, PRAGMA user_version=6)")]
    MOT["engine/motor.py + foto.py\n(Funciones puras, reloj inyectado, E1–E7)"]
    DIF["api/difusion.py\n(Bus SSE con seq monotónico + Last-Event-ID)"]
    API["api/rutas.py\n(REST + X-Perfil + /api/version + /mapas)"]
    MDNS["mdns.py\n(zeroconf _lorabeacon._tcp)"]

    F1 --> PP --> Q
    F3 --> PP
    F2 --> Q
    Q --> PROC
    PROC --> DB
    PROC --> MOT
    MOT --> DIF
    API <--> DB
    API --> MOT
    DIF -- "GET /api/eventos (SSE)" --> WEB["web/dist\n(Navegador Laptop / APK Android Capacitor)"]
    API -- "REST JSON + PMTiles Range" --> WEB
    MDNS -. "Descubrimiento LAN" .-> WEB
```

### Invariantes arquitectónicas clave
- **Cero dependencias externas en ejecución (`SIS-INT-01`):** fuentes (`@fontsource/inter`), CSS (Tailwind v4 empaquetado), mapas (PMTiles locales) y lector QR funcionan 100 % sin internet.
- **Un solo escritor SQLite:** `db/conexion.py` usa modo `WAL` con transacciones atómicas (`bd.escribir()`); toda mutación del operador registra su entrada en `bitacora` dentro de la misma transacción.
- **Reloj inyectado y determinismo:** `engine/motor.py` y los repositorios reciben `ahora` como argumento, permitiendo pruebas sin `sleep` y reproducción histórica exacta.

---

## 3. Modelo de Datos — SQLite (21 tablas, `PRAGMA user_version = 6`)

Migraciones en `server/lora_beacon/db/migrations/`:
- `0001_inicial.sql`: núcleo de personal, dispositivos, incidentes, eventos, alarmas, cuadrillas, tareas y bitácora (12 tablas).
- `0002_despliegue_orden.sql`: historial de despliegues y orden de cuadrillas (`despliegue`, +1).
- `0003_clima_posiciones.sql`: clima manual y posiciones de PM/infraestructura (`clima`, `pm_posicion`, `infra_posicion`, +3).
- `0004_padron_cbp_y_caracterizacion.sql`: compañías y padrón offline (`companias`, `voluntarios`, +2).
- `0005_pivote_nacional_y_coexistencia.sql`: pivote nacional `.xlsx` (`D92`) y coexistencia con/sin wearable (`D93`) (`cuerpo`, `oficialidad`, `especialidades`, +3; reconstrucción no destructiva de `voluntarios` y `asignacion`, `companias.codigo`, `bombero.clave_radial`, `cuadrilla.sin_nominar`).
- `0006_apagado_termico.sql`: reconstruye `evento` sin perder filas para aceptar el tipo `apagado_termico` (`D125`, `D126`).

```mermaid
erDiagram
    cuerpo ||--o{ companias : "estructura"
    cuerpo ||--o{ oficialidad : "jerarquia"
    cuerpo ||--o{ especialidades : "catalogo"
    companias ||--o{ voluntarios : "agrupa"
    companias ||--o{ bombero : "pertenece"
    dispositivo ||--o{ nodo_historial : "cambia_node_id"
    dispositivo ||--o{ asignacion : "asignado_en"
    dispositivo ||--o{ evento : "genera"
    dispositivo ||--o{ infra_posicion : "posicion_manual"
    incidente ||--o{ asignacion : "contiene"
    incidente ||--o{ evento : "registra"
    incidente ||--o{ alarma : "ocurre_en"
    incidente ||--o{ cuadrilla : "organiza"
    incidente ||--o{ clima : "condiciones"
    incidente ||--o{ pm_posicion : "ubicacion_pm"
    incidente ||--o{ acceso : "entradas_V2"
    incidente ||--o{ bitacora : "audita"
    bombero ||--o{ asignacion : "participa"
    bombero ||--o{ miembro_cuadrilla : "integra"
    cuadrilla ||--o{ miembro_cuadrilla : "compuesta_por"
    cuadrilla ||--o{ tarea : "ejecuta"
    cuadrilla ||--o{ despliegue : "ciclos_zona"
```

---

## 4. Contratos y especificaciones asociadas

- **Contrato radio (Firmware ↔ Servidor):** [proto/lorabeacon.proto](../proto/lorabeacon.proto) y [proto/README.md](../proto/README.md).
- **Contrato HTTP REST (Servidor ↔ Interfaz/APK):** [docs/api/openapi.json](api/openapi.json) (generado con `scripts/exportar_openapi.py`).
- **Contrato de tiempo real SSE:** [docs/api/sse-eventos.md](api/sse-eventos.md).
- **Parámetros operativos:** [config/parametros.toml](../config/parametros.toml).
