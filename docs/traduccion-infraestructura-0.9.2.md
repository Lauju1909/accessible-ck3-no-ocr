# Traducción del mod: infraestructura y primeras superficies (0.9.2)

Pedido del jugador (6 de diciembre de 2026): empezar a implementar la traducción descrita en [plan-traduccion-mod.md](plan-traduccion-mod.md). Es la fase 1 del plan (infraestructura), más una superficie de la GUI (resumen de campaña, Alt+Z) y una de la compañera (reloj y estados de los controles), para probar los dos caminos de punta a punta.

## Decisiones que se aplican

Del plan y del jugador: el mod habla en el idioma del juego si hay catálogo y, si no, en inglés; por ahora solo inglés y español; los textos del juego, siempre en el idioma del juego; el trabajo interno sigue en español.

Decisiones de esta entrega:

- **Claves del juego cuando existen.** Los nombres de los recursos del resumen y de sus niveles salen de `game_concept_*` (oro, tesoro, bienes de trueque, prestigio, piedad, provisiones, influencia, renombre, grey, soldados, límite de dominio y los niveles de fama, devoción, influencia y esplendor). Así salen en los nueve idiomas con las palabras exactas del juego. **Cambio audible en español**: el nivel del renombre se oía «Nivel de renombre», que el mod se inventó; ahora es «Nivel de esplendor», como en el juego (`game_concept_dynasty_prestige_level`).
- **Marca del idioma sin comando nuevo.** El idioma viaja tras `|AAC_END|` de los mensajes que ya se emiten, delante del relleno de 8 KB, así que no hay riesgo nuevo de `console.cpp:1245`.
- **Instalador**: catálogos y `.yml` en un bloque de inventario nuevo (0.9.2), con la actualización desde 0.9.1 admitida.

## Qué se hizo

**Implementado**:

### GUI: `tools/gui_text.py`

- `t('clave')` devuelve `Localize('AAC_clave')`. Si la clave no está en el catálogo inglés, la generación falla con `KeyError`.
- Catálogos: `tools/gui_text_english.py` (referencia) y `tools/gui_text_spanish.py`, diccionarios `TEXTS` con las mismas claves.
- `check()` exige:
  - los mismos conjuntos de claves en los dos catálogos;
  - claves cortas en minúsculas (`[a-z][a-z0-9_]{0,23}`);
  - valores no vacíos y sin `[ ] $ # @ £ § " \ |` ni saltos de línea, porque `Localize` no recibe el contexto de datos (lección de 0.6.22) y la barra es el separador del transporte.
- `write_localization` escribe `localization/<idioma>/aac_ui_l_<idioma>.yml` para los nueve idiomas de CK3, en UTF-8 con BOM:
  - `spanish` con el catálogo español y los otros ocho con el inglés;
  - cada archivo con `AAC_LANG` igual al nombre del idioma del juego.
- `check_collisions` comprueba que ningún hash murmur3 de las claves nuevas coincida con una clave del juego ni con otra del mod (mapa, vecinos, acantonamiento, geografía, eventos).
- `build_mod.generate` escribe los `.yml` en todas las variantes, los admite en el destino y anota `translation` en el manifiesto. `VERSION` pasa a `0.9.2-experimental`.

### Superficies traducidas en la GUI

- `gui_expr`: el separador decimal de `balance` y `decimal` («+1,7» / «+1.7») y «año/años» de `years` («41 years»). Estos ayudantes los usan unas 25 hojas, así que los decimales y las edades salen ya en el idioma del juego en F1, matrimonio, condado, fe y las demás.
- Cuatro hojas tenían su propio separador de dos decimales y pasan también a `t('decimal')`: `county_sheet`, `culture_sheet`, `domicile_common` y `vassal_contract_sheet`.
- `campaign_summary` (Alt+Z): todos los textos. Los nombres de las teclas del manifiesto pasan a inglés.

### Marca del idioma

`gui_text.language_pad` antepone ` AACLANG=<Localize('AAC_LANG')>` al relleno de tres emisores:

- el emisor de campaña (`event_accessibility.campaign_emitter`);
- los mensajes del menú principal (`main_menu.message`);
- el emisor de las hojas del menú (`front_sheet.transport`).

Queda así: `…|AAC_END| AACLANG=english xxxx…`.

### Compañera: `companion/voice_text.py`

