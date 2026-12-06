# 0.9.3: traducción de la GUI del mod (F1, HUD, eventos, menús)

Pedido del jugador (6 de diciembre de 2026, «Si. Adelante.»): seguir el plan de traducción ([plan-traduccion-mod.md](plan-traduccion-mod.md)) con la entrega 0.9.3. Traduce las frases que escriben las ventanas del mod, empezando por F1, el menú de pausa y los eventos. La vista de condado espera a la tarea del presupuesto de sus expresiones.

## Mecanismo: frases traducidas al final de la generación

Los generadores escriben unas 2200 frases distintas en español dentro de las expresiones de la GUI (`'Ubicación: '`, `'. Intro para abrir'`). Cambiar cada literal del código por `t('clave')` habría tocado cientos de módulos. En su lugar:

- `tools/gui_phrases_english.py` guarda `PHRASES = {frase española: frase inglesa}`, por superficie.
- La clave de cada frase es `p` y diez cifras de su SHA-1 (`gui_text.phrase_key`).
- `gui_text.localize_output(output)` corre al final de `build_mod.generate`, sobre todos los `.gui` del mod:
  - cambia por `Localize('AAC_p…')` cada literal que coincide entero con una frase;
  - solo dentro de las expresiones `[...]` de una cadena entre comillas dobles;
  - se salta los comentarios `#` y el argumento de un `Localize('…')` existente, que se consume entero para que las comillas no se desemparejen.
- `gui_text.UNTRANSLATED_OUTPUTS` deja fuera `gui/window_county_view.gui`.
- El `.yml` español lleva la propia frase; los demás idiomas, la inglesa (`gui_text.text`). Las frases se suman a las claves de `keys()`, con la misma comprobación de colisiones murmur3.
- `check()` rechaza:
  - una frase vacía;
  - comillas simples o los caracteres de `FORBIDDEN`;
  - un valor de protocolo (`PROTOCOL_VALUES`: `guerra`, `mar`, `yes`…);
  - claves repetidas.
- El manifiesto `translation` añade `phrases`, `phrases_used` y `untranslated_outputs`.

Una frase tiene una sola traducción: un texto que necesite dos según el contexto va al catálogo con `t('clave')`.

**Por qué es seguro con las comparaciones.** Los literales que se comparan con `EqualTo_string` lo hacen contra `''` (detalle vacío) o contra una variable que se rellenó con la misma expresión. Todas las apariciones de una frase cambian a la vez, así que las dos partes siguen coincidiendo. El único texto que la compañera buscaba en español era «Escribe el nombre», la fila de la hoja de guardar donde el teclado deja pasar las letras. Ahora es la regla `typing_row` de los catálogos de voz (`^Escribe el nombre\b` / `^Type the name\b`).

**Corregido de paso.** La primera versión del paso buscaba los literales con `(?<!Localize\()'…'`. Tras un `Localize('clave')`, la comilla de cierre se tomaba por una de apertura y las frases siguientes se saltaban. Ahora la regex consume `Localize('…')` entero (`gui_text.LITERAL`).

## Traducido (407 frases)

- **F1** (`window_character.gui`): pestañas y categorías, filas, detalles de legitimidad, fe, cultura, personas clave, vecinos y diplomacia; también los textos comunes de las listas de personajes (estados, opinión).
- **HUD**: «Campaña», Tab (alertas, diplomacia, guerras), las pestañas del domicilio y las frases comunes de las hojas («Sin información adicional.», «Ninguno.», «de», «. Intro para abrir»).
- **Eventos**: «Sin descripción.», «Evento sin título», la cuenta atrás y las sugerencias de nombre.
- **Menú de pausa, guardar, cargar y salir**, **ajustes** y **mensajes**, **menú principal**, **nueva partida** y las **lecciones del tutorial**.

Las frases comunes cambian en todas las ventanas, así que las hojas aún sin traducir quedan mezcladas: con el juego en inglés, la vista del reino dirá «Sin información adicional» en inglés y sus etiquetas propias en español.

## Herramienta

`python -B tools/translate_gui.py <generación> [archivo.gui …]` lista, por archivo, las frases de las expresiones que no están en `PHRASES`, con sus apariciones. Filtra los identificadores técnicos (variables, `AAC_NB_…`, `AACLOC~`, la marca de idioma y el relleno). En toda la GUI quedan unas 1800 frases. Los tokens con `=` del HUD (diagnóstico) y `' fp'` (huella de eventos) son técnicos y no se traducen.

## Pruebas

- `tests/test_translation.py`:
  - `PhraseTests`: el paso respeta comentarios, comillas y `Localize`; los textos por idioma; las frases que `check()` rechaza.
  - `GeneratedPhraseTests`, sobre una generación completa:
    - todas las frases se usan, y solo dentro de expresiones;
    - F1, el HUD, los menús, los ajustes y las ventanas de eventos no conservan español según el detector;
    - la vista de condado no lleva ninguna frase;
    - los `.yml` llevan las frases.
- La guarda de literales de las fuentes ya no cuenta un literal que esté en `PHRASES`. `tests/translation_pending.json` baja de 1745 a 1410 textos. Quedan exentos `translate_gui.py` y `gui_phrases_english.py`.

## Prueba del jugador (sesión f8130438)

Con el juego en inglés, F1, Tab, el menú de pausa, guardar, los ajustes y el menú principal sonaron en inglés; la vista de condado y las ventanas sin traducir, en español, como se esperaba. Sin errores en los registros (410 mensajes con `AACLANG=english`).

Hallado y corregido después:

- **Salir de la partida** seguía en español: faltaban las frases de `pause_exit_sheet`.
- **El eco al escribir el nombre de la partida no funcionaba desde 0.6.3**:
  - `main.py` calculaba `typing` con `item.text`, pero la hoja llega como `Item`, con el texto en `name`, así que `typing` era siempre falso;
  - ahora lo calcula `main.is_typing(item)`, con la regla `typing_row` de los dos idiomas.
- **Cinco iconos de los avisos de Tab** (`court_physician_icon`, `hostage`, `child_icon`, `county_icon`, `cs_knight_icon`) se registraban como desconocidos. Su texto ya dice lo mismo: pasan a `SILENT_ICONS`.
- **No es del mod**: los apodos y artículos en español de algunos nombres («'el/la Viejo'», «las Isles») están guardados en el `gamestate` de una partida empezada en español.

Probado por el jugador en inglés (sesión b43cae01):

- el eco al escribir el nombre: cada letra, «space», «backspace» y «delete»;
- salir de la partida: «Exit Game. Save the game as autosave_exit: yes.».

No hubo errores en los registros.

## Pendiente

- El resto de las ventanas, con `translate_gui.py` como lista de trabajo.
- La vista de condado, cuando sus dos `onclick` gigantes quepan en el presupuesto.
- Los nombres de los atajos y las instrucciones del manifiesto, que lee la compañera.
- Algunas frases de F1 que se arman por partes en el código (`Opinión hacia ti`, `Discípulos`) ya salen traducidas en la GUI generada, pero la guarda de las fuentes aún las cuenta.
- El instalador en inglés (fase 4).
