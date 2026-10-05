# Nueva partida sin foco — 0.1.41

El jugador informó de un bloqueo al abrir Nueva partida en 0.1.40.
La sesión `4239464f-17fa-4404-b5f3-d33a18403340` registra la activación
nativa de Nueva partida, `bookmarks_active=true`, `main_active=false`, pero
`window` y `bookmarks_focus` vacíos. No se publicó ninguna transición AACW1
ni lectura de la nueva pantalla. El lector conservó su última instantánea
del menú principal. Eso no representa el foco vivo posterior.

El motor siguió publicando diagnósticos y un callback del bloqueador de Intro
hasta las 16:38:25; registró el cierre solicitado por el sistema a las 16:38:36.
Los archivos de errores del motor, avisos GUI y stderr del lector están vacíos.
No hay entrada al navegador geográfico en esta sesión. La evidencia identifica
una falta de inicialización semántica, pero no permite atribuirla al filtrado
ni determinar por qué no se ejecutó la transición del observador.

## Corrección

Al terminar la animación nativa de apertura, después de activar el adaptador,
se solicita explícitamente `aac_initialize_<ventana efectiva>` mediante
`PdxGuiTriggerAllAnimations`. Cada observador dispone además de un estado
`trigger_on_create`. Se conserva `_show` para las transiciones de visibilidad.
Así se cubre tanto la creación como la activación posterior de la pantalla,
sin depender exclusivamente de que un widget inicialmente visible reciba `_show`.

Antes de modificar datos, cada estado comprueba que Nueva partida está activa,
que sigue siendo la ventana efectiva y que aún necesita esa transición.
La autorización se captura antes de cambiar la ventana. Un segundo callback
no incrementa la generación, no borra el mensaje pendiente y no reinicia el foco.
Los callbacks tardíos con la pantalla cerrada o con otro modal no actúan.
Se conservan los filtros y la organización geográfica de 0.1.40.

## Comprobaciones

La nueva reproducción ejecuta la apertura del padre sin ejecutar `_show` de
sus observadores, tanto con tutorial como sin él. Comprueba ventana, foco,
mensaje AACW1, reapertura, inicialización temprana, duplicados y cierre.
Las pruebas previas comprueban además el rechazo de callbacks de otro modal.

Pasan 24 pruebas enfocadas de las bases de Nueva partida y 211 de la suite
general. Instalada 0.1.41 con el juego cerrado; verificados 19 archivos contra
el recibo y las fuentes de instalación. La comprobación
automatizada no acredita el recorrido físico con teclado y lector; queda
pendiente una nueva prueba del jugador.

[Evidencia de la sesión y de instalación](evidencia/correccion-nueva-partida-0.1.41.json).

## Revisión posterior

El recorrido de 0.1.41 fue revisado antes del commit: apertura de Nueva partida,
navegación por regiones y títulos, con 264 anuncios aceptados y sin errores
del adaptador observados. [Alcance y evidencia](validacion-regiones-0.1.41.md).
