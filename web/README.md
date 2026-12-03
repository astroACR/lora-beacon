# web/: interfaz del CI y app Android de la tablet

Svelte 5 + Vite + TypeScript + Tailwind v4, todo empaquetado localmente (sin CDN ni peticiones externas, `SIS-INT-01`). MapLibre GL + PMTiles para el mapa offline (P6), con grilla UTM propia. El build (`web/dist`) lo sirve `server/` en la laptop y también se empaqueta dentro de la APK Android de la tablet (`D40`, fase P5b).

| Carpeta | Contenido |
|---|---|
| `src/lib/styles/` | Tokens de diseño U2 (claro y oscuro) |
| `src/lib/components/` | Barra superior, banner de mayday, panel de personal, tarjetas, modales, panel RF con QR offline, `PantallaConexionTablet.svelte` y `ModalEscanerQR.svelte` (P5b) |
| `src/lib/screens/` | Perfil, enlace previo, vista operativa, vista técnica RF, cierre, pantalla secundaria (D89) y `ActualizarApp.svelte` (bloqueo por versión incompatible, D40) |
| `src/lib/stores/` | `servidor.svelte.ts` (validación `/api/version` + foto + SSE con seq, reloj del servidor, aviso `SIS-INT-04`), `sesion.svelte.ts`, `modal.svelte.ts` y toasts |
| `src/lib/api/` | Tipos del contrato B4 y cliente REST (cabecera `X-Perfil`) |
| `src/lib/map/` | MapLibre GL + PMTiles + grilla UTM + marcadores y rastros |
| `src/lib/audio.svelte.ts` | Beep del mayday y de la cancelación (Web Audio, A20, D45) |
| `src/lib/plataforma.ts` | Capa nativa Capacitor (`LoraBeaconNativo`: keep-awake, descubrimiento mDNS/NSD, URL recordada en `localStorage`, audio sin gesto y modo `?cliente=tablet` para pruebas) |
| `capacitor.config.ts`, `android/` | Proyecto Android Capacitor (`cl.lorabeacon.tablet`, `androidScheme: 'http'`, `cleartext: true`) con plugin nativo `LoraBeaconNativoPlugin.java` |
| `tests/` | Pruebas Playwright contra servidores reales |

## Cómo correr la interfaz web

Requiere Node 22 y npm 10. Desde `web/`:

```powershell
npm install
npm run dev        # Vite en http://localhost:5173; reenvía /api al servidor local
npm run check      # svelte-check (falla también con advertencias)
npm run build      # genera dist/, que sirve FastAPI y empaqueta Capacitor
npm run test:e2e   # Playwright (la primera vez: npx playwright install chromium)
```

Para ver la interfaz con datos simulados y abierta en la red WiFi local (para conectar la tablet):

```powershell
uv run --project server lora-beacon --demo --lan
```

Luego abre `http://localhost:8000` en la laptop. La Vista Técnica RF muestra el código QR offline y la dirección LAN para la tablet.

Tokens: `src/lib/styles/tokens.css` y `src/app.css` exponen los tokens U2 a Tailwind con `@theme inline` y quitan la paleta por defecto, así que ninguna utilidad usa colores fuera del sistema visual. El tema se cambia con `data-theme` en `<html>`.

## App Android de la tablet (Capacitor, D40)

La tablet usa la misma compilación de Svelte empaquetada dentro de la APK (`web/dist`), así la interfaz carga incluso antes de encontrar el servidor local. Todo funciona **100 % offline**: sin Google Play Services, sin descargas de modelos ML y sin certificados HTTPS locales.

### 1. Prerrequisitos en tu computador de compilación

- **Node.js 22 y npm 10** (ya usados por `web/`).
- **JDK 21** (por ejemplo Temurin / Adoptium 21). Verifica con `java -version` que `JAVA_HOME` apunte a JDK 21 (versiones muy nuevas como Java 26 suelen no estar soportadas aún por Gradle).
- **Android Studio / Android SDK** con `ANDROID_HOME` configurado (y `platform-tools` en tu `PATH` para usar `adb`).
  - SDK Platform correspondiente a `compileSdkVersion` definido en `web/android/variables.gradle`.
  - Android SDK Build-Tools instalado desde el SDK Manager.

### 2. Compilar la interfaz y sincronizar el proyecto Android

Cada vez que cambies algo en `web/src/`, vuelve a compilar y sincronizar antes de generar la APK:

```powershell
Set-Location web
npm run build
npx cap sync android
```

### 3. Generar y respaldar tu llave de firma (`*.jks`) fuera del repositorio

