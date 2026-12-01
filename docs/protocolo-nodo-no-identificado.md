# Protocolo: nodo no identificado (V1 forestal)

Versión 1.0, 01-12-2026. Estado: **aprobado** por el autor (D77, que precisa D47; Anexo F de `docs/especificacion-requerimientos.md`). El requisito es SW-ASG-06. Los pasos del CI se validan con el GTO (`docs/informacion-por-validar.md`); un cambio después de esa validación va como decisión nueva.
Confianza: **Ver.** verificado, **Inf.** inferencia, **PV** por verificar.

## 1. Qué es un nodo no identificado

Un nodo no identificado es un node_id que envía paquetes por el canal privado y que no corresponde a ningún equipo registrado (tabla `dispositivo`). No es lo mismo que un equipo **sin enlazar** (SW-ASG-05), que está registrado con su etiqueta pero no tiene un bombero asignado.

| Causa probable | Cómo se reconoce | Conf. |
|---|---|---|
| Equipo propio cuyo node_id cambió: actualización de firmware (en la 2.8, el número se deriva de la clave pública, D27), cambio de placa o restablecimiento de fábrica | Un equipo registrado deja de reportar más o menos cuando aparece el desconocido, en una posición parecida | Inf. |
| Equipo propio que nunca se dio de alta (salió de bodega sin pasar por el registro) | Ningún equipo registrado dejó de reportar | Inf. |
| Equipo de otra compañía con LoRa Beacon y la misma clave de canal | Posición lejos de las cuadrillas propias; no lo reconoce nadie en el PM | PV: depende de si cada compañía tiene su propia clave |
| Error de configuración (por ejemplo, un nodo de pruebas con la clave real) | — | Inf. |

## 2. Qué hace el sistema solo (implementado en P1 a nivel de datos)

1. **Nunca descarta un paquete.** Lo guarda en `evento` con su node_id de origen y sin equipo. Ver. (pruebas `test_d47_*`)
2. **Un mayday de un nodo no identificado es un mayday.** Genera su alarma igual que cualquier otro, con el banner, el beep y el parpadeo (SIS-CON-02, SW-UI-09). Reconocerlo y cerrarlo (D31) **no espera** a la identificación: lo primero es la persona; el registro viene después. Ver. (datos); la interfaz, en P4 y P5.
3. **Lista de no identificados**, con node_id, primer y último paquete, cantidad de paquetes y alarmas abiertas (`personal.nodos_no_identificados`). Ver.

## 3. Qué ve el CI

- Un aviso compacto **"No identificados"** en la columna del mapa, bajo los banners de mayday, fuera de la lista de personal para no cambiar su alto (D78; en P4 quedó arriba de la lista y pasa al mapa en P5). Va con un ícono propio (forma de "?", nunca solo color). Cada fila muestra el node_id en el formato de Meshtastic (`!0badcafe`), la edad del último contacto, la última posición en UTM, la batería, el modo que informa el latido (SIS-CON-08) y el RSSI y SNR del último paquete. Inf.
- En el mapa, un marcador con la misma forma "?".
- El banner de un mayday no identificado dice "Equipo no identificado · !0badcafe" en lugar del nombre y la cuadrilla, junto con la última posición en UTM y la hora. SIS-CON-02 pide nombre y cuadrilla: en este caso no existen, y el banner lo dice explícitamente en lugar de dejar el espacio vacío. Inf.
- **Pista automática:** "LB-06 dejó de reportar 40 s antes de que apareciera !0badcafe, a 30 m". Sugiere un cambio de node_id sin decidirlo por el CI. P5.
- **Se muestra desde el primer paquete** que se descifra: con el canal cifrado, un paquete así no es ruido.
- **Nodo "ajeno":** el CI o el ayudante pueden marcar un nodo como ajeno (de otra compañía). Pasa a una sección plegada "Ajenos", con su cantidad a la vista; la marca queda en la bitácora con hora y perfil y se puede deshacer. **Sus maydays nunca se ocultan**: un mayday de un nodo ajeno se muestra como cualquier otro. P5.

## 4. Qué hace el CI o el ayudante (se valida con el GTO)

1. **Si hay mayday:** se aplica el procedimiento de mayday de siempre con la posición que muestra el banner. La identificación va en paralelo.
2. **Identificar**, con estos medios, en este orden:
   1. La pista automática y la posición en el mapa respecto de las cuadrillas.
   2. Un llamado por radio de voz a las cuadrillas cercanas a esa posición.
   3. Leer la etiqueta impresa en la carcasa cuando el equipo llegue al PM o al relevo.
3. **Registrar** con la acción "Identificar nodo", de dos formas:
   - **Es un equipo registrado** (cambió su node_id): elegirlo de la lista. Su asignación y su cuadrilla siguen igual; el node_id anterior queda en el historial (D27).
   - **Es un equipo nuevo:** escribir la etiqueta impresa y el tipo. Si es un wearable, sigue el flujo de "sin enlazar" (SW-ASG-05): nombre y cuadrilla nueva antes de desplegarse, porque nadie sale solo.

   En ambos casos, los paquetes y alarmas anteriores quedan asociados al equipo, y la acción queda en la bitácora con hora y perfil. Ver. (datos)
4. **Después del incidente, en el cuartel:** revisar los no identificados del incidente, dar de alta el equipo con su configuración versionada (SIS-MNT-02) y averiguar la causa.

## 5. Decisiones (01-12-2026, D77)

1. **Nodo "ajeno":** sí, a una sección plegada; sus maydays nunca se ocultan (sección 3).
2. **¿Cada compañía tiene su propia clave de canal?** Sigue PV con el GTO. El protocolo funciona igual en los dos casos: si cada compañía tiene su clave, la causa "equipo de otra compañía" desaparece.
3. **Tiempo mínimo antes de mostrarlo:** ninguno; se muestra desde el primer paquete que se descifra.
4. **Requisito:** SW-ASG-06, con el texto propuesto: "CUANDO llegue un paquete de un nodo no registrado, EL SISTEMA DEBE guardarlo y mostrar el nodo y sus alertas como de un equipo no identificado, y LA INTERFAZ DEBE permitir identificarlo como un equipo registrado o uno nuevo, registrando hora y perfil."

El alta de un equipo nuevo en el cuartel (paso 4.4) usa el inventario versionado `config/nodos/inventario.csv` (D72, D79).
