# Sonda de la vista del ejército y del combate — fase 1 (10 de noviembre de 2026)

Fase 1 de `docs/diseno-vista-ejercito-2026-11-10.md`. Estado: **implementada y comprobada técnicamente; sin instalar ni
probar por el jugador**. No cambia lo que el mod anuncia.

## Reconocimiento (sin tocar el juego)

`tools/survey_window.py` sobre los `.gui` de CK3 1.20.1.2 (en `D:\SteamLibrary`):

- `combat_window`: contexto `CombatWindow` en 134 sitios, **ninguno en la raíz**; sus estados `_show` y `_hide` solo animan
  posición y sonido: **no escriben ninguna variable**. Receptores nativos: solo los de `buttons_window_control` (Alt+Q, B,
  Retroceso, N, Escape). No choca con las teclas de las hojas.
- `army_window`: raíz con `datacontext = [ArmyWindow.GetArmy]`. Su `_show` escribe `county_view_open` y
  `hide_bottom_left_HUD`, y `_hide` las borra. Receptores H, G, B, N, Alt+F, F, Alt+R y J. `Intro` y `Alt+C` solo chocan en
  `attach_to_army_window` (`select_button`).
- El juego consulta `IsGameViewOpen('army')` (`map_icon_layer_templates.gui`). Para el combate no hay ninguna consulta
  equivalente en los `.gui`: el nombre de la vista **se desconoce**.
- Getters de `CombatWindow` que el diseño quiere leer: `GetLeftCommanderTraits`, `GetRightCommanderTraits`,
  `GetLeftSideMaaTypes`, `GetRightSideMaaTypes`, `IsAttackerOnLeftSide`, `GetAdvantage`, `IsCombatInPursuitPhase`. Los
  datos del comandante dependen de `Character.IsValid`: **pueden faltar**, y se leerán solo con `trigger_when` seguro.
- Salidas guardadas en `out/probe-army/army.txt` y `combat.txt`.

## Instrumentación

La sonda AACZ1 (`main_tab_sheet.window_probe`) añade al final de su mensaje:

`|ejercito=0 combate=0 combate_w=0 hudizq=0`

- `ejercito`: `IsGameViewOpen('army')`.
- `combate` y `combate_w`: `IsGameViewOpen('combat')` e `IsGameViewOpen('combat_window')`, dos suposiciones del nombre.
- `hudizq`: `hide_bottom_left_HUD`, que `army_window` activa en `_show` y `combat_window` no.

AACZ1 sale cuando cambia cualquiera de sus campos, así que cada apertura y cierre deja una línea en `logs/debug.log`.
Comprobado: `test_events` (sonda AACZ1) y `test_expression_budget` pasan (120 s). La suite completa no se ha ejecutado.

## Prueba del jugador (cuando la autorice)

Instalar con `dev_install.bat` y arrancar con `dev_start.bat`. En una partida con un ejército:

1. Seleccionar un ejército **quieto** desde la barra lateral (Ctrl+Mayús+Q), esperar unos segundos y pulsar Escape.
2. Repetirlo con uno **en combate** (como el 1º Ejército de Úlster de la sesión cd085aa5) y pulsar Escape.
3. Con un ejército en combate seleccionado, dejar que la batalla termine y observar si cambia de ventana.

Qué se mirará en `debug.log` (líneas `AACZ1`) y en `reader.jsonl`:

- Si `modo=normal` sigue en 1 con cada ventana abierta (si pasa a 0, hay que declararla con `gui_mode`).
- Qué clases `C I M R S N F L` activa cada ventana y cuál de `combate` o `combate_w` se pone a 1 (si ninguna, el nombre es otro).
- Si `hudizq` se pone a 1 solo con el ejército, y si Escape cierra de una vez o hacen falta varias pulsaciones.
- Si el emisor sigue publicando (sin mensajes obsoletos rechazados) y si aparece `console.cpp:1245`.

