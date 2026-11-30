import { mount } from 'svelte';

// Inter empaquetada localmente (A1, SIS-INT-01): solo el subconjunto latino, que cubre el español,
// y los pesos que usa la maqueta (400, 500, 600 y 700).
import '@fontsource/inter/latin-400.css';
import '@fontsource/inter/latin-500.css';
import '@fontsource/inter/latin-600.css';
import '@fontsource/inter/latin-700.css';
import './app.css';

import App from './App.svelte';

const destino = document.getElementById('app');
if (!destino) throw new Error('Falta el contenedor #app en index.html');

export default mount(App, { target: destino });
