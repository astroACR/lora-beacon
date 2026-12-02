import { mount } from 'svelte';

// Michroma (OFL) solo para el nombre "LoRa Beacon"; el resto del texto va en TeX Gyre Heros
// (styles/base.css). Todo empaquetado: la presentación funciona sin internet.
import '@fontsource/michroma/latin-400.css';
import './styles/base.css';

import App from './App.svelte';

const destino = document.getElementById('app');
if (!destino) throw new Error('Falta el contenedor #app en index.html');

export default mount(App, { target: destino });
