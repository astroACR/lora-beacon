# Cómo ejecutar el proyecto y la presentación

## Requisitos

- Git.
- Node.js y npm, si el proyecto está basado en JavaScript. Confirma la versión requerida en `package.json` o en el `README.md` de la carpeta correspondiente.
- Un navegador web actualizado.

## Ejecutar el software de UX

1. Abre una terminal en la raíz del repositorio `lora-beacon`.
2. Instala las dependencias con el gestor indicado por el archivo de bloqueo. Por ejemplo, si existe `package-lock.json`:

	```bash
	npm install
	```

3. En la misma terminal corre `uv run --project server lora-beacon --demo`:
   - **1 pantalla (laptop):** abre `http://127.0.0.1:8000` (o `http://localhost:8000`).
   - **Split en laptop (2 ventanas):** pulsa **`↗`** en la barra superior o abre `http://localhost:8000/?pantalla=secundaria` en la segunda ventana.
   - **Tablet + Laptop en la misma red WiFi (`--lan`):** corre `uv run --project server lora-beacon --demo --lan`. En Windows, **no abras `http://0.0.0.0:8000` en el navegador** (da `ERR_ADDRESS_INVALID`, porque `0.0.0.0` solo indica que el servidor escucha en todas las interfaces): en la laptop abre `http://localhost:8000`. En la tablet Android puedes conectar automáticamente vía **mDNS** (`_lorabeacon._tcp.local.`), escanear el código **QR** que aparece en la Vista Técnica **RF** de la laptop, o ingresar `http://<IP-WiFi>:8000` manualmente.

### Probar ingesta sin hardware (gateway virtual TCP, P8a)

1. En una terminal, levanta el gateway virtual que simula los equipos de `config/nodos/inventario.csv`:

	```powershell
	uv run --project server python scripts/gateway_virtual.py --aceleracion 60 --ciclo-mayday
	```

2. En otra terminal, arranca el servidor conectado por TCP con la marca de datos simulados:

	```powershell
	uv run --project server lora-beacon --tcp-simulado --lan
	```

   (`--tcp-simulado` equivale a `--tcp 127.0.0.1:4403 --datos-simulados`; si usas otro host o puerto, pasa `--tcp <host>:<puerto> --datos-simulados`).

### Conectar un gateway Meshtastic real por USB (`--serie`)

1. Revisa o completa `config/nodos/inventario.csv` con la etiqueta, tipo (`wearable`, `rit`, `repetidor` o `gateway`) y `node_id` (`!xxxxxxxx`) de tus equipos. Al iniciar sin `--demo`, el servidor importa este inventario automáticamente y conserva el historial de `node_id`.
2. Conecta el gateway por USB y arranca indicando el puerto serie (por ejemplo `COM5` en Windows o `/dev/ttyACM0` en Linux):

	```powershell
	uv run --project server lora-beacon --serie COM5 --lan
	```

4. (Solo para desarrollo frontend con recarga en vivo) abre una terminal nueva en `web/` y corre `npm run dev`, abriendo la URL local de Vite.

## Ejecutar o abrir la presentación

Primero localiza la carpeta `presentacion`, abre una terminal y corre "npm run dev", abre la IP que te entregó el terminal con Ctrl+C.

