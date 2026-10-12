# Sonda del menú de interacciones y de la barra lateral — 0.3.8

Estado: **probada por el jugador (sesión 438c4dd5) y retirada**; sus resultados
están en la entrega [interacciones-barra-lateral-0.3.8.md](interacciones-barra-lateral-0.3.8.md).
Preparó la entrega 0.3.8 según
[evaluacion-interacciones-2026-10-12.md](evaluacion-interacciones-2026-10-12.md).
No añade lectura: lo observado va en el mensaje AACZ1 de debug.log (parte
`|sonda=…`) y en reader.jsonl (teclas Aplicaciones y Q). Módulo
`tools/interaction_probe.py`.

## Decisiones del jugador (12 de octubre de 2026)

- El menú de interacciones se abre con **Aplicaciones y Mayús+Intro**.
- **Ctrl+Mayús+Q** enfoca la barra lateral y, si está oculta, primero la muestra.
  Mayús+Q (ducados de iure), Ctrl+Q (gobiernos) y Alt+Q (fijar) son del juego y
  se conservan.
- Textos fieles al juego («Jugadores fijados»); la vista de títeres entra en 0.3.8.

## Preguntas y cómo responde la sonda

| Pregunta | Instrumento | Dónde se lee |
|---|---|---|
| ¿Abre `DefaultOnCharacterRightClick(CharacterWindow.GetCharacter.GetID)` el menú desde F1? | Mayús+Intro en F1 | `tecla:mayus_intro:…` y después `im:1` |
| ¿Qué clase de ventana activa el menú? | AACZ1 de siempre | `C… I… L…` con `im:1` |
| ¿Sigue un latido dentro de la raíz la apertura del menú? (no tiene `_show`/`_hide` propios) | latido `aac_zp_im_beat` y vigilante del HUD | `im:1` / `im:0` |
| ¿Qué expone el menú? | `imi:` nombre, categorías, «Más…» visible/elementos; `imp:` títeres y vista activa; `imf:` filtro y fuera de alcance | AACZ1 |
| ¿Nombre de la tecla Aplicaciones en el motor? | `gui/aac.shortcuts` con `apps`, `application`, `menu`, `context_menu`; un receptor por nombre en F1 | `tecla:apps_<nombre>:…` en AACZ1; `key: apps` en reader.jsonl; nombres no válidos o archivo no cargado en error.log |
| ¿Carga el motor un catálogo `.shortcuts` propio de un mod? | el mismo archivo | si no lo carga, error.log dirá que `aac_probe_apps_N` no existe |
| ¿Cuándo se dibuja la barra? | `_show`/`_hide` de la raíz (`L`), del contenido que ocultan las ventanas derechas (`I`) y latido en la raíz (`B`) | `ol:L1I1B1` |
| ¿Funciona Ctrl+Mayús+Q? ¿Cambia el modo de mapa (Ctrl+Q o Mayús+Q)? | dos receptores exclusivos en el HUD; con la barra sin dibujar llama a `ToggleGameView('outliner')` | `tecla:ctrl_mayus_q_mostrar:…` o `ctrl_mayus_q:…`, `mapa:` |
| ¿Pliega Ctrl+1…4 en F1 también los grupos de la barra? | grupos desplegados y recuentos desde la raíz de la barra | `cat:1011000 n:0,0,3,6,0,0,0` (orden: fijados, jugadores, ejércitos, posesiones, residencia, posesiones fijadas, títulos fijados) |

La letra final de `tecla:` alterna (`a`/`b`) en cada pulsación para que cada una
produzca un mensaje. Los receptores de F1 solo actúan con la ficha abierta y,
como todo atajo de fondo, se ceden durante un evento.

El volcado de tipos no hace falta: el de `runtime/api-1.20.0.3-research/logs/data_types`
(3 de octubre de 2026) ya tiene las funciones de títeres
(`GetAvailablePuppets`, `IsPuppetViewActive`, `SelectPuppet`,
`PreviewPuppetInteractions`, `InteractionItem.IsPuppetInteraction`…). El de
`runtime/probe` (23 de septiembre) es anterior a 1.20 y no debe usarse.

## Recorrido para la prueba física

Con la partida cargada y en pausa. Tras cada paso, esperar unos dos segundos.
La sonda no habla: el menú y la barra no se leen todavía.

1. **Q**: oculta la barra lateral del juego (visible al cargar).
2. **Ctrl+Mayús+Q**: debería volver a mostrarla.
3. **Ctrl+Mayús+Q** otra vez: no debería hacer nada (la barra ya está).
4. **F1** (tu personaje). Esperar a que la ficha se lea.
5. **Ctrl+2** y después **Ctrl+1**: pestañas de F1; la sonda dirá si la barra
   también pliega grupos.
6. **Mayús+Intro**: debería abrir tu menú de interacciones. **Escape** una vez:
   anotar si se oye que se cierra F1 (la sonda dirá qué se cerró).
