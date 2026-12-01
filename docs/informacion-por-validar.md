# Información por validar (reunión con la operativa del GTO, T0.7)

Regla de este archivo: toda entrada se escribe como pregunta, para llevarla tal cual a la reunión y anotar la respuesta debajo. Si surge un dato nuevo por validar, se agrega como pregunta, no como afirmación.

Estado al 30-11-2026. Fuente de verdad del proyecto: la ERS (https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD).

## Estación meteorológica portátil del puesto de mando
- ¿Qué marca y modelo es la estación portátil?
- ¿Se puede conectar a una laptop (USB, WiFi o Bluetooth) o solo se lee en su propia pantalla?
- ¿Qué variables mide (viento y dirección, temperatura, humedad relativa, otras)?
- ¿Cada cuánto se actualiza la lectura y quién la registra hoy?
- ¿Queda siempre en el puesto de mando o se mueve con las cuadrillas?

## Coordenadas
- ¿Se confirma que las coordenadas se informan en UTM con datum WGS-84, según el estándar operativo nacional?
- ¿Se dicta la zona UTM junto a la coordenada (por ejemplo 19H o 19S) o se da por entendida?
- ¿Con cuántos dígitos se dictan el este y el norte por radio (precisión de 1 m, 10 m o 100 m)?

## Montaje del wearable en forestal
- ¿Dónde se puede llevar el wearable sin modificar el EPP (por ejemplo, la mochila de hidratación)?

- ¿Ese lugar deja el botón de mayday accesible con guantes y con una sola mano?

## Formato oficial SCI 211 y SCI 204
- ¿Quién entrega el formato oficial vigente de Bomberos de Chile y en qué versión?
- ¿Qué campos son obligatorios en cada formulario?
- ¿Se entregan impresos, en PDF o en planilla?

## Red WiFi del puesto de mando (D40)
- ¿El puesto de mando tiene su propio router o hotspot? ¿Qué marca y modelo es?
- ¿Quién lo administra y se le puede cambiar la configuración (por ejemplo, reservar una IP para la laptop)?
- ¿Tiene conexión 4G o a internet? ¿Se enciende siempre que se arma el PM?
- ¿Qué tablets se usarían en el PM? ¿Son Android? ¿Se les puede instalar una app a mano?

## Operación de cuadrillas (para CI, también en T0.6)
- ¿Cada cuánto tiempo debería rotar una cuadrilla en un incendio forestal (valor por defecto de T_zona)?
- ¿Ese tiempo cambia según la tarea (ataque directo, liquidación, vigía)?
- ¿Cuál es el mínimo de integrantes de una cuadrilla en forestal? (Valor provisorio del sistema: 5, D74.) ¿Una cuadrilla más chica puede salir igual, con aviso?
- ¿El CI y el ayudante usan guantes al operar la tablet en el PM? ¿De qué tipo (táctiles, de trabajo, estructurales)? (D78: los botones de acción miden al menos 48 px.)

## Nodo no identificado (D77, protocolo-nodo-no-identificado.md)
- ¿Cada compañía tendría su propia clave de canal, o varias compañías comparten la misma en un incidente conjunto?
- ¿Los pasos para identificar un equipo (pista en pantalla, llamado por radio a las cuadrillas cercanas, etiqueta impresa al llegar al PM) calzan con cómo se opera hoy?
- ¿Cómo se informa hoy por radio que un mayday quedó superado?