- `t('clave', **valores)` busca el texto en el catálogo del idioma en uso, con `str.format`. Catálogos: `voice_text_english.py` (referencia) y `voice_text_spanish.py`.
- `set_language` fija el idioma del juego. Cualquier idioma sin catálogo usa el inglés.
- Al arrancar, `main.py` lee el idioma de `pdx_settings.txt` del perfil (el padre de `logs/`). Si no lo encuentra, se queda en inglés.
- En cada lectura de `debug.log`, antes de decodificar, `LanguageMarks` busca la marca en el texto en bruto, aunque llegue partida entre dos lecturas, y cambia el idioma si es distinto.
- Cada idioma fijado se registra en `reader.jsonl` como evento `language`, con `source` (`settings`, `default` o `game`), `game_language` y `language`.
- Textos traducidos de la compañera:
  - estados de `Item.speech`: Activado/Checked, Desactivado/Unchecked, Seleccionado/Selected, No seleccionado/Not selected, No disponible/Unavailable y Cargando/Loading;
  - encabezados de las secciones del menú principal y «Sin información adicional» de Mayús+V;
  - el reloj (Mayús+Z, Espacio, Z y X);
  - «Resumen cerrado».

### Pruebas

- **`tests/translation.py`**:
  - `Environment` es el entorno de `GuiEvaluator`. Al leer `Localize`, resuelve antes las claves `AAC_` con el catálogo de su idioma (español por defecto) y deja las demás a la `Localize` de la prueba.
  - `derive()` sustituye las copias `{**environment, …}` de los arneses.
  - `game_localize(idioma, claves)` da el texto real del juego instalado.
  - Al importarse, fija la voz de la compañera en español, porque las expectativas son en español; las pruebas en inglés usan `voice_text.speaking()`.
- **`tests/test_translation.py`**:
  - catálogos y valores prohibidos;
  - los nueve `.yml`, con las mismas claves, BOM y `AAC_LANG`;
  - colisiones de hash;
  - la marca en el emisor y en el menú, y la marca partida entre dos lecturas;
  - `pdx_settings.txt` de varias líneas y los idiomas sin catálogo;
  - en inglés: reloj, estados, edades, decimales y Alt+Z («Gold: 378, +9.7 per month.», «Renown: 475, +1.2 per month. Level of Splendor: Ilustre.», «Paused.», «Summary closed.»).
- **Guarda de literales** (`SpanishLiteralGuardTests`):
  - Cuenta los textos en español que quedan fuera de los catálogos, archivo por archivo: literales de la GUI dentro de las cadenas de `tools/` y cadenas de `companion/`. Excluye docstrings, excepciones, errores del decodificador (no se dicen; `main.py` dice textos fijos), `print` y ayudas de argparse.
  - Compara con `tests/translation_pending.json`, que hoy tiene **1910 textos en 126 archivos**: 1731 en `tools/` y 179 en la compañera.
  - Si la cuenta de un archivo sube, falla. Si baja, también, hasta regenerar la lista con `python tests/test_translation.py --pending`.
  - Es heurística (acentos y palabras españolas frecuentes): una palabra suelta sin acento, como «Oro», se le escapa.
  - Quedan exentas las herramientas del desarrollador, cuya salida no llega al jugador: `build_release`, `update_game_contract`, `check_engine_api`, `survey_window`, `latency_report` y las comprobaciones de sondas.

### Instalador

- `dev-common.ps1`: bloque `TranslationFiles` con los tres módulos de voz y los nueve `.yml`, y `$beforeTranslationInventory` para que una instalación 0.9.1 se actualice.
- `tests/test-dev-install.ps1`: caso nuevo «actualizar desde 0.9.1» y el caso del ejército ampliado.
- Al revés no funciona. Los `.bat` de la release local 0.9.1 no reconocen una instalación 0.9.2: dicen «Inventario de instalación incompatible» al arrancar y al instalar. Cada versión del instalador solo conoce los inventarios hasta la suya, y el recibo no guarda la versión. Con una instalación más nueva hay que usar los `.bat` de la raíz del repositorio o una release generada con la misma versión. Ocurrió el 6 de diciembre de 2026; el `start.bat` de la raíz arrancó sin problema la misma instalación.

## Cómo traducir una superficie (para las fases siguientes)

