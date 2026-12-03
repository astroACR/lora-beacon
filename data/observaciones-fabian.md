**TERMINOLOGÍA**

- C.I.:			Comandante del Incidente.
- C.C.: 		Centro de Comandancia.
- S.C.I.: 		Sistema de Comando de Incidentes.
- P.A.S.S.: 		Alarma personal. (211 llegadas? 204 Asignaciones?)
- R.I.T.: 		Rapid Intervention Team
- Dispositivo: 	Conjunto de las piezas y partes del hardware implementado.

**REQUISITOS FUNCIONALES**

Todo lo que reporte Equipo debe estar registrado por Control. Checkear una a una que estén reportando los mismos datos.

	En Control:

- Estado de alerta
- Batería restante
- Posición (¿Respecto a qué?)
- Señal de estado de cada módulo integrado.

	En Equipo:

- Estado de alerta
- Batería restante
- Posición (¿Respecto a qué?)
- Señal de estado de cada módulo integrado.

**DECISIONES**

- ¿Qué usaremos y qué función cumple?
- Base: RAK19007 -
- Chip: RAK4631 -
- GPS: RAK12501 - Detecta la posición de cada individuo y la reporta a Control.
- Acelerómetro: RAK12601 -
- ¿Cada cuánto se transmite el ping?
- ¿Qué información encapsula cada ping?
- ¿Cuántos ping pueden haber al mismo tiempo sin interferir entre ellos?
- ¿Qué frecuencia se utilizará?
- ¿Qué ancho de banda poseemos?
  - 901-929KHz (915KHz +- 15KHz, estándar Subtel)

**HALLAZGOS CLAVE**

¿Consideramos la opción de una fuente de alimentación renovable? I.e. paneles de energía solar portátiles.

Debemos implementar y calibrar dos sistemas para la distribución de dispositivos.

- Incidentes Menores (1-20 voluntarios)
- Incidentes Mayores (21+ voluntarios)

**ANALOGÍAS ÚTILES**

- Los dispositivos se interconectan para crear un sistema el cual puede ser entendido como una cuidad de noche, donde buscamos los focos de luz. Sin focos, no podemos ver nada. Con los suficientes focos, podemos ver qué ocurre en esa zona y cada uno es identificable de manera sencilla. Con demasiados focos, la misma luz nos ciega y es difícil identificar cada foco.
  Por lo anterior, se diseña un sistema donde para Incidentes Menores cada voluntario tiene su 'foco' encendido y puede comunicarse directamente con C.C., mientras que para Incidentes Mayores, los voluntarios se dividen en cuadrillas, con su respectivo líder de cuadrilla, y es este último quien gestiona las comunicaciones con C.C. En caso de un voluntario que no sea de C.C. ni líder de cuadrilla y necesite comunicarse con C.C., estará autorizado para encender su 'foco' y comunicarse con C.C. de forma directa.
  *Esto aún debe calibrarse a detalle de cada situación. Además, queda a criterio de C.C. el qué considera un Incidente Menor e Incidente Mayor.

**FASES**

1. Construcción maqueta
3. Prototipo
4. MVP
5. Stress test
6. Alpha test
7. Beta test
8. Recolección de data y calibración fina.
9. Propuesta para exhibición
10. Diseño final
11. Producto implementable
12. Producto funcional

Para futuro:

La velocidad de transmisión se mide según:

DR = SF * (BW/2^SF) * CR

Donde

SF = Factor de expansión: Cuanto menor es el SF, mayor es la velocidad pero menor el alcance. Cuanto mayor es el SF, más lenta es la velocidad pero más fuerte es la capacidad de penetración.

A mayor BW, mayor velocidad y menor es la sensibilidad.

BW = Ancho de banda: Comúnmente 125KHz, 250KHz o 500KHz (915KHz para nuestro caso, si no me equivoco)*

CR = Tasa de codificación: Comúnmente 4/5 o 4/8. Cuanto mayor es la redundancia de corrección de errores, más lenta es la velocidad efectiva.