> **Importante:** guarda la llave de firma (`lora-beacon-release.jks`) y sus contraseñas **fuera del repositorio** (por ejemplo en una carpeta segura con respaldo en pendrive cifrado o bóveda del Cuerpo de Bomberos). `.gitignore` bloquea `*.jks`, `*.keystore` y `keystore.properties` para evitar subirlos por accidente. **Si pierdes esta llave, Android no te permitirá instalar una actualización encima de la APK ya instalada** y tendrás que desinstalarla primero (perdiendo preferencias guardadas en la tablet).

Genera la llave una sola vez con `keytool` (incluido en JDK 21), en una ruta fuera del repositorio:

```powershell
keytool -genkeypair -v `
  -keystore C:\claves-lora-beacon\lora-beacon-release.jks `
  -alias lora-beacon-ci `
  -keyalg RSA -keysize 2048 -validity 10000
```

Para firmar `assembleRelease` desde Gradle sin guardar secretos en git, crea `web/android/keystore.properties` (ignorado por `.gitignore`) o configura la firma desde Android Studio (`Build > Generate Signed App Bundle / APK > APK`):

```properties
storeFile=C:/claves-lora-beacon/lora-beacon-release.jks
storePassword=TU_CLAVE_KEYSTORE
keyAlias=lora-beacon-ci
keyPassword=TU_CLAVE_ALIAS
```

### 4. Compilar la APK (`assembleRelease` o `assembleDebug`)

Desde `web/android/`:

```powershell
Set-Location web\android
.\gradlew.bat assembleRelease
```

La APK generada queda en `web/android/app/build/outputs/apk/release/` (carpeta ignorada por `.gitignore`). Si solo quieres probar rápido en banco sin firma de publicación, puedes compilar `.\gradlew.bat assembleDebug`.

### 5. Instalar manualmente en la tablet Android (USB / `adb`)

1. En la tablet Android, activa las **Opciones de desarrollador** y la **Depuración por USB** (o copia el archivo `.apk` y habilita "Instalar apps de origen desconocido").
2. Conecta la tablet a la laptop por cable USB y verifica que aparezca autorizada:

```powershell
adb devices
```

3. Instala o actualiza la APK sobre la versión anterior (con la misma llave de firma):

```powershell
adb install -r web\android\app\build\outputs\apk\release\app-release.apk
```

### 6. Lista de verificación en terreno (sin internet ni datos móviles, D40)

Antes de salir a operación o a una prueba de campo, verifica cada punto en la tablet con **datos móviles apagados** y conectado únicamente al **WiFi o hotspot local del Puesto de Mando (sin salida a internet)**:

- [ ] **Descubrimiento automático:** inicia el servidor en la laptop con `--lan` (`uv run --project server lora-beacon --lan`). Al abrir la app en la tablet, descubre `_lorabeacon._tcp` automáticamente sin escribir la IP.
- [ ] **Respaldo por QR 100 % offline:** si el router bloquea multicast mDNS, abre la Vista Técnica RF en la laptop y escanea el código QR desde la tablet. No debe descargar nada ni pedir conexión a internet.
- [ ] **Dirección recordada:** cierra y vuelve a abrir la app; debe reconectarse sola al último servidor guardado.
- [ ] **Sin desplazamiento:** en modo `--demo` (20 bomberos), toda la lista y el mapa se ven sin desplazamiento vertical en la pantalla de la tablet.
- [ ] **Pantalla encendida (keep-awake):** deja la tablet abierta 30 minutos sin tocarla; la pantalla no debe apagarse ni bloquearse.
- [ ] **Audio sin toque previo (A20):** dispara un mayday apenas abra la app sin tocar la pantalla; el beep debe sonar de inmediato (si el modelo de tablet igual exige un gesto, anótalo y usa el chip "Activar sonido").
- [ ] **Pérdida y recuperación del servidor (`SIS-INT-04`):** detén el servidor en la laptop; en ≤ 5 s aparece `"Sin conexión con el servidor · hace X s"` manteniendo visibles los últimos datos marcados como antiguos. Al volver a iniciar el servidor, la tablet se recupera sola.
- [ ] **Bloqueo por versión incompatible:** contra un servidor con otro `contrato_b4`, la app bloquea la operación y muestra `"Actualiza la app de la tablet"`.

## Pruebas (Playwright)

- `playwright.config.ts` levanta el servidor **sin** `--demo` en el puerto 8765, con `data/ui-prueba.db` recreada por `scripts/sembrar_equipos.py`. Lo usan `sin-red.spec.ts` y `enlace-previo.spec.ts`.
- Las pruebas en modo demo (`operativa.spec.ts`, `audio.spec.ts`, `p7.spec.ts`, `p5b.spec.ts`) levantan cada una su propio servidor con `tests/servidor.ts` en un puerto libre y BD temporal `data/demo-pw-<puerto>.db`.

Plan general: `docs/plan-prototipo-ci.md`.
