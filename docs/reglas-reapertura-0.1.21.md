# Reapertura y preparación de reglas — 0.1.21 experimental

La sesión `d04b9204-c3b6-4be8-842a-66348dd94f53` de 0.1.20 contiene dos
inventarios válidos de 86 reglas. Tardaron 12,609 y 13,562 segundos desde Begin
hasta End. La primera apertura permitió lectura, Inicio/Fin, saltos y modificación
de la fecha de fin. En la segunda se anunció inventario no disponible incluso
después de recibir las 86 identidades y validar el inventario.

La sonda posterior reprodujo el fallo e instrumentó los callbacks. Identificó
`aac_rules_timeout`: la animación declarada con duración de 60 segundos ejecutó
su finalización a los pocos segundos de reabrir, con la preparación nueva activa.
Marcó el mapa como error. La finalización de esa animación reutilizada no sirve
como reloj de tiempo transcurrido por apertura. Se retiró de 0.1.21.
[Evidencia de la sesión](evidencia/reglas-reapertura-0.1.21.json).

## Cambio de preparación

Antes, cada fila necesitaba una animación de inicio, cuatro fases de comparación
y una de emisión, y esperaba además la salida del mensaje anterior. Esas esperas
se repetían para las 86 filas. La navegación no se habilitaba hasta emitir End.

Ahora `tools/rules_fast_inventory.py` prepara las filas independientemente del
buzón de transporte. Cada fila evalúa cuatro expresiones acotadas en un único
callback; conserva el límite de 24 candidatos por expresión. El mapa se valida
en grupos acotados de posiciones y solo se habilita cuando están todas las filas
de la generación actual, sin identidades desconocidas ni duplicadas.

La identidad se compara de nuevo con el objeto vivo. No se deduce por posición
ni por nombre traducido. Cambios de tamaño/categoría invalidan el mapa y cada
acción conserva la revalidación de identidad, estado y ventana.

El diagnóstico AACI1 se transmite después desde el mapa preparado, con el mismo
protocolo. Su End puede llegar más tarde que la primera regla utilizable; medir
también el primer control de regla recibido para evaluar la latencia del jugador.

## Reapertura

Al mostrar Reglas se retira inmediatamente la disponibilidad del mapa anterior.
Las filas procesadas, las identidades vistas y los grupos comprobados guardan la
generación que los validó. No se depende de borrar decenas de indicadores
`seen=yes` de la apertura anterior. Los resultados de generaciones anteriores
no habilitan la lista nueva. Se conserva el foco por identidad y la comprobación
de ajustes al reabrir después de Aplicar.

Si una comprobación falla, el control de estado registra y anuncia el motivo:
identidad desconocida/ambigua, identidad duplicada o cambio de objeto/ajuste vivo.
Se retiró el temporizador GUI defectuoso. Si el mapa no está completo, las
acciones siguen deshabilitadas. La compañera conserva su diagnóstico de inventario
incompleto basado en reloj monotónico a los 60 segundos; no se usa una animación
reutilizada para deshabilitar la lista. Los callbacks tardíos de invalidación
revalidan su condición actual, sin depender de indicadores compartidos anteriores.

Las pruebas cubren preparación con el buzón Begin sin vaciar, filas en orden
inverso, mapa incompleto, cambio de categoría, tres reaperturas, callbacks
repetidos, duplicados, lectura, edición, Aplicar y comprobación al reabrir.
Las comprobaciones técnicas y sus límites se registran en la evidencia.

## Comprobación y entrega

0.1.21 experimental está instalada en el perfil habitual de OneDrive para CK3
1.20.0.3. Se verificaron los hashes de los 17 archivos del recibo de instalación.
Pasan 133 pruebas Python y 21 pruebas de instalación aislada.

La sonda nativa `c28a6e02-e99e-4deb-babc-82a0203b9588` abrió Reglas, cerró y
volvió a abrir. En ambas aperturas el mapa quedó disponible: la primera dentro
del mismo segundo del registro y la segunda al segundo siguiente. Con la
resolución de un segundo del log, la preparación local tardó menos de dos
segundos en ambas, frente a los 12–14 segundos del inventario anterior.
La segunda conservó `ready=yes`, `valid=yes` y todas las filas de la generación
actual mientras continuaba la transmisión diagnóstica. No hubo errores de
expresiones GUI en esta sonda.

Esta prueba usa callbacks nativos instrumentados; no cambia reglas ni inicia
una partida. Comprueba el estado del motor, pero no acredita pulsaciones físicas
ni lectura oída. Sus tiempos corresponden a la preparación local del motor.


## Confirmación del jugador — 3 de octubre de 2026

Tras instalar 0.1.21, el jugador confirmó: «Perfecto. ahora funciona». Esta
confirmación corresponde al problema de la segunda apertura y la demora de
carga tratado en esta entrega. Se registra como confirmado por el jugador
en su recorrido con lector. No aporta una medición de la latencia de voz ni
una nueva comprobación individual de cada atajo, regla, categoría o preajuste.
La confirmación anterior de edición, Aplicar y persistencia sigue documentada
en 0.1.17. Personajes en CK3 1.20.0.3 conserva su validación pendiente.
