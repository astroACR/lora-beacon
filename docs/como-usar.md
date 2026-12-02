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

3. En la misma terminal corre "uv run --project server lora-beacon --demo", con esto abres el servidor local que consume el frontend.

4. Abre una terminal nueva en la carpeta "/web" y corre "npm run dev", abre la IP que te entregó el terminal con Ctrl+C.

## Ejecutar o abrir la presentación

Primero localiza la carpeta `presentacion`, abre una terminal y corre "npm run dev", abre la IP que te entregó el terminal con Ctrl+C.

