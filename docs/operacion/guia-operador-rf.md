# Guía Rápida — Operador de RF (LoRa Beacon V1)

Procedimiento rápido para despliegue de infraestructura LoRa (Gateway y Repetidores) y monitoreo de salud de red desde la **Vista Técnica RF**.

---

## 1. Modos del nodo (Selector físico de 2 posiciones, `D37`)

| Posición del selector | Conexión USB de datos | Modo resultante | Uso |
|---|---|---|---|
| **Nodo** | — | **Wearable** (`CLIENT_MUTE`, `rebroadcast=NONE`) | Equipo personal del bombero (`D98`) |
| **Infraestructura** | **Con** USB de datos a la laptop | **Gateway** (`CLIENT`, sin TX LoRa de Pos/Tel) | Receptor del Puesto de Mando (`D76`, `D99`) |
| **Infraestructura** | **Sin** USB de datos (batería o solo carga USB) | **Repetidor** (`ROUTER`, `rebroadcast_mode=ALL` forzado) | Extiende cobertura en terreno |

> [!CAUTION]
> Conectar un repetidor a un cargador USB en el carro (solo alimentación, sin datos) **lo mantiene como repetidor**. Nunca conectes un nodo sin su antena instalada: puede dañar la etapa de RF.

---

## 2. Despliegue de Repetidores en terreno (V1 Forestal)

1. **Ubicación y altura (`D29`, `D98`):** busca línea de vista elevada hacia la zona de trabajo y hacia el PM. Coloca la antena de `5,8 dBi` (repetidor y gateway) a **`>= 2,0–2,5 m` sobre el suelo** (techo de carro bomba/camioneta o mástil/trípode en punto alto despejado) para cuidar el 60 % de la 1.ª Zona de Fresnel a `921 MHz`.
2. **Protección:** en V1 forestal, instala el equipo dentro de un carro o bajo techo con la antena de `5,8 dBi` en el exterior; usa trípode/mástil solo con buen tiempo (`D29`).
3. **Verificación en Vista Técnica RF:**
   - Confirma que el repetidor aparezca en la lista de infraestructura con modo **Repetidor**.
   - Revisa su nivel de batería / alimentación externa y RSSI/SNR.
   - Si el repetidor no reporta su posición GNSS automáticamente, márcalo manualmente en el mapa desde la Vista Técnica RF (`D46`).

---

## 3. Qué vigilar en la Vista Técnica RF

| Métrica / Indicador | Rango saludable | Acción si sale de rango |
|---|---|---|
| **Enlace Gateway–Servidor** | Conectado (verde) | Revisar cable USB de datos y puerto serie en la laptop (`Runbook PM`). |
| **Uso del canal (`channel_utilization`)** | `< 25 %` (`U_canal`) | Verificar que no haya nodos extraños ni presets distintos a `ShortSlow` (o perfil de prueba). |
| **Tiempo en aire TX (`air_util_tx`)** | `< 25 %` | Reducir repetidores redundantes si están en la misma zona de cobertura. |
| **Clave del Gateway (`clave_gateway`)** | Presente en todos los wearables | Si un equipo aparece sin clave antes de salir, esperar anuncio del gateway o revisar canal privado. Sin clave, el Mayday cae al respaldo por difusión (`D28`). |
| **Nodos no identificados (`?`)** | `0` | Usar la pista automática y radio de voz para identificar si un nodo cambió de `node_id` o salió de bodega sin registro (`protocolo-nodo-no-identificado.md`). |
| **Conexión de Tablet** | Conectada por mDNS o QR | Mostrar el **código QR offline** en la Vista Técnica RF si el router bloquea mDNS. |

---

## 4. Parámetros de radio y criterio regulatorio (SUBTEL Chile, `D98`)
- **Banda / Región:** 915–928 MHz (`ANZ`).
- **Preset base:** `ShortSlow` (`SF8 / 250 kHz / CR 4/5`, `D98`); `ShortFast` y `MediumFast` en pruebas comparativas.
- **Potencia TX y límite normativo (`D114`):** en terreno ningún nodo supera **EIRP 27 dBm** (`tx_power + ganancia − pérdida`). Repetidor y gateway van siempre en modo normativo; el modo permisivo (hasta `22 dBm` conducidos del `SX1262`) es solo para un wearable en pruebas de banco y el script avisa cada vez. El límite vive solo en `config/parametros.toml` (`[radio].eirp_max_dbm`).
- **Canal:** siempre **canal privado cifrado** (`cbpmesh`, nunca el canal por defecto de Meshtastic).