7. Con F1 abierta, la tecla **Aplicaciones** (no Mayús+F10). Después **Escape**
   una vez.
8. En F1, ir a un pariente o al cónyuge y pulsar **Intro** para abrir su ficha.
   Allí, **Mayús+Intro**; después **Escape** una vez.
9. Cerrar F1 y abrir **F2**: la barra se oculta tras la ventana derecha. Cerrar F2.
10. Decirme cuándo has terminado. No hace falta cerrar el juego.

## Qué revisar después

- debug.log: líneas `AACZ1|…|sonda=…` en orden; `console.cpp:1245`.
- error.log: `aac.shortcuts`, `aac_probe_apps`, `aac_zp_`, `Outliner`,
  `CharacterInteractionMenuWindow`.
- reader.jsonl: `key_input` con `apps` y `q` (modificadores), lectura de F1 tras
  Mayús+Intro (si el Intro de la ficha actuó también) y tras Escape.

## Prueba del jugador: sesión 438c4dd5 (12 de octubre de 2026, 13:03–13:06)

Sin `console.cpp:1245`; error.log sin errores del mod salvo los de la sonda de
Aplicaciones. Resultados:

1. **Mayús+Intro en F1 abre el menú** (`DefaultOnCharacterRightClick` con el
   personaje mostrado): «Rey Harold de Inglaterra cat=16» y, desde la ficha de su
   hijo, «Godwine cat=16». El Intro de la ficha no actuó a la vez (F1 no anunció
   nada).
2. **El menú no activa ninguna clase de ventana** (`C0 I0 M0 R0 S0 N0 F0`, solo
   `L1` de F1). `NATIVE_BLOCKER` no lo ve: la hoja tendrá que usar el **latido**,
   que siguió la apertura y el cierre en menos de un segundo (`im:1`/`im:0`).
3. **Escape cierra solo el menú**; F1 sigue abierta (confirmado por el jugador).
4. Sin títeres para Harold ni Godwine (`imp:0 vista=0`), sin filtro y dentro del
   alcance. `mas=0/0`: el contenedor «Más…» solo aparece al pulsar una fila «N
   más…» (en la captura, «1 más…», «3 más…»).
5. **16 categorías por estar en `-debug_mode`**: la captura muestra
   «DEPURACIÓN: principal», «DEPURACIÓN: caminos al poder», «DEBUG: Papal Mayhem»
   con interacciones como «¡Matar al personaje!». Al abrir el menú, el juego
   evalúa `debug_change_the_christian_church:is_valid` y escribe 7 errores de
   script propios en error.log (no son del mod). `CharacterInteractionCategory`
   no expone su clave (solo nombre, color, icono, descripción): las categorías de
   depuración no se distinguen sin mirar el texto.
6. **Tecla Aplicaciones: no funciona.** El gancho la vio (`key: apps`), pero el
   motor **no carga `gui/aac.shortcuts`** («Failed finding shortcutname
   'aac_probe_apps_1…4'», `pdx_gui_shortcut_manager.cpp:409`). Además, la tabla de
   nombres de teclas de `ck3.exe` (`pdx_input`: PAGE_UP, DEL, KP_DIVIDE, LOS, ROS,
   LCTRL…) **no tiene ningún nombre para Aplicaciones** (ni APPS, APPLICATION ni
   MENU), así que tampoco funcionaría sustituyendo `shortcuts.shortcuts`.
7. **Barra lateral**: la marca de `_show`/`_hide` de la raíz y el latido siguen Q y
   Ctrl+Mayús+Q (`L0 B0` al ocultarla, `L1 B1` al mostrarla). La del contenido
   (`I`) no se fija al cargar (`I0` con la barra visible): no sirve.
8. **Ctrl+Mayús+Q funciona** y no cambia el modo de mapa (`mapa:realms` todo el
   rato); la segunda pulsación solo se registró.
9. **Ctrl+2 y Ctrl+1 en F1 cambian solo las pestañas de F1** («Pestaña Relación»,
   «Pestaña Familia»); los grupos de la barra no cambiaron (`cat:1111000`).
10. Grupos de la barra: fijados, jugadores, ejércitos y posesiones desplegados;
    recuentos 0, 1, 3, 6 (un jugador aunque la partida es de uno).
11. No se abrió F2: falta comprobar la barra con una ventana derecha.

## Verificación técnica

`tests/test_interaction_probe.py` (7 pruebas): nombres libres en el catálogo y en
todas las `.gui`; latido del menú con sus datos y vigilante; ciclo de vida, latido
y grupos de la barra; receptores de F1 (solo con la ficha abierta, Mayús+Intro
frente a Aplicaciones, `DefaultOnCharacterRightClick` con el personaje mostrado);
Ctrl+Mayús+Q exclusivo por modificadores y por estado de la barra; parte
`|sonda=` del mensaje AACZ1; compilación completa con versión, catálogo, cesión
durante eventos e inventario del instalador. `companion/keyboard_trace.py`
registra además Aplicaciones (`apps`) y Q (`q`).
