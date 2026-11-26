import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

// El visor fija data-theme="dark"|"light" en la raíz, o nada (entonces decide el sistema).
const root = document.documentElement
const mq = window.matchMedia('(prefers-color-scheme: dark)')
const sync = () => {
  const t = root.getAttribute('data-theme')
  root.classList.toggle('dark', t ? t === 'dark' : mq.matches)
}
sync()
mq.addEventListener('change', sync)
new MutationObserver(sync).observe(root, { attributes: true, attributeFilter: ['data-theme'] })

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
