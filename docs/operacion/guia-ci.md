# Guía Rápida — Comandante del Incidente (CI) y Ayudante

Tarjeta de referencia operativa para la interfaz de **LoRa Beacon (V1 Forestal)**.

---

## 1. Significado de estados (forma + color)

El estado nunca depende solo del color. Si un bombero tiene más de una condición, se muestra la de mayor prioridad y las demás aparecen como insignias secundarias.

| Prioridad | Estado | Indicador visual | Qué significa |
|---|---|---|---|
| **1** | **MAYDAY** | Banner rojo parpadeante + beep | El bombero mantuvo el botón de emergencia por 2 s. **Prioridad absoluta.** |
| **2** | **Cancelado por bombero** | Banner rojo con borde punteado | El bombero mantuvo 5 s para cancelar. **Sigue abierto hasta que el CI confirme y cierre.** |
| **3** | **Inmóvil** | Triángulo ámbar | Más de `150 s` sin movimiento detectado por acelerómetro. |
| **4** | **Apagado por calor** | Rombo ámbar | El equipo avisó que se apaga por calor (`D118`, `D126`). No es un mayday, pero **deja de transmitir posición y no puede enviar uno: controla al bombero por radio de inmediato.** El aviso termina cuando el equipo vuelve a transmitir. Si se apagó sin alcanzar a avisar, aparece como **Sin reporte**. |
| **5** | **Sin reporte** | Círculo punteado gris | Más de `135 s` (`2 × 60 s + 15 s`) sin recibir ningún paquete. |
| **6** | **Batería baja** | Anillo ámbar | Batería del wearable bajo `20 %`. |
| **7** | **OK** | Círculo verde | Reportando con normalidad. |

- **Tiempo en zona (`T_zona`):** cuando un bombero supera el tiempo de rotación fijado para el incidente, su tiempo desplegado pasa a ámbar con ícono de reloj y la cuadrilla muestra **"Rotar"**.
- **Colores de Compañía (CBP Peñaflor):** aparecen en los encabezados y como acento discreto en oficiales con voz de mando (`4X`, `X01`, `X02`, `X03`), **nunca** reemplazan el color de estado en el mapa.

---

## 2. Flujo de trabajo en 4 pasos

### Paso 1 — Abrir el incidente
1. Selecciona tu perfil (**CI** o **Ayudante general**).
2. Ingresa nombre del incidente, tipo y tiempo de rotación (`T_zona`).
3. Pulsa **"Iniciar Vista Operativa →"**. Todos los equipos encendidos aparecen de inmediato aunque no estén caracterizados todavía.

### Paso 2 — Organizar personal y cuadrillas (Panel Personal)
- En el **Mapa Principal**, usa el interruptor **`[ Por Compañía | Por Cuadrilla ]`** para cambiar la vista de la lista derecha.
- Para armar o editar cuadrillas, abre **Panel Personal**:
  - **Caracterizar (opcional):** ingresa el número de servicio del voluntario para cruzarlo con el padrón offline (nombre, compañía, rango y especialidades). Caracterizar no obliga a asignar cuadrilla.
  - **Armar cuadrilla:** arrastra bomberos (caracterizados o anónimos) a **`+ Crear cuadrilla`** o pulsa **`+ Nueva cuadrilla`**, escribe la tarea y elige el líder (★).
  - **Desplegar / Replegar:** el reloj de tiempo desplegado corre por bombero desde que la cuadrilla se despliega hasta que se repliega.

### Paso 3 — Gestionar un Mayday
1. Al sonar el beep y aparecer el banner rojo, verifica **nombre/compañía, cuadrilla, coordenadas UTM, distancia/rumbo desde el PM y compañeros más cercanos**.
2. Pulsa **"Reconocer"** para acusar recibo visual en el PM (esto **no** cierra la alarma).
3. Para cerrar la alarma (esté activa, reconocida o cancelada por el bombero):
   - Verifica la situación del voluntario.
   - Selecciona obligatoriamente **"Confirmado por"** (*Radiofrecuencia*, *Visual*, *Compañero* u *Otro* con detalle).
   - Pulsa **"Emergencia superada"**.

### Paso 4 — Cerrar incidente y exportar SCI
1. Confirma que no existan alarmas Mayday abiertas.
2. Pulsa **"Cerrar incidente"**.
3. Descarga **SCI 211** (llegadas) y **SCI 204** (asignaciones). Si quedaron nodos sin caracterizar, se exportan igualmente con su compañía y `node_id` conservando sus tiempos y posiciones.

---

## 3. Reglas de oro en operación
- **Modo Sombra:** si la barra superior muestra **"MODO SOMBRA · no decidir con este sistema"**, el sistema está en validación; opera 100 % con tu protocolo habitual de radio y SCI.
- **Sin conexión:** si aparece `"Sin enlace con gateway"` o `"Sin conexión con el servidor"`, avisa de inmediato al Operador de RF y continúa el control por radio de voz hasta recuperar el enlace.
