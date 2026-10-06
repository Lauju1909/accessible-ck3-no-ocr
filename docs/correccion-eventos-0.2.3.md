# Eventos 0.2.3: recuperación del transporte y prueba del jugador

La versión 0.2.2 añadió una raíz al HUD para el emisor persistente. Esa
ubicación produjo una regresión: no se recibían mensajes de campaña/evento.
0.2.3 sitúa el emisor dentro de la raíz nativa `meta_info`, independiente del
reloj. Una prueba comprueba tanto esa ubicación como la conservación de las
raíces originales. Las 26 pruebas de eventos pasan; la generación e instalación
verificaron los 149 archivos del inventario.

## Evidencia de la prueba física

Sesión instalada: `80a21200-d96b-4f43-9031-065c44aa7501`.
Run: `e21a0b10-86b7-4166-a727-5e28761cd3ed`.
Fuentes: `aac-dev-logs/current/reader.jsonl` y `logs/error.log` del perfil
real de CK3. La prueba corresponde a 0.2.3 experimental.

- Ctrl+Intro físico inicia la partida a las 08:41:41 UTC.
- Primera lectura aceptada: descripción, generación 6/revisión 3, a las
  08:41:47. Incluye el contexto evaluado de la Contienda ibérica, fase de
  Oportunidad, participación del jugador y efectos.
- Se leen posteriormente el título «La Contienda ibérica», la descripción
  y la opción «¡Asumir el destino!».
- Alt+E anuncia expansión (revisión 23). El tooltip se lee como fila
  independiente (revisión 34), incluidos efectos inmediatos y peso de IA.
- No hay errores de decodificación/protocolo, escapes GUI ni localización
  de contienda; stderr está vacío. Se rechazan siete mensajes obsoletos.

## Pendientes constatados

El título no es la primera lectura. El Intro físico sobre la opción a las
08:43:02 pasa el hook, pero no llega después un mensaje de campaña: el registro
no confirma la activación ni el cierre del evento. Shift+Z posterior sigue
bloqueado por el foco de evento. La consola registra 20 errores indicando que
no se pueden añadir comandos mientras sigue ejecutándolos. Es necesario
corregir la reentrada del transporte y verificar la activación/cierre nativos.

La lectura recuperada no demuestra que todo el flujo de eventos esté resuelto.
Los intentos anteriores mediante teclado inyectado no confirmaron activación;
no constituyen por sí solos evidencia de una regresión del teclado físico.
