# Runbook Operativo — Puesto de Mando (LoRa Beacon V1)

Procedimiento estándar de despliegue, operación y contingencias del servidor local y la interfaz del Comandante del Incidente (CI). **Operación 100 % offline** (sin internet ni servicios en la nube).

> [!IMPORTANT]
> LoRa Beacon **complementa** el Sistema de Comando de Incidentes (SCI) y la alarma personal (PASS); **nunca los reemplaza**. Durante validación en **modo sombra**, nadie toma decisiones operativas con este sistema.

---

## 1. Preparación previa (en cuartel o en ruta)

- [ ] Laptop del Puesto de Mando con batería al 100 % y cargador de carro/generador disponible.
- [ ] Tablet Android cargada (≥ 80 %), con datos móviles apagados y APK de LoRa Beacon instalada.
- [ ] Nodo Gateway (selector en posición **Infraestructura**) + cable USB **de datos** (no solo carga) + antena conectada.
- [ ] Mapas offline de la jurisdicción presentes en `maps/` (`<zona>.base.pmtiles` y `<zona>.terreno.pmtiles`).
- [ ] Padrón offline actualizado en `data/` (si se usa caracterización real).

---

## 2. Arranque en Puesto de Mando (PM)

1. **Red local:** Encender el router WiFi del PM (o hotspot local de la laptop, sin internet). Conectar laptop y tablet a esa red.
2. **Conectar Gateway:** Enchufar el nodo Gateway al puerto USB de la laptop. Verificar que el selector físico esté en **Infraestructura**.
3. **Iniciar el servidor local:**
   - En operación normal con gateway real por USB:
     ```powershell
     uv run --project server lora-beacon --lan --serie COMx
     ```
     *(Reemplazar `COMx` por el puerto serie del gateway; si se usa solo en la laptop, omitir `--lan`).*
   - En demostración o ejercicio simulado:
     ```powershell
     uv run --project server lora-beacon --demo --lan
     ```
4. **Abrir interfaz en la laptop:** Navegar a `http://localhost:8000` (el arranque imprime además la IP LAN para la tablet).
5. **Conectar la tablet Android:**
   - Abrir la app **LoRa Beacon** en la tablet.
   - Esperar descubrimiento automático por mDNS (`_lorabeacon._tcp`).
   - **Si mDNS no responde** (ej. router bloquea multicast): abrir la **Vista Técnica RF** en la laptop y escanear el **código QR offline** desde la tablet.
6. **Apertura de Incidente:**
   - Seleccionar perfil (`CI`, `Ayudante general` u `Operador de RF`).
   - Verificar indicador de **Gateway conectado** en verde.
   - Definir nombre, tipo, `T_zona` (alerta de rotación) y activar **Modo Sombra** si es validación.
   - Pulsar **"Iniciar Vista Operativa →"** (no requiere enlazar nodos previamente; todos los wearables activos aparecen de inmediato).
7. **Fijar posición del PM:** Marcar la ubicación del PM en el mapa (o tomar el GNSS del gateway si está disponible).

---

## 3. Matriz de contingencias en terreno

| Falla / Síntoma | Qué muestra la interfaz | Acción inmediata |
|---|---|---|
| **Se desconecta el cable USB del Gateway** | En ≤ 5 s aparece aviso `"Sin enlace con gateway"` en barra superior | 1. Revisar cable USB y conector (usar cable de datos de repuesto).<br>2. Verificar que el selector del nodo esté en **Infraestructura**.<br>3. El servidor reconecta automáticamente sin perder eventos previos. |
| **La tablet pierde WiFi o el servidor se reinicia** | En ≤ 5 s aparece `"Sin conexión con el servidor · hace X s"`; los datos visibles se marcan como antiguos | 1. No cerrar la app ni reiniciar los wearables (los nodos siguen transmitiendo).<br>2. Si cayó la laptop, reiniciar `lora-beacon`: SQLite WAL recupera el incidente abierto íntegro.<br>3. La tablet reconecta sola por SSE y sincroniza los cambios pendientes. |
| **No suena el beep de Mayday en laptop** | Chip `"Activar sonido"` visible en la barra superior | Hacer un clic en `"Activar sonido"` (restricción de autoplay del navegador tras recargar). En la tablet APK el audio suena sin toque previo. |
| **Aparece un nodo no identificado (`?`)** | Aviso `"No identificados"` bajo los banners y marcador `?` en mapa | Seguir [protocolo-nodo-no-identificado.md](../protocolo-nodo-no-identificado.md). **Si emite Mayday, atender el Mayday primero** y registrar la identidad en paralelo. |
| **Uso de canal > 25 % (`U_canal`)** | Alerta en Vista Técnica RF | Revisar cantidad de nodos/repetidores activos; verificar que no haya nodos mal configurados fuera del preset `ShortSlow` (`D98`). |
| **Sin mapa de la zona** | Fondo cambia automáticamente a grilla **UTM WGS-84** | Operación continúa normal con coordenadas UTM, distancia y rumbo desde el PM. |
| **Error `"Actualiza la app de la tablet"`** | Bloqueo en pantalla de conexión | La versión de la APK no coincide con `contrato_b4` del servidor. Operar desde el navegador de la laptop o actualizar la APK vía `adb`. |

---

## 4. Cierre de incidente y respaldo

1. Verificar que **no queden alarmas Mayday sin cerrar** (el sistema bloquea el cierre si existe una alarma abierta o cancelada sin confirmar).
2. Confirmar el repliegue de todas las cuadrillas.
3. Pulsar **"Cerrar incidente"** (si hay nodos sin caracterizar, el sistema avisa sin bloquear y los exporta con su compañía y `node_id`).
4. En la pantalla de cierre, exportar los archivos CSV:
   - **SCI 211** (llegadas de personal)
   - **SCI 204** (asignaciones y cuadrillas)
   - **Registro completo** y **Registro de despliegues**
5. Copiar las exportaciones y un respaldo de `data/lora_beacon.db` al almacenamiento designado del Cuerpo de Bomberos siguiendo [privacidad-y-datos.md](privacidad-y-datos.md).
