# Política de Seguridad y Privacidad — LoRa Beacon

LoRa Beacon es un sistema de apoyo a la contabilidad de personal en emergencias. Su diseño asume operación **100 % offline** en red local (sin nube ni internet) y protección estricta de credenciales y datos personales de voluntarios.

## 1. Reglas de secretos y credenciales (no negociables)

Nunca se versionan en Git ni se suben a Notion:

- **Clave PSK del canal privado LoRa/Meshtastic:** debe vivir únicamente en `config/canal.local.toml` (ignorado por `*.local.*` en `.gitignore`) o en la variable de entorno `LORA_BEACON_PSK`. Nunca usar el canal por defecto de Meshtastic.
- **Llave de firma de la APK Android (`*.jks`, `*.keystore`, `keystore.properties`):** debe almacenarse fuera del repositorio con respaldo físico cifrado (ver [web/README.md](web/README.md)). Si se pierde, no se podrá actualizar la APK instalada sin desinstalar primero.
- **Datos personales reales (PII) de voluntarios:** la base de datos operativa (`data/lora_beacon.db`), exportaciones SCI 211/204, registros de pruebas con personas y padrones reales viven exclusivamente en `data/` (ignorado por `.gitignore`). El archivo `config/padron_cbp.csv` incluido en el repositorio es únicamente un padrón sintético de demostración.

## 2. Superficie de red y seguridad operativa

- **Red local aislada (`D40`):** el servidor escucha en `127.0.0.1` por defecto y solo abre en LAN (`0.0.0.0`) con `--lan`. La red WiFi/hotspot del Puesto de Mando debe usar cifrado WPA2/WPA3 y no depender de internet.
- **Sin inyección HTML:** la interfaz Svelte 5 escapa todo texto libre por defecto; está prohibido usar `{@html}` con datos ingresados por usuarios o recibidos por radio.
- **Trazabilidad sin fricción (`D14`):** las acciones mutantes requieren la cabecera `X-Perfil` (`ci`, `ayudante_general`, `operador_rf`) y quedan registradas en `bitacora` dentro de la misma transacción SQLite.
- **Integridad de radio (`SIS-REG-01`):** el firmware restringe la potencia de transmisión y el EIRP declarado no puede superar **27 dBm** (SUBTEL Res. 1985).

## 3. Protección de datos personales (Ley 21.719 / Comité de Ética)

El detalle de retención, anonimización, respaldo y purga segura está documentado en [docs/operacion/privacidad-y-datos.md](docs/operacion/privacidad-y-datos.md). El sistema **no almacena datos médicos** de voluntarios.

## 4. Reporte de vulnerabilidades o incidentes

Si detectas una fuga accidental de secretos, PII en un commit o una vulnerabilidad en el servidor, la interfaz o el firmware:

1. **No** publiques detalles en un issue público.
2. Notifica directamente al autor del proyecto (Diego Acuña) por canal privado.
3. Si se comprometió una clave PSK LoRa o una llave `.jks`, rotar inmediatamente la clave afectada y reconfigurar los nodos antes del siguiente despliegue.
