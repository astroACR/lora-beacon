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
   - **Tablet + Laptop en la misma red WiFi (`--lan`):** corre `uv run --project server lora-beacon --demo --lan`. En Windows, **no abras `http://0.0.0.0:8000` en el navegador** (da `ERR_ADDRESS_INVALID`, porque `0.0.0.0` solo indica que el servidor escucha en todas las interfaces): en la laptop abre `http://localhost:8000` y en la tablet abre la IP local `http://<IP-WiFi>:8000` que imprime la terminal al arrancar.

4. (Solo para desarrollo frontend con recarga en vivo) abre una terminal nueva en `web/` y corre `npm run dev`, abriendo la URL local de Vite.

## Ejecutar o abrir la presentación

Primero localiza la carpeta `presentacion`, abre una terminal y corre "npm run dev", abre la IP que te entregó el terminal con Ctrl+C.