## Resultado de la primera prueba (sesión e75ce1fe, 10 de noviembre de 2026, 12:17–12:19)

Tres selecciones de «1º Ejército de Úlster» desde la barra lateral, **todas con el ejército «En movimiento» o «Parado»; ninguna en
combate**. Por tanto solo está respondida la mitad de `army_window`.

- `army_window` abierta: `ejercito=1` y `hudizq=1` a la vez, y se ponen a 0 al cerrarla. Confirmado.
- Clases `C I M R S N F L`: todas a 0 con ella abierta. No activa ninguna clase de ventana.
- Modo de la interfaz: `modo=normal1` todo el tiempo. **No cambia el modo**; no hace falta `gui_mode`.
- El foco de hojas se queda en `outliner`. Escape: **una pulsación cierra la ventana del ejército** y la siguiente cierra la
  barra lateral («Campaña.»).
- El emisor siguió publicando; un mensaje obsoleto rechazado (12:18:18, normal) y **0 apariciones de `console.cpp:1245`**.
- `combate` y `combate_w` siguieron en 0 siempre: sin combate abierto no dicen nada sobre si el nombre es correcto.

## Resultado de la segunda prueba (misma sesión e75ce1fe, 12:21:44–12:21:56)

Partida recargada. «1º Ejército de Úlster… En combate.» seleccionado con Intro a las 12:21:49 (el mod dijo «Ejército seleccionado.
Su ventana aún no se lee.»).

- `combat_window` abierta (12:21:50–12:21:51): **`combate=1`**, `combate_w=0`, `ejercito=0`, `hudizq=0`. El nombre de la vista es
  `combat`; `combate_w` sobra.
- Clases `C I M R S N F L`: todas a 0. `modo=normal1`: **no cambia el modo**. El foco de hojas sigue en `outliner`.
- No escribe `hide_bottom_left_HUD` (`hudizq=0`), como decía el reconocimiento.
- **Transición**: a las 12:21:54, con la partida corriendo (Espacio a las :52), la batalla terminó y CK3 sustituyó la ventana de
  combate por la del ejército sin ninguna tecla del jugador: `combate=0`, `ejercito=1`, `hudizq=1`. El mod no dijo nada. La ventana
  de combate solo estuvo abierta unos 4 s.
- Sin `console.cpp:1245`. Los dos `clock_stale_rejected` son del reloj tras Espacio (normales). Espacio siguió anunciando
  («Corriendo», «En pausa») con la ventana abierta.
- **No se probó Escape con la ventana de combate** (el jugador no lo pulsó); sigue sin saberse cuántas pulsaciones hacen falta.

## Resultado de la tercera prueba (misma sesión e75ce1fe, 12:26:06–12:26:21)

Partida recargada otra vez; mismo ejército «En combate», seleccionado a las 12:26:09; Espacio a las :14 (corriendo) y Escape a las :15.

- `combate=1` de las 12:26:11 a las :12. **Una sola pulsación de Escape cerró la ventana de combate** (a las :16 `combate=0` y
  `ejercito=0`: no la sustituyó la del ejército, porque la batalla no había terminado o no se reabrió en los 3 s siguientes). La segunda
  pulsación (:17) cerró la barra lateral («Campaña.»), como con la ventana del ejército. `modo=normal1` y clases a 0 todo el rato.
- Sin `console.cpp:1245`. Espacio volvió a anunciar «Corriendo» y «En pausa».
- Lo visto a las 12:25:40 confirma que **la ventana del ejército que sustituye al combate se queda abierta** hasta que se cierra a mano
  (llevaba abierta desde las 12:21:54).

Cerrado: Escape cierra una ventana por pulsación en las dos. Sin probar: si la ventana de combate se reabre sola con la batalla en curso
pasados unos segundos (solo se observaron 3 s).

Fase 1 **concluida**; el diseño se mantiene sin cambios.
