# 0.9.4: traducción de las hojas de campaña y del vestíbulo

Pedido del jugador (6 de diciembre de 2026): «Continúa con el resto de las traducciones». Sigue a [traduccion-gui-0.9.3.md](traduccion-gui-0.9.3.md) con el mismo mecanismo (frases traducidas al final de la generación) y cubre toda la GUI del mod salvo la vista de condado.

## Qué se traduce

Unas 1330 frases nuevas, en `tools/gui_phrases_english_sheets.py`, agrupadas por ventana:

- **Reino** (F2: súbditos, leyes, sucesión, dominio, posturas vasallas), **título**, **pretendientes** y **elección del heredero**.
- **Fe**, **creencias personales**, **crear o reformar rito**, **cultura** y **divergir de la cultura**.
- **Casa y dinastía** (legados, aspiración, relaciones entre casas, miembros), **domicilio** y **diarquía**.
- **Ejército**, **combate**, **resumen de batalla**, **militar**, **hombres de armas**, **tropas contratadas**, **levas**, **automatización de ejércitos**.
- **Guerras**: Ver guerra, declarar guerra, llamar a la guerra e intervenir, y sus notificaciones.
- **Consejo**, **corte**, **corte real**, nombrar consejero y puesto de la corte.
- **Actividades** (lista, invitación y planificador), **estilo de vida** y **enfoque de educación**.
- **Matrimonio**, **contrato de vasallaje**, **transferir vasallo**, **menú de interacciones** y **barra lateral**.
- **Memorias**, **conjuras**, **facciones**, **lista de muertes**, **pestes**, **decisiones**, **situaciones** y **diálogos del juego**.
- **Vestíbulo de Nueva partida**: la exploración geográfica, la ficha del gobernante y las reglas de la partida.
- Valores sueltos que se leen en voz: «activado/desactivado» de los ajustes, «femenino/masculino», «ascendente/descendente», el estado de salud del matrimonio, «ninguno», «nadie», «vacante», «casa/casas» y «ti» («Sobre ti» → «On you»).

Los términos del juego salen de su localización inglesa, comparando las dos con `tests/translation.game_texts`: Rite (no Faith) para `rito`, Faith para `fe`, Tenet, Head of Rite, Branched Rite, Barter Goods, Herd, Station, Kurultai, Vassal Stance, Scales of Power, Diarch, Mandate, House Unity, Fascination, Cultural Head, Spiritual Fulfillment, Pressed Claim. Las teclas siguen `KEYS.md`: Enter, Ctrl+Enter, Control Enter, Shift+V, Backspace, Page Up y Page Down.

## Cambios de código

- `tools/gui_phrases_english_sheets.py`: el diccionario nuevo. `gui_phrases_english.PHRASES` lo fusiona con `_merge`, que se niega si una frase está en los dos módulos (tendría dos traducciones). Al fusionar apareció `'no se pudieron leer'`, ya traducida en 0.9.3.
- Sin apóstrofos en las traducciones: `check()` rechaza comillas simples, así que «Liege's Power Sharing» es «Power Sharing of the liege».
- `tools/translate_gui.py`: `TECHNICAL` deja fuera las rutas de foco (`campaign>…`), los pares de diagnóstico del HUD (`foco=`), la huella de eventos (`' fp'`), el VFX de las ventanas de evento, los identificadores CamelCase y los nombres propios del menú principal. Lo que queda en la lista son frases o textos del juego.
- `tests/test_translation.py`: la prueba de superficies sin español recorre toda la GUI generada salvo `UNTRANSLATED_OUTPUTS`, en vez de una lista de archivos. El nuevo módulo queda exento de la guarda de fuentes.

## Comprobaciones previas

- **Comparaciones**: se listaron los literales que aparecen dentro de `EqualTo_string` y funciones parecidas (313 de las frases nuevas). Son comparaciones de cambio («¿el texto publicado es el mismo que el de ahora?»): las dos partes salen de la misma expresión y cambian juntas. Los valores sueltos se comprobaron uno a uno: «activado/desactivado» se compara con `aac_cfg_value`, que se escribe con la misma expresión.
- **Valores que no se traducen**: `elegido/eligiendo`, `soldados/caballeros/resumen` y `cerradas` son claves de salto (`*_JUMP`, `SHOWN`), no texto hablado; `padre/madre` de `event_names` es interno.
- **Vista de condado**: lee variables que se escriben en otras ventanas (cursores, buzones) y otras ventanas leen las suyas, pero ninguna compara texto entre las dos. Las hojas que viven en `window_county_view.gui` (condado, edificios, tipo de posesión) siguen en español.
- **Compañera**: no reconoce ninguna de estas frases. Sus reglas (`voice_text_*.RULES`) leen textos del juego, salvo `typing_row` de 0.9.3.

## Pruebas

- Suite completa: 1139 pruebas en 925 s. Solo falla `test_expression_budget`, con el fallo previo de la vista de condado.
- `test_station_probe` comparaba `map_icon_layer.gui` con la adaptación sin traducir; el planificador escribe allí «sí» en su diagnóstico (frase de 0.9.3), así que ahora compara con `gui_text.localize_phrases` de la adaptación.
- `test_translation`: el ejemplo del detector usaba «: sin marcar», que ahora es frase; pasa a «: sin rellenar». `translation_pending.json` baja de 1392 a 462 textos: la vista de condado y sus hojas (unos 150), las descripciones de atajos del manifiesto y textos de diagnóstico.

## Prueba del jugador (sesión 649b589e)

Con el juego en inglés sonaron en inglés F1, el consejo, la corte, los caballeros, el reino, la diarquía, el ejército, la automatización, los hombres de armas, la fe, el menú de interacciones, la exploración geográfica y el menú de pausa. Sin errores de transporte ni claves sin resolver; `error.log` solo con la línea del juego y errores de script del juego.

Corregido después (sin probar todavía):

- «Nueva pista.»: el texto de los avisos de `suggestions_panel.notifier` iba dentro del literal del protocolo; ahora va en su propio literal, con las frases «Nueva pista», «Nueva alerta» y «Nuevo aviso diplomático».
- «Dismiss, a Sichfraidh»: frase `', a '` → `', to '` (destinatario de `interaction_parts`; `translate_gui` no ve literales de una letra).
- «Faith católica.»: `'Fe '` → «Faith: ».
- El icono `trade_category_fabrics` va seguido de su nombre: `trade_category_\w+` entra en `SILENT_ICONS`.

No es del mod: los nombres de las fes y los ritos («Catolicismo», «católica», «cristiana romana», «insularistas») están guardados en la partida, empezada en español. Con una partida empezada en inglés saldrán en inglés.

## Pendiente

- **La vista de condado** y sus hojas, cuando sus dos `onclick` gigantes quepan en el presupuesto de expresiones.
- Los nombres de los atajos y las instrucciones del manifiesto, que lee la compañera.
- El instalador en inglés (fase 4 del plan).
- La prueba del jugador con el juego en inglés y en español.
