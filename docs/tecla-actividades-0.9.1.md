# Mayús+F9 abre Actividades (0.9.1)

Pedido del jugador (5 de diciembre de 2026): CK3 1.21 dio F9 a Decisiones y dejó Actividades sin tecla (solo el botón del HUD),
así que la lista de actividades y el planificador (0.7.15 y 0.7.16) quedaron fuera de su alcance. Propuesta del jugador: la misma tecla
con Mayús. Pendiente anotado en [port-ck3-1.21-0.9.0.md](port-ck3-1.21-0.9.0.md).

## Implementación

- **Botón nativo, no un receptor propio.** `activity_list_sheet.adapt_hud_key` añade `shortcut = _shift_f9` al blockoverride
  `maintab_button` de `tab_activities` en `hud.gui`. Conserva su `onclick` (`ToggleGameView('activity_list_window')`), su `down` y su
  tooltip: la misma tecla abre y cierra la ventana, como el clic. Es el patrón del juego: Decisiones lleva `shortcut = decision_window` en
  el mismo bloque y la corte real va en Mayús+F2 junto a Mi señorío (F2); el libro de cuentas, en Mayús+F1 junto a F1.
- **La hoja no cambia**: sigue a la ventana por `IsGameViewOpen('activity_list_window')`, de modo que se anuncia al abrirse como con F9
  en 1.20.
- **Guardas del generador** (`activity_list_sheet.build`): `_shift_f9` debe existir en `shortcuts.shortcuts` como `shift+f9`, ninguna
  tecla con nombre del juego puede valer `shift+f9`, ningún `.gui` del juego puede recibirla (`free_key`, como la guarda de Mayús+Z) y el
  botón debe reconocerse (clic, padre `tab_activities`, tooltip `ACTIVITY_LIST_BUTTON`) y no tener ya tecla.
- `DISABLE_SHORTCUT_ACCESS_FOR_WINDOW_NAMES` (`common/defines/graphic/00_graphics.txt`) enumera las teclas con nombre de las pestañas
  principales; la corte real (Mayús+F2) tampoco está en la lista, así que no se imita.
- **Contrato**: `activity_list` declara `shortcuts.window = 'Mayús+F9 abre y cierra Actividades (botón nativo del HUD)'`.
- **Compañera**: `keyboard_trace.KEYS` registra F9 (`0x78`), solo para diagnóstico; la guarda de eventos (`EventKeyGuard`) no depende de
  esa lista.

## Lo que hay que comprobar en el juego

Los precedentes del proyecto no zanjan si un atajo sin modificador del juego (F9, Decisiones) se dispara también con Mayús: la Z nativa
cede con Mayús y Alt desde 0.2.10 por precaución, pero la prueba de la corte real (0.6.23) con Mayús+F2 solo abrió la corte. En
`reader.jsonl`, tras un `key_input` `f9` con `shift: true`, debe abrirse la hoja `activity_list` (AACAL1) y **no** la de Decisiones. Si
se abren las dos, el receptor de `decision_window` debe ceder con Mayús, como la Z de `campaign_clock` (gemelo invisible con
`enabled = Not(IsShiftDown)`).

## Pruebas

`tests/test_activity_sheets.OpenKeyTests` (4): el botón recibe Mayús+F9 una sola vez y conserva clic, `down` y tooltip, y el resto del
HUD no cambia; la tecla está libre en el juego y Decisiones sigue en F9; el generador rechaza un botón con tecla o no reconocido; el
`hud.gui` de una generación completa tiene un único receptor. Versión `0.9.1-experimental` en los cuatro módulos que la comprueban.

## Prueba del jugador (sesión `ff092854`, 5 de diciembre de 2026)

**Confirmado**: a las 05:29:02, Mayús+F9 (`key_input` `f9`, `shift: true`) abrió Actividades y la hoja habló («No tienes actividades en
curso. Puedes celebrar o unirte a una actividad»); Abajo leyó «Actividades grandiosas (1)» y Escape volvió a Campaña. No se abrió
Decisiones: en CK3 la F9 sin modificadores no se dispara con Mayús, como F1/Mayús+F1. Una primera prueba sin Mayús+F9 registrada
(solo F9 sin Mayús, que abrió Decisiones) mostró el valor de trazar F9. Sin `console.cpp:1245` ni errores del mod.