1. Buscar si el juego ya tiene la palabra (`game/localization/english` y `spanish`, sobre todo `game_concept_*`) y si su valor es fijo (sin `[...]`). Si lo tiene, usar `Localize('<clave del juego>')`.
2. Si no, añadir la clave a los dos catálogos (`gui_text_english.py` y `gui_text_spanish.py`) y escribir `t('clave')` en lugar del literal. Mantener la puntuación compartida en la expresión (`"': '"`) salvo que el orden de las palabras cambie entre idiomas: entonces, plantilla por frase.
3. En la compañera, lo mismo con `voice_text_english.py`, `voice_text_spanish.py` y `t()`.
4. Las pruebas de la superficie siguen esperando español. Añadir al menos una expectativa en inglés (`Environment.language = 'english'`, `voice_text.speaking('english')`).
5. Regenerar `tests/translation_pending.json` y comprobar que el archivo traducido baja a 0.
6. Pasar `test_expression_budget`: `Localize('AAC_x')` es más largo que un literal corto.

## Comprobado técnicamente

- **72 de los 83 módulos de prueba**, todos los que evalúan la GUI generada, generan el mod o usan `GuiEvaluator`: unas 1100 pruebas en varias tandas.
  - Las expectativas en español siguen igual, con el entorno nuevo.
  - Se actualizaron:
    - la versión esperada en cuatro módulos;
    - la marca de idioma en dos (`test_events`, `test_front_menus`);
    - «Nivel de esplendor» en `test_campaign_summary`;
    - la comparación de encabezados en `test_main_menu`;
    - la comprobación de claves de `test_personal_beliefs_sheet`, que ahora ignora las del mod.
- **Un fallo previo**: `test_expression_budget`.
  - Dos expresiones `onclick` del cursor de la vista de condado miden 447.619 y 478.066 caracteres, con un límite de 128 KB.
  - Una generación desde `tools/` de HEAD (432dbc3) da exactamente las mismas, y no contienen ningún `Localize`: no viene de esta entrega.
  - Probablemente entró con la categoría Distritos de 0.9.0.
  - La mayor expresión del HUD sigue en 22.179 caracteres. La GUI generada crece 7.285 bytes, con 362 llamadas `Localize('AAC_…')`.
- `build_release.check_docs` acepta los cuatro documentos con la versión 0.9.2.
- **Sin ejecutar**:
  - `tests/test-dev-install.ps1`: ya se paraba en su segundo caso antes de esta entrega;
  - los módulos que no tocan la GUI ni la compañera traducida: teclado, eco, voz, latencia, reconocimiento de ventanas, contrato del juego, sonda de Nueva partida, texto del vestíbulo y texto de la geografía.

## Visto en el registro (sin confirmar por el jugador)

Sesión `332519fd`, CK3 en inglés, 6 de diciembre de 2026. Era una instalación anterior a los separadores de las cuatro hojas, que se reinstalaron después (sesión `4f86e4ee`).

- `reader.jsonl`: evento `language` al arrancar con `source: settings`, `game_language: english` y `language: english`. Ningún evento `source: game`: la marca nunca cambió el idioma, como se esperaba.
- `debug.log`: 63 mensajes con `|AAC_END| AACLANG=english`, en el menú (`AAC1`) y en la partida (`AACT1`, `AACF1`, `AACE1` y los demás que pasan por el emisor de campaña). Ningún `console.cpp:1245`.
  - De las 98 líneas `help help`, las 35 sin marca son exactamente los diagnósticos `AACD1`, que no pasan por los tres emisores marcados y no se dicen.
- CK3 carga los `.yml` del mod y **conserva los espacios de los extremos** de sus valores:
  - el reloj llega como `1st of January, 1067 AD` (`' of '`) y se oye «1st of January, 1067 AD. Speed 3. Paused.»;
  - F1 llega como `of Dubhlinn. 41 years` (`' years'`) y se oye «Earl Murchad mac Diarmait of Dubhlinn. 41 years.».
- La compañera dice «Multiplayer. Host Game» y «Single player. Load» con los encabezados del catálogo inglés.
- `error.log`: una sola línea, del propio juego (`scheme_manager.cpp`), ninguna del mod.
- Siguen en español, como se esperaba en esta fase: «Continuando partida», «Campaña», el resto de F1 («Orientación sexual», «Estrés», «Casa», «Ubicación», «Rasgos… 1 de 4»), «Ventana del juego sin lectura todavía», «Intrigue: Intriga» y el menú de pausa («tecla Escape», «Guardar la partida como autosave_exit: sí»).
- No se usó Alt+Z en esa partida: el resumen en inglés solo está comprobado con el evaluador.

