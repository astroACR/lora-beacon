# config/: configuración versionada

Archivos que reproducen la configuración del sistema (SIS-MNT-02).

- `parametros.toml`: parámetros de la tabla 4.1 de la ERS (T_latido, T_inmóvil, U_term, B_baja, T_rastro, zona UTM…). Lo lee `server/`.
- `nodos/`: perfiles Meshtastic versionados por modo (`wearable.toml`, `repetidor.toml`, `gateway.toml` con región `ANZ`, preset `SHORT_SLOW` (`D98`), roles `CLIENT_MUTE` / `ROUTER` / `CLIENT`, canal `"cbpmesh"`, telemetría por radio apagada (`D99`, `D123`) y potencia según antena; el límite EIRP `27 dBm` está solo en `parametros.toml` (`D114`)), plantilla `canal.ejemplo.toml` e `inventario.csv` (`etiqueta ↔ node_id`, sin PII; `D72`, `FW1`).
- `padron_cbp.csv`: padrón **sintético de demostración** para pruebas del rediseño CBP Peñaflor (6 compañías, sin datos médicos). **Nunca** subas un padrón con datos personales reales de voluntarios al repositorio: los padrones reales viven únicamente en `data/` (ignorado por git).
- `ejemplos/`: plantilla `.xlsx` del Cuerpo y ejemplo CBP Peñaflor con nombres ficticios ("Voluntario NN", `D115`). El `.xlsx` real del Cuerpo va en `data/`: el servidor lo sincroniza al arrancar desde ahí, nunca desde `config/` (`D117`).

**Nunca** se versiona la clave del canal privado: va en un archivo `*.local.*` (ignorado por git) o en una variable de entorno. Nunca se usa el canal por defecto de Meshtastic.
