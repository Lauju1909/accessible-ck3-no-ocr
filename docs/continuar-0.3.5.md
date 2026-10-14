# Continuar: lectura de F3, F4, F5, F6 y F8 (0.3.5)

Continuamos Alfred's Accessible CK3 en `D:\repos\ck3`. Lee primero `CLAUDE.md` y
`AGENTS.md` (la sección de 0.3.4 está arriba). Después, en este orden:

1. `docs/motor-hojas-0.3.4.md`: motor de hojas 0.3.4 (commit 53bf725). Registro
   `tools/campaign_sheets.py`, `NestedRows`, `Scalar.action`, `Rows.available`,
   `yields`, `NativeKey`, auditoría de atajos, receta para una hoja nueva y la
   prueba de regresión 2246f8b9, sin fallos.
2. `docs/evaluacion-reutilizacion-2026-10-10.md`: sobre todo las secciones
   «F3, F4, F5, F6 y F8: comparación» y «F3 (Ejército): lo ya investigado». No
   repitas esa investigación.

## Tarea

Entrega **0.3.5**: solo lectura de F3 (Ejército, `military_view`), F4 (Consejo,
`council_window`), F5 (Corte, `court_window`), F6 (Intriga, `intrigue_window`) y
F8 (Decisiones, `decisions_view`), más el detalle de la decisión
(`decisiondetail_view`, vista `decision_detail`, contexto `DecisionDetailView`)
como segunda hoja pequeña para poder tomar decisiones.

## Decisiones ya tomadas por el jugador

- Primero solo lectura. Las acciones (contratar, asignar tareas…) van en
  entregas posteriores, salvo Intro sobre personas (abre F1, ya accesible) y
  desplegar o plegar.
- Las teclas peligrosas del juego se **anuncian**, no se desactivan (`NativeKey`):
  - F3: Intro y Alt+C = «Levantar todos» (`button_primary`,
    `PlayerRaiseAllRegiments`).
  - F5, pestaña Prisión: Alt+1, Alt+2 y Alt+3 = pedir rescate, liberar y
    ejecutar a todos (`CourtWindow.MassPrisonerAction`).
  - Detalle de F8: Intro = tomar la decisión (`decision_confirm_button`,
    `DecisionDetailView.Confirm`).
- La auditoría no permite que una `NativeKey` comparta tecla con receptores
  propios de la hoja. En F3, si Intro se anuncia como «Levantar todos», ninguna
  fila de F3 puede tener Intro propio, o hay que decidirlo con el jugador.
- Poca verbosidad, como en F2.

## Pendiente de decidir con el jugador antes de programar

- Orden: las cinco en una entrega o una a una.
- Por ventana: categorías, orden y qué se lee en cada fila. Ejecuta
  `python tools/survey_window.py <archivo.gui>` (pestañas, atajos heredados,
  modelos y el texto de cada fila) y propónselo de forma breve.

## Cómo añadir cada hoja

Receta en `docs/motor-hojas-0.3.4.md`:

- Una línea en `campaign_sheets.SHEETS`: capa `maintab`, `yields=True`, lado
  `left`.
- Un módulo como `tools/realm_sheet.py` con `SHEET`, `VARIABLES`,
  `adapt_window`, `adapt_hud`, `build(game, hud, session, bindings)` y
  `contract()` con `categories` y `notices`.
- Pruebas con `tests/sheet_harness.py`.
- La compañera no debería necesitar cambios: lee `sheets` del manifiesto.
- Protocolos: `AAC?1` con una letra libre. En uso: AAC1–AAC6, AACW1, AACI1,
  AACD1, AACT1, AACE1, AACP1, AACF1, AACS1, AACR1, AACA1 y AAC_LOBBY1.
- Con elementos ocultos, usar `numbered=False`.

Al registrar hojas nuevas cambian a propósito los `peers` de F1, F2 y Pistas,
`NATIVE_BLOCKER` y el orden del panel. Hay que verificarlo con
`tests/test_sheet_engine.py` (`RegistryTests`) y en la prueba física.

## Comprobar en la sonda física

- Si el juego clasifica F3…F8 como ventanas izquierdas, como F2. Si no, poner
  `side='right'` en el registro.
- Si F2…F8 se excluyen entre sí.
- El panel de Pistas abierto sobre una pestaña principal nueva no debe decir
  «Ventana del juego sin lectura».

## Pendientes menores

- «1 años» en singular, en F1 y en la ficha del lobby.
- «Eres tú..» con Mayús+V sobre uno mismo: `character_sheet_model` une las
  líneas y añade un punto.
- En 0.3.4 no se probaron Tab sobre F2 ni desplegar las posesiones vacías.

## Reglas

- No cerrar CK3, instalar ni reiniciar registros sin que lo pida el jugador.
- Versión 0.3.5 (`VERSION` en `tools/build_mod.py`).
- La entrega añade una sección al principio de `AGENTS.md` y `README.md` y crea
  `docs/<tema>-0.3.5.md`.
- Antes de entregar, la suite completa y `tests/test-dev-install.ps1`, en
  segundo plano.
- Commit solo con la autorización del jugador.
- Compilación de referencia de 0.3.4 en `out/dev-builds/final-0.3.4` (sesión
  `00000000-0000-4000-8000-000000000034`) para comparar la salida.