## Prueba del jugador en inglés (sesión 4f86e4ee)

6 de diciembre de 2026, con la instalación que ya incluye los separadores de las cuatro hojas. El jugador hizo la prueba en el juego y yo revisé el registro.

- **Alt+Z en inglés**, con los espacios de `' per month'` conservados y el punto decimal:
  - «Gold: 16, +1.7 per month.»
  - «Prestige: 603, +1.0 per month. Level of Fame: Established.»
  - «Piety: 110, +3.4 per month. Level of Devotion: Dutiful.»
  - «Soldiers: 246 of 246. Army quality: High Quality, level 3.»
  - «Domain Limit: 1 of 2.»
  - «Summary closed.»
- **Reloj**: «Paused.», «Speed 3.», «Running.».
- **Números**: «Ingresos. Oro: 2.7» en el dominio y «5 years» en el tiempo de construcción. No se abrió F1 (la edad ya se vio en la sesión 332519fd) ni una hoja con dos decimales.
- **Fallo**: «Renown: 170, +0.6 per month. Level of Splendor: Renombre. Insignificant.»
  - El nombre del nivel que da el juego (`GetDynastyPrestigeItem.GetCurrentLevelName`) lleva el icono `@dynasty_prestige_icon!`, y la tabla de iconos de la compañera (`collection_model.DESCRIPTION_ICONS`, 135 iconos, en español) lo dice «Renombre».
  - Es el mismo origen que «Oro. 200», «Tiempo. 5 years», «Supply Limit: Suministro. +5%» o «Fort Level: Nivel de fortaleza. +1» en la vista de condado.
- **«Rito: Catolicismo»**: lo emite la GUI (`AACCO1`, `County.GetFaith.GetNameNoTooltip` en `province_navigation`), no la compañera; la cultura sí sale en inglés («Norse-Gael»). Es un dato del juego, quizá de la partida; sin investigar.
- `debug.log`: 121 líneas `help help`, de las que 104 llevan `AACLANG=english`. Las 17 que no la llevan son exactamente los `AACD1`. Ningún `console.cpp:1245`.
- `error.log`: solo la línea del propio juego (`scheme_manager.cpp`).

## Qué mirar en las próximas pruebas

Con CK3 en inglés (`pdx_settings.txt` dice `l_english` ahora mismo):

- En `reader.jsonl`:
  - un evento `language` al arrancar con `source: settings`, `game_language: english`;
  - si la marca llega desde el juego, otro con `source: game` solo si cambia algo.
- Alt+Z y Mayús+Z en `tolk_output`: «Gold: …, +9.7 per month», «Speed 3. Paused.», «Summary closed.»
- Las edades de F1 deben decir «years» y los decimales llevar punto.
- En `debug.log`, las líneas `Running console command: help help …|AAC_END| AACLANG=english xxxx`.
- En `error.log`: ni `Data error in loc string` ni claves `AAC_` sin resolver. Una clave que se oiga tal cual (`AAC_per_month`) indicaría que el `.yml` no se cargó.
- Que Alt+Z diga «+9.7 per month» y no «+9.7per month» (`' per month'` es el valor del `.yml` con espacio inicial en el resumen). Ya se vio que CK3 conserva los espacios de los extremos en `' of '` y `' years'`.

Con CK3 en español, lo mismo en español. La única diferencia con 0.9.1 debe ser «Nivel de esplendor».

## Después de la prueba: la voz de la compañera (sin probar en el juego)

Pedido del jugador tras la sesión 4f86e4ee: «Si. Continúa con el resto». Se tradujo todo lo que la compañera dice por su cuenta.

