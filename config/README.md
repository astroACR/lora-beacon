# config/: configuración versionada

Archivos que reproducen la configuración del sistema (SIS-MNT-02).

- `parametros.toml`: parámetros de la tabla 4.1 de la ERS (T_latido, T_inmóvil, U_term, B_baja, T_rastro, zona UTM…). Lo lee `server/`.
- `nodos/`: configuración Meshtastic de cada modo (región ANZ, preset MediumFast, potencia), cuando llegue T1.1, e `inventario.csv` (`etiqueta ↔ node_id`, sin PII).
- `padron_cbp.csv`: padrón **sintético de demostración** para pruebas del rediseño CBP Peñaflor (6 compañías, sin datos médicos). **Nunca** subas un padrón con datos personales reales de voluntarios al repositorio: los padrones reales viven únicamente en `data/` (ignorado por git).

**Nunca** se versiona la clave del canal privado: va en un archivo `*.local.*` (ignorado por git) o en una variable de entorno. Nunca se usa el canal por defecto de Meshtastic.
