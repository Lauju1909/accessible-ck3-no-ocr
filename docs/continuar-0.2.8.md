# Continuar con Intro 0.2.8

Estado: **rediseñado tras la primera prueba física; comprobado técnicamente; pendiente de nueva prueba.**

## Prueba f52579ef (primera implementación): fallo

Con el foco en «Continuar» (confirmado por `last_snapshot` y por el contexto del
callback), Intro activó **Nueva partida** (`main_new`) en las tres pulsaciones;
`main_continue` nunca se disparó. Causa: el `shortcut` dinámico no se reevalúa.
Tras mover el foco a Nueva partida, `confirm` quedó registrado en ese botón y no se
retiró al volver a Continuar. Es la misma lección de 0.1.5/0.1.6. La Nueva partida de
0.1.41 arrastraba el mismo fallo latente: Intro en Continuar tras haber pasado por
Nueva partida iniciaba Nueva partida.

## Diseño final (sustituye al atajo dinámico)

- Ningún `shortcut` dinámico. `aac_confirm_continue` y `aac_confirm_new` son botones
  invisibles, hijos de los botones originales, con `shortcut = confirm` fijo,
  `enabled` según `aac_active` y el foco, y `onclick` = acción nativa
  (`FrontEndLoadView.OnContinue` / `FrontEndMainView.OnNewGame`). Como hijos heredan
  visibilidad, habilitación y contexto: DLC ausente o sin partidas los inutiliza.
- `aac_block_confirm` queda habilitado solo cuando el foco no es `new` ni `continue`;
  una prueba comprueba que, para cada foco, exactamente un receptor de `confirm` está activo.
- Diagnóstico: `main_continue_enter` y `main_new_enter` (AACD1) en los receptores.
  La compañera anuncia «Continuando partida» con `main_continue` o `main_continue_enter`.
- Pendiente de demostrar: que un botón hijo con `shortcut` reciba Intro. Si el registro
  nuevo no muestra `main_continue_enter`, el plan alternativo es un receptor hermano.

## Prueba e38eea26 (diseño final): Intro funciona, aviso corregido

Intro con foco en Continuar cargó la partida (Campaña a los 13 s, Alt+X y Nueva partida
con Intro tras volver al menú). Bugs hallados en el registro:

1. **Sin aviso durante la carga (13 s de silencio).** `main_continue_enter` sí se activó,
   pero su mensaje AACD1 salió del búfer solo al volver al menú, porque el menú y su
   emisor desaparecen al cargar. Un aviso basado en ese callback es imposible o llega tarde.
   Ahora la compañera usa la marca nativa `Setting idler 'Load Save'` de `debug.log`
   (~1 s después de Intro, independiente de la GUI): «Continuando partida» si hubo Intro
   reciente con foco en Continuar y, si no, «Cargando partida» (p. ej. desde Cargar).
   Clase `LoadWatch`; registro `game_loading` en `reader.jsonl`.
2. **16 errores «Ventana AACD1 inválida».** `aac_window` vale `campaign`/`event` tras jugar
   y se filtra a los diagnósticos del menú al volver; la compañera no lo admitía. Se admiten.
3. Sin efecto: `FRONTEND_CONTINUE_TT` (pdx_data_localize.cpp:161) ya existía desde 0.1.x;
   sin `console.cpp:1245`; los duplicados `*_stale_rejected` son el reenvío único previsto.

Observación fuera de alcance: Alt+X lee «Earldom de Dubhlinn» (nombre del tipo de título
de la localización del juego para ese condado).

## Prueba 061f3ec8: aviso tardío y Intro en Campaña

Dos cargas con Intro: correctas (Campaña a los 18 y 15 s). Sin errores de protocolo,
sin `console.cpp:1245` y sin los «Ventana AACD1 inválida». Bug: «Continuando partida»
sonó 9 y 7 s después de Intro. El motor escribe la marca `Load Save` ~3 s tras Intro,
pero `debug.log` no se vuelca hasta que llegan más mensajes. Ahora `LoadWatch.key`
anuncia al pulsar Intro con el foco `continue` y el control habilitado (los datos del
control que el jugador oyó); la marca solo confirma (`game_load_confirmed`) y sin Intro
previo anuncia «Cargando partida» (carga desde Cargar). Si el botón está deshabilitado
(DLC ausente, sin partidas) Intro no anuncia nada.

**Abierto, sin causa demostrada:** las tres veces que se pulsó Intro en el foco
«Campaña» (sin eventos, `can_activate: false`), CK3 escribió un guardado
(`Savegame time 0`) en el mismo segundo y volvió al menú o se cerró. El hud generado
no contiene ningún `confirm`; los receptores de Intro de este cambio solo existen en
`frontend_main.gui`. Pendiente de aclarar si es una salida deliberada del jugador.

## Diseño original (descartado)

## Motivo

Cada prueba obligaba a crear una partida nueva. Continuar ya se leía y recorría con
las flechas, pero el mod retiraba sus atajos nativos (`confirm`, `confirm_2`) y los
bloqueadores se tragaban Intro. Ahora Intro sobre «Continuar» carga la última partida.

## Diseño

- Mismo mecanismo que Nueva partida (`new_game.py`): el `continue_button` original
  recibe un atajo dinámico, `confirm` solo si `aac_active` y `aac_focus == continue`,
  y `tab_14` (sin tecla) en otro caso. Se conservan `onclick = FrontEndLoadView.OnContinue`
  y `enabled = Not(SaveGameItem.HasMissingDLCs)`: una partida con DLC ausente sigue bloqueada.
- `aac_block_confirm` cede con foco `new` o `continue` mediante `enabled`.
  `aac_block_alt_confirm` (Alt+C) sigue bloqueado.
- Sin partidas guardadas el botón activo es invisible y `continue_button_disabled` está
  deshabilitado y sin atajo: Intro no hace nada.
- Receptor de diagnóstico `main_continue` (AACD1) sobre `continue_button`.
- La compañera dice «Continuando partida» solo al recibir ese callback nativo
  (`continue_notice` en `companion/gui_diagnostics.py`), con el contexto `main`, foco
  `continue` y menú activo. No se anuncia por la mera pulsación de Intro, para no
  prometer una carga que no ocurre. Queda en `reader.jsonl` como `continue_game`.

## Pruebas técnicas

`tests/test_new_game_enter.py` (atajo, bloqueadores, callbacks nativos conservados) y
`tests/test_gui_diagnostics.py::ContinueNoticeTests`.

## Pendiente de prueba física

1. Menú con foco inicial «Continuar»: Intro anuncia «Continuando partida» y carga.
2. Con foco en otra opción, Intro no continúa.
3. Tras cargar: «Campaña», reloj (Shift+Z) y eventos pendientes al cargar.
4. Revisar en `reader.jsonl` el registro `gui_diagnostic` con `target: main_continue`.
5. No demostrado: si el atajo dispara el estado `_mouse_release` (`PreContinueSaveCheck`).
   En el juego original Intro ya activaba Continuar.