- **Iconos**: `ICONS` (135) y `SHEET_ICONS` en los dos catálogos de voz. Los nombres ingleses salen de la localización inglesa del juego: se buscó la clave española con el mismo texto (sobre todo `game_concept_*`) y se tomó su valor inglés; los que no tienen concepto se escribieron a mano («Critical Stress», «Travel Speed», los estilos de vida y algunos gobiernos). `voice_text.Localized` es un `Mapping` que resuelve el idioma en cada consulta: `{**SHEET_ICONS, **icons}` y las búsquedas funcionan como con un diccionario.
- **Reglas** (`RULES`, `voice_text.rule`): el estrés tras su icono, que en inglés va delante del valor («You gained [stress_gain_i]20 Stress»); la conjunción de las listas de iconos, que distingue mayúsculas como antes (`(?-i:…)`); el sueldo («/month» → «per month»); y los clics de los tooltips de Pistas («Click to view» → «Enter to view»).
- **Frases**: avisos de error de `main.py`, carga de partida, eventos, mapa (rumbos, vecinas, distancias, ubicación de F1), acantonamiento, avisos comunes de las hojas y de Pistas, colecciones de Nueva partida y eco al escribir. Con el juego en inglés, el rito del mapa se dice «Faith», como en el juego.
- **Alt+Z**: el nivel del renombre ya no dice su icono («Level of Splendor: Insignificant.»).
- **Pruebas**: `EnglishCompanionTests` (iconos y reglas, mapa, acantonamiento, evento, hoja y eco en inglés) y `test_voice_tables_have_the_same_keys`.

### Qué mirar en la próxima prueba (juego en inglés)

- Alt+Z sobre el renombre: «Level of Splendor: Insignificant.».
- Vista de condado, un edificio: «Gold. 200 Time. 5 years» en vez de «Oro. 200 Tiempo. 5 years», y «Supply Limit: Supply. +5%» en los modificadores.
- Mayús+V sobre un rasgo de F1: «Diplomacy: +2», en vez de «Diplomacy: Diplomacia. +2».
- Vecinas con Ctrl+Mayús+1…0: «Meath, northeast. Ruler: …».
- Un evento: «Event. Option 1 of 2…».
- En `reader.jsonl`, ningún `character_sheet_unknown_icons` nuevo ni `protocol_error`.

## Prueba del jugador de la voz traducida (sesión 744f94d6)

El jugador hizo la prueba en el juego, revisó el registro y autorizó el commit.

- Carga y campaña: «Continuing game», «Campaign.».
- Mapa: «Earldom of Dubhlinn. Culture: Norse-Gael. Faith: Catolicismo. Ruler: you.». El nombre de la fe sigue en español: lo da el juego (`GetFaith.GetNameNoTooltip`).
- F1: «Ubicación: Dubhlinn. In your capital. …» y «Rasgos. Lustful. 1 of 4.». Las etiquetas de F1 siguen en español porque son de la GUI (0.9.3).
- Alt+Z: «Renown: 170, +0.6 per month. Level of Splendor: Insignificant.» y los tooltips de Mayús+V del juego.
- `debug.log`: 125 mensajes, todos con `AACLANG=english` salvo los 12 `AACD1`. Ningún `console.cpp:1245`.
- `reader.jsonl`: ningún `protocol_error` ni icono desconocido. `error.log`: solo la línea del juego.
- No se probaron: un edificio de la vista de condado, las vecinas, un evento ni el acantonamiento.

## Pendiente

- La GUI, como entrega 0.9.3, en el orden en que el jugador la oye en español: F1 (`character_sheet`), las hojas del menú de pausa, `event_accessibility`, el menú principal y Nueva partida, y el mapa y la geografía. Para cada archivo:
  - sustituir solo dentro de las cadenas del árbol sintáctico, nunca con un reemplazo de texto, porque las etiquetas que los ayudantes envuelven luego en comillas de la GUI quedarían anidadas;
  - hacer un inventario completo de los literales con letras, porque la guarda se salta las palabras sueltas;
  - dejar fuera del catálogo los valores con `# [ ] $ @ | "`;
  - medir el presupuesto de expresiones tras cada archivo.
- `county_sheet` espera a la tarea del presupuesto de la vista de condado.
- Lo que la compañera compara con texto de la GUI cambia a la vez: «Escribe el nombre» de `pause_save_sheet` en `main.py`.
- El `label` y la `instruction` de los contratos de colección (`setup_identities`) llegan en español por el manifiesto: hay que mandar claves y resolverlas con `voice_text.t`.
- Fases 3 (resto de hojas) y 4 (instalador en inglés).
- «Catolicismo» con el juego en inglés: sin investigar, es independiente de esta entrega.
