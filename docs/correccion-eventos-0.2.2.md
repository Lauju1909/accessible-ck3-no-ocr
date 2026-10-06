# Corrección de eventos 0.2.2

La prueba del jugador del 6 de octubre de 2026, ejecución
`7a115947-4e1c-458a-a817-5c5b70772672`, utilizó 0.2.1 con sesión
`77644836-2a7b-48b1-820f-e24ab40688fb`. La compañera rechazó dos veces
la descripción de la Contienda ibérica, a las 07:30:36 y 07:30:54 UTC,
con `AACE1: Descripción de colección con caracteres de control.`

## Causas y correcciones

- El encabezado nativo de efectos emplea `U+0015 S`. Se reconoce ese formato
  concreto y se conservan su texto, enlaces, párrafos, cantidades e iconos.
  Las marcas desconocidas continúan produciendo un error diagnosticable.
- Los separadores `\n` insertados en expresiones GUI producían errores del
  lexer y barras sueltas. Se utiliza la localización nativa `double_line_break`.
- `Localize('STRUGGLE_START_EVENT_DESC')` no recibía los contextos Struggle y
  StrugglePhase. El registro mostraba huecos en participación, nombre y fase.
  El adaptador captura estos valores desde el componente nativo y genera dos
  claves propias a partir de los textos instalados. Sus expresiones leen los
  valores capturados; se conservan los formatos y conceptos originales.
  Los nueve archivos de origen tienen hashes congelados. No se sustituyen
  las claves originales ni se guarda una copia del texto del juego en el código.
- El productor podía dejar de estar visible al actualizar su propia firma,
  antes de terminar el envío. Había además emisores concurrentes y errores de consola
  reentrante. Las filas ahora toman muestras con un temporizador estable y
  depositan mensajes en una cola. Un único emisor de eventos entrega primero
  la transición de ventana y después la instantánea más reciente.
- La recuperación de campaña dependía del ciclo de visibilidad de un hijo del
  reloj. El observador y emisor son ahora un widget independiente del panel del
  reloj. La vuelta exige observar la campaña y la desaparición del evento;
  conserva la protección entre eventos consecutivos y no modifica la pausa.

## Comprobaciones

Se reprodujeron los 15 mensajes AACE1 reales del registro con el decodificador
corregido: cero errores, incluidas las dos descripciones antes rechazadas.
Se conservaron los encabezados de efectos y el coste de mercenarios de -30.0 %.
Esta reproducción verifica la lectura, no repara los campos que ya llegaron
vacíos en la sesión antigua.

Pasan 26 pruebas de eventos y 30 de protocolo, colecciones, iconos, teclado y
reloj. Se revisaron 2418 expresiones generadas de eventos/foco, sin escapes GUI
inválidos ni paréntesis desequilibrados. La validación viva del título inicial,
los valores completos de contienda y la recuperación de campaña sigue pendiente.

Pasan también las 25 pruebas de instalación, migración, reversión y conservación
de archivos ajenos. Se corrigió durante ellas la retirada de la carpeta vacía
de localización. Evidencia aislada:
`runtime/dev-install-tests/0bdec58f-b48e-4883-83c2-592e624c08a1/`.

Instalada en el perfil habitual de OneDrive con sesión
`9a7dc5ab-aa06-45f3-aef6-bb78c1d60e44`. El recibo verificó la migración de
140 a 149 archivos gestionados y los hashes instalados. La evidencia previa
se conserva en `runtime/event-fix-0.2.2-evidence/`; no se inició el juego ni
se reiniciaron sus registros durante la corrección.

Para probar: iniciar con `dev_start.bat`, entrar en la partida y escuchar el
título; bajar a la descripción y comprobar participación, nombre y fase;
recorrer opción y consecuencias mediante Alt+E; activar la opción y comprobar
el regreso a campaña con Shift+Z. No usar las pruebas de decodificación como
confirmación del recorrido físico con NVDA.
