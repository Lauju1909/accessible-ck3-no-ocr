## Estado: 0.10.0 experimental, instalador en inglés

Pedido del jugador (6 de diciembre de 2026, «Ahora necesito que traduzcas el instalador»): fase 4 del plan de traducción, con su decisión de un instalador solo en inglés. Detalle en [docs/instalador-ingles-0.10.0.md](docs/instalador-ingles-0.10.0.md).

**Implementado**: mensajes en inglés en `dev-common.ps1`, `dev-install.ps1`, `dev-start.ps1`, `dev-uninstall.ps1`, `dev-logs.ps1` y `launch_manifest.py` (64 mensajes); los `.bat` de la release y de desarrollo cambian `pause` por «Press any key to close this window.» y `pause >nul`; el inventario incompatible explica qué hacer. Siguen en español el generador (`build_mod.py`, solo desarrollo) y las herramientas de sondas. Documentación para jugadores en los dos idiomas, con el comienzo inglés de cada error en `ESTADO.md` y `LEEME.txt`. Versión 0.10.0.

**Comprobado técnicamente**: `test-dev-start.ps1` (11), `test-dev-logs.ps1` (6) y `test-dev-game-root.ps1` (13) correctos; `test_front_menus`, `test_interaction_menu_outliner`, `test_neighbors_sheet`, `test_station_probe` y `test_translation` (93) correctos; `check_docs` correcto.

**`test-dev-install.ps1` estaba roto desde antes** (no se ejecutaba desde 0.9.2; el fallo no depende de los mensajes: `Read-DevReceipt` rechaza los inventarios que la prueba simula. No se ejecutó con el código anterior para confirmarlo). Los casos de inventarios antiguos quitaban `window_diarchy.gui`, `window_activity_planner.gui` y `window_army.gui`, que van en el contrato de eventos desde 0.2.3 y por tanto en todos los inventarios reales; `EventFiles` los repite y el borrado fallaba la segunda vez; y el caso de 0.7.6 dejaba los archivos de 0.7.15 en adelante. Corregido solo en la prueba: los bucles no quitan lo que ya estaba en 0.3.8 (`BeforeProposalFiles`), las listas con `EventFiles` van sin repetidos, el caso de 0.7.6 quita también actividades, ejército y traducción, y se retira el caso «antes de la diarquía», que simulaba un inventario que nunca existió. Resultado: 44 de 45 casos en una ejecución completa y el 45.º, ya corregido, por separado. El instalador no cambia de lógica.

**Confirmado por el jugador**: el paquete 0.10.0 (`install.bat`, `start.bat` y `uninstall.bat`; instalación con la sesión 1b0c658c, menú principal en inglés, `error.log` vacío). La desinstalación no se ve en los registros porque el mod quedó instalado después.

**Preparación de la primera release pública** (7 de diciembre de 2026, «Si, arréglalo»), sin cambiar de versión porque aún no hay ninguna release publicada:

- **El paquete nombraba el perfil del desarrollador**: los 519 `.pyc` del Python copiado guardan la ruta de su fuente (dentro del perfil de usuario de Windows). `build_release.py` ya no copia `__pycache__` (`LIB_SKIP_ANYWHERE`; el Python del jugador recompila al arrancar) y `verify` busca la ruta del perfil, sin la unidad y con barras de los dos tipos, en todo el paquete (`home_leaks`), no solo en el mod generado. El jugador probó el paquete regenerado (sesión c5cb1cc8: menú principal en inglés, `error.log` vacío, salida normal).
- **`STATUS.md` citaba en español** diez avisos que con el juego en inglés se oyen en inglés («Ventana del juego sin lectura», «Lectura pendiente», «Obra en cola»…): ahora da el texto inglés de `voice_text_english.py` y de los diccionarios.
- **Dónde informar de fallos**: `STATUS.md`, `ESTADO.md`, `README.txt` y `LEEME.txt` enlazan las issues de GitHub (https://github.com/aefren/accessible-ck3-no-ocr/issues) y avisan de que los registros pueden mostrar el nombre de usuario de Windows en las rutas.
- **Nombre nuevo** (7 de diciembre de 2026, «El mod se debe llamar accessible ck3 (No OCR) para diferenciarse de otros proyectos que ya hay, que usan OCR», y «Quita el nombre de todos los lugares, menos del copyright»): **Accessible CK3 (No OCR)**, y `accessible-ck3-no-ocr` en los identificadores. Cambian la carpeta y el descriptor del mod en el perfil (`DevId`), el nombre del descriptor (`build_mod.py`) y su comprobación en `Test-DevDescriptorOwned` (la misma cadena, comparada con `-eq`), el mensaje final del instalador, la carpeta y el zip de la release (`NAME`), las sondas, las pruebas, `.gitignore`, la documentación (también la histórica y `docs/evidencia`) y los enlaces al repositorio. El nombre anterior solo queda en el copyright y en el historial de git. Los identificadores internos `AAC` (protocolos, `aac-manifest.json`, `.aac-dev-install.json`, `aac-dev-logs`, claves `AAC_p…`) no cambian. Sin código de migración, porque nadie más tenía instalado el nombre anterior: la instalación del jugador se quitó con los scripts anteriores antes del cambio, y los paquetes anteriores pasaron a `out/old-releases/`. El repositorio de GitHub se renombra al publicar, con la confirmación del jugador.
- **Sin Python en los textos para jugadores** («el jugador no tiene por qué saber de desarrollo»): `README.txt`, `LEEME.txt`, `STATUS.md` y `ESTADO.md` ya no dicen que el paquete lleva Python. El apartado «desde el código fuente» lo conserva.
- **Repositorio renombrado** (7 de diciembre de 2026, «Renombra el repo»): `aefren/accessible-ck3-no-ocr`, con `origin` actualizado. GitHub redirige las direcciones anteriores.
- **Lo pendiente llegará** («agrega en los documentos en inglés y español que lo que no está aún implementado vendrá en futuras instalaciones»): «What cannot be done yet» de `STATUS.md` y «Lo que todavía no se puede hacer» de `ESTADO.md` empiezan diciendo que eso aún no está disponible pero llegará en futuras versiones, y mover ejércitos dice «todavía». Las notas de la release dicen lo mismo.

## Estado: 0.9.5 experimental, vista de condado traducida y probada en inglés por el jugador

Pedido del jugador (6 de diciembre de 2026, «Si. Haslo así.»): traducir ya la vista de condado y dejar aparte la reducción de las dos expresiones gigantes de su cursor. Detalle en [docs/traduccion-condado-0.9.5.md](docs/traduccion-condado-0.9.5.md).

**Investigado**: los dos `onclick` del cursor de la vista de condado (478.066 y 447.619 caracteres, fallo previo de `test_expression_budget`) no llevan texto: unos 3.400 literales técnicos, `'no_buildings'` 1.204 veces. Crecen con el cuadrado de las filas de Distritos (0.9.0: 8 casillas fijas × 6 estados), porque el cursor encadena las condiciones de visibilidad de todas las filas siguientes. Con las frases de 0.9.4, el paso final cambia 41 frases del archivo, que crece 1 KB, y las dos expresiones no cambian. Traducir no depende de reducirlas.

**Implementado**:

- **177 frases** en `tools/gui_phrases_english_county.py` (total 1915): condado (AACCO1), construcción (AACCB1) y tipo de posesión (AACHY1), con los términos ingleses del juego (Holding District, Trade Post, Duchy District, Special District, Great District, Entrepôt District, Lessee, De Jure, Winter Severity…).
- `gui_text.UNTRANSLATED_OUTPUTS` queda vacío; `test_translation` mete la vista de condado en `TRANSLATED_OUTPUTS` y comprueba que las dos expresiones gigantes siguen sin frases.
- `translation_pending.json`: de 461 a 325 textos (los que quedan del condado son piezas de frases y descripciones de atajos del manifiesto, que no se dicen).
- Versión 0.9.5; documentación para jugadores en los dos idiomas (`LEEME.txt` gana la nota de idioma que ya tenía `README.txt`).

**Comprobado técnicamente**: `translate_gui.py` no deja frases en la vista de condado; las frases solo se comparan con `''` (detalle vacío); la compañera no las reconoce; `check_docs` correcto. Pruebas de los módulos afectados (`test_translation`, `test_county_sheet`, `test_county_building_sheet`, `test_expression_budget`, `test_front_menus`, `test_interaction_menu_outliner`, `test_neighbors_sheet`, `test_station_probe`; 127 pruebas, 191 s): solo falla `test_expression_budget` con el **fallo previo**, con los mismos tamaños (447.619 y 478.066). Sin ejecutar: la suite completa y `test-dev-install.ps1`.

**Prueba del jugador en inglés** (sesión 9e007f78, según el registro): la vista de condado y la construcción hablaron en inglés: «Earldom of Dubhlinn, your county», «De Jure: Duchy of Meath, no holder. Enter: open the title», «County Popular Opinion of you: -15», «Control: 42 (-0.10 per month)», «Culture: Norse-Gael, acceptance 25%, not your culture», «Baronies. Dubhlinn, Castle, terrain Plains, county capital, selected. 1 of 5», «Baile Átha Troim, no holding», «Districts. Holding District: City Holding District. Enter: open», «District 1: Villages District», «Building slots used: 2 of 2», «Slot 1: Village Butcher», «Next level cost: Gold. 100 (you cannot afford it)», «Queue Farming Villages II. Ctrl+Enter», «Replace the building. Ctrl+Enter: replace». 57 mensajes AACCO1 y 58 AACCB1, 302 con `AACLANG=english`; ningún `console.cpp:1245` ni clave `AAC_p` sin resolver; `error.log` solo con líneas del juego; cierre normal. «Faith: Catolicismo» viene de la partida, empezada en español (0.9.4). No se probaron el tipo de posesión, arrasar, las capitales ni una obra real (no había oro).

**Confirmado por el jugador** (6 de diciembre de 2026): «Lo he probado. Funciona bien.»

**Corrección** (pregunta del jugador: no encontraba los atajos en español): los «nombres de los atajos del manifiesto» que 0.9.3 y 0.9.4 daban como pendientes no llegan a la voz. Son el campo `shortcuts` del contrato de cada hoja (`main_tab_sheet.contract`) en `aac-manifest.json`, y la compañera no lee ese campo (ninguna referencia en `companion/`). Los demás textos de `translation_pending.json` son igual de internos: descripciones de contrato, mensajes de diagnóstico de `reader.jsonl` (`speech.py`, `identity_model.py`, `main.py`) y piezas de frases ya traducidas; la GUI generada no conserva español. Corregidos `STATUS.md`, `ESTADO.md` y `README.md`: solo el instalador sigue en español.

**Pendiente**: reducir las dos expresiones del cursor (y vigilar las dos de la construcción, 126.846 y 121.894, justo por debajo del límite), el instalador y la prueba del jugador en inglés y en español.

## Estado: 0.9.4 experimental, GUI de las hojas de campaña y del vestíbulo traducida y probada en inglés por el jugador, con correcciones sin probar

Pedido del jugador (6 de diciembre de 2026, «Continúa con el resto de las traducciones»): traducir el resto de las ventanas con el mecanismo de 0.9.3. Detalle en [docs/traduccion-hojas-0.9.4.md](docs/traduccion-hojas-0.9.4.md).

**Implementado**:

- **1331 frases** en `tools/gui_phrases_english_sheets.py` (total 1738): reino, título, pretendientes, elección, fe, creencias, rito, cultura, divergir, casa y dinastía, domicilio, diarquía, ejército, combate, batalla, militar, guerras, consejo, corte, actividades, estilo de vida, matrimonio, contratos, interacciones, barra lateral, memorias, conjuras, facciones, pestes, decisiones, situaciones, diálogos, el vestíbulo de Nueva partida (exploración geográfica, ficha del gobernante) y las reglas.
- Términos del juego tomados de su localización inglesa (Rite, Faith, Tenet, Barter Goods, Herd, Station, Kurultai, Scales of Power…).
- `gui_phrases_english._merge` fusiona los dos módulos y se niega ante una frase repetida.
- `translate_gui.TECHNICAL` filtra rutas de foco, diagnóstico, huella de eventos e identificadores: la lista solo muestra frases y textos nativos del juego.
- `test_translation`: toda la GUI generada sin español salvo `UNTRANSLATED_OUTPUTS`.

**Comprobado técnicamente**: las frases nuevas que aparecen en comparaciones (313) son comparaciones de cambio con la misma expresión en los dos lados; «activado/desactivado» de los ajustes se compara con una variable escrita por la misma expresión. Las claves de salto (`elegido`, `soldados`, `cerradas`) no se traducen. La compañera no reconoce estas frases. Suite completa (1139 pruebas, 925 s): solo falla `test_expression_budget` con el **fallo previo** de la vista de condado (447.619 y 478.066 caracteres). Corregidas en la entrega: `test_station_probe` compara `map_icon_layer.gui` con la salida ya localizada (el «sí» del diagnóstico del planificador, frase de 0.9.3), el ejemplo del detector usa un texto que no es frase y `translation_pending.json` baja de 1392 a 462 textos (casi todos de la vista de condado y de las descripciones de atajos del manifiesto). Sin ejecutar: `test-dev-install.ps1` (el instalador no cambia). Instalado y lanzado con `start.bat`.

**Prueba del jugador en inglés** (sesión 649b589e, según el registro): F1, el consejo, la corte, los caballeros, el reino, la diarquía, el ejército, la automatización, los hombres de armas, la fe, el menú de interacciones, la exploración geográfica de Nueva partida y el menú de pausa sonaron en inglés («Gold: 2.8. Vassals 1.1. Tributaries 0.0. Domain 1.6», «Head of Rite: …», «Rite divergence: 37%», «Assign Commanders: Limited. Ctrl+Enter: change», «Region. Europe. 4 of 21»). 866 mensajes con `AACLANG=english`; ningún `console.cpp:1245` ni clave `AAC_p` sin resolver; `error.log` solo con la línea del juego (`COURT_WINDOW_NO_COURTIERS`) y errores de script del juego.

**Hallado en la prueba y corregido** (sin probar todavía en el juego):

- «Nueva pista.»: el texto de los avisos del panel de pistas iba dentro del literal del protocolo y el paso final no lo veía. `suggestions_panel.notifier` lo pone en su propio literal; frases «Nueva pista», «Nueva alerta» y «Nuevo aviso diplomático».
- «Dismiss, a Sichfraidh»: el `', a '` del destinatario (`interaction_parts`) no lo detectaba `translate_gui` (una sola letra). Frase `', a '` → `', to '`.
- «Faith católica.»: `'Fe '` pasa a «Faith: ».
- El icono `trade_category_fabrics` de F1 va seguido de su nombre («Fabric»): `trade_category_\w+` entra en `SILENT_ICONS`.
- **No es del mod**: «Catolicismo», «católica», «cristiana romana», «insularistas» y «el Papacy». La partida guardada, empezada con el juego en español, lleva los nombres de las fes y los ritos (`catholic` → «Catolicismo», «católica»; `roman_rite` → «Rito romano», «cristiana romana»; `insular_celtic` → «Insularismo»). Cierra el fallo «Catolicismo» del plan de traducción.
- Esperado: «Titular: Tú», «sin titular. Intro: abrir el título» y «condado en …» son de la vista de condado, que sigue en español.

Comprobado técnicamente tras las correcciones: `test_translation`, `test_suggestions_panel`, `test_character_sheet` y `test_interaction_menu_outliner`. Pendientes: 461 textos.

**Pendiente**: la vista de condado y sus hojas (condado, edificios, tipo de posesión), los nombres de los atajos del manifiesto, el instalador, instalar las correcciones (CK3 estaba abierto) y probarlas.

## Estado: 0.9.3 experimental, GUI de F1, HUD, eventos y menús traducida y probada en inglés por el jugador, con sus correcciones

Pedido del jugador (6 de diciembre de 2026, «Si. Adelante.»): la entrega 0.9.3 del plan de traducción, empezando por F1, el menú de pausa y los eventos, con la vista de condado aparte. Detalle en [docs/traduccion-gui-0.9.3.md](docs/traduccion-gui-0.9.3.md).

**Implementado**:

- **Paso final de la generación** (`gui_text.localize_output`, llamado en `build_mod.generate` tras `generate_events`):
  - cambia por `Localize('AAC_p<sha1>')` cada literal de una expresión `[...]` que coincide entero con una frase de `tools/gui_phrases_english.py`;
  - no toca comentarios ni argumentos de `Localize`; queda fuera `gui/window_county_view.gui` (`UNTRANSLATED_OUTPUTS`);
  - el `.yml` español lleva la frase y los demás la inglesa; `check()` rechaza valores de protocolo (`PROTOCOL_VALUES`), comillas simples y `FORBIDDEN`.
- **407 frases**: F1, listas de personajes, HUD (Tab, alertas, diplomacia, domicilio), eventos, menú de pausa, guardar, cargar, ajustes, mensajes, menú principal y nueva partida. Las frases comunes cambian en todas las ventanas.
- **Compañera**: la fila de escribir el nombre de la hoja de guardar se reconoce con la regla `typing_row` (`main.py`), no con `startswith('Escribe el nombre')`.
- **Herramienta** `tools/translate_gui.py <generación> [archivo.gui …]`: frases que faltan por archivo (unas 1800).
- **Corregido antes de entregar**: la regex `(?<!Localize\()'…'` se desalineaba tras un `Localize('…')` y se saltaba frases; ahora `gui_text.LITERAL` consume el `Localize` entero.

**Comprobado técnicamente**:

- `test_translation` (27 pruebas, con una generación completa): todas las frases usadas y solo dentro de expresiones, superficies traducidas sin español, vista de condado sin frases, `.yml` correctos.
- Otros 13 módulos que leen la GUI generada o la hoja de guardar (`test_character_details`, `test_events`, `test_front_menus`, `test_gui_diagnostics`, `test_interaction_menu_outliner`, `test_main_menu`, `test_neighbors_sheet`, `test_settings_sheet`, `test_setup_foundations`, `test_character_sheet`, `test_pause_save_load`, `test_pause_exit`, `test_keyboard_trace`): correctos.
- `test_expression_budget` sigue con el **fallo previo** de la vista de condado (447.619 y 478.066 caracteres); la mayor expresión del HUD sigue en 22.179.
- `tests/translation_pending.json`: de 1745 a 1410 textos. `check_docs` correcto.
- Sin ejecutar: la suite completa y `test-dev-install.ps1`.

**Probado por el jugador en inglés** (sesión f8130438), según el registro:

- F1 entero en inglés: «Location: Dubhlinn. In your capital. Enter to view the holding, Control Enter to go to the map», «Stress: level 0, 0 of 300 points», «Key people. Spouse: … Opinion of you: +97», la legitimidad («Aspiring ruler, 1 of 5. Legitimacy level for Count Rank…»), vecinas por tierra y por mar, títulos, derechos y diplomacia;
- Tab («Alerts. No alerts», «Diplomacy. No diplomatic notices», «Tips, 6 unread… Danger. New»), el menú de pausa («Save Game, key 1»), guardar («Suggested name: …», «Type the name…», «Saving game»), los ajustes y el menú principal;
- 410 mensajes con `AACLANG=english`; ningún `console.cpp:1245`, `protocol_error` ni clave `AAC_p` sin resolver; `error.log` solo con una línea del juego;
- en español, como se esperaba: la vista de condado, la ficha de la casa y las demás ventanas sin traducir.

**Hallado en la prueba y corregido** (probado después, sesión b43cae01):

- Salir de la partida seguía en español («Guardar la partida como autosave_exit: sí», «Saliendo al menú principal»): 8 frases de `pause_exit_sheet`, y de paso las 8 del tutorial.
- **El eco al escribir el nombre de la partida no se activaba desde 0.6.3**: `main.py` leía `item.text`, y la hoja llega convertida en `Item`, con el texto en `name`; `typing` era siempre falso. Ahora `main.is_typing(item)`, probado en los dos idiomas (`test_save_name_row_turns_on_the_typing_echo_in_both_languages`).
- Cinco iconos de los avisos de Tab salían como desconocidos (`court_physician_icon`, `hostage`, `child_icon`, `county_icon`, `cs_knight_icon`). Acompañan a un texto que ya dice lo mismo: pasan a `SILENT_ICONS`.
- No es del mod: los apodos («'el/la Viejo'», «'el Cabezón'») y «las Isles» en inglés vienen del `gamestate` de la partida, empezada con el juego en español (29 apariciones de «el/la Viejo»).

Comprobado técnicamente tras las correcciones: `test_translation`, `test_pause_exit`, `test_pause_save_load`, `test_character_sheet` y `test_tutorial` (109 pruebas). Pendientes: 1392 textos.

**Probado por el jugador en inglés** (sesión b43cae01): el eco al escribir el nombre de la partida («s», «a», «v», «e», «space», «backspace», «delete», 79 `typed_key`) y salir («Exit Game. Save the game as autosave_exit: yes.», «Exit to Main Menu, Control Enter key.»). 58 mensajes con `AACLANG=english`; ningún `console.cpp:1245` ni clave sin resolver; `error.log` solo con la línea del juego.

**Siguiente**: el resto de las ventanas con `translate_gui.py`; el eco no se ha probado con el juego en español.

## Estado: 0.9.2 experimental, infraestructura de la traducción y voz de la compañera, probadas en inglés por el jugador

Pedido del jugador (6 de diciembre de 2026): revisar el plan de traducción ([docs/plan-traduccion-mod.md](docs/plan-traduccion-mod.md)) y empezar a implementarlo. **Implementado** (fase 1 del plan más una superficie de cada camino):

- **GUI** (`tools/gui_text.py`): `t('clave')` → `Localize('AAC_clave')` y `KeyError` al generar si la clave falta.
  - Catálogos `gui_text_english.py` (referencia) y `gui_text_spanish.py`, con las mismas claves. `check()` rechaza `[ ] $ # @ £ § " \ |` y los saltos de línea.
  - `write_localization` escribe `localization/<idioma>/aac_ui_l_<idioma>.yml` en los nueve idiomas (español en `spanish`, inglés en los demás) con `AAC_LANG`, en todas las variantes. `check_collisions` compara los hashes murmur3 con las claves del juego y con las demás del mod.
  - Manifiesto `translation`.
- **Marca del idioma sin comando de consola nuevo**: `gui_text.language_pad` pone ` AACLANG=<idioma>` entre `|AAC_END|` y el relleno en el emisor de campaña, los mensajes del menú principal y el emisor de `front_sheet`.
- **Compañera** (`companion/voice_text.py`, catálogos `voice_text_english.py` y `voice_text_spanish.py`, `t(clave, **valores)`):
  - al arrancar, el idioma de `pdx_settings.txt` del perfil; si no hay, inglés;
  - `LanguageMarks` lee la marca del texto en bruto antes de decodificar, aunque llegue partida entre dos lecturas;
  - el evento `language` de `reader.jsonl` registra cada cambio, con su `source`.
- **Traducido**:
  - en `gui_expr`, el separador decimal de `balance`/`decimal` y «año/años»: unas 25 hojas; también el separador propio de `county_sheet`, `culture_sheet`, `domicile_common` y `vassal_contract_sheet`;
  - el resumen de campaña completo. Los recursos y sus niveles usan `game_concept_*`; en español, «Nivel de renombre» pasa a «Nivel de esplendor», como el juego;
  - en la compañera: los estados de `Item.speech`, los encabezados del menú principal (`main_menu.HEADINGS` queda como lista de secciones), «Sin información adicional», el reloj y «Resumen cerrado».
- **Pruebas**:
  - `tests/translation.py`: el entorno de `GuiEvaluator` (`Environment`) resuelve `AAC_` en español por defecto antes que la `Localize` de cada prueba; `derive()` sustituye las copias `{**environment}`; `game_localize` da los textos reales del juego; la voz queda en español al importarlo.
  - `tests/test_translation.py`: catálogos, los nueve `.yml`, colisiones, marca, `pdx_settings.txt`, Alt+Z y reloj en inglés.
  - Guarda de literales: un trinquete por archivo contra `tests/translation_pending.json` (1910 textos en 126 archivos; se regenera con `python tests/test_translation.py --pending`).
- **Instalador**: bloque `TranslationFiles` en `dev-common.ps1`, actualización desde 0.9.1 (`$beforeTranslationInventory`) y caso nuevo en `tests/test-dev-install.ps1` (sin ejecutar).
  - **Al revés no funciona**: los `.bat` de la release local 0.9.1 (`accessible-ck3-no-ocr-0.9.1/`) no conocen el inventario 0.9.2 y dicen «Inventario de instalación incompatible» al arrancar e instalar. Le pasó al jugador el 6 de diciembre de 2026, tras instalar 0.9.2 desde el repositorio. La instalación estaba bien: el `start.bat` de la raíz la lee (218 archivos). Con una instalación más nueva hay que usar los `.bat` de la raíz o una release generada con la misma versión.

**Comprobado técnicamente**:

- 72 de 83 módulos de prueba (unas 1100 pruebas), con expectativas actualizadas: versión, marca de idioma, «Nivel de esplendor», encabezados y claves del mod en `test_personal_beliefs_sheet`.
- **Fallo previo** en `test_expression_budget`: dos `onclick` del cursor de la vista de condado de 447.619 y 478.066 caracteres. Son idénticos al generar desde HEAD y no tienen `Localize`; probablemente vienen de Distritos (0.9.0). La mayor expresión del HUD sigue en 22.179.
- `check_docs` correcto.
- Sin ejecutar: `test-dev-install.ps1`.

**Visto en el registro, sin confirmar por el jugador** (sesión 332519fd, CK3 en inglés, instalación anterior a los separadores de las cuatro hojas):

- evento `language` con `source: settings` y `language: english`;
- 63 mensajes con `AACLANG=english`, del menú y de la partida; ningún `console.cpp:1245`;
- CK3 conserva los espacios de los extremos de los valores del `.yml`: «1st of January, 1067 AD. Speed 3. Paused.» y «… of Dubhlinn. 41 years.»;
- encabezados del menú en inglés («Multiplayer. Host Game»);
- `error.log` sin líneas del mod;
- Alt+Z no se usó.

**Probado por el jugador en inglés** (sesión 4f86e4ee, con los cuatro separadores), según el registro:

- Alt+Z dice «Gold: 16, +1.7 per month.», «Level of Fame: Established.» y «Summary closed.»;
- el reloj dice «Paused.», «Speed 3.» y «Running.»;
- los números: «Oro: 2.7» y «5 years»;
- 104 mensajes marcados; los 17 sin marca son los `AACD1`;
- ningún `console.cpp:1245` y `error.log` limpio.

**Fallo**: «Level of Splendor: Renombre. Insignificant.». El nivel del juego lleva `@dynasty_prestige_icon!` y la tabla de iconos de la compañera, en español, lo dice «Renombre». «Rito: Catolicismo» sale de la GUI (`GetFaith.GetNameNoTooltip`); sin investigar.

**Implementado después de la sesión 4f86e4ee, sin probar en el juego** (pedido del jugador: «Continúa con el resto»): toda la voz propia de la compañera sale de sus catálogos.

- **Iconos**:
  - la tabla de 135 iconos pasa a `ICONS` de `voice_text_english.py` y `voice_text_spanish.py`, con los nombres ingleses del propio juego (`game_concept_*`);
  - las variantes de las hojas, a `SHEET_ICONS`;
  - `voice_text.Localized('ICONS', …)` es un `Mapping` que lee el idioma en uso en cada consulta, y lo usan `collection_model.DESCRIPTION_ICONS`, `event_model.EVENT_ICONS` y `character_sheet_model.SHEET_ICONS`.
- **Reglas que leen texto del juego**: `RULES` y `voice_text.rule(clave)`, sin distinguir mayúsculas salvo la conjunción, que va con `(?-i:…)`:
  - el estrés tras su icono («de estrés» / «[icon]20 Stress»);
  - la conjunción de una lista de iconos (`y|e|o|u` / `and|or`);
  - el sueldo (`/mes` / `/month`);
  - los clics de los tooltips de Pistas («clic» / «click» → Intro/Enter, «clic secundario» / «right-click» → Supr/Delete).
- **Avisos y frases**:
  - los avisos de error de `main.py`;
  - la carga de partida («Continuando partida» / «Continuing game»);
  - los eventos (opciones, consecuencias, nombres);
  - el mapa (rumbos, vecinas, distancias, ubicación de F1, «Rito» / «Faith»);
  - el acantonamiento;
  - los avisos comunes de las hojas y de Pistas;
  - las colecciones de Nueva partida;
  - el eco al escribir (`CHARACTERS`, «mayúscula A» / «capital A»).
- `voice_text.t` acepta valores por posición (`{0}`).
- Alt+Z ya no dice el icono del renombre delante del nivel: «Level of Splendor: Insignificant.», en español también.
- Pruebas: `test_translation.EnglishCompanionTests` y la comprobación de las tablas de los catálogos.
- **Sigue en español** (parte de la GUI, 0.9.3):
  - las frases que escribe el generador (F1, vista de condado, menú de pausa, eventos, menú y Nueva partida);
  - el `label` y la `instruction` de los contratos de colección (`setup_identities`);
  - `main.py` reconoce la escritura del nombre de la partida por el texto de la GUI «Escribe el nombre», así que hay que cambiarlo a la vez que `pause_save_sheet`.

Instalado y lanzado (sesión 744f94d6); pasan 48 módulos de prueba afectados (877 pruebas). **Siguiente**: que el jugad**Probado por el jugador en inglés** (sesión 744f94d6; el jugador revisó y autorizó el commit), según el registro:

- carga y campaña: «Continuing game», «Campaign.»;
- mapa: «Earldom of Dubhlinn. Culture: Norse-Gael. Faith: Catolicismo. Ruler: you.»;
- F1: «In your capital» y «Rasgos. Lustful. 1 of 4.»;
- Alt+Z: «Level of Splendor: Insignificant.», sin el icono, y los tooltips de Mayús+V en inglés;
- 125 mensajes, todos con `AACLANG=english` salvo los 12 `AACD1`;
- ningún `console.cpp:1245`, `protocol_error` ni icono desconocido; `error.log` solo con la línea del juego.

No se probaron: un edificio de la vista de condado, las vecinas, un evento ni el acantonamiento.

**Siguiente**: la GUI como entrega 0.9.3, empezando por F1, el menú de pausa y los eventos; la vista de condado espera a la tarea del presupuesto de sus expresiones. experimental, documentación para jugadores en inglés

Pedido del jugador (6 de diciembre de 2026): la comunidad es sobre todo anglófona; como mínimo el inglés debe estar listo, empezando por la documentación. **Implementado**: `STATUS.md`, `KEYS.md` y `THIRD-PARTY-NOTICES.md` en inglés (idioma principal); sus parejas en español son `ESTADO.md`, `ATAJOS.md` y `COMPONENTES-DE-TERCEROS.md` (antes `THIRD-PARTY-NOTICES.md`). `README.md` empieza en inglés, con un bloque «En español». La release lleva `README.txt` (inglés) y `LEEME.txt` en la raíz y la documentación en `documents/english` y `documents/spanish`; `build_release.py` (`check_docs`) se niega si falta un documento o si alguno de los cuatro con versión no dice la del mod y la del juego. Los documentos en inglés avisan de que el mod habla en español y citan lo que se oye en español con su traducción. **Revisado el registro** de la sesión del jugador con CK3 en inglés (run `dd736d45`, release `431a7402`): los textos del juego salen en inglés y los del mod en español, mezclados («Cultura: Norse-Gael», «Intrigue: Intriga. +2», «Oro: 16, +1,7 al mes»); sin `console.cpp:1245` ni errores del mod; «Catolicismo» salió en español sin explicar; dos «Ventana del juego sin lectura» en F1 sin tecla previa; iconos desconocidos `trade_category_fabrics` y `court_physician_icon`. **Siguiente**: traducir el mod (claves de localización por idioma en la GUI con inglés en los idiomas sin traducción, catálogo de la compañera según el idioma que publique el juego, números y nombres de teclas); plan para una sesión nueva en [docs/plan-traduccion-mod.md](docs/plan-traduccion-mod.md). Detalle en [docs/documentacion-ingles-0.9.1.md](docs/documentacion-ingles-0.9.1.md).

## Estado anterior: 0.9.1 experimental, release local con Python propio y el mod ya generado, comprobada técnicamente

Pedido del jugador (6 de diciembre de 2026): una release local en la raíz del proyecto para simular una real: instalar, jugar y desinstalar desde ella. **Implementado**: `tools/build_release.py` arma `accessible-ck3-no-ocr-<versión>/` y su `.zip` en la raíz (ignorados por git): lanzadores `install.bat`/`start.bat`/`uninstall.bat` y `LEEME.txt` (plantillas en `tools/release/`), documentación y licencias, y en `app/` los `dev-*.ps1` con `launch_manifest.py`, la compañera, las DLL, `app/python` y el mod ya generado en `app/payload`. `app/python` es una copia del Python que ejecuta el script, sin paquetes de terceros, pruebas ni depuración. Los scripts de desarrollo entran en modo release si existe `app/aac-release.json` (`$script:DevRelease` en `dev-common.ps1`):

- `Resolve-DevPython` usa solo `app/python` con `-E -s -B`, nunca el del PATH.
- Los mensajes nombran `install.bat` (`$script:DevInstaller`, también `launch_manifest.py --installer`).
- `Exit-DevError` da los errores en una línea.
- **El mod va ya generado** (decisión del jugador del 6 de diciembre de 2026, tras preguntar si hacía falta regenerarlo): es el mismo para todos con CK3 1.21.1.1, salvo el identificador de sesión, y solo el recibo y el descriptor llevan rutas del equipo, que se escriben al instalar. `build_release.py` lo genera con el Python del desarrollador y comprueba versión, variante base, contrato y que no lleve la ruta del perfil. `install.bat` pasa `launch_manifest.py --release` sobre `app/payload` (versión y 154 archivos contratados) y lo copia; `start.bat` pasa la misma comprobación con `--release`, que cambia el consejo: con otra versión del juego hace falta otra versión del mod, no reinstalar. La release no lleva el generador, numpy ni Pillow, y se niega a instalar las sondas.
- Instrucciones de instalación revisadas: sección «Instalar, jugar y desinstalar» en `ESTADO.md` (pasos, errores y qué hacer, `-GameRoot` desde una consola, actualizar el mod, tras un parche, desde el código fuente), las mismas en `LEEME.txt`, enlace desde `README.md` y estado actual al principio de `docs/instalacion-desarrollo.md`.

Cambios comunes a desarrollo y release:

- `Resolve-DevGameRoot` busca primero en las bibliotecas de Steam (`Get-DevSteamGameRoots`: registro y `libraryfolders.vdf`) y usa `[IO.Path]::Combine`, porque `Join-Path` fallaba con unidades inexistentes.
- El aviso de generación dice «unos dos minutos» y se retiraron los mensajes de 0.1.x del arranque y la instalación.
- La generación baja de unos 130 a 81 s con `gui_source.parse_cache()`, que solo activa `build_mod.generate`: guarda los últimos 64 árboles, porque el 47 % de las lecturas repetían un texto. La salida es idéntica y el pico de memoria sube de 591 a 765 MB. Fuera de `generate` no hay caché, porque `test_main_tab_sheets` amplía un árbol leído. El zip instala en 134 s, frente a 177-283 s antes.

No se usa `._pth`, porque su modo aislado no añade la carpeta del script a `sys.path`. `build_release.py` verifica el aislamiento en cada release (PATH sin Python, `PYTHONPATH`/`PYTHONHOME` trampa: ninguna ruta fuera de `app/`). **Comprobado técnicamente**: `test-dev-game-root.ps1` (13) y `test-dev-start.ps1` (11). `test-dev-install.ps1` se detiene en su segundo caso («actualizar la sonda 0.3.8»: «Inventario de instalación incompatible»), un fallo previo que se reproduce igual con el `dev-common.ps1` anterior. El zip, descomprimido en una ruta con espacios y con un perfil desechable y PATH sin Python: instala (283 s con la caché fría y 154 s después), pasa `launch_manifest.py`, desinstala dejando el perfil limpio, y `start.bat` sin instalación lo dice sin abrir CK3. Con el mod ya generado (187 MB descomprimida, 22 MB en zip): instala en 22 s y reinstala en 25 s; con un CK3 falso de versión 1.22.0, o con la versión correcta y un archivo contratado cambiado, dice el motivo y «No se ha instalado nada» sin tocar el perfil. **Pendiente**: la prueba del jugador en su perfil real. Para la release pública, armarla con un Python 3.12 reciente y decidir qué hacer con la marca de Internet del zip. Detalle en [docs/release-local-0.9.1.md](docs/release-local-0.9.1.md).

## Estado: 0.9.1 experimental, Mayús+F9 abre Actividades, confirmado por el jugador

Pedido del jugador (5 de diciembre de 2026): CK3 1.21 dejó Actividades sin tecla (F9 es ahora Decisiones) y la lista y el planificador quedaron fuera de su alcance; propuso la misma tecla con Mayús. **Implementado**: `activity_list_sheet.adapt_hud_key` añade `shortcut = _shift_f9` al botón nativo `tab_activities` de `hud.gui` (blockoverride `maintab_button`), con su `onclick`, `down` y tooltip intactos: abre y cierra como el clic, y la hoja sigue a la ventana por `IsGameViewOpen` como antes. Es el patrón del juego (Decisiones lleva `decision_window` en el mismo bloque; corte real en Mayús+F2 junto a F2). Guardas del generador: `_shift_f9` definido como `shift+f9`, ninguna tecla con nombre del juego en `shift+f9`, ningún `.gui` del juego que la reciba (`free_key`) y botón reconocido sin tecla previa. La compañera traza F9 (`keyboard_trace.KEYS`, `0x78`). **Comprobado técnicamente**: `test_activity_sheets` (con `OpenKeyTests`, 4 pruebas nuevas, una sobre la generación completa), `test_keyboard_trace` y los 13 módulos que leen la versión o el `hud.gui` generado (19 y 355 pruebas, sin fallos); instalado (sesión `ff092854`, `hud.gui` instalado con un único `_shift_f9`) y lanzado. **Prueba del jugador (sesión `ff092854`, 5 de diciembre)**: a las 05:29:02 `key_input` `f9` con `shift: true` abrió `activity_list` («No tienes actividades en curso…») y Abajo leyó «Actividades grandiosas (1)»; ningún `decisions_sheet` tras la pulsación, así que F9 no se dispara con Mayús y no hace falta cederla. Las F9 sin Mayús abren Decisiones. Sin `console.cpp:1245` ni errores del mod en `error.log` (el aviso de `CourtWindow`/`COURT_WINDOW_NO_COURTIERS` de las 05:18:44, al abrir la Corte con F6, no viene de este cambio). Detalle en [docs/tecla-actividades-0.9.1.md](docs/tecla-actividades-0.9.1.md).

## Estado: 0.9.0 experimental, el mod pasa a CK3 1.21.1 («Florin»), comprobado técnicamente

Pedido del jugador (5 de diciembre de 2026): tras la actualización del juego, `dev_install.bat` se negaba a generar (el generador exigía 1.20.1.2). **Implementado**: `tools/update_game_contract.py` reescribe el contrato (88 archivos contratados cambiados, `GAME_VERSION = '1.21.1'`, contrato geográfico rehecho con 4 archivos nuevos) y `tools/check_engine_api.py` comprueba que cada función de la GUI generada existe en `ck3.exe` (macros de `data_binding` y `GetX('clave')` de bases de datos aceptados; 5125 de 5138 nombres de la GUI del juego encontrados por el método); **0 funciones del mod ausentes**. Comparación de la generación nueva con la 0.8.2 usando la misma sesión. Portes: Mi señorío (F2) agrupa el dominio por mercados (`GetTradeMarketDomainItems`, `TradeMarketGroup`, Intro pliega) y lee prosperidad, control y opinión popular (`AccessProsperityChange`, `AccessOpinion`); la vista de condado lee opinión, control y prosperidad en el orden de la ventana y recupera invierno, terreno y regimiento acantonado como datos propios (en 1.21 dejan de ser `HoldingStatus`; el acantonamiento es `lazy`), **sin caminos, edificios ni distritos**; la hoja de construcción (`county_building`) sale del registro hasta portarla a `district_view`; Corte usa `GetCourtOrCouncilPositionItems` (el puesto de consejo del cónyuge no se lee y los puestos pierden «1 de N»: leerlo pasa por `GetCouncillor('councillor_spouse')`, posible nulo); fila de instrucciones de la casa retirada; `AreMoreInteractionsVisible`, `GetCostTooltip`, `IsHoldingConstructionInProgress` e `IsSteamSubscriptionActive`; `sheet_engine` reconoce `enabled = no` y amplía las raíces ajenas de la auditoría a `widgetid` y tipos. Geografía: 78 regiones nuevas de mecánicas excluidas (`MECHANICAL_REGIONS`, prefijos y `_bounty_region`; las innovaciones nuevas sacaban de la raíz a Asia, Estepa, Asia Menor y Tíbet): la raíz vuelve a ser la de 1.20. **Teclas del juego nuevas**: F5 Comercio (sin lectura), Corte F6, Intriga F7, Facciones F8, Decisiones F9; Actividades sin tecla nativa (solo el botón del HUD); el menú principal pierde sus teclas 1–4 y 0. Las hojas siguen a la ventana, no a la tecla. Los modos de mapa nuevos de Ctrl+Mayús+S y Ctrl+Mayús+T ceden ante acantonar y la lección (`event_accessibility.CEDED_SHORTCUTS`); consejos del tutorial al día (`reactive_advice.KEYS`). **Comprobado técnicamente**: todos los módulos de prueba (1116 pruebas en dos tandas, 7 saltadas a propósito: construcción y casillas de edificio); generación completa y `check_engine_api` sin ausencias. Expectativas que ya fallaban antes del porte: `test_house_sheet` desde 0.8.2 (simulacro sin los iconos de estado) y `test_notifications` desde 0.7.13 (resumen de batalla en el registro). **Pérdida para el jugador**: Actividades sin tecla nativa deja la lista y el planificador fuera de su alcance; propuesta Mayús+F9. **Primer arranque** (menú, AAC1 publicado): `error.log` señaló cuatro expresiones del mod rechazadas al cargar, corregidas: `HoldingTypeItem.CanConstructBuilding` → `CanConstructDistrict` (existe en otro tipo y `check_engine_api` no lo vio), `HoldingTypeItem.GetTooltip` y `HoldingView.GetHoldingUnderConstructionTooltip` piden `( GetPlayer.Self )`, y `development_level` en el orden de vecinos y de la sonda de acantonamiento → `prosperity_level`. `check_engine_api` compara ahora también la aridad con la GUI nativa (detecta dos de las cuatro). CK3 carga toda la GUI en el menú: `error.log` tras arrancar es la prueba definitiva de un parche. **Segunda prueba** (sesión `8961bccb`): la vista de condado había perdido la construcción (Av Pág no pasaba de «Posesión seleccionada»), un elemento mudo tras «Terreno» (estados ocultos de `GetHoldingStatuses`) y silencio al pasar a una baronía sin titular. **Implementado**: categoría Distritos (`county_sheet.DISTRICTS`, un productor por estado, Intro abre y Ctrl+Intro cancela), construcción portada a la subventana `district_view` (`county_building_sheet` de nuevo en el registro, cuatro categorías por estado, latido dentro de la subventana que solo abre la hoja con `IsBuildingTracksViewShown`, porque la subventana oculta corre su ciclo al crearse con la vista de condado); en la compañera, un salto de categoría que sigue a una confirmación de la misma hoja en menos de 1,5 s se dice detrás de ella en vez de cortarla (`follows_confirmation`), estados limitados a epidemias y leyendas, modificadores de la posesión y cursor a «sin titular». Contrato al día para CK3 1.21.1.1 (solo cambia `ck3.exe`). **Comprobado técnicamente** con pruebas nuevas de las dos hojas; **sin probar en el juego**. Sin revisar a fondo: domicilio, libro mayor, caballeros, inventario y las filas nuevas de F1 (comerciantes, compañía). No se ha ejecutado `tests/test-dev-install.ps1`. **Tercera prueba (run f3092a33, sesión `a0258b19`, 5 de diciembre)**: confirmados en los registros Distritos, la hoja de construcción (niveles, costes, desglose, distritos posibles), la propuesta de tutor desde Pistas, los filtros de matrimonio y F1; sin `console.cpp:1245` ni errores del mod. El juego se cerró a las 03:31:53 porque la app de Claude se actualizó (18.19841.1.0 → 18.35363.2.0) y CK3 se había lanzado desde su terminal: no fue el mod. **Corregido** (comprobado técnicamente, sin probar en el juego): «Cancelar la construcción» exige `IsConstructing` (el `abort_button` vive en `vbox visible = IsConstructing`) y «No se puede construir ahora» exige el contenedor de costes del nivel elegido (`cant_construct`), que repetía «Ya se ha construido Templo II» con el actual elegido; Escape de F1 cede también mientras una hoja de la capa de diálogos tiene el foco (`neighbors_sheet.CEDE` con `OVER_F1`): una pista abrió a la vez la ficha del obispo y «Comenzar conjura», el Escape cerró la ficha y la interacción quedó abierta y muda (sonda `I1` 58 s), y la pista del tutor necesitó tres Intro; la compañera avisa a los 15 s si tras «Continuando partida» no llega la marca de carga (`LoadWatch.expired`, `game_load_missing`) y dice «Cargando partida» si llega después (un Intro un segundo después de traer CK3 al frente no lo recibió el juego). **Sin corregir**: «Obra en cola» no comprueba el resultado (sonó tres veces en Carraig Fhearghais, ciudad ajena; sin saber cuántas obras entraron), la primera apertura de la construcción no se anunció (falta `g8 r2`), la primera pasada por Distritos posibles omitió «(no puedes pagarlo)» en cinco filas, Intro mudo sobre «Posesión seleccionada», la fila de fe y casa de matrimonio tarda unos 3 s y 19 iconos nuevos sin traducir. Pruebas: `test_gui_diagnostics`, `test_main_menu`, `test_lifestyle_sheets`, `test_neighbors_sheet`, `test_character_sheet`, `test_county_building_sheet` y `test_county_sheet` (163 pruebas, más 1 nueva de construcción). Detalle en [port-ck3-1.21-0.9.0.md](docs/port-ck3-1.21-0.9.0.md).

## Estado: 0.8.2 experimental, iconos de estado y casillas libres en la ficha (F1), probada en parte por el jugador

Pedido del jugador (14 de noviembre de 2026, captura de la ficha de Cathalán de Úlster): que F1 muestre todo lo de la ventana, con sus tooltips. **Investigado**: seis huecos ([investigacion-ficha-f1-2026-11-14.md](docs/investigacion-ficha-f1-2026-11-14.md)); esta entrega cubre los dos primeros. **Implementado**: las filas de Familia, Relación, Súbditos, Subordinados y Personas clave dicen los iconos de estado del retrato entre la edad y la opinión («Hijo, 12 años, rehén, con ganchos. Opinión hacia ti: +10») y Mayús+V añade el tooltip de cada uno (`courtier_item.status_labels`/`status_tooltips` sobre el mismo `STATUS` de Cortesanos; `who` reescribe `Character.` para Personas clave, cuyos datos pasan a ser perezosos para no leer un cónyuge o heredero nulo); el cónyuge añade «lejos de casa», que solo tiene el retrato grande. Las casillas «+» son filas al final de su sección (`character_sheet.slot`): Encontrar cónyuge en Cónyuges secundarios, Encontrar concubina/o en Concubinato, Educar vástago y Ofrecer pupilo en Pupilos, Educar vástago y Ofrecer tutela en Tutor; visibles con `IsPlayerInteractionShown` y huecos libres, Mayús+V con el tooltip de la interacción e Intro la abre o dice el motivo. La compañera limpia el «. » inicial y los puntos dobles del detalle de una persona. **Memoria**: no se recortaron iconos; F1 es el 2 % de la suma de cuadrados del mod y el cambio añade un 0,3 % del total; la mayor expresión de la ventana queda en unos 66 KB. **Comprobado técnicamente** (`test_character_sheet` 45, `test_courtier_item` 8 y los módulos de versión). **Probado en parte por el jugador (run 9f1f4a5f, 15 de noviembre)**: las filas de Familia dicen los iconos («Cummascach, 18 años, pariente, heredero jugable. Opinión hacia ti: +99», «Halfdan, 5 años, pariente, con ganchos», «Guðfrið, 32 años, caballero aclamado, con tierras») y Cónyuges secundarios lee «Casilla libre: Encontrar cónyuge. Huecos libres: 3. Intro para abrir»; fichas de otros personajes sin cónyuge o sin heredero abiertas sin errores del mod; sin `protocol_error` ni `console.cpp:1245`. **Segunda revisión del mismo run (03:31-03:34 UTC)**: iconos en Personas clave («Heredero jugable: Cummascach, 18 años, pariente» sin repetir «heredero jugable»; «Señor feudal: tú, 49 años, pariente, parentesco con el jefe de dinastía, con tierras»), la casilla de Pupilos («Casilla libre: Educar vástago. Huecos libres: 2») con su Mayús+V («Educar vástago, Nombrar pupilo y tutor en tu corte») y «Buscar cónyuge para esta persona» en la ficha de un hijo, cuyo Intro abrió Concertar matrimonio; sin errores del mod ni `console.cpp:1245`. Sin probar: Intro sobre una casilla, Mayús+V sobre una fila con iconos, y las casillas de Concubinato y Tutor. `error.log` tiene 28.519 «Object of type 'character' is not valid for 'ES_OA'», solo mientras estuvo abierta la ventana de memorias de Halfdan e Ivar (no con las tuyas ni las de Björn): viene del texto de una memoria, no de este cambio; por investigar si lo emite la ventana nativa o la hoja de memorias. Pendiente: `IsInTransit` en «viajando», «tu señor» e «hijo predilecto» del retrato grande, y los huecos 3 a 6 (caducidad de modificadores, puntuación de guerra, personalizar retrato y fijar, tooltips menores). Detalle en [iconos-casillas-ficha-0.8.2.md](docs/iconos-casillas-ficha-0.8.2.md).

## Estado: 0.8.1 experimental, Cargar y Configuración desde el menú principal, confirmado por el jugador

Pedido del jugador (14 de noviembre de 2026, captura del menú principal): las dos ventanas ya tenían hoja desde el menú de pausa, pero en el menú principal su Intro estaba bloqueado (`aac_block_confirm`) y las teclas 2 y 0 abrían ventanas mudas. **Implementado**: Intro en «Cargar» (solo con partidas) y en «Configuración» con receptores fijos (`new_game.confirm_receiver`); la vista de cargar del menú (`mainmenu_load`, `tools/front_load_sheet.py`) lleva la misma hoja que la de la pausa (`pause_load_sheet.segments`, `AACPL1`) con `FrontEndLoadView`, Ctrl+Intro carga y el botón nativo cede Intro; Configuración (`AACST1`) vale también con la marca `aac_cfg_front`, que pone el propio botón del menú. Fuera de la partida no hay `meta_info` ni emisor de campaña: `tools/front_sheet.py` da una hoja con marca de apertura (`FrontSheet`) y un emisor único por superficie (`transport`, enfriamiento de 0,24 s); el conductor, el aviso y el emisor de Configuración van en la raíz del menú principal (`settings_sheet.front_widgets`), que sigue viva debajo. Al volver, el menú sube la generación y conserva el cursor (`aac_return_sub`, `aac_cfg_back`, `main_menu.return_watch`) y dice «Configuración guardada». La compañera y el inventario del instalador no cambian. **Comprobado técnicamente** (`test_front_menus` 18 y los módulos afectados; generación completa). **Primera prueba (sesión 45e62499)**: Configuración se lee desde el menú (abierta con la tecla 0; seis `AACST1`), pero al cerrarla el menú quedó mudo (la vuelta por `_hide` y `trigger_when` nunca corrió) e Intro en «Cargar» lo absorbió el bloqueo (`FrontEndLoadView` no existe en la raíz del menú). **Corregido**: la vuelta vigila la variable nativa `pause_submenu` con un ciclo y el `_show` de un hijo (`aac_front_settings_watch`), y el bloqueo solo lee variables (sin partidas, Intro inerte en el botón apagado). **Confirmado por el jugador (sesión 03540657)**: Cargar se lee, Intro elige, Ctrl+Intro carga y Escape vuelve a «Cargar»; Configuración se abre con Intro y al cerrar dice «Configuración guardada. Configuración»; Continuar sigue funcionando; sin `console.cpp:1245`, `protocol_error` ni errores del mod. Después, tres aperturas seguidas con la tecla 0 y las páginas 1, 2 y 3, todas leídas. **Fallo abierto**: «Enviar datos de telemetría opcionales», último ajuste de Partida, se lee el primero (bajo «Idioma») al volver a esa página con la tecla 1: la ronda de recogida numera por orden de reacción de los widgets. **Hueco**: abierta con 0 desde otra fila, al cerrar no se dice «Configuración guardada». Sin probar: cambiar un ajuste desde el menú principal y el menú sin partidas guardadas. Comprobar además Intro en Continuar y Nueva partida (regresión de 0.3.3). No se ha ejecutado la suite completa ni `tests/test-dev-install.ps1`. Detalle en [docs/cargar-configuracion-menu-principal-0.8.1.md](docs/cargar-configuracion-menu-principal-0.8.1.md).

## Estado: 0.8.0 experimental, hojas del ejército y del combate (solo lectura), probadas por el jugador en lectura

Pedido del jugador (10 de noviembre de 2026): fase 2 de `docs/diseno-vista-ejercito-2026-11-10.md`, tras la sonda (sesión e75ce1fe: ninguna de las dos ventanas cambia el modo, activa clases ni resiste a Escape; la vista de combate se llama `combat`). **Implementado**: `army_sheet.py` (AACAR1) y `combat_sheet.py` (AACBT1), registradas con `IsGameViewOpen('army')` e `IsGameViewOpen('combat')`; J cedida y G, F, Alt+F, Alt+R y H anunciadas; la barra lateral dice «Ejército seleccionado.». Inventario del instalador al día. Detalle en `docs/ejercito-combate-0.8.0.md`. **Revisión (10 de noviembre de 2026)**: el desgaste se leía siempre «0%» (es una fracción) y la cabecera del combate empezaba con un punto fuera de la persecución; corregidos, junto con cifras truncadas como `|0`, relación del bando (`GetLeftSideRelation`), bando que huye solo con su total, tendencia de suministros por su signo, máximo solo con el ejército incompleto, Mayús+V en desgaste y tropas, ejército seguido con `lazy` y restos de la sonda retirados; **comprobado técnicamente, sin probar en el juego**. **Pendiente**: anuncio de cambios de fase y del final, acciones (fase 3), prueba del jugador de la revisión y del combate en fase principal.

## Estado: 0.7.16 experimental, planificador de actividades (tipo, lugar sin ratón y opciones), probado por el jugador

Pedido del jugador (9 de noviembre de 2026): tras «Planificar Cacería» el mod se quedó mudo. **Causa (sesión f7cca971)**: ninguna sonda AACZ1 tras abrir el planificador: cambia el modo de la interfaz. **Implementado**: hoja `activity_planner` (`AACPN1`, `gui_mode`) por etapas: «Dejar de planificar» siempre primera (Intro: `Close`), tarjetas del tipo especial y de cada opción (Intro elige, Mayús+V tooltip), lugares del mapa leídos desde los iconos de `map_icon_layer.gui` (casillas `aac_pn_li_N`; Intro hace que el icono llame a su `OnClick`), destino, intención, invitados, opciones y coste; Control Intro pulsa Confirmar o Empezar. Corrige además el productor de la invitación de 0.7.15 (`Concatenate` con tres argumentos). **Confirmado por el jugador (sesión d6a5b723 y siguientes)**: tipo, lugares (tras pasar `Province.GetID` por `UIntToString`), elegir con Intro, opciones, tarjetas, coste y el motivo de «Empezar»; Escape y «Dejar de planificar» salen; sin errores del mod. Pico de memoria de arranque 9,0 GB (0.7.14: 8,6–8,9). **Pendiente**: Ráth Bhoth (lugar donde está el personaje) no aparece en la lista; ventanas de invitados e intención y panel Viaje sin lectura. Detalle en [planificador-0.7.16.md](docs/planificador-0.7.16.md).

## Estado: 0.7.15 experimental, Actividades (F9) con su detalle de celebrar y la invitación, lista y celebrar probadas por el jugador

Pedido del jugador (8 de noviembre de 2026, captura de Actividades): leerla como la ve un vidente, con sus tooltips. **Implementado**: tres hojas sobre `window_activity_list.gui` adaptadas juntas (`activity_window.py`): lista (`activity_list_sheet`, `AACAL1`, `IsGameViewOpen('activity_list_window')`), celebrar (`activity_host_sheet`, `AACAH1`, `_show`/`_hide`) e invitación (`activity_invite_sheet`, `AACAI1`, `_show`/`_hide`, `valid`). Estado, grupos con recuento y plegado propio, coste medio, «no disponible» / «no se puede planificar» (X roja, `CanAlwaysPlan` falso), «seleccionada», tooltips en Mayús+V; la actividad en curso va en Scalar `lazy` (puede ser nula). Decisión del jugador (9 de noviembre): «Unirse» y «Rechazar» con Ctrl+Intro en su fila. El planificador queda para la fase 2. **Comprobado técnicamente** (pruebas del evaluador y generación completa); **sin probar en el juego**: modo de interfaz, cierre con Escape del detalle de celebrar, textos reales y memoria de arranque. Detalle en [actividades-0.7.15.md](docs/actividades-0.7.15.md).

## Estado: 0.7.14 experimental, el pico de memoria de arranque baja de 28,8 a menos de 9 GB

Pedido del jugador (8 de noviembre de 2026): resolver el pico de memoria de arranque que causaba `hud.gui`. **Causa**: dos expresiones de 1,14 MB (`aac_sg_native_back` y `aac_sg_native_free`, retorno del foco «native» de `suggestions_panel.native_widget`) que llamaban a `campaign_sheets.any_opened()`, la apertura completa de las 58 hojas, cada una con `NATIVE_BLOCKER` y las hojas anteriores (cuadrático; `peers()` lo había resuelto en 0.3.6 con `open_now`). **Implementado**: `any_opened()` lee `<prefijo>open_now` de cada hoja; el desfase de un pulso lo cubren los dos pulsos que ya espera `native_widget`. `hud.gui` de 8,98 a 6,73 MB. Nueva `test_expression_budget` (64 KB por expresión en el HUD, 128 KB en las demás ventanas). **Medido antes de cambiar el generador** (copia de 0.7.13 con solo el HUD sustituido, `medir_versiones.ps1`, sin compañera, menú a los 95 s, dos arranques alternos): pico de memoria reservada **8,61 y 8,93 GB** frente a **28,82 GB** de 0.7.13 (su primer arranque se cerró antes de medir, 0xC0000409, sin explicar); sin errores en `error.log`. El pico sigue a la longitud de las expresiones más largas, no al tamaño de la interfaz (curva de versiones regenerada: R² 0,97 frente a 0,47). Otros 5,2 MB del HUD aún crecen con el cuadrado del número de hojas (`release_changes`, `opened`, bucle de `peers`, `ROLLOVER` repetido): mejora opcional con un coordinador de foco. **Comprobado técnicamente**: `test_suggestions_panel`, `test_sheet_engine`, `test_expression_budget`, `test_interaction_menu_outliner`, `test_neighbors_sheet`, `test_station_probe`, `test_realm_sheet`, `test_interaction_sheets` (171). **Sin probar en partida**: el retorno del foco «native» (ventana sin lectura con el panel abierto y con F1 debajo). Detalle en [docs/pico-memoria-arranque-0.7.14.md](docs/pico-memoria-arranque-0.7.14.md).

## Estado: 0.7.13 experimental, resumen de batalla activado y corregido; el pico de memoria de arranque es del mod, no de la hoja

Pedido del jugador (8 de noviembre de 2026): evaluar el peso del mod tras 0.7.12 y aplicar lo aprendido al resumen de batalla. **Medido (pico de memoria reservada de `ck3.exe` con el menú cargado; una ejecución por caso)**: sin mod 10,5 GB; mod 0.7.12 sin la hoja 27,1 GB; con la hoja 27,5 GB (28,7 GB antes de las correcciones). La hoja aporta unos 0,4 GB, así que **vuelve al registro** (`campaign_sheets.SHEETS`, tras Ver guerra). El pico de unos 27 GB lo causa el mod al arrancar (en régimen cuesta unos 1,3 GB), con o sin la hoja; su origen está sin localizar (sospecha sin comprobar: la tabla de localización de 0.7.12; pendiente medir el paquete de 0.7.11). El paquete pesa 128,8 MB frente a 145,1 MB de 0.7.11. **Probado por el jugador (sesión 8ee1b2b4)**: la hoja se leyó entera con una batalla real y las cifras coinciden con la ventana; sin errores del mod. **Corregido**: el `|0` del juego trunca (`gui_expr.truncated`; muertes y bajas salían 1 por encima), el nombre del campeón es el corto (`GetNameNoTooltip`), se lee la opinión del retrato y «muerto» si lleva la calavera, y lo caído se consulta como lo hace la ventana. **Sin probar**: Eventos, Descartar, Av Pág en la última categoría, el desplegable de orden. Posible desfase de un punto en otros usos de `gui_expr.whole`. Detalle en [docs/memoria-resumen-batalla-0.7.13.md](docs/memoria-resumen-batalla-0.7.13.md). **Análisis del pico de arranque (curva de versiones, bisección, hipótesis del `hud.gui` y siguientes pasos): [docs/pico-memoria-arranque-analisis.md](docs/pico-memoria-arranque-analisis.md).**

## Estado: 0.7.12 experimental, geografía del vestíbulo en localización (CK3 ocupa 4 GB menos), medida en partida

Pedido del jugador (8 de noviembre de 2026): medir la memoria de CK3 y saber por qué el mod la aumenta tanto. **Medido en partida (misma partida guardada)**: sin mod 7,8 GB de memoria física, 0.7.11 con la compañera 13,2 GB (la compañera, 150 MB), 0.7.11 sin el `multiplayer_lobby.gui` adaptado 9,0 GB. **Causa**: `geography_gui.loaders()` generaba un estado por menú del navegador geográfico (G en «Elegir otro personaje»): 1.290 estados con 146.698 sentencias (33,6 MB, el 99 % del vestíbulo; 104.412 de la proyección viva de ducados, `load_rows`) para unas 9.000 filas, y CK3 los conservaba toda la sesión, también en campaña. **Implementado**: `tools/geography_table.py` escribe las filas en localización (38.709 claves técnicas, unos 2,1 MB por idioma, en `aac_province_l_<idioma>.yml`, sin cambiar el inventario del instalador; sal por menú `aac_gs_<menú>` contra colisiones de hash, seis menús con sal `b`; respaldos `aac_g_void_*` porque `Select_CString` no cortocircuita; ningún valor vacío) y `geography_gui.loaders()` es un único estado `aac_geo_load` de 1.564 sentencias (62 casillas desenrolladas) que lee con `Localize(Concatenate(...))`, calcula los ducados vacantes en vivo y escribe **las mismas variables `aac_geo_<menú>_*` que 0.7.11**; teclado, acciones, publicaciones y contratos no cambian. `load_rows` sale de producción y queda como referencia en `tests/geography_reference.py`. `multiplayer_lobby.gui` pasa de 36 a 2,2 MB. **Comprobado técnicamente**: `test_geography_table` (nuevo) compara en los 1.290 menús reales las variables del cargador nuevo con las de 0.7.11 (84.438 por caso; ducados con titular, vacantes y alternos con títulos no disponibles), más recarga, carga ajena, colisiones y tamaño; `test_geography` y `test_holder_projection` adaptados; 39 + 119 pruebas de los módulos afectados y `test_events` aprobadas. **Medido (sesión c8296d6f, 02:31)**: 0.7.12 con la compañera, **9,1 GB** en partida (máximo 9,2; reservada 12,0), sin errores del mod en error.log ni `console.cpp:1245`. **Probado por el jugador (sesión c8296d6f, escenario de 867)**: G, «Región. Antigua Persia. 1 de 21», Europa ▸ Europa Occidental ▸ Britania (Inglaterra e Irlanda «Sin titular», Alba con su rey), Alt+V abre la ficha de Causantín II y Escape vuelve a «Reino de Alba… 3 de 4», Retroceso a «Britania. 4 de 4», y Germania (menú con sal `b`) da «Reino de Baviera. Titular: Rey Ludwig II… 1 de 9» con su ficha; cada lista se anuncia en 0,02–0,17 s; sin `protocol_error`, sin `console.cpp:1245` y sin errores del mod en error.log (los nuevos son de escenas de corte del juego). Queda el primer `Localize` con clave construida comprobado en vivo. Después, **Reino de Inglaterra** (proyección viva): «Ducado. Gran ducado de Cornualles. Titular: Gran duque Dumnarth II… 1 de 22», sus 2 condados y «Último nivel»; sin errores nuevos. Sin recorrer hasta el final la lista de Inglaterra, donde van los condados de los ducados vacantes. Fuera de alcance: el resto del mod (~1,2 GB, con las expresiones de 1,1 MB de `aac_sg_native_return`) y el resumen de batalla, que solo con su ventana subía el pico de arranque de 15,9 a 26,2 GB (anomalía propia; sigue desactivado). Detalle en [memoria-vestibulo-0.7.12.md](docs/memoria-vestibulo-0.7.12.md).

## Estado: 0.7.11 experimental, resumen de batalla en el orden de la ventana, desactivado (CK3 se queda sin memoria al arrancar)

Pedido del jugador (8 de noviembre de 2026, captura del resumen de la batalla de Ailech): hacer accesible la ventana que abre Intro sobre una batalla de Diplomacia, «muy fiel a lo que un jugador que puede ver percibe». **Investigado (sesión 20bae2bb)**: `battle_summary` (`window_battle_summary.gui`, `BattleSummaryWindow`) no activa clases de ventana ni cambia el modo de la interfaz (sonda AACZ1 y emisor vivos); Escape la oculta de forma nativa (`close_window` en el botón Ocultar, `Close`) y Descartar (`Dismiss`, Intro y Alt+C nativos) quita el aviso; «Salir de la partida» en esa prueba fue el jugador saliendo del juego, no Escape (corrige lo dicho en 0.7.10). **Implementado**: hoja `battle_summary` (`tools/battle_summary_sheet.py`, AACBS1, `aac_bs_`, capa de diálogos tras Ver guerra, latido y `_show`/`_hide`, `gui_mode` y clases declarados). Resumen: cabecera «Victoria. Batalla en Ailech. fecha» primero (al abrir solo se lee el elemento), y después, de izquierda a derecha, tu comandante y su estandarte (Mayús+V sus tooltips, Intro la ficha), recompensas visibles (fama/devoción si eres el líder vencedor), «+26% Puntuación bélica», contribución, el comandante enemigo, las dos mitades de la barra, tus soldados, el terreno con sus efectos y los soldados enemigos espejados, Detalles, Descartar (cedido), Ir allí y «Ocultar: Escape». Soldados y Caballeros (con los detalles; Ctrl+1/Ctrl+2 nativos, salto con anuncio de categoría): fases, orden, regimientos por lado con muertes, tropas y bajas de la fase; caballeros por lado o eventos. Textos con contexto montados con sus funciones; objetos que pueden faltar solo en su `datacontext` y perezosos; filas de regimiento y de evento con variantes. El resumen abierto desde el panel le quita el foco y al ocultarlo el panel vuelve encima. Ya era salida de la capa de eventos: sin cambio de inventario. **Comprobado técnicamente** (163 pruebas de 8 módulos). **Primer arranque (8 de noviembre, 00:07) sin memoria**: `ck3.exe` llegó a 31,5 GB y la compañera cayó con `MemoryError`; causa probable, `Terrain.IsValid` (no existe) en el fondo de la cadena de `Select_CString` de la hoja, más `Character.Self.GetID` (la persona con `datacontext` es `Character`). Corregidos y comprobada cada cadena contra `data_types`, pero **el segundo arranque cayó igual sin errores**. Sin la hoja, CK3 arranca con un pico de 15,9 GB (como 0.7.10): hipótesis, las dos expresiones de 1,1 MB de `aac_sg_native_return` (apertura de cada hoja repetida ~19 000 veces, crecimiento cuadrático) y la hoja nueva cruza el límite; sin descartar algo propio de la ventana. **Prueba A (00:33, CK3 lanzado sin la compañera)**: solo la ventana adaptada, sin el HUD de la hoja, sube el pico de arranque a **26,2 GB** (luego baja a 6,8); la prueba B (solo el HUD) quedó sin hacer. **Decisión del jugador (8 de noviembre)**: guardar el código con la hoja **fuera del registro** (`campaign_sheets.BATTLE_SUMMARY`, registro propio en `battle_summary_sheet.REGISTRY`; `test_suggestions_panel` omite su prueba de foco); el mod generado e instalado no la lleva. Error mío durante el diagnóstico: cambié a mano un archivo instalado y `dev-install`/`dev-start` se negaron por su hash hasta restaurarlo. **Sin probar en el juego.** Pendiente: criterio de orden, secuencias de eventos de caballero, contrarrestos y terreno por regimiento, y la confirmación de salir que no se anunció con el panel abierto. Detalle en [resumen-batalla-0.7.11.md](docs/resumen-batalla-0.7.11.md).

## Estado: 0.7.10 experimental, ofertas diplomáticas de la barra superior en el panel Tab y su aviso, probada en parte por el jugador

Pedido del jugador (7 de noviembre de 2026, dos capturas): sonó algo en el juego y no se anunció ni estaba en el Registro de mensajes. **Investigado (sesión 2912bec7)**: no hubo toast ni feed (sin AACNT1, `avisos=dinamica1 calentado1`, registro nativo vacío); en la barra superior había una **oferta diplomática** (`InGameTopbar.GetDiplomaticItems`, círculo verde con espadas cruzadas), que suena al añadirse (`sfx_ui_notifications_topbar_diplomacy`), no es un mensaje y el mod no leía. Qué oferta era no se pudo saber (`message.log` en búfer). **Implementado**: tercera categoría **Diplomacia** del panel Tab (`suggestions_panel.diplomacy_widgets`, en `ingame_topbar`, `aac_sg_diplo_*`): tooltip del juego más «Quedan N días» por debajo de 30, Mayús+V con `GetTimeoutDesc`, Intro `DiplomaticItem.OnClick`; **sin Supr**, porque el clic secundario nativo rechaza la propuesta o rompe un compromiso. Aviso de Campaña **«Nuevo aviso diplomático»** (`newdiplo`, mismo `notifier` que las alertas). La compañera lee las filas de varias líneas como frases (`character_sheet_model.LINES`). **Comprobado técnicamente** (`test_suggestions_panel` 20 y los módulos de hojas). **Probado por el jugador (sesión 20bae2bb, partidas de las 06:16 y las 23:40)**: la oferta era una batalla ganada; «Diplomacia, 1. ¡Victoria! Batalla de Ailech.» (tooltip `END_OF_COMBAT_ACTION_ITEM` con formato y salto de línea, bien limpiado) e Intro «Activada.» abrió el resumen de batalla, sin lectura hasta 0.7.11; sin `protocol_error` ni `console.cpp:1245`. Sin probar: «Nuevo aviso diplomático» (la partida estuvo en pausa) y una oferta con remitente y días. Las pruebas de versión de 0.7.10 seguían en 0.7.9 (corregido en 0.7.11). Detalle en [ofertas-diplomaticas-0.7.10.md](docs/ofertas-diplomaticas-0.7.10.md).

## Estado: 0.7.9 experimental, nivel de fama y devoción, legitimidad completa y soldados en F1, confirmado por el jugador

Pedido del jugador (7 de noviembre de 2026, captura de la ficha de Cathalán de Úlster): saber en F1 el nivel de fama y cuánto falta para Ilustre, si la legitimidad y su tooltip están completos y si se leen los soldados. **Investigado (sesión 22854134)**: F1 decía «Prestigio: 905» (el nivel solo en Mayús+V), «Legitimidad: nivel 3 de 5» con un Mayús+V mínimo («Legítimo gobernante. Legitimidad: 377.») y «Fuerza militar: 1270» sin la barra de soldados; el progreso de fama no está en la ventana, solo en el tooltip de la barra superior, y Alt+Z leía de él solo «Progreso a: …». **Implementado**: Prestigio, Piedad e Influencia dicen su nivel (`GetPrestigeLevelName`…); Alt+Z Mayús+V añade la cifra (`GetProgressTooltip`); F1 Mayús+V, en tu ficha, añade ese progreso mediante un relevo de la barra superior (`aac_level_relay`, variables `aac_level_prestige`/`aac_level_piety`, solo con F1 abierta); la legitimidad lee el tooltip completo (título, tipo, valor sobre el máximo, cambio mensual, umbral y efectos del nivel siguiente con «faltan N», umbral y efectos del actual, expectativas de los vasallos y aviso) con el nivel siguiente por `datacontext_from_model` (`sheet_engine.FromModel`, índice acotado, dato perezoso); la fuerza militar añade «Soldados: X de Y» y la parte de hombres de armas de su tooltip. **Comprobado técnicamente** (`test_character_sheet`, `test_campaign_summary`, `test_county_sheet`, `test_faith_culture_sheets`, `test_county_building_sheet`). **Probado por el jugador (sesión 57eedcc7)**: progreso «685/1000» de fama y «365/500» de devoción en F1 y Alt+Z, legitimidad «377 de 700 … necesita al menos 400; faltan 23», «Soldados: 1270 de 1272»; sin `protocol_error` ni `console.cpp:1245`. **Fallo corregido después** (solo compañera): el icono de nivel se decía («Progreso a: Nivel de fama. Distinguido»); `prestige_level_N_icon`/`piety_level_N_icon` son ahora silenciosos. **Confirmado por el jugador (sesión 2912bec7)**: «Progreso a: Distinguido. Progreso: 986/1000 …», legitimidad «402 de 1000 … faltan 198», sin errores del mod. Sin leer: el desglose del cambio mensual de legitimidad. Detalle en [fama-legitimidad-soldados-0.7.9.md](docs/fama-legitimidad-soldados-0.7.9.md).

## Estado: 0.7.8.1 experimental, la opción de una carta con fervor, divergencia y enlaces al rito principal y a la fe se lee, confirmado por el jugador

Pedido del jugador (7 de noviembre de 2026, captura de la carta del dogma Santidad de la naturaleza): la opción «Que así sea» no se leía. **Causa (sesión bf8e3ebc)**: sus consecuencias traían `fervor_icon` y `divergence_icon`, desconocidos, el rito principal con id 0 (`ONCLICK:RITE,0`) y la fe con su clave (`TOOLTIP:FAITH,christian_faith`); la compañera rechazaba el AACE1 («Icono de descripción no reconocido: fervor_icon»). **Corrección** (solo compañera, `collection_model`): los dos iconos, `RITE`/`FAITH` con id 0 y `FAITH` con clave; además, los 76 iconos que faltaban de los conceptos `game_concept_*_i` de CK3 1.20, con el nombre de su concepto. `test_lobby_text` ya no trata `RITE,0` como mal formado. **Comprobado técnicamente** con el texto real. **Confirmado por el jugador (sesión 22854134)**: la misma carta volvió a salir, «Que así sea» se leyó con sus consecuencias e Intro la eligió (el juego anunció «Rito cambiado»); sin `protocol_error`, sin `console.cpp:1245` y `error.log` solo con errores del juego (escena de la corte, actividades de la IA, una clave de localización). Detalle en [iconos-dogma-evento-0.7.8.1.md](docs/iconos-dogma-evento-0.7.8.1.md).

## Estado: 0.7.8 experimental, Invitar a Campeones, Invitar a pretendientes y descripción de invitado en Tus cortesanos (F5)

Pedido del jugador (7 de noviembre de 2026, captura de la Corte): revisar qué faltaba en «Tus cortesanos» e implementar los botones de invitar y la descripción de invitado. **Implementado** (`court_sheet.invite`): los dos `button_decision_entry` de la cabecera de la pestaña (`invite_knights_decision`, `invite_claimants_decision`) son las primeras filas de la categoría, antes de la lista, visibles como en la ventana (con corte y `Decision.IsShownForPlayer`); dicen «, no disponible» si no es posible, Mayús+V da `Decision.GetDescriptionForPlayer` e Intro abre el detalle de decisión (`OpenGameViewData`, el clic nativo). La línea 1 de un invitado usa `Character.GetRelationAndGuestDesc`, como la fila de `window_court.gui` (`courtier_item.line_one(guest=True)`, solo en la Corte; F1 no cambia). **Comprobado técnicamente** (`test_courtier_item` 7, `test_main_tab_sheets`, `test_character_sheet`, `test_realm_sheet`, `test_title_sheet`, `test_diarchy_sheet`: 173). **Probado por el jugador (sesión bf8e3ebc)**: «Invitar a Campeones» se leyó como primera fila en las dos aperturas, sin `protocol_error` de la Corte, sin `console.cpp:1245`. Sin comprobar: Intro y Mayús+V en el botón, y la descripción de invitado (no había invitados). Sigue sin lectura: rótulo «Tus invitados y cortesanos», búsqueda por nombre, desplegable «Ordenar por», cuatro iconos de estado y los botones por preso de Prisioneros. Detalle en [invitar-cortesanos-0.7.8.md](docs/invitar-cortesanos-0.7.8.md).

## Estado: 0.7.7 experimental, Intro sobre un protagonista de un evento abre su ficha (F1), confirmado por el jugador

Pedido del jugador (7 de noviembre de 2026, captura de «Médico de la corte»): los dos candidatos solo se oían como «Daniel, Errante, opinión -39» (sesión ff6aa73d) y no podía evaluarlos. **Implementado**: Intro sobre una fila de protagonista (`char/0…4`) ejecuta el clic nativo del retrato (`DefaultOnCharacterClick`) y anota la consulta (`aac_event_inspect`, fila y huella del evento). F1 toma el foco desde `event` solo con esa consulta; el evento no lo recupera mientras F1 (u otra hoja abierta desde ella) lo tiene; al cerrar F1 la devolución pasa por `native` (sin «Campaña») y el evento vuelve a la misma fila. La compañera da `activate` a las filas `person`. **Comprobado técnicamente**: `test_events` (51, con dos pruebas nuevas). **Confirmado por el jugador (sesión 1c9fcc72)**: en «Médico de la corte», Intro abrió la ficha de Daniel y de Máel-Mide (rasgos y habilidades leídos) y Escape devolvió «Evento. Daniel, Errante, opinión -39» sin «Campaña» intermedia; sin `console.cpp:1245` ni errores del mod en `error.log`. Detalle en [ficha-protagonistas-evento-0.7.7.md](docs/ficha-protagonistas-evento-0.7.7.md).

## Estado: 0.7.6.1 experimental, la descripción de un evento con enlace a una epidemia y el estrés crítico se leen, confirmado por el jugador

Pedido del jugador (7 de noviembre de 2026, captura de «Malos augurios de Oriel»): el evento no se leía al completo. **Causa (sesión ea6554ef)**: la descripción traía `ONCLICK:EPIDEMIC,3 TOOLTIP:EPIDEMIC,3` (el brote de gripe del humor frío), que `collection_model._clean_description` no retiraba; la compañera rechazó el AACE1 de la descripción («Descripción de colección con caracteres de control») y dijo «No se pudo leer este elemento del evento»; el título, las personas y las opciones sí se leyeron. **Corrección** (solo compañera): `EPIDEMIC` se añade a los enlaces con id numérico que se retiran; tipos desconocidos e ids no válidos siguen siendo error. **Comprobado técnicamente**: `test_description_icons` con el texto real y `clean_event_text` sobre el mensaje del `debug.log` de la sesión, que da los cuatro párrafos completos. **Confirmado por el jugador (sesión af1283c7)**: la descripción se lee entera. **Segundo fallo en la misma prueba**: la opción 2 traía `stress_critical_icon` («Ganas 20 [icono] de Estrés (crítico)»), desconocido; `collection_model` lo añade («Estrés crítico») y omite cualquier icono de estrés seguido de «de estrés», que también daba «Pierdes 8 Ganancia de estrés. de estrés» en la opción 1. **Confirmado por el jugador (sesión ff6aa73d)**: «Consecuencias de la opción 2. • Earldom de Oriel gana Apuros ignorados durante 10 años • Ganas 20 de Estrés (crítico) porque eres Generoso» y la opción 1 dice «Pierdes 8 de estrés»; sin errores de protocolo ni `console.cpp:1245`. Detalle en [enlace-epidemia-evento-0.7.6.1.md](docs/enlace-epidemia-evento-0.7.6.1.md).

## Estado: 0.7.6 experimental, opciones de las decisiones (Aislar capital, Entrar en aislamiento y 65 más), probada en parte por el jugador

Pedido del jugador (7 de noviembre de 2026, dos capturas con una peste cerca): investigar las decisiones y hacer accesibles primero **Aislar capital** y **Entrar en aislamiento**; el detalle decía «Esta decisión tiene opciones sin lectura todavía» (reader.jsonl del 6 de noviembre). Las dos usan `decision_view_widget_option_list_generic` con `decision_option_list_controller`, como otras 65 decisiones en 11 widgets de `gui/decision_view_widgets`; **`DecisionViewWidgetOptionList` y `Entry` solo existen dentro del archivo del widget**. Decisión del jugador: **Intro elige la opción; Ctrl+Intro pulsa el botón de la ventana desde cualquier fila** («Elegir una acción» o tomar la decisión), también en las decisiones sin opciones. **Cambios** en `tools/decision_detail_sheet.py`: `DecisionOptions` (subclase de `NestedRows`) genera su navegación, resolutores, productores e Intro en cada widget (`OPTION_WIDGETS`) y su presencia sale de un espejo (`aac_dd_opts` = título de la decisión, `aac_dd_optlabel`, `aac_dd_optview`); filas nuevas: rótulo de la lista, opciones («seleccionada», «no disponible», Mayús+V con el tooltip), Atrás (Intro), botón con «Control Intro» y la casilla «Notificar cuando esta decisión esté disponible»; `confirm` (siguiente paso o `Confirm`, con «Decisión tomada: …» o el motivo), `ceded` para los tres controles nativos con `Confirm`/`ToggleCustomWidgetState` (fuera las `NativeKey`) y un salto de vista (efectos al avanzar, opciones al volver). Instalador: `DecisionOptionFiles` en `tools/dev-common.ps1` y caso nuevo en `tests/test-dev-install.ps1`; `build_mod.py` copia los widgets sin adaptar en las generaciones sin hojas. **Comprobado técnicamente** (`test_main_tab_sheets.DecisionDetailTests` 10, con el recorrido completo de Aislar capital; `RealWindowTests`; pruebas de versión) e instalado sobre el perfil 0.7.5 del jugador. **`test-dev-install.ps1` no pasa** por un fallo previo desde 0.6.16 (los casos antiguos retiran `window_diarchy.gui`, que está en el contrato de eventos desde 0.2.3; falla igual con HEAD): pasa el primer caso y el caso nuevo no llega a correr. **Probado en parte por el jugador (sesión ea6554ef)**: las dos decisiones leen descripción, rótulo, opciones con «no disponible», el motivo con Intro, el botón y la casilla; Escape vuelve a F8 sin volcado; sin errores del mod ni `console.cpp:1245`. **Falta probar** elegir una opción disponible, Ctrl+Intro a los efectos, Atrás y tomar la decisión: ninguna opción estaba disponible porque **el personaje está fuera de su capital** (con su ejército) y la peste aún no ha entrado en su señorío. F8 las dice disponibles porque el juego las muestra con una peste en un condado vecino; la disponibilidad de cada opción solo se ve en el detalle (fiel al juego). **Pendiente**: las 24 decisiones de `select_scope_object` (personaje, condado, rito, precepto, lugar sagrado, artefacto), la orden sagrada y la selección de título. Detalle en [decisiones-opciones-0.7.6.md](docs/decisiones-opciones-0.7.6.md).
## Estado: 0.7.5 experimental, ubicación del personaje en F1 con rumbo y condados de distancia, probada por el jugador

Pedido del jugador (6 de noviembre de 2026, tres capturas): saber desde F1 hacia dónde y a qué distancia está un personaje e ir a su lugar (puede estar con un ejército). **CK3 no da rumbo ni distancia a la interfaz** (`squared_distance` solo existe en guion): la compañera los calcula con el mapa del mod, como el menú de vecinos. Decisiones del jugador: origen **tu capital, o tu ubicación si no la tienes**; **Intro abre la propiedad y Ctrl+Intro enfoca el lugar y cierra F1**; **también los encarcelados**; **solo la F1 de un personaje**. Unidad sin respuesta: la recomendada, **condados de distancia** por tierra o estrecho; sin camino (el canal de la Mancha no tiene estrecho), «por mar» y una banda en línea recta con los umbrales de `00_distance_values.txt`. **Cambios**: `ProvinceMap.provinces` (centro y condado de cada provincia; `CACHE_VERSION` `province-map-3`), manifiesto `neighbors_map.provinces` y `links`; la fila `location` de `character_sheet.py` en cuatro variantes perezosas (capital o no, tierra o mar: `Select_CString` no cortocircuita y serían nulos) con la cola `AACLOC~c|u~origen~provincia~texto~ayuda`, Mayús+V con el tooltip del enlace (`ProvinceTooltip`: título, rango y `GetCOADefaultTooltip`), Intro (`PanCameraTo`, `aac_province_focus`, `OpenGameViewData('holding_view')`) y Ctrl+Intro (cámara, foco, petición `locate` y `CharacterWindow.Close`; el productor `aac_province_locate` espera al foco Campaña y dice «Cámara en …»); en el mar solo cámara. Compañera: `LocationMap`/`location_text` (búsqueda en anchura) y repetición en cola de «Cámara en …» tras «Campaña.» si este es el mensaje siguiente. **Comprobado técnicamente** (`test_character_sheet`, `test_province_navigation` con el mapa real, `test_interaction_sheets.LocateTests`, `test_neighbors_sheet` y versión). **Pruebas del jugador**: sesión 1e2b6fb0, lecturas confirmadas («Halifax. Este, a 5 condados», «Lothian. Noreste, a 3 condados»), Intro abre la vista leída por la hoja de condado y Ctrl+Intro fija Alt+X; fallo: «Campaña.» cortaba «Cámara en …». Sesión cf26df54: **la compañera se cerraba al entrar en campaña** (`Item` sin `kind` en la repetición; corregido leyendo el tipo antes). **Run d5561b1e**: «Campaña.» y después el condado completo; sin errores ni `console.cpp:1245`. Sin probar: Escape tras Intro y un personaje en el mar. Detalle en [ubicacion-personaje-0.7.5.md](docs/ubicacion-personaje-0.7.5.md).

## Estado: 0.7.4 experimental, Pestes (P o Ctrl+3 en Situaciones), probada por el jugador; la ventana se reabre sola tras Escape

Pedido del jugador (6 de noviembre de 2026, una captura de la vista Pestes): la ventana en el orden de la imagen y con el texto de la pantalla y de sus tooltips. Decisiones del jugador: **una fila por peste con su cabecera y debajo una fila por línea de la ficha**; **lista y detalle de la lupa**; el tooltip del modo de mapa («No infectada por ninguna epidemia») **para más adelante**. **Hoja nueva** `tools/epidemics_sheet.py` (`epidemics`, `AACEP1`, `aac_ep_`, capa `maintab`, lado `any`, `gui_mode=True`) sobre `window_epidemics.gui`: **apertura por latido** (el juego no consulta `IsGameViewOpen('epidemics')` y la raíz no tiene `_hide`). Una sola categoría: en la lista, las tres secciones con las variables de plegado del juego (`expand_epidemics_*`; Intro dice «Plegado»/«Desplegado»), su texto vacío y cada peste como `NestedRows` con las líneas de la ficha como `RowAction` (sin hijos del modelo); los niveles de infección de los tooltips de modificadores se acumulan con `list_text` solo para la fila enfocada. Intro sobre la peste ejecuta los dos onclick de la lupa (`ZoomCameraTo` y `SelectFocusedEpidemic…` con su índice); un salto (`jumps`) lleva al encabezado del detalle y, al volver, a la primera sección. Detalle: «Ir a la enfermedad», «Volver a Pestes», encabezado, ficha (líneas con `context` de la peste enfocada y `lazy`), infecciones del dominio (`Rows`) y de señorío y mundiales (`NestedRows` con `IsExpanded`/`ToggleExpanded`); Intro sobre una baronía abre `holding_view` y mueve la cámara. **Lección aplicada**: la visibilidad de las líneas de modificadores del detalle no lee el tipo de la peste enfocada fuera de su contexto (`And` no cortocircuita; sin peste sería nulo): `focus_readers` copia esos dos datos a `aac_ep_focus_realm`/`aac_ep_focus_local` desde dentro del contexto. Situaciones deja de anunciar «Pestes: lectura pendiente» con Ctrl+3. La compañera ya no dice «:.» (`tidy_stops`). El instalador gestiona `window_epidemics.gui`. **Comprobado técnicamente**: `test_epidemics_sheet` (5 pruebas) y los módulos afectados; `tests/test-dev-install.ps1` falla en «actualizar la sonda 0.3.8…» («Inventario de instalación incompatible»), **igual en 7ea8cff** (`window_diarchy.gui` está en el contrato de eventos y la prueba lo retira): pendiente aparte. **Primera prueba (run 1778463e)**: lista, plegado, «Fallecidos» y detalle confirmados; corregidos Mayús+V mudo en la cabecera (la descripción del rasgo con `GetNullCharacter.GetFaith.Self` no se publicaba; ahora `GetFullDescription(GetPlayer.Self, GetPlayer.GetRite.Self)`, que nombra al jugador) y el detalle indistinguible de la lista (Intro anuncia «Ver peste: <nombre>» y Volver «Volver a Pestes»). **Segunda prueba (run 9533b34f)**: confirmados el tooltip del rasgo, los niveles de los modificadores, la escala de porcentajes (10/50/80, infección 6%), «Ver peste», Infecciones mundiales con su señorío y baronía, y la clase de la ventana (sonda AACZ1: `R1`); sin `console.cpp:1245` ni errores del mod. **Fallo abierto**: tras Escape la ventana se vuelve a abrir sola a los dos segundos (sonda `R0`→`R1`, tres veces, y también al cerrar el menú de pausa sin pulsar P). El mod no abre vistas; hipótesis: el juego la reabre mientras el modo de mapa sigue en Pestes (su «back_to_realms» también usa Escape, pero la ventana se lo lleva antes). Propuesta pendiente de decisión del jugador: que Escape devuelva además el modo de mapa a señoríos. Sin probar: Intro sobre una baronía, infecciones del dominio y del señorío propio, y Ctrl+2 (Leyendas, sin anuncio). Detalle en [pestes-0.7.4.md](docs/pestes-0.7.4.md).

## Estado: 0.7.3.1 experimental, una opción de evento con enlace a una conjura ya no bloquea el juego

Pedido del jugador (6 de noviembre de 2026): en «Una conjura en la corte» no podía elegir la opción. **Causa (run 258d1d40)**: el tooltip de la opción traía `TOOLTIP:SCHEME,16777772`, que `collection_model._clean_description` no retiraba; la compañera rechazaba el AACE1 (caracteres de control) y, como `EventKeyGuard` absorbe Intro cuando el elemento enfocado no se pudo leer, ningún Intro llegó al juego. **Corrección** (solo compañera): se retiran también los enlaces con id de `SCHEME`, `ARTIFACT`, `ACTIVITY` y `WAR`; tipos desconocidos e ids no válidos siguen siendo error. **Confirmado por el jugador (run cfee2bd9)**: la opción y sus consecuencias se leen e Intro la eligió; sin errores del mod ni `console.cpp:1245`. **Riesgo que sigue**: cualquier otro tipo de enlace desconocido en una opción vuelve a bloquear Intro hasta añadirlo. Detalle en [enlaces-conjura-evento-0.7.3.1.md](docs/enlaces-conjura-evento-0.7.3.1.md).

## Estado: 0.7.3 experimental, opinión hacia ti en la ficha de personaje, probada por el jugador

Pedido del jugador (6 de noviembre de 2026, captura de la ficha de Jarl Ivar): la ficha de otro personaje no decía su opinión hacia el jugador, que la ventana muestra bajo el retrato principal (`portrait_opinion` del bloque `opinion_box`, `shared/portraits.gui:1456`; −29 en la captura). F1 solo la daba para las personas de sus filas. **Cambio** en `tools/character_sheet.py`: el elemento `name` de Identidad añade «. Opinión hacia ti: N» con la condición del recuadro nativo (vivo y no el jugador, `OWN_OPINION`), y su Mayús+V añade a la fecha el desglose (`breakdown(W, 'GetPlayer', …)`) y el tooltip del temor (`OWN_DREAD`, `ShouldShowDreadEffectIcon`/`GetPlayerDreadEffectTooltip`). **Comprobado técnicamente** (`test_character_sheet` 39, con la prueba nueva `test_other_character_says_opinion_of_you_with_breakdown_and_dread`, y las pruebas de versión). **Probado por el jugador (run 258d1d40)**: Ivar y Halfdan dicen «Opinión hacia ti: -29» al abrir su ficha y Mayús+V da el desglose; la ficha propia no dice opinión; sin errores del mod ni `console.cpp:1245`. Los `Data error in loc string 'OPINION_REASON_HOUSE_RELATION'` de `error.log` son de la traducción española del juego (`HOUSE_RELATION_LEVEL`, inexistente; la inglesa usa `HOUSE_RELATION.GetLevel`) y salen también en el tooltip nativo. **Antes de la prueba CK3 se cerró tres veces al cargar** (`0xc0000409`, evento 2004 de Windows con ck3.exe en 12,6–26 GB comprometidos; paginación fija de 8 GB, límite 40 GB); la compañera murió con `MemoryError`. Pasa desde octubre, también con 0.7.2: por investigar si la memoria de CK3 (≈15 GB el 22 de octubre, 23–26 GB desde el 30) sigue al tamaño del GUI generado (93 MB). Detalle en [opinion-ficha-0.7.3.md](docs/opinion-ficha-0.7.3.md).

## Estado: 0.7.2 experimental, Creencias personales (Ctrl+Alt+R), probada por el jugador

Pedido del jugador (6 de noviembre de 2026, una captura): la vista de dogmas personales en el orden de la imagen y con el texto de la pantalla y de sus tooltips. Decisiones del jugador: **elegir y rechazar un dogma con Ctrl+Intro**; **Escape en el modo cambio deja de seleccionar** (nativo) y se anuncia «Selección cancelada». **Hoja nueva** `tools/personal_beliefs_sheet.py` (`personal_beliefs`, `AACPB1`, `aac_pb_`, capa `dialog` antes de `faith`, `classes=DECLARABLE`, `gui_mode=True`, apertura por `_show`/`_hide`): Creencias personales (rito con su tooltip y fe), Tus dogmas personales (casillas; cada dogma con estandarte, descripción corta y tooltip; filas fijas «Rechazar» con Ctrl+Intro y «Cambiar» con Intro; casillas libres «Adoptar Dogma personal»), Realización espiritual (valor, nivel y marcas), y las pestañas Dogmas (orden, grupos plegables, modo de selección con Ctrl+Intro) y Doctrinas (categorías plegables; por grupo, la doctrina del rito y su estado) como `Tab` del motor ligadas a `IsActiveTab`. Saltos al entrar y salir del modo de selección y al cambiar el recuento de casillas; las filas Rechazar y Cambiar no se crean sobre una casilla vacía (tras rechazar, `TenetType` es nulo). Vista de fe: «Cumplimiento espiritual» pasa a «Realización espiritual» (el nombre del juego) e Intro abre las creencias personales. **Límites**: «Ordenar por» solo se lee (sin función que elija una opción); de cada grupo de doctrinas solo la del rito; la confirmación del juego al elegir o rechazar, por comprobar. **Comprobado técnicamente** (`test_personal_beliefs_sheet` 12, `test_sheet_engine`, `test_faith_culture_sheets` y pruebas con generación completa); **Primera prueba (run 18e48e80)**: confirmados la lectura en orden, la barra, «Ordenar por: Nombre», el modo de selección y que **Ctrl+Intro abre la confirmación del juego (`base_dialog`, leída por `game_dialog`)**, cuya aceptación adoptó el dogma; sin errores del mod ni `console.cpp:1245`. **Fallo corregido**: al aceptarla, Pistas (desde cuya alerta se abrió la hoja) recuperó el foco nueve segundos; `suggestions_panel.order_widget` solo devuelve el panel encima al cerrarse una hoja que lo tapó (`aac_sg_<hoja>_over`). Mejoras: Intro en un dogma fuera de la selección explica cómo adoptar; la barra dice «tu nivel». **Segunda prueba (run 06b720bd)**: sin errores del mod; confirmados Ctrl+Alt+R, el modo cambio con su confirmación «Cambiar dogmas personales», que Escape en ella devuelve el foco a las creencias (corrección del panel comprobada) y «tu nivel». Detalle menor sin corregir: Intro en Cambiar dice un instante «Dejar de seleccionar» antes de saltar a la selección. Sin ver: rechazar, la espera, Doctrinas y la apertura desde la vista de fe. Detalle en [creencias-personales-0.7.2.md](docs/creencias-personales-0.7.2.md).

## Siguiente: falso aviso «Ventana del juego sin lectura» de Pistas al cerrar una vista lateral; después Configuración desde el menú de pausa (0.7)

Run 9891f339: al cerrar con Escape la vista de título abierta desde Pistas, Pistas avisó de una ventana nativa que no había (AACZ1 con todas las clases a 0) y el Escape siguiente cerró Pistas. Causa probable: `NATIVE_BLOCKER` cuenta `IsLeftWindowOpen` durante el desvanecimiento del `_hide`, cuando `aac_ti_open` ya está vacío. Propuesta: retardo de dos pulsos para la ventana izquierda nativa. Detalle en [escape-propuestas-0.7.1.md](docs/escape-propuestas-0.7.1.md). De 0.7.1 queda sin probar: F1 encima de una propuesta y una propuesta con «Enterado». `test_war_sheets.RegistryTests.test_meta_info_stays_visible_outside_the_default_gui_mode`, que ya fallaba en 4fa15ae (lista de hojas con `gui_mode` sin las de 0.6.18 y 0.6.23), se corrigió en 0.7.2.

## Estado: 0.7.1 experimental, Escape ya no rechaza una propuesta recibida

Pedido del jugador (6 de noviembre de 2026, run cc6994f8): Escape, pulsado para volver a la campaña sin saber dónde se está, rechazaba la llamada a la guerra (la X de la cabecera, `close_window` → `CallAllyInteractionNotificationWindow.Close`). Decisión del jugador: proteger las cuatro ventanas de propuesta (genérica, intervenir, matrimonio y llamada a la guerra; las tres primeras cierran con `CharacterInteractionNotificationWindow.Close`, sin comprobar si rechaza). **`proposal_parts.ProposalSheet`**: mientras la propuesta espera respuesta, la X nativa se deshabilita con el mod activo tenga quien tenga el foco (`Sheet.cede_guard`, nuevo en el motor; por defecto `ceded_guard`) y el receptor `aac_<prefijo>escape` de la hoja solo dice «Escape no cierra esta propuesta, para no rechazarla sin querer. Responde con Control Intro sobre Aceptar o Rechazar»; con «Enterado» (`IsAutoAcceptNotification`) Escape es el del juego. La compañera quita el punto tras «!» o «?» (`tidy_stops`: la carta se oía «Lodbrok!. Firmado»). Pruebas nuevas en `test_proposals_memories`. **Escape en la llamada a la guerra, confirmado en el run 91d64775**: avisa, la ventana sigue abierta, sin menú de pausa; Ctrl+Intro aceptó. Sin probar: F1 encima y «Enterado». Corregido en la vista de título tras ese run: formatos encadenados (`\x15V;L;` dejaba «L;», `character_sheet_model.FORMAT`), el requisito de títulos de su nivel solo mientras no se cumple (como el juego) y «Sin sucesión que mostrar» en un título sin crear (antes «Sin texto»); **confirmado en el run 9891f339**. Revisión del run cc6994f8: sin `console.cpp:1245`; error.log solo con los 57 errores de la escena de la corte al cargar (personaje no válido en `00_default_cultures.txt`), probablemente del juego (sin comprobar). Ver docs/escape-propuestas-0.7.1.md.

## Pendiente: probar Configuración desde el menú de pausa (0.7) y decidir qué hacer con los deslizadores y las listas sin tabla; después Grandeza, Artefactos y Visuales de la corte real

Primero comprobar que **Intro sigue funcionando en Continuar y Nueva partida del menú principal y Ctrl+Intro en Empezar** (la regresión que retiró 0.3.3), después el recorrido de [configuracion-0.6.24.md](docs/configuracion-0.6.24.md). Si el experimento de «Velocidad de desplazamiento» no cambia el valor, los deslizadores (retardos de ayuda emergente, desplazamiento, escala de la interfaz y volúmenes de Audio) quedan de solo lectura; Idioma, Modo de pantalla, Resolución, Monitor y Tarjeta gráfica necesitan sus claves de opción.

## Estado: 0.7 experimental, Configuración accesible desde el menú de pausa

Pedido del jugador (6 de noviembre de 2026, a partir de [evaluacion-configuracion-2026-11-06.md](docs/evaluacion-configuracion-2026-11-06.md)): hacer accesible la ventana de Configuración. Decisiones: solo desde el menú de pausa, Escape guarda y cierra como el juego, páginas con 1/2/3 nativas, Ctrl+Espacio para casillas y para «Reiniciar consejos reactivos». **Módulo nuevo** `tools/settings_sheet.py` (hoja `pause_settings`, `AACST1`, `aac_cfg_`, capa `pause`, `submenu='settings'`): portado de la rama retirada `trabajo/menu-pausa-0.3.3` al motor de hojas actual. Ronda de recogida en `meta_info` que numera los ajustes con ordinales unarios (la ventana no corre ciclos), productores `trigger_when` en cada tipo de ajuste con la firma de las hojas, avisos de valor por el `said` del motor, Arriba/Abajo, Re Pág/Av Pág, Inicio/Fin, Izquierda/Derecha (listas con tabla de claves verificada y segmentadas), Alt+V, Mayús+V, **Ctrl+Espacio** (único atajo sobre controles nativos), **Ctrl+Intro** (guardar y cerrar; «Vale» cede Intro) y «Configuración guardada» al volver (prefijo de la fila del menú de pausa, que ahora abre Configuración con Intro y ya no avisa «sin lectura»). `event_accessibility.block_background` trata `setting_types.gui` como el menú de pausa. **Límites**: identidad por título traducido; deslizadores movibles solo con pasos fijos (`NUDGE_STEPS`; escala de GUI y de renderizado de solo lectura); Idioma, pantalla, resolución, monitor y tarjeta gráfica sin tabla de claves; sin «Descartar cambios». **Comprobado técnicamente** (`test_settings_sheet` 25, `test_pause_menu_sheet`, motor, pausa, eventos y pruebas de versión con generación completa); **sin probar en el juego**. **Primera prueba del jugador (6 de noviembre, 01:36–01:47)**: sin errores del mod ni `console.cpp:1245`; confirmados la lectura de las tres páginas, categorías, tooltips, 1/2/3, Ctrl+Espacio en una casilla, las listas con tabla y «Configuración guardada». **El experimento del deslizador funciona** (`scroll_speed` 50 → 45 → 40 guardado) pero avisaba «no cambió» tras cada cambio (corregido); `NUDGE_STEPS` lo extiende a volúmenes (±0,05) y retardos de ayuda emergente (±0,05 s), sin probar. **Segunda y tercera prueba (02:00 y 02:16)**: volúmenes de Audio, Ctrl+Espacio en casillas y en «Reiniciar consejos reactivos» (con su confirmación) confirmados; sin errores del mod. **Comportamiento aceptado por el jugador**: mantener Izquierda/Derecha en un deslizador suena muchas veces como si cambiara rápido, pero el valor solo avanza un paso (5%, o 0,05 s) cada 1–4 s, porque el juego aplica la barra con retraso y descarta las pulsaciones intermedias; se pulsa una vez por paso (los receptores se deshabilitan mientras hay un cambio en curso; el origen del sonido sigue sin determinarse). Sin ver: Ctrl+Intro, retardos de ayuda emergente, Intro en el menú principal tras salir. Detalle en [configuracion-0.6.24.md](docs/configuracion-0.6.24.md).

## Siguiente: probar la corte real (Mayús+F2, 0.6.23) y decidir las preguntas abiertas del diseño (Ctrl+4 para Visuales, casillas ocupadas, vista de idioma); después Grandeza, Artefactos y Visuales

La primera entrega ([corte-real-0.6.23.md](docs/corte-real-0.6.23.md)) lee encabezado, pestañas y Salón del Trono; la sonda de modo va incluida (`gui_mode`). Orden restante en [diseno-corte-real-2026-10-30.md](docs/diseno-corte-real-2026-10-30.md): Grandeza (barra, niveles, tipo de corte, comodidades), Artefactos y ficha de artefacto, Visuales.

## Estado: 0.6.23 experimental, corte real: encabezado, pestañas y Salón del Trono

Segunda prueba (30 de octubre, 16:22): con «Celebrar corte» abierto desde antes, el evento de corte no tomaba el foco al entrar en la corte (sonda `court_event p1 … s0 … fcampaign`, luego `froyal_court`). Ni `trigger_on_create` ni `_show` de `aac_event_claim` corrían. El latido del diagnóstico, con la misma visibilidad, sí. Corregido con el latido de reclamo `aac_event_claim_tick_court_event`, cuya condición no incluye la huella. **Comprobado técnicamente** (`test_events`); **sin probar en el juego**. Detalle en [corte-real-0.6.23.md](docs/corte-real-0.6.23.md).

Tercera prueba (17:00): el evento de corte ya toma el foco y se lee (confirmado por el jugador). Elegir una opción cerró el juego: el volcado apunta a `left_portrait` y a `aac_event_person_0`, es decir, a las posiciones de retrato que `event_names.persons` lee cada 0,05 s durante el cambio de escena. El evento de corte no tiene posiciones (usa `GetInvolvedCharacters`): `Provider.portraits=False` las quita de esa superficie. **Comprobado técnicamente**; **sin probar en el juego**.

Cuarta prueba (17:10): elegir una opción ya no cierra el juego y los eventos encadenados (Tierras legítimas, duelo) toman el foco (**confirmado por el jugador**). En el duelo, las opciones se rechazaban por el formato `BOL`: `collection_model.GAME_TEXT_FORMATS` añade los formatos de `textformatting.gui` que faltaban. **Comprobado técnicamente**; **sin probar en el juego**.

Quinta prueba (17:23): el duelo se lee entero. Hubo dos fallos de texto, ya corregidos: formatos encadenados (`L;V;`) e icono `spiritual_fulfillment_loss_icon`. **Sin corregir**: la confirmación «Salir de la partida» no responde a las flechas con un evento debajo, y el evento sigue publicando mientras está abierta.

Sexta prueba (17:38): las correcciones del duelo están confirmadas en el registro, y «Salir de la partida» funciona sin evento debajo. Las opciones de «Un sitio en la corte» se rechazaban por `TOOLTIP:COURT_POSITION_TYPE`; se añade a la lista de enlaces, y se retira el icono con parámetros `aptitude:N:…!` (séptima prueba, 17:51). **Comprobado técnicamente** con todos los AACE1 guardados. Octava prueba (18:01): el ciclo de «Celebrar corte» se lee de principio a fin salvo `legitimacy_icon`, ya añadido. Riesgo: 457 iconos de la localización no están en la tabla, y uno desconocido rechaza la fila entera.

Pedido del jugador (30 de octubre de 2026): implementar el diseño de la corte real. Hoja nueva `tools/royal_court_sheet.py` (`AACRK1`, `aac_rk_`, capa `maintab` tras el detalle de decisión, `gui_mode` y `classes` declarados por si la escena 3D cambia el modo). Zona fija con el encabezado y las cuatro pestañas (Intro las activa; Ctrl+1…3 nativos); Salón del Trono con las situaciones de corte, «Celebrar corte» y «Pedir audiencia» (abren el detalle de decisión). Grandeza, Artefactos y Visuales: «Lectura pendiente». Se compone con `observe_parent` de eventos. **Comprobado técnicamente** (`test_royal_court_sheet` 8, motor y pestañas principales, `test_events`); **sin probar en el juego**: lo decisivo es si la hoja habla dentro de la corte (modo de interfaz). Detalle en [corte-real-0.6.23.md](docs/corte-real-0.6.23.md).

## Siguiente: probar el menú principal por secciones (0.6.22) y decidir cómo se activan Empezar y Reglas de juego; después probar Resumen y Ctrl+Intro de divergir cultura y crear un rito de verdad, y elegir entre la segunda fase de fe y cultura (nombres editables, Convertirse, Detalles de la fe) y lo pendiente de la diarquía

Las vistas de fe y cultura (0.6.17) esperan la prueba del jugador ([fe-cultura-0.6.17.md](docs/fe-cultura-0.6.17.md)). Candidatos a continuar: la segunda fase de la fe (comparar fes con Alt+D y sus subventanas de religión, rito y precepto, santos, crear o reformar un rito, convertirse, y las posesiones y el líder de cada orden sagrada) y de la cultura (reformar, añadir o sustituir una tradición, hibridar y divergir); lo pendiente de 0.6.16: una hoja para `designate_heir`, las ventanas sin hoja de Leyes y los filtros de candidatos a regente.

## Estado: 0.6.22.1 experimental, la compañera ya no enmudece en la segunda partida del mismo proceso

Fallo del jugador (30 de octubre de 2026, sesión `cb691950-d65d-452a-b034-2bb114195c15`): primera partida a las 12:22 con normalidad; tras **Salir al menú principal** (12:50:42) y empezar otra partida con el rey de Alba (`AAC_START1` a las 12:52:10), **ningún comando AAC más** en `debug.log` y F1 respondió «La ficha de personaje no respondió». Causa: el HUD no se recrea entre partidas y los ciclos de campaña cuyo `visible` propio exige `HasGameStartedForTheFirstTime` (emisor `aac_campaign_transport`, latido `aac_timeline_wait` del que depende `aac_campaign_owner`, foco, resumen y su vigilante, navegación y vista de provincias) se detienen al ocultarse en el menú y solo arrancaban con `trigger_on_create`. Corrección: un estado `_show` que salta a su paso, como ya hacía `gui_expr.tick` (0.3.4). **Primera prueba fallida** (sesión `ca4c2365-36d7-45d4-99fc-ed9003ddc434`): además, salir de la partida corta el `_show` del emisor con un mensaje pendiente y `aac_console_ready` se queda en «yes»; el emisor sigue visible sin transición y no vuelve a disparar. El `_show` del transporte reinicia el enfriamiento y el menú principal borra el estado del emisor y todos los buzones. Prueba nueva `test_events.CampaignCycleResumeTests` sobre la salida generada. **Confirmado por el jugador** (sesión `343349d8-e873-41dc-a967-339ffcca7e59`): Continuar, salir al menú y partida nueva con Alba; la segunda partida habla (Campaña, reloj, Pistas, menú de pausa, F1) sin `console.cpp:1245` ni errores de GUI. Detalle en [docs/segunda-partida-0.6.22.1.md](docs/segunda-partida-0.6.22.1.md).

## Estado anterior: 0.6.22 experimental, menú principal por secciones con Mayús+V

Pedido del jugador (28 de octubre de 2026, captura de la pantalla de inicio): leer lo que el menú no decía (panel «Personaje de la semana», suscripción, redes sociales, barra de DLC, versión y suma de verificación, el tooltip de Continuar con los iconos de la partida) **dividido en secciones con Re Pág y Av Pág, tooltips en Mayús+V y el orden y el texto de la imagen**. **Módulo nuevo** `tools/main_menu.py` (el menú sigue siendo AAC1, no el motor de hojas): cinco secciones (Menú con la suscripción al final, Personaje de la semana, Redes sociales, DLC, Versión), Arriba y Abajo se paran en los extremos de la sección, Re Pág y Av Pág (`zoom_out`/`zoom_in`) saltan al primer elemento de la sección anterior o siguiente que exista (`ShouldShowChallengeCharacter`, `ShouldHoldForCharacters`, `IsSteamAvailable` y el recuento de filas), Mayús+V (`_shift_v`) repite el elemento con el estado AAC1 `tooltip`. Los elementos nuevos cuelgan de los widgets originales (hijos con su contexto de datos); los logros y los DLC mueven su cursor desde el widget de cada fila (`aac_ach_i`, `aac_dlc_i`, recuentos `aac_ach_n`, `aac_dlc_n`). **Compañera**: `protocol.py` limpia los textos del juego (estilos `#high;bold`, iconos, saltos de línea), lee solo el tooltip con `tooltip` y antepone el nombre de la sección al cambiar (`HEADINGS`, también «Un jugador» y «Multijugador»); `Item.tooltip` es campo nuevo. **Intro no activa ningún elemento nuevo** (Empezar y Reglas de juego necesitan diseño propio: ¿Intro o Ctrl+Intro?). Sin tooltip: gobierno y dificultad (no hay función de GUI). **Comprobado técnicamente** (`test_main_menu` 34, `test_core`, `test_gui_diagnostics`, `test_shortcut_handoff`, `test_new_game_enter`, `test_dlc_ironman`; generación completa sin errores, 32 controles); **Primera prueba del jugador (sesión 53b7eda8)**: Intro en Continuar sigue funcionando; secciones, Re Pág/Av Pág, Mayús+V, los encabezados, la suscripción, redes, la barra de DLC entera (también «no habilitado»), la historia, la versión y los widgets hijos dentro de `text_single` **funcionan**. **Fallos** (`error.log`, `debug.log`): (1) **`Localize()` de una clave con funciones de datos NO usa el contexto del widget** («Data error in loc string», texto vacío): salían «,», «Cultura:», «Rito:», «Señorío:», «Dificultad:», el gobierno sin mensaje, el tooltip de Continuar con ««»» vacío y el de los DLC solo con «Haz clic para visitar la tienda», con ~16 errores por segundo; ahora esos textos se arman con las funciones de la clave (`BookmarkCharacter.GetName`, `SaveGameItem.GetName`, `Dlc.GetDesc`…) y una prueba prohíbe esas claves en `Localize`. (2) Las once opciones evaluaban su mensaje en cada pulso aunque no estuvieran enfocadas (origen del ruido de `FRONTEND_CONTINUE_TT`): su publicador solo es visible con el cursor. (3) **Los logros nunca se anunciaron** (el recuento `aac_ach_n` no se escribió con `trigger_on_create`): ahora lo sincroniza también un estado `trigger_when`. (4) Dos Mayús+V seguidos sobre Cargar no hicieron nada (la revisión no avanzó, mientras Organizar partida pasaba de «verificando archivos» a habilitado): sin causa; el receptor `aac_key_tooltip` y `aac_key_page_down` tienen objetivo AACD1 (`main_tooltip`, `main_page_down`) para ver si la pulsación llega al callback. **Segunda prueba**: los textos del panel, la suscripción, redes, DLC y versión se leen bien; **Continuar quedó mudo** (sin error en `error.log`): `SaveGameItem.GetName/GetPlayerName/GetTitleName` son `CUTF8String` y `Concatenate` descarta la expresión en silencio; ahora pasan por `GetString_CUTF8String` (también los logros) y una prueba lo vigila. **Tercera prueba (sesión cb691950)**: **confirmado**: Continuar y su tooltip (partida guardada y aviso de logros desactivados), el panel completo con el logro («Logro: ¡Por la fe!, desbloqueado»), suscripción, redes, DLC y la versión con su tooltip; `error.log` vacío y sin `console.cpp:1245`. **Sin ver**: Mayús+V sobre un logro, un DLC, el escudo, el señorío y Reglas de juego tras las correcciones, y que Intro siga funcionando en Nueva partida y Continuar con este código. Pendiente: activar Empezar y Reglas de juego. Detalle y qué revisar en el registro en [menu-principal-0.6.22.md](docs/menu-principal-0.6.22.md).

## Estado: 0.6.19 experimental, crear rito y Ctrl+Inicio/Ctrl+Fin

Pedido del jugador (28 de octubre de 2026): hacer accesible la vista de ritos que faltaba y saltar al inicio y fin de la sección actual con **Ctrl+Inicio y Ctrl+Fin** en F1, cultura y fe. **Registro** de la sesión 4e1c2c5a: sin errores del mod; el jugador buscaba «Crear rito» en la fe y no estaba. **Motor**: `Sheet(section_edges=True)` (receptores `_ctrl_home`/`_ctrl_end`, primer y último elemento de la categoría del cursor) activado en F1, cultura, fe, divergir y crear rito. **Fe**: categoría nueva **Acciones** («Modificar/Reformar rito», «Crear rito separado de la fe X»; Intro abre la vista). **Hoja nueva** `tools/rite_creation_sheet.py` (`AACRC1`, `aac_rc_`, antes que la fe en el registro): Preceptos centrales (hueco → «Elegir precepto»), Pecados y virtudes, Doctrinas (→ «Elegir doctrina»), Resumen (bloqueos, tolerancia, adopción, divergencia, coste y **Ctrl+Intro confirma**) y las dos listas de elección con salto automático del cursor; botones primarios nativos cedidos. **Sin lectura**: nombre, icono, color y convertidos. El instalador gestiona `gui/window_rite_creation.gui` (fuera de `event_contract.json`; caso nuevo en `test-dev-install.ps1` sin ejecutar). **Probado por el jugador** (0.6.19 a 0.6.21): sin errores del mod; arregladas las listas mudas (contexto y argumentos de `GetDoctrineCost`), el Resumen alcanzable con una lista abierta y Cancelar con Intro o Ctrl+Intro; confirmados doctrinas, resumen y el motivo de Ctrl+Intro; **sin ver** crear de verdad un rito (faltan 5474 de piedad). **Comprobado técnicamente** (`test_faith_culture_sheets` 26 y módulos del motor). Detalle en [crear-rito-0.6.19.md](docs/crear-rito-0.6.19.md).

## Estado: 0.6.18 experimental, divergir de la cultura

Pedido del jugador (28 de octubre de 2026): hacer accesible la vista de divergir. Hoja nueva `tools/diverge_culture_sheet.py` (`AACDV1`, `aac_dv_`, capa de diálogos, tras `culture`; clases y modo declarados desde el principio): categorías **Pilares** (nombre, ética, idioma, herencia, tradición marcial y estética; Intro elige), **Tradiciones** (Intro elige la que se sustituye y abre el panel), **Resumen** (bloqueos, nueva cultura, aceptación, adopción del señorío, coste, enfriamiento y «Divergir cultura» con **Ctrl+Intro**) y **Sustituir tradición** (solo con el panel; salto automático del cursor). El botón primario nativo (Intro y Alt+C) se cede. **Sin lectura**: editar nombre, nombre colectivo y prefijo, color y lista de vasallos. **Primera prueba del jugador**: sin errores; confirmados pilares, tradiciones y el panel de sustitución; **sin ver** Resumen, Ctrl+Intro ni sustituir. Detalle en [divergir-cultura-0.6.18.md](docs/divergir-cultura-0.6.18.md).

## Estado: 0.6.17 experimental, vistas de fe (rito) y cultura

Pedido del jugador (28 de octubre de 2026): «al presionar Intro sobre fe y cultura, se debe mostrar su vista». **F1**: Intro sobre «Fe» y «Cultura» (categoría «Habilidades, fe y cultura») abre `faith_window` y `culture_window` con el clic nativo (`OpenGameViewData('faith', Rite.Self)` y `('culture_window', Culture.GetID)`, copiados de `window_character.gui` con su datacontext) y las filas dicen «Intro para abrir». **Hojas nuevas** de la capa de diálogos, con apertura por `_show`/`_hide` (`adapt_dialog`) y tras `title` y `diarchy` en el registro: `tools/culture_sheet.py` (`AACCU1`, `aac_cu_`; categorías Cultura, Pilares y tradiciones, Innovaciones e Innovaciones de la era; Intro selecciona una era, pliega un grupo o abre la ficha del cabeza; **Ctrl+Intro elige la fascinación**) y `tools/faith_sheet.py` (`AACFH1`, `aac_fh_`; Rito, Cabezas y aspirantes, Preceptos centrales, Doctrinas, Virtudes y pecados, Lugares sagrados y Órdenes sagradas). La ventana de la fe muestra un rito (`FaithWindow.GetSelectedRite`) dentro de su fe; Alt+D, Alt+F y Ctrl+1…3 quedan nativos. **Sin lectura** (fase 2): comparar fes y sus subventanas, santos, crear o reformar un rito, convertirse, reformar/añadir tradición, hibridar y divergir. **Lecciones**: el volcado `api-1.20.0.3-research` no es la versión instalada (`CultureInnovation.HasBonusProgress` figura en él y la GUI no lo usa), así que `test_uses_only_gui_functions` exige que cada función aparezca en los `.gui` o la localización del juego; los nulos (cabeza de cultura, fascinación, difusión, reforma, cabeza de la fe y del rito) van en contextos `lazy`; sin cambios en `event_contract.json` ni en el instalador (las dos ventanas ya eran salidas de eventos). **Primera prueba del jugador (sesión 62594729, cinco capturas)**: `error.log` sin errores del mod; ambas hojas leen desde el primer Intro. Corregido por fidelidad: la cultura en dos categorías con las etiquetas de las pestañas («Tradiciones y pilares», «Innovaciones (era)»), pilares por filas, botones y **líder cultural al final con su información**; la fe con la cabecera «Rito separado. Tu rito / Fe católica / fervor», lugares sagrados como la pestaña («En posesión del rito romano», Intro abre el lugar), pecados y virtudes antes de las doctrinas, «Órdenes militares» y la divergencia ×100 (era una fracción). **Segunda prueba (sesión 070f2ae7)**: sin errores; todo confirmado salvo **Órdenes militares, que quedaba muda** (el modelo `GetHolyOrders` es de `HiredTroopItem`, no de `HolyOrder`): corregido sin probar. **Tercera prueba (sesión caeb0a61)**: Órdenes militares y la aceptación cultural (0-100, 15%) confirmadas. **Pendiente**: Ctrl+1…3 nativos no se sincronizan con las categorías. **Comprobado técnicamente** (`test_faith_culture_sheets` 14, `test_sheet_engine`, `test_character_sheet`, `test_main_tab_sheets`, `test_suggestions_panel`, `test_title_sheet`, `test_county_sheet`, `test_house_sheet`, `test_diarchy_sheet` y las tres pruebas de versión con generación completa); **sin probar por el jugador**: clase de ventana y modo (AACZ1), si sustituyen a F1 y el foco al cerrarlas. Detalle en [fe-cultura-0.6.17.md](docs/fe-cultura-0.6.17.md).
## Estado: 0.6.16 experimental, hoja de la diarquía (reparto de poder)

Pedido del jugador (28 de octubre de 2026): implementar la vista de diarquía tras revisar Sucesión. **Revisión previa** (sesión 45e6fbef): sin errores del mod; Sucesión confirmada; corregido en la compañera el punto antes de «y» en las listas de iconos («Minoritario. y Beligerante»; `collection_model._describe_icon` trata «y/e/o/u» como continuación); la instalación anterior se había cortado a medias (tubería con `Select-Object -First 3`: usar siempre `$out = … 2>&1`). **Hoja `diarchy`** (`tools/diarchy_sheet.py`, `AACDC1`, prefijo `aac_dy_` —`aac_dc_` es de las decisiones—, capa de diálogos, sin clases de ventana ni `gui_mode`: la sonda AACZ1 no las vio): categorías *Diarquía* (estado, pestañas, mandatos, balanza y niveles, mover la balanza, nombrar regente, el diarca con retrato y habilidades, puntuación, aptitud y lealtad con desglose desplegable, beneficios, fin y afianzar), *Sucesión de regencia* y *Candidatos a regente* (Ctrl+Intro nombra; `jumps` mueven el cursor al abrir o cerrar la lista). Apertura por `adapt_beating` (la ventana vive todo el juego y se ve con `DiarchyWindow.IsVisible`, que también es el `valid` de la hoja); el botón primario nativo «Fin de …» hereda Intro y se cede (`Sheet.ceded`). F2 deja de avisar «sin lectura». Instalador: `gui/window_diarchy.gui` en `dev-common.ps1` y en `test-dev-install.ps1`. **Probado por el jugador (sesión 98f9a67a, personaje sin diarquía activa)**: `error.log` sin errores del mod; confirmados mandatos, balanza y niveles, candidatos, Ctrl+Intro sobre un candidato con la confirmación del juego leída (cancelada con Escape), desgloses y sucesión; corregidos «heredero jugable» repetido, la Destreza de más y un punto inicial en los beneficios. Sin ver: pestañas, mover la balanza, fin y afianzar, nombrar de verdad. **Comprobado técnicamente** (`test_diarchy_sheet` 14, registro, `test_realm_sheet`, `test_events`, `test_notifications`, pruebas de versión con generación completa). Detalle en [diarquia-0.6.16.md](docs/diarquia-0.6.16.md).
## Estado: 0.6.15 experimental, Mi señorío (F2): pestañas Sucesión y Súbditos (fases C y D)

Pedido del jugador (28 de octubre de 2026, tras la prueba de Leyes): continuar con el resto de las vistas de F2. **Revisión previa** (`reader.jsonl` y `error.log` de la sesión 5be88b0f): sin errores del mod ni `console.cpp:1245`; Ctrl+4 y Ctrl+2 decían «Lectura pendiente». El plan preveía una entrega por fase; el jugador pidió ambas, así que van juntas en dos módulos independientes. **Sucesión** (`tools/realm_succession.py`, cuatro categorías): *Heredero* (heredero jugable con el retrato de `courtier_item` y «Preferido por» —se calla si está vacío, como la ventana—, aviso de heredero no principal con la condición exacta de la línea 2537, sin heredero la advertencia del juego, «Nombrar heredero» que **solo se anuncia**: el botón primario de `window_succession_designate_heir.gui` hereda Intro y no se pudo descartar que `CanDesignate` sea verdadero al abrir, como el presupuesto del tesoro de 0.6.14), *Títulos de la sucesión* (reparto heredado, títulos perdidos con su heredero y los de reparto como hijos, condados perdidos por el tipo de posesión, excepciones con ley y heredero; Intro abre la vista del título con `DefaultOnCoatOfArmsClick`), *Línea de sucesión* (`HasSingleHeir`) y *Kurultái* (estado, sucesor, caos, votos y electores; sustituye al bloque normal con `KurultaiSuccession.IsValid`). Los nulos (heredero, heredero de un reparto, de una excepción) se leen dentro de un `datacontext` que solo existe con ellos (`Scalar(context, lazy)`, `visible='Character.IsValid'`, `Variant` con y sin `Title.GetHeir.IsValid`). **Súbditos** (`tools/realm_subjects.py`): categoría *Súbditos* (opinión, temor, límite de vasallos, posturas con vasallos, aviso del filtro de gobierno) y tres listas (*Vasallos poderosos*, *Tributarios*, *Vasallos*) con **tres líneas por súbdito** (identidad, señorío con lo que te paga, contrato), `Ctrl+Intro` = dar directiva / liberar tributario / modificar contrato según la línea, todo con las interacciones del juego. Los filtros de gobierno y de postura **no se pueden cambiar** desde la hoja: solo tienen `onselectionchanged`, sin función de datos que elija una opción. **Motor**: `NestedRows(child_lazy=True)` cuelga el productor de cada variante de línea de un contenedor visible solo con su condición. Tamaño de la GUI de F2: 1,08 MB → **1,95 MB** (Sucesión 1,43 MB; Súbditos suma 0,5 MB por las tres listas): vigilarlo, F1 llegó a 1,9 MB. **Primera prueba del jugador (sesión fe85fce9)**: `error.log` sin errores del mod; confirmadas las dos pestañas, los tooltips de la cabecera y del vasallo, el heredero y abrir un título desde Sucesión. Corregido por fidelidad a las capturas: tres iconos de postura sin nombre en la compañera (Fervoroso, Minoritario, Beligerante, Terrateniente menor: reiniciar la compañera), «Preferida por», «del señorío», «Límite de vasallaje», «Posturas vasallas», habilidades en la línea 1, descripción de la postura y tamaño solo si no es barón. Sin comprobar: Ctrl+Intro, tributarios, lealtad de título, kurultái. **Comprobado técnicamente** (`test_realm_sheet` 44, `test_sheet_engine`, `test_main_tab_sheets`, `test_suggestions_panel`, `test_courtier_item`, `test_title_sheet`, `test_county_sheet`, `test_marriage_sheet`, `test_court_sheet`, `test_character_sheet`, pruebas de versión con generación completa); nómadas, mérito y aventureros solo en teoría. Detalle en [sucesion-subditos-mi-senorio-0.6.15.md](docs/sucesion-subditos-mi-senorio-0.6.15.md).
## Estado: 0.6.14 experimental, Mi señorío (F2): pestaña Leyes (fase B)

Pedido del jugador (24 de octubre de 2026): continuar el rediseño de F2 con Leyes (Ctrl+3), que dejaba «Lectura pendiente». **Promulgar** (comprobado antes de programarlo): el `.gui` llama a `GuiLaw.Enact` sin confirmación, pero `laws_l_spanish.yml` (`ADD_LAW_CONFIRMATION_*`), `_laws.info` y `00_realm_laws.txt` (`confirmation_title/button_text`) definen una confirmación que construye el código; lo probable es un `base_dialog` que lee la hoja `game_dialog`: **dos Ctrl+Intro** (F2 abre, el diálogo acepta). Sin comprobar en vivo: la prueba debe traer un AACG1 tras el Ctrl+Intro de F2. **Leyes** (`tools/realm_laws.py`, cuatro categorías como las secciones de la ventana): *Leyes del señorío* (un grupo por línea con su ley vigente, Intro despliega sus niveles de uno en uno con `aac_mr_law_open`, cada nivel dice vigente / se puede promulgar con su coste / no disponible, Mayús+V lee `general_law_tooltip` en el grupo y `pass_law_tooltip` armado con funciones en el nivel, **Ctrl+Intro promulga**, y los votos de vasallos poderosos o del kurultai); *Leyes de sucesión* (Intro abre `succession_law_change` o dice el motivo, «Ver elección» y las elecciones por título hacia la hoja `title_election`); *Leyes provinciales*; *Presupuesto del tesoro* (grupos de solo lectura; «Gestionar presupuesto» solo dice que su ventana no tiene lectura y **no la abre**: su `button_primary` hereda Intro y se habilita con `CanEnact`). El cambio de ley de sucesión sí se abre con Intro y avisa «Su ventana aún no tiene lectura; Escape la cierra»: en ella pulsar solo Escape. **Motor**: `NestedRows(lazy=True)` cuelga el texto, las acciones y el productor del padre de un contenedor visible solo con su filtro; el ciclo de un widget corre al crearse aunque no se vea y evaluaría la ley vigente de grupos no disponibles (posible nulo). GUI de F2: 0,68 MB → 1,08 MB. **Probado por el jugador (sesión 253f1b80, 28 de octubre)**: la confirmación existe y la lee `game_dialog` (dos Ctrl+Intro), la ley cambió y la hoja releyó «vigente»; corregidos tres textos (clave `crown_authority_singular` en el grupo, coste duplicado, «Pass» en inglés); sin ver provincial, presupuesto y elecciones; segunda prueba (sesión 5be88b0f): las tres correcciones **confirmadas**, `error.log` sin errores del mod y sin `console.cpp:1245`. **Comprobado técnicamente** (`test_realm_sheet` 28, `test_sheet_engine`, `test_suggestions_panel`, `test_main_tab_sheets`, pruebas de versión con generación completa; `dev_install` sin errores); (nómadas, mandala y aventureros solo en teoría). Detalle y tabla en [leyes-mi-senorio-0.6.14.md](docs/leyes-mi-senorio-0.6.14.md).
## Estado: 0.6.13 experimental, vista del título completa (retratos, guerras fronterizas e interacciones)

Pedido del jugador (24 de octubre de 2026, vistas del Gran ducado de Munster y del Earldom de Desmond). Revisión de 0.6.12 (sesión db407083): **confirmado** el aviso de Dominio con el ducado «de iure, no es tuyo», «1 título», Escape en los pretendientes de vuelta a «5 pretendientes» y la tarjeta de pretendientes; `error.log` sin errores nuevos. **Vista del título** (`tools/title_sheet.py`): rango bajo el nombre («Ducado título»), textos del juego «Tu título» y «No tienes derechos sobre este título», política de guerras fronterizas del señor supremo, titular y línea de sucesión con opinión e iconos de estado (pieza común `courtier_item.portrait`/`portrait_detail`, también en pretendientes y cortesanos), títulos con el nombre primero, «Tu personaje» (botón Yo) e interacciones con el titular junto a la capital (Conceder título, Exigir y Decretar la sucesión de la Iglesia, Comprar derechos) con su motivo si no están disponibles. Los datos del titular se leen desde un widget que solo existe con titular (`TitleSheet.extra_keys`, marcas `aac_ti_g_*`). **Comprobado técnicamente** (`test_title_sheet` 18). **Probado por el jugador (sesión 1cfdb5b4)**: rango, «Tu título», «No tienes derechos…», política fronteriza, opinión del titular y tooltips de F2 (desarrollo, control, posesión, límite de dominio); `error.log` sin errores del mod. Sin comprobar: línea de sucesión, interacciones, «Tu personaje» y desgloses con Intro. Detalle en [vista-titulo-retratos-0.6.13.md](docs/vista-titulo-retratos-0.6.13.md).

## Estado: 0.6.12 experimental, revisión de la prueba de F2 y pretendientes completos

Prueba del jugador (24 de octubre de 2026, sesión 8cff41dc, tres capturas). **Causas** (`reader.jsonl`, `error.log`): (1) Av Pág a Dominio mudo y la fila del ducado sin voz: `Title.IsHeldBy` está en `data_types` pero la GUI no la encuentra («Could not find data system function»); ahora `ObjectsEqual(GetHolder, GetPlayer)` y una prueba lo vigila. **Lección: que una función figure en `data_types` no garantiza que la GUI la acepte; preferir las que usa algún `.gui` del juego.** (2) «Sin texto» en Vasallos de la vista del título: `GetOwnedBy` vacío; la cabecera dice «N títulos». (3) Escape en los pretendientes llevaba a F2: lo recibía el cierre de la vista del título (cierra también los pretendientes); con `aac_cl_open` ese cierre se deshabilita y el foco vuelve a la vista del título. **Pretendientes**: cada uno dice su tarjeta (edad, parentesco, opinión, iconos del retrato de `courtier_item.STATUS`, derecho, casa) y Mayús+V sus tooltips, el concepto del derecho y la fuerza. Confirmado de 0.6.11 en el registro: escudos con Intro, ley del señorío, Desarrollo y Control como filas, límite de dominio. **Comprobado técnicamente** (`test_realm_sheet` 18, `test_title_sheet` 17); **sin probar en el juego**. Detalle en [pretendientes-foco-0.6.12.md](docs/pretendientes-foco-0.6.12.md).

## Estado: 0.6.11 experimental, Mi señorío (F2) fiel a la ventana: fase A del rediseño

Pedido del jugador (24 de octubre de 2026, captura de F2): poner F2 al día con las vistas recientes y leer los tooltips tal como en el juego. Análisis en [plan-mi-senorio-f2-rediseno.md](docs/plan-mi-senorio-f2-rediseno.md), con ocho decisiones del jugador (desgloses desplegables como en la vista de condado, Intro igual al clic del escudo, decir si el ducado no es tuyo, fases A-B-C-D, Súbditos en tres líneas, leyes con Ctrl+Intro, sin tooltips de pestaña, límite de dominio en fila propia). **Fase A** (`tools/realm_sheet.py`): Resumen con Intro/Mayús+V en el título, ley del señorío nueva, gobierno y tamaño en Mayús+V, diarquía con Intro (ventana sin hoja, se avisa); Dominio con ducado «de iure, no es tuyo», escudos de ducado y condado con Intro (`DefaultOnCoatOfArmsClick`) y tooltip, Desarrollo y Control como filas propias con su tooltip y desglose de dos niveles desplegable con Intro (`DomainTree` con `…/dv/i/j`, `aac_mr_bd/bi/bn`), y tooltips de oro, levas, capital y obra en la posesión; Ingresos en una sola categoría para Dominio y Súbditos, con desglose de oro, levas y pago al señor (Intro), fila de límite de dominio y botones de contrato. Motor: `Scalar.action` admite varias `Act`. GUI de F2: 0,68 MB (con `NestedRows` en ingresos era 1,9 MB). **Comprobado técnicamente** (`tests/test_realm_sheet.py` 17, generación completa); **sin probar en el juego**. Leyes, Sucesión y Súbditos siguen pendientes (fases B a D). Detalle en [mi-senorio-0.6.11.md](docs/mi-senorio-0.6.11.md).

## Estado: 0.6.10 experimental, ordenar y filtrar de matrimonio en una sola sección

Pedido del jugador (24 de octubre de 2026): toda la ordenación y los filtros de Concertar matrimonio en la sección 3 y cada filtro en una línea con su valor («Cultura: todas»); Intro despliega sus opciones. Hecho: sección «Ordenar y filtrar» (Av Pág) con Invertir orden, las cinco habilidades, los 15 filtros de la ventana y Restablecer; un solo filtro desplegado a la vez; elegir una opción pliega, devuelve el cursor al filtro y anuncia «Fe: protestante». Mecanismo: `NestedRows(current=…)` con espejo oculto del valor; la pieza `character_list_controls.filters` (ahora con prefijo) la comparten matrimonio, elección de heredero y cortesanos de F1/Corte. «Ordenar por: Relevancia» sigue sin callback en el juego. 129+ pruebas aprobadas, sin suite completa; pendiente de prueba física. Segunda parte: en ordenar y filtrar, Inicio/Fin saltan al primer/último elemento (dentro de un filtro desplegado, a su primera/última opción) y X restablece los filtros con aviso «Filtros restablecidos.»; la hoja cede los receptores nativos de X (subir velocidad) e Inicio (capital) con `campaign_sheets.FILTER_VIEWS`; se aplica también a elección de heredero y cortesanos de F1/Corte. 259 pruebas aprobadas. Detalle: docs/matrimonio-filtros-0.6.10.md.

## Estado: 0.6.9 experimental, lecciones del tutorial y consejos reactivos

Pedido del jugador (23 de octubre de 2026, tres capturas): leer los consejos y la vista que abren, en el orden de la imagen y con los tooltips del juego. **Causa** (run 6b4e6e37, `reader.jsonl`): las alertas «?» son consejos reactivos (acciones de tipo `tutorial`, sin `_label`) y Pistas leía `GetLabel` tal cual: «action_reactive_advice_religion_rites_label». **(1)** Categoría Alertas de Pistas: `tools/reactive_advice.py` resuelve las 64 acciones tutorial con `Localize('<acción>')` («Consejo: Títeres»); una prueba compara la lista con los archivos del juego. **(2)** Hoja nueva `lesson` (`tools/lesson_sheet.py`, `AACLC1`, capa `dialog`, la última) sobre `tutorial_window` (`window_tutorial.gui`, en el inventario del instalador). **Decisiones del jugador**: la lección no es modal y sigue abierta mientras se juega, así que **avisa y se abre con Ctrl+Mayús+T** sin tomar el foco (aviso `newalert` de Pistas con foco Campaña; Escape o la tecla devuelven el foco; Escape sobre la X nativa con Campaña también se anuncia), y **Omitir lección va con Ctrl+Intro**. Lectura en el orden de la ventana: título con el paso, Leer más tarde (Mayús+V: su tooltip, el único de la ventana), texto, «Para continuar» e instrucción, tutorial completo/rápido, Atrás, Repetir, Omitir y Siguiente (deshabilitado dice la instrucción pendiente); un paso nuevo relee desde el título. Siguiente (Intro y Alt+C) y la X (Escape) nativos se ceden con otra hoja en foco. **Lección técnica**: la instancia `tutorial_window` se crea al cargar y no tiene `_show`/`_hide` (los define el tipo): el latido y la tecla comprueban `Tutorial.ShouldBeVisible` dentro de sus sentencias. **Comprobado técnicamente** (`tests/test_lesson_sheet.py` 17, motor, Pistas, notificaciones, generación, instalador); **Sin lectura**: enlaces de conceptos del texto. **Probado por el jugador (run 373ba781)**: alertas con su nombre; Intro sobre un consejo enfoca la lección (corregido: antes solo avisaba y esperaba Ctrl+Mayús+T; ahora Intro sobre una alerta marca `aac_lc_want` y la lección que aparece toma el foco); lectura en orden (título, Leer más tarde, texto, «Para continuar: No cumple…», Omitir, Siguiente no disponible; la casilla se oye como «No cumple»); Escape cerró la hoja, devolvió el foco y el aviso de Escape sobre la X funcionó; sin errores en `error.log`; el orden de las alertas coincide con la imagen. **Falta por comprobar**: Siguiente habilitado, Omitir con Ctrl+Intro, Atrás y Repetir, Mayús+V sobre Leer más tarde, Ctrl+Mayús+T, el aviso al cambiar de paso, lecciones con fila de tutorial completo o rápido y el aviso al aparecer una lección que no viene de una alerta. Detalle en [lecciones-0.6.9.md](docs/lecciones-0.6.9.md).

## Estado: 0.6.8 experimental, pretendientes accesibles y revisión de la vista del título

Pedido del jugador (23 de octubre de 2026): revisar bugs de la prueba de 0.6.7 y hacer accesible la lista de pretendientes. **Revisión** (`reader.jsonl`, `error.log`): la vista del título funcionó; corregido que Intro sobre una persona abría la ficha pero la hoja del título conservaba el foco (`person_then` = cerrar la ventana) y que «No disponible» leía el tooltip entero (ahora el motivo va en Mayús+V). Quedan 4 errores de localización una sola vez al crear la ventana (datos de «Crear título»). **Hoja `claimants`** (`tools/claimants_sheet.py`, `AACCL1`, capa `dialog`, encima del título): Intro sobre «N pretendientes» en Acciones; cabecera, cada pretendiente con su derecho y si es aliado, Mayús+V con la comparación de fuerzas, Intro abre su ficha y cierra ambas ventanas (`CloseGameView( 'title_view_window' )`). Sin lectura: «Ordenar por» y la casa. La ventana entra en el inventario del instalador. **Lección**: `ClaimantsWindow.GetParent.Close` no carga («requires non const promote») y cierra CK3 al iniciar; los demás cierres de esa tarde fueron del equipo (arrancó tras reiniciar el PC). **Comprobado técnicamente** (`tests/test_title_sheet.py` 15). **Probado por el jugador (run 02e7abf5)**: abrir pretendientes desde Acciones, recorrerlos e Intro abre la ficha (F1 sin error); Mayús+V no decía nada: `GetTargetTotal` y `GetViewerTotal` son CFixedPoint y `IntToString` directo es un error de tipo (corregido con `fixed` y **confirmado** en el run siguiente: ratio, fuerzas, aliados y desglose de sus tropas). Detalle en [pretendientes-0.6.8.md](docs/pretendientes-0.6.8.md).

## Estado: 0.6.7 experimental, vista de un título accesible y abrible desde la jerarquía de iure

Pedido del jugador (23 de octubre de 2026): en la vista de condado no se podía abrir el ducado, reino o imperio de iure y la vista que se abre no tenía lectura. (1) **Vista de condado**: Intro sobre «De iure: …» abre la vista de ese título (`DefaultOnCoatOfArmsClick`, el clic del escudo nativo). (2) **Hoja nueva `title`** (`tools/title_sheet.py`, `AACTI1`, capa `dialog`, identidad `Title.GetKey` para releer al cambiar de título sin cerrar): Resumen (nombre, titular con ficha, reclamación, parte de iure de, capital de iure y posesión; Intro abre cada título), Vasallos (títulos de iure por debajo agrupados por dueño y vasallos que juran), Sucesión (regla, elección, línea) y Acciones (personalizar, fijar, reclamantes, historia, volver, buscar vasallo, leyes con Intro; quitar leyes, hacer primario, destruir, usurpar y crear con Ctrl+Intro y la confirmación del juego). El Intro nativo de «Crear título» y de la decisión nómada se cede a la hoja. (3) F1 ya no avisa «su ventana aún no tiene lectura» al abrir un título. **Sin lectura**: regiones eclesiásticas, órdenes sagradas, compañías mercenarias, sucesión por nombramiento y ventanas hijas (reclamantes, historia, leyes, buscar vasallo, personalizar). **Comprobado técnicamente** (`tests/test_title_sheet.py` 9, `test_county_sheet`, `test_sheet_engine`, generación y auditoría de atajos); **sin probar en el juego**; clase de ventana y modo sin comprobar. Detalle en [vista-titulo-0.6.7.md](docs/vista-titulo-0.6.7.md).

## Estado: 0.6.6 experimental, vista de condado: terreno, tooltips y botones

Pedido del jugador (23 de octubre de 2026): la lista de Baronías no decía el terreno y la vista no enviaba varios tooltips ni sus botones. (1) **Terreno** en cada fila de Baronías (con y sin posesión) y en el detalle de las vacías; el estado de la posesión (terreno, invierno, acantonamiento, epidemia) sube justo tras el nombre de «Posesión seleccionada» (antes era lo último). (2) **Control** añade los efectos del nivel (`GetCountyControlEffectsDesc`); **fertilidad** se despliega con Intro en su desglose de cambio (`AccessFertilityChange`); el detalle de cada baronía añade el desglose de suministros. (3) **Botones** en Resumen, con Intro y anunciados: Ir a la capital del condado (centra el mapa), Volver (si hay historial), Siguiente posesión (con motivo si no hay otra) y Personalizar título. (4) **Condicionales**: abandonar tierras/pastor (Ctrl+Intro abre la confirmación del juego), mover domicilio de aventurero (planificador) y Buscar vasallo (abre su ventana, **sin hoja propia**: solo se anuncia la apertura). Cerrar queda fuera por decisión del jugador. Sin añadir: tooltip de los títulos de iure. **Comprobado técnicamente** (`tests/test_county_sheet.py` 15, `test_main_tab_sheets`, `test_sheet_engine`); **sin probar en el juego**. Comprobado en vivo por el registro (terreno, control, Ir a la capital, Siguiente, Personalizar título); pendientes fertilidad, Volver, pastor, domicilio y Buscar vasallo. Personalizar título no tiene hoja (ventana visual, decisión del jugador). Detalle en [condado-terreno-0.6.6.md](docs/condado-terreno-0.6.6.md).

## Estado: 0.6.5 experimental, cortesanos en tres líneas (F1 Ctrl+3 y Tus cortesanos de la Corte)

Pedido del jugador (23 de octubre de 2026): la lista de cortesanos se lee como la tarjeta de la ventana (`widget_courtier_item`), con tres líneas por personaje (como los candidatos de matrimonio) y sus tooltips en Mayús+V.
(1) **Línea 1**: nombre, edad, relación, opinión, iconos de estado del retrato, «quiere abandonar la corte» y «sin tutor». (2) **Línea 2**: las cinco habilidades de la ventana (sin Destreza). (3) **Línea 3**: casa, rasgos,
reclamaciones, fe y cultura (los rasgos, con el lector de `list_text.py`). Mayús+V de cada línea concatena los tooltips del juego de sus elementos. Módulo nuevo `tools/courtier_item.py`, usado por `character_sheet.py` y `court_sheet.py`;
`Variant.person` en el motor. Segunda entrega: categoría «Ordenar y filtrar cortesanos» tras la lista (orden por habilidad, invertir, filtros nativos de cada ventana, restablecer); el desplegable «Ordenar por» no tiene función de datos. Corregido: rehén y castigable daban error de localización (`GetHostageTooltip`, `PunishmentTooltip`) y se escriben a mano. **Comprobado técnicamente** (`tests/test_courtier_item.py` 6; `test_character_sheet`, `test_main_tab_sheets`); **sin probar en el juego**. Detalle en [cortesanos-0.6.5.md](docs/cortesanos-0.6.5.md).

## Estado: 0.6.4 experimental, salir de la partida también con Alt+F4

La confirmación de salir se abre también con Alt+F4 desde la partida, sin el menú de pausa: la apertura de `pause_exit_sheet` es solo `aac_px_open`. Sin comprobar con una ficha o un evento debajo. Detalle en [salir-partida-0.6.3.md](docs/salir-partida-0.6.3.md).

## Estado: 0.6.3 experimental, salir de la partida desde el menú de pausa

Pedido del jugador (23 de octubre de 2026), con 0.6.2 confirmado por el registro (guardar, cargar y Escape de vuelta). **Intro** sobre «Salir de la partida» abre la confirmación `ingame_resign_confirmation` y una hoja nueva de la capa `pause`
(`pause_exit_sheet.py`, `AACPX1`) la lee: la pregunta, la casilla de guardar antes de salir (o el aviso de Ironman), **Salir al menú principal** y **Salir a escritorio** con **Ctrl+Intro**, y Cancelar. Su apertura no es
`pause_submenu` (la ventana no lo fija): estados `_show`/`_hide` explícitos, latido y vigilante con `aac_px_open`; `Sheet.PAUSE_UNDER` silencia el menú mientras está abierta y lo hace releer su fila al cerrarse. **Comprobado
técnicamente** (`tests/test_pause_exit.py` 7, motor, menú, eventos); **sin probar en el juego**. Detalle en [salir-partida-0.6.3.md](docs/salir-partida-0.6.3.md).

## Estado: 0.6.2 experimental, guardar y cargar partida desde el menú de pausa

Pedido del jugador (23 de octubre de 2026): Intro en el menú de pausa debe abrir y leer las vistas de guardar y de cargar. (1) **Intro** sobre «Guardar partida» y «Cargar partida» hace el clic nativo con la
condición del botón (cargar bloqueado dice el motivo) y no relee la fila; 1 y 2 siguen nativas y dejan de decir «sin lectura». (2) **Dos hojas nuevas** de la capa `pause` (`Sheet(pause=True, submenu=…)`,
`SheetSpec.submenu`; `AACPS1` y `AACPL1`): su apertura es `pause_submenu` = `save` / `load`, que fija el propio juego. (3) **Guardar** (`pause_save_sheet.py`): nombre propuesto, no válido, sobrescritura, nube, partidas existentes
(Mayús+V: casa, título, fechas, versión), no válidos, Cancelar, Guardar. **Edición del nombre como en el evento de nacimiento**: Intro sobre el nombre muestra un segundo campo con foco, la hoja aparta sus teclas (`Sheet.typing`), la compañera dice cada tecla (`keyboard_trace.py`) y Intro o Escape terminan; **Ctrl+Intro guarda**. Corregido: el menú volvía mudo tras cerrar una ventana hija (misma generación, `Focus.accept`); ahora sube la generación. «Guardando
partida» se anuncia al ver `IsSaving` (aviso `aac_pa_said` del menú). (4) **Cargar** (`pause_load_sheet.py`, en `frontend_ingame_menu.gui`, compuesto por `pause_menu_sheet.build`): Intro elige, **Ctrl+Intro carga** (el botón
nativo cede Intro y conserva `Not(SaveGameItem.HasMissingDLCs)`), la elegida se lee con contexto `lazy` y la bandera `aac_pl_ready` (los nulos no se leen fuera de su contexto); Borrar y Borrar todas solo se leen. (5) Al cerrarse una
ventana hija el menú **relee su fila** (`sub`/`back` del HUD). **Comprobado técnicamente** (`tests/test_pause_save_load.py` 17, motor y menú; suite completa y `test-dev-install` ver abajo); **sin probar en el juego**: segunda apertura de
cada ventana, flechas y V mayúscula con el campo enfocado, el anuncio del guardado y Ctrl+Intro. Detalle en [guardar-cargar-0.6.2.md](docs/guardar-cargar-0.6.2.md).

## Estado: 0.6.1 experimental, menú de pausa (Escape)

Pedido del jugador (23 de octubre de 2026): el menú de pausa no anunciaba nada. Ahora Arriba/Abajo recorren la ventana entera en su orden (Continuar, Ironman, Guardar, Cargar,
multijugador, Cambiar personaje, Salir, Cuenta, Configuración, Logros, Reglas, estado de Ironman y logros, versión); lo bloqueado dice «no disponible» (Mayús+V da el motivo) y cada
fila dice su tecla («Guardar partida, tecla 1»). Las teclas del juego (1, 2, 3, 0 y Escape) siguen actuando y **anuncian lo que hacen**. Solo se anuncia: Intro no activa nada.
(1) **Bandera `pause`** en el motor: capa `pause` del registro (`AACPA1`, `aac_pa_`, apertura `IsPauseMenuShown`), fuera de las relaciones de las demás hojas; la hoja no toma
ni devuelve `aac_campaign_focus` y cede con `pause_submenu`. (2) **Evento debajo del menú**: la capa de eventos deshabilitaba Escape, 1, 2, 3 y 0 del menú de pausa con un evento
enfocado; ahora `Or(IsPauseMenuShown, …)` (caso previo, sin comprobar en vivo). (3) Se aprovechan las sondas de la rama retirada `trabajo/menu-pausa-0.3.3` (emisor vivo con el
menú abierto), no su código. **Comprobado técnicamente** (`tests/test_pause_menu_sheet.py` 12, `test_sheet_engine`, `test_main_tab_sheets`, `test_county_sheet`, `test_events`,
`test_character_sheet`, módulos de guerra y de transporte; sin suite completa); **Confirmado por el jugador y por el registro** (sesión 8253983d, 23 de octubre, tres aperturas): la segunda y la tercera apertura funcionan, el recorrido completo en ambos sentidos con los bordes, «Menú de pausa cerrado.» seguido de «Campaña.» (sin cortarse), sin `console.cpp:1245` ni errores de la hoja; el mapa no se movió con Arriba/Abajo (captura). **Sin probar**: 1, 2, 3 y 0, Cargar bloqueado, Ironman, Escape con un evento debajo. Detalle en [menu-pausa-0.6.1.md](docs/menu-pausa-0.6.1.md).

## Estado: 0.6 experimental, guerras de un personaje: Ctrl+Intro desde F1 y Ver guerra en el orden de la ventana

Pedido del jugador (22 de octubre de 2026): las guerras de un personaje salen en F1 como elementos de Diplomacia y Intro abría la ficha del otro bando, sin forma de llegar a «Ver guerra» de una guerra ajena.
(1) **Ctrl+Intro** sobre un elemento con `DiplomacyItem.HasWarScore` hace el clic nativo (`DiplomacyItem.OnClick`, el «Clic para ver» del tooltip); Intro, Mayús+Intro y Alt+V no cambian, y la fila y su Mayús+V avisan de la tecla
(sin cambios en el motor, `Rows.ctrl`). (2) **Crash** de la primera prueba (08:40, C0000005): Ver guerra se abría por primera vez sin que el jugador participara y la hoja leía `GetPlayerParticipantItem`, nulo, en cada ciclo
(volcado: lectura nula, R9 = `aac_wo_publish`); corregido con una variable guardada por `IsPlayerParticipant` y `trigger_when`. (3) **Ver guerra en el orden de la ventana** y con los tooltips del juego, contrastado con
`window_war_overview.gui` (centro, panel de cada bando, paz con los cautivos primero; comparación de fuerzas en el panel derecho; Intro sobre «Aliados» despliega la lista nativa; la línea de batalla del tooltip lee bajas y
soldados; faltaba el tooltip de desgaste). (4) Dos `Localize` (`WAR_OVERVIEW_STARTED`, `WAR_OVERVIEW_ALLIES_*`) salían vacíos desde la hoja y daban 26 errores en `error.log`; se montan con las funciones de la ventana.

**Confirmado por el jugador y por el registro** (sesiones del 22 de octubre, 09:12 y 09:29, sin crash, sin errores de la hoja ni `console.cpp:1245`): Ctrl+Intro desde la ficha de Murchad y la de Diarmait, recorrido completo de las
categorías con sus tooltips, pestañas Ctrl+1…3 y cautivos, «Guerra iniciada: hace 5 meses» y «Aliados (0)». **Al abrir la guerra se cierra la ventana del personaje** (el clic nativo la sustituye): Escape vuelve al esquema desde el que se abrió la ficha, no a F1. **Sin ver en el juego**: Ver guerra de una guerra propia con participantes y contribución
(la hoja no cambió para ellos), que la lista de aliados se despliegue (se anuncia el clic, no lo que se ve) y una guerra con aliados. **Observado, sin causa**: en la primera apertura de la sesión (09:29:37) las cuatro
pulsaciones siguientes no leyeron nada durante 4 s con el foco ya en la hoja y `modo=normal` en AACZ1; la segunda apertura respondió de inmediato (la primera apertura de la 0.4.1 se parecía). Pruebas:
`test_character_sheet`, `test_war_sheets` (24), `test_main_tab_sheets`, `test_war_choice_sheet` y módulos del motor; sin suite completa. Detalle en [guerras-diplomacia-0.6.md](docs/guerras-diplomacia-0.6.md).

## Estado: 0.5.17 experimental, nombrar personajes y protagonistas en los eventos

Petición del jugador (22 de octubre de 2026): el evento de nacimiento tiene un campo para escribir el nombre de cada hijo y botones de sugerencia que el mod ignoraba (`event_names.py`, widgets
`name_child` y `name_pope`). Ahora el recorrido es descripción → **protagonistas** (nombre, relación, opinión; `char/0…4`) → por hijo, **nombre** (Intro edita con el campo nativo y eco por
letras, Intro aplica, Escape restaura) y **sugerencias** (familiares, antepasado, fe, cultura) → opciones. Tres roles nuevos en AACE1 (`name`, `suggest`, `person`); la compañera cede todas las
teclas durante la edición y ya no absorbe Imprimir pantalla en eventos. **Confirmado por el jugador** (sesión 8a024325): protagonistas, edición, Escape, eco, sugerencias y acentos.
**Sin confirmar**: que el nombre final quede aplicado (ficha), el evento del papa, teclas del juego al escribir. `enter_text` sigue sin adaptar. Pasa la suite completa (760) y test-dev-install (38). Detalle en
[nombrar-eventos-0.5.17.md](docs/nombrar-eventos-0.5.17.md).

## Estado: 0.5.16 experimental, vecinos por tierra y por mar, con soldados y guerra

Pedido del jugador (22 de octubre de 2026) sobre Ctrl+Mayús+G en F1 (`neighbors_sheet.py`): los gobernantes con vasallos y sin ellos van en la misma sección, primero los que
tienen vasallos; solo los que limitan **por mar** pasan a la segunda sección («Vecinos por tierra» / «Vecinos por mar», `by_land`/`by_sea`; el propio señor del vasallo, por tierra); y cada
gobernante dice «soldados N» (`GetMilitaryStrengthText`, la «Fuerza militar» de F1) y «en guerra» tras su nombre y rumbo: «Earl Diarmait mac Donnchad de Leinster, este. soldados N, en guerra.».
Los condados propios no lo dicen. Entrada nueva `AAC_NB_np` (cómo toca el soberano la ficha: `senor`/`tierra`/`mar`) que decide la sección al abrir; el orden de cada sección se calcula al abrir con listas
enlazadas por clase (`nxt_`/`prv_`) y las `nx_`/`pv_` de cada sección; el mensaje AACNB1 pasa a 13 campos. **Comprobado técnicamente** (`tests/test_neighbors_sheet.py`, suite completa);
**pendiente del jugador**: probarlo en el juego (secciones, soldados contra la ficha, `error.log` y tiempo de apertura). Detalle en
[vecinos-tierra-mar-0.5.16.md](docs/vecinos-tierra-mar-0.5.16.md).

## Estado: 0.5.15 experimental, transporte de campaña más rápido

El jugador pidió más fluidez. La compañera no frena (0,3 ms por sondeo, 0,05 ms por mensaje); el retraso de 46 a 515 ms (sesión c8ccdfbc) se
iba antes de llegar a `debug.log`. Cambios: (1) `campaign_emitter` emite en cuanto hay mensaje si han pasado al menos 0,2 s desde el anterior
(reloj libre de 0,05 s, `aac_console_age`/`ready`/`quiet`), en vez de esperar a un pulso fijo de 0,2 s; (2) el relleno de 8 KB (`CONSOLE_PAD`)
lo añade solo el emisor: los productores de campaña ya no lo concatenan en cada latido (`Select_CString` no cortocircuita); (3) el reenvío
sale tras 0,5 s de silencio y no ocupa el turno de la pulsación siguiente; (4) `reader.jsonl` lleva `perf`, `input_perf` y `log_chunk`, y
`tools/latency_report.py` da la latencia del juego, de la compañera y total. El menú no cambia. OneDrive no se toca (decisión del jugador).
**Comprobado técnicamente** (módulos afectados; suite completa no ejecutada por petición del jugador); **pendiente del jugador**: una sesión
normal, `latency_report.py` y buscar `console.cpp:1245`. Sesión c3a2fd22: mediana del juego 260 ms, compañera 1 ms, 0 rechazos y sin errores de GUI; la sonda de ventanas AACZ1 (26 de 58 mensajes) salía antes que F1 en cada pulsación y la retrasaba 0,2 s. Corregido: `QUIET_OUTBOXES` la deja para tras 0,5 s de silencio; **confirmado por el registro** en la sesión 42901441: mediana 179 ms, 0 rechazos, sin errores de GUI. Queda un tramo de F1 a 320–385 ms que se va en la propia ficha, antes del buzón. Siguiente experimento: `CONSOLE_PAD` de 4.096. Detalle en
[rendimiento-transporte-0.5.15.md](docs/rendimiento-transporte-0.5.15.md).

## Estado: 0.5.14 experimental, vista detallada de Diplomacia en F1 (Alt+D)

El jugador pidió la vista detallada de Diplomacia (los aliados con sus detalles sin pasar el ratón por las banderas), fiel visualmente para poder retransmitir. **Alt+D** en F1
reproduce el botón nativo «Diplomacia» con sus dos clics (`SetMapMode` y `ToggleExpandedDiplomacy`) y anuncia abrir o cerrar (`CharacterSheet.diplomacy_key`); sin elementos dice
el motivo. Alt+D es nativo de `domicile`, `faith_details`, `holy_site_inventory` y `mass_directives`, ninguno en `window_character.gui`; solo `hud_camp_button` (nómadas y
aventureros) cede con `enabled` desde `adapt_hud`. **Comprobado técnicamente** (dos pruebas nuevas); **pendiente del jugador**: abrir la vista y revisar `reader.jsonl` y
`error.log`. Detalle en [diplomacia-detallada-0.5.14.md](docs/diplomacia-detallada-0.5.14.md).

## Estado: 0.5.13 experimental, la ficha F1 completa su información y sus tooltips

El jugador comparó la ventana del personaje con F1 (capturas del 20 de octubre de 2026) y pidió lo que faltaba. Todo en `tools/character_sheet.py`
(más `Rows.person_when` en `sheet_engine.py`). Detalle y tabla en [ficha-tooltips-0.5.13.md](docs/ficha-tooltips-0.5.13.md).

- **Diplomacia**: Mayús+V sobre un aliado da su nombre y edad, título, fuerza militar, relación, opiniones, fe, cultura y casa; Intro abre su ficha
  (Mayús+Intro, su menú). Las filas sin personaje (lucha, confederación) no abren nada (`person_when`). `GetInfo` repetía la fila y se quitó.
- **Elementos nuevos**: Estrés (Identidad, solo el jugador), Idiomas (con más de uno), Encontrar cónyuge (Personas clave; Intro abre
  `marry_off_interaction`), Tipo de heredero jugable y del título (Señorío y recursos).
- **Mayús+V nuevo**: Legitimidad, Cultura, Fe (rito, cabeza, descripción), Gobierno, título del señorío (tooltip del escudo) y filas de Títulos
  (`Title.GetCOADefaultTooltip`). Intro sobre el título del señorío o una fila de título abre su ventana, que **no tiene hoja** y queda muda:
  se avisa «Su ventana aún no tiene lectura; Escape la cierra».
- **Opinión desglosada**: en personas clave, filas de familia, relaciones, cortesanos, súbditos y aliados, Mayús+V añade las causas de la opinión
  (`GetOpinionHeadingText` + `GetOpinionBreakdownText`); en señor, soberano y anfitrión, la del personaje hacia ellos. El señor y el anfitrión
  añaden el efecto del temor y el cónyuge el tipo de matrimonio.
- **Errores aprendidos**: `GetPlayer.GetOpinionOf(Character)` falla, el argumento debe ser `Character.Self`; `PERSONS` sobrescribía el detalle de
  los elementos sin persona con `None.GetRelationToStringExtended` (un error único al cargar, corregido); el «Rito» es el nombre de esta versión
  para la fe (`Rite.GetFaith` es la fe madre) y sus funciones solo están en la GUI/localización, no en el volcado de `data_types`.

**Confirmado por el registro** (sesiones 1860e5f7, 76ec6ca3, 447d4d34, f11e4925, 30ab5222 y 44af757e, sin errores de script ni `console.cpp:1245`):
aliados, estrés, cultura, legitimidad, Encontrar cónyuge, opinión desglosada, tipo de heredero, fe, título del señorío, fila de título y el
aviso de la ventana muda. **Sin comprobar en vivo**: idiomas, tipo de matrimonio, efecto del temor del señor (no se mostraba), detalle de
Gobierno. **Pendiente**: hoja propia para la ventana del título, divergencia del rito, variante «realm» de la sucesión, orientación sexual y
casos puntuales (jefe religioso, organización, arrendamiento teocrático, corte real, diarquía, radiancia).

## Estado: 0.5.12 experimental, candidatos de matrimonio en tres filas

Cada candidato de la lista de matrimonio se lee ahora en tres filas siempre desplegadas (`NestedRows`): nombre, edad, relación, salud y
opinión; habilidades y rasgos; fe, cultura, casa y «alianza posible», con los aliados (nombre, fuerza militar, relación y opinión)
en Mayús+V. Se corrige además la «Fuerza militar: 0»: la cifra de la ventana es la del aliado, no la del candidato. Intro elige y Alt+V
abre la ficha desde cualquier línea. `list_text.py` recorre las listas (rasgos y aliados) solo para el candidato enfocado.
Detalle y pendientes en [matrimonio-candidatos-0.5.12.md](docs/matrimonio-candidatos-0.5.12.md). **Confirmado por el registro** (sesión 7aabd3ea): filas, rasgos y aliados con la fuerza de la pantalla, sin errores de script. Corregidos
sin repetir la prueba: salud corta (umbrales del juego sobre `GetHealth`) y relación entre casas (sin `Localize`). **Pendiente**: repetir.

## Estado: 0.5.11 experimental, concertar matrimonio completo

La hoja de concertar matrimonio (`marriage_sheet.py`) leía solo parte de la ventana. Con la pareja elegida añade, en el orden de la
ventana: remitente y receptor con su opinión, opinión de cada cónyuge, prestigio de cada lado, la casa de los hijos, la descendencia
y la consanguinidad como filas propias (antes en Mayús+V), rasgos congénitos, alianzas con su fuerza militar, «sin alianzas» y el
cambio de relación entre casas. `prestige` pasa a `interaction_parts.py`. Detalle y tabla en
[matrimonio-0.5.11.md](docs/matrimonio-0.5.11.md). **Comprobado técnicamente** (`MarriageTests`, `test_proposals_memories`);
**pendiente del jugador**: abrir la ventana, elegir pareja y revisar `reader.jsonl` y `error.log` (textos de rasgos y de relación entre casas).

## Estado: 0.5.10.1 experimental, corrección del crash al abrir la mansión

El crash al abrir Residencia (0.5.10: run a6ee61cf, 22:12; primer intento de 0.5.10.1: 22:28, ambos C0000005 sin ningún AACDM1) tenía una causa más profunda que la primera corrección. Un widget oculto **ejecuta igualmente su ciclo al crearse** (`trigger_on_create`, ver CLAUDE.md): los lectores de `domicile_guard.ScopedSheet` colgaban de contenedores con `visible`, pero su primer ciclo consultaba `GetSelectedBuildingSlot`, el árbol y la vista previa antes de que existieran. `guarded()` sustituye ahora `trigger_on_create` por `trigger_when = "[<primer predicado>]"` (solo variables de la GUI; `_show` reanuda el ciclo). Prueba estática `test_no_cycle_with_selection_queries_starts_on_creation` (falla sin el cambio).

**Confirmado por el jugador y por el registro** (sesión ae2ee9df): la mansión abre y se recorre sin crash, sin errores de GUI ni `console.cpp:1245`. Del mismo registro salieron dos fallos de lectura, corregidos y comprobados en la sesión 9f0f853f: (1) `go()` no actualizaba `cat_label`; `DomicileSheet.g('cat_label')` se deriva ahora de la categoría vigente; (2) abrir/cerrar el resumen y volver del panel a la escena duplicaban el anuncio porque el salto por cambio de modo repetía lo que `go()` ya había fijado: `Sheet.jump_unless` (nuevo en el motor, vacío por defecto) lo suprime en modos `scene`/`overview`. La supresión para volver del panel a la escena (doble «Edificios de la mansión…» al pulsar Escape en la sesión 9f0f853f) se comprueba solo con prueba estática; falta confirmarla con el lector. Suite completa: 736 pruebas, 731 aprobadas a la primera; las 5 restantes eran expectativas obsoletas por la hoja de mansión (versión 0.5.9 y orden de hojas), actualizadas y aprobadas por separado. `test-dev-install.ps1`: 37 pruebas de instalación aprobadas. Ver `docs/correccion-mansion-0.5.10.1.md`.

## Estado: 0.5.10 experimental, mansión japonesa

El jugador pide implementar la vista de mansión respetando el orden visual; Mayús+V es el único atajo de tooltips, Mayús+Intro queda libre, Escape y Retroceso vuelven. `domicile_sheet.py` (AACDM1) con `domicile_common.py` y `domicile_detail.py`: cabecera, pestaña, controles, escena, resumen, selección de edificio, casillas internas, nodos de mejora, efectos, desgloses y acciones nativas. Ctrl+Intro construye/mejora; Demoler/Cancelar abren la confirmación. Registrada antes de Casa; reutiliza el inventario reversible existente de la capa de eventos (no duplicar window_domicile.gui). Pruebas específicas: 10 mansión y 18 casas aprobadas; **no ejecutar la suite completa: el jugador la ha excluido para este trabajo**. Pendiente toda validación viva de la nueva hoja con teclado/lector y contraste del orden con varios edificios. Las ventanas de renombrado/traslado, gabinete de curiosidades y las secciones de otros domicilios no se declaran accesibles. Árbol leído como nodos del modelo, sin reconstruir sus conexiones. Documentación: `docs/mansion-0.5.10.md`.

## Estado: 0.5.9 experimental, vistas de Pistas y candidatos de matrimonio

Transferir vasallo (`transfer_vassal_sheet.py`, AACTV1), elecciones (`title_election_sheet.py`, AACTE1) y pacto de vasallaje
(`vassal_contract_sheet.py`, AACVC1) reutilizan el motor de hojas. Transferencia usa TransferVassalWindow.Send;
elecciones usa Title.OnPlayerNominatesSuccessor, y el pacto ModifySubjectContractInteractionWindow.Send, siempre
con las condiciones del juego. Pacto: obligaciones/derechos en el orden de la columna izquierda y resultado a la derecha;
Mayús+V da GetObligationLevelTooltipFor y los desgloses. Inventario del instalador admite actualizar desde 0.5.8.

Correcciones probadas de elecciones: nombres/puntos GetScore son uint32 (UIntToString); una fila breve por personaje
como corte y habilidades en Mayús+V. El jugador detectó la tercera sección muda: ahora tiene cabecera fija y el filtro
se enlaza en el padre de sus opciones. CharacterListFilterOption.OnClick e IsSelected son los contratos correctos;
GetCurrentFilterIndex es CVector2i y SetCurrentFilterFromIndex es un evento de desplegable sin argumentos: no usarlo con índice.
La pieza compartida character_list_controls permite ordenar por habilidades, invertir, seleccionar filtros y Predeterminados.
El desplegable general Relevancia sigue pendiente; no se inventa su callback. RowAction.lazy protege objetos opcionales.

Matrimonio: participantes, Matrilineal, Gran boda, indicación, ordenación por cinco habilidades, candidatos breves y contador;
Página abajo abre Fe, Cultura, Alianza militar y Predeterminados. El jugador confirma ordenación, filtros y restablecimiento.
Mientras IsBuildingList no se puede elegir una fila vieja. Intro selecciona y Ctrl+Intro envía. Alt+V sobre candidato abre
la ficha completa con Rows.inspect sin seleccionar; el receptor de repetición cede. SheetSpec.character_inspection deja
que F1 tome el foco manteniendo matrimonio abierto, su identidad y cursor. El botón Cerrar de matrimonio cede Escape;
_hide de F1 limpia aac_mg_inspecting y devuelve el foco a la misma fila. El ciclo de matrimonio también limpia esa marca.

Validación viva, sesión b5cb4805-c91a-4148-9154-74e5791c8e49: Alt+V abre Uta (índice 2) y Stella Carrick (6);
Escape regresa a esos índices. Después Intro selecciona Stella y Ctrl+Intro publica el envío de propuesta. Se revisó el
registro y se conservan muestras en docs/evidencia/matrimonio-0.5.9-validacion-jugador.json. Instalado y arrancado con
dev_install.bat/start.bat; GUI de matrimonio y personaje iguales al payload, reader.stderr vacío. El jugador autoriza ahora
la suite completa y el commit (sustituye su instrucción anterior de no ejecutarla). Cierre: **718 pruebas Python y 61
PowerShell aprobadas** (37 instalación, 11 arranque, 6 registros, 7 rutas Steam). Primera pasada Python: 717/718;
se actualizó la expectativa del registro para las tres vistas nuevas y la pasada completa final pasó (581,622 s).
Se corrigió además el proceso simulado de test-dev-logs con HandleCount=1. No se alteró el código probado por el jugador.

Incidencias separadas observadas en esa sesión: dos rechazos AACE1 al leer una carta con TOOLTIP:GLOSSARY,DOUGHTY_GLOSS;
avisos CourtWindow/COURT_WINDOW_NO_COURTIERS en otra vista; errores nativos de escenas de corte/culturas y red. No se declaran
resueltos ni se afirma ausencia general de bugs. Transferencia/pacto: comentario favorable del jugador y pruebas específicas,
sin evidencia de cada envío. Elecciones: nombres, puntos y Mayús+V acreditados; nominación/obligar voto no confirmados en vivo.
Documentación de diseño e historia: docs/vistas-pistas-0.5.9.md y docs/matrimonio-filtros-0.5.9.md.

## Estado: 0.5.8 experimental, casa y dinastía (fase 2: legados, aspiración e historia de relaciones)

Pedido del jugador (17 de octubre de 2026): continuar la fase 2. Tres hojas nuevas que se abren con Intro desde la hoja de casa y dinastía: `legacy_sheet.py`
(AACLG1, legados como lista de dos niveles con sus perks; Intro sobre un perk llama a `DynastyView.SelectPerk`), `house_aspiration_sheet.py` (AACHA1, elegir
aspiración y nivel con Intro; cambiar o mejorar con Ctrl+Intro y el motivo si no es posible) y `house_relation_history_sheet.py` (AACHR1, solo lectura, apertura por latido).
Motor: `Rows.context` admite varios datacontext. `build_mod.py` busca CK3 también en `D:\SteamLibrary` (el juego se movió de biblioteca). Instalador: aspiración e historia
entran en el inventario gestionado. **Confirmado en el registro del jugador** (casas Kimiko, Godwin, Yngling, Normandie y Clare): los legados se leen y se recorren con
Mayús+V (activan solo `IsLeftWindowOpen`, sin cambio de modo); las relaciones de casa y su historia se leen (Godwin: Dunkeld y Yngling). Fallo encontrado y corregido: la
fila de relaciones quedaba muda porque `HouseRelation.GetLatestChangeDescription` falla en el juego (diagnóstico con una fila por expresión); el último cambio se lee en la
historia. **Sin probar:** la aspiración de casa (ninguna casa probada la tiene; mandala y administrativo), desbloquear un perk con su confirmación y abrir la ficha del jefe,
heredero o dinasta. Suite completa y pruebas de instalación aprobadas. Queda para la 0.5.9: árbol dinástico, personalización, casa confederada, domicilio, orden de casas y
filtros de miembros. Detalles en docs/casa-dinastia-0.5.8.md.

## Estado: 0.5.7 experimental, casa y dinastía accesibles (fase 1)

Pedido del jugador (17 de octubre de 2026): hacer accesible la vista de casa y dinastía; Intro sobre «Casa» en F1 abre la ventana. Nueva hoja
`house_sheet.py` (AACHO1, `aac_ho_`, foco `house`, capa de diálogos sobre F1) con cinco categorías (Casa, Dinastía, Casas de la dinastía, Unidad de la
casa —solo gobiernos de clan— y Relaciones de casa), lectura directa de los modelos de `DynastyHouseView` sin cambiar la pestaña nativa, y la lista de
miembros (`house_members_sheet.py`, AACHM1, `aac_hm_`). F1 gana la fila «Dinastía», Intro sobre «Casa» o «Dinastía» llama a
`DefaultOnHouseCoatOfArmsClick` y la fila de casa dice «cabeza de la dinastía» y «no es miembro legítimo». Motor: `Scalar.person_then`. Instalador:
la lista de miembros entra en el inventario gestionado (la ventana de casa ya estaba en el de eventos); se corrigió además la prueba de instalación
«ejércitos automáticos», que ya fallaba desde 0.5.1. **Confirmado en el registro del jugador** (sesiones 89f4b260 y 305dd203, 17 de octubre de 2026):
la hoja se abre desde F1, Casa, Dinastía, Casas y Relaciones se leen con Mayús+V, «Miembros vivos» abre la lista y Escape cierra; la sonda AACZ1 dio L1 en la
casa y C1+L1 en los miembros, sin cambio de modo (se retiró `gui_mode`); sin `console.cpp:1245`. Tras la primera prueba se quitaron dos `Localize` con contexto
(errores de datos en `error.log`) y «Av Pág» pasó a «Página abajo» en la fila de casas. Suite completa (691) y `test-dev-install.ps1` aprobados.
**Sin probar:** abrir la ficha del jefe, heredero o dinasta, cambiar de casa con varias, una casa ajena (relación con tu casa), Unidad de la casa y filtros
de miembros. Fase 2: aspiración, legados, árbol, historia de relaciones, personalización. Detalles en docs/casa-dinastia-0.5.7.md. La versión del
generador pasa a `0.5.7-experimental`.

## Estado: 0.5.6 experimental, aviso de pestañas del Consejo y puesto vacío con nombre

Pedido del jugador (16 de octubre de 2026): con un señor, el consejo del señor (Ctrl+2) no se leía y un puesto sin nadie ni tarea (cónyuge)
decía solo «: sin nombrar». La etiqueta de «Tu consejo» avisa ahora de Ctrl+2 (y Ctrl+3 con señor principal); el nombre vacío se sustituye
por el del juego; la traza de teclado registra Ctrl+1…4 (`ctrl_1…ctrl_4`) para saber si el cambio de pestaña llega. **Confirmado en el registro del jugador** (sesión 2b0c4830, 16 de octubre de 2026): Ctrl+1/Ctrl+2 cambian de pestaña y el consejo del señor se lee; sin errores nuevos (docs/consejo-pestanas-0.5.6.md).

## Estado: 0.5.5 experimental, información de los consejeros en F4

Pedido del jugador (16 de octubre de 2026): F4 no leía lo que la tarjeta del consejero muestra con iconos y cifras. Ahora la fila de cada
puesto añade la opinión del consejero, el parentesco (iconos de dinastía y sangre), la aprobación del obispo y «con tierras»; el puesto
desplegado gana los hijos de solo lectura Opinión, Parentesco, Aprobación del obispo y Habilidad (desglose en Mayús+V). El bonus de habilidad por tarea se probó y **dejó mudas las filas de tarea** (run 9eed0e4e: ninguna tarea se leía); se retiró. **Confirmado en el registro del jugador** (sesiones 90592b7a, 4d765205 y 4fefe219, 16 de octubre de 2026): filas, hijos y desgloses de Mayús+V (opinión, habilidad, aprobación del obispo) se leen, sin errores nuevos en `error.log` ni `console.cpp:1245`; pendientes las pestañas del consejo del señor (docs/consejo-informacion-0.5.5.md).
Los demás iconos de estado del retrato siguen sin leerse.

## Estado: 0.5.4 experimental, tareas de condado del consejo sin mapa (F4)

Pedido del jugador (16 de octubre de 2026): usar el condado enfocado con Alt+X como objetivo de las tareas que el juego pide elegir en el
mapa. En F4 (tu consejo) Intro sobre una tarea de condado (`IsCountyTask`) llama a `GetPlayer.StartCouncilTaskIn(clave, capital del
condado del foco)`, la misma llamada del botón nativo de inventar derechos; la fila dice el condado y si no es posible, con el motivo en
Mayús+V. La clave se deduce comparando `GetName` con `Localize` (8 tareas; kurultái y tareas de corte siguen «en el mapa»). Comprobado
con las pruebas y **confirmado en el registro y en capturas del jugador** para Inventar derechos (sesión del 16 de octubre de 2026); falta probar
las demás tareas y el motivo en Mayús+V (docs/tareas-condado-0.5.4.md).

## Estado: 0.5.3 experimental, foco de provincia (cámara, Alt+X persistente e Inicio)

Pedido del jugador (16 de octubre de 2026): Ctrl+Mayús+1…0 dos veces ahora también mueve la cámara (`Province.PanCameraTo`, sin anuncio);
Alt+X y las vecinas parten de un foco (`aac_province_focus`) que sobrevive a Escape; **Inicio** lleva la cámara a la capital, lo anuncia
y vuelve el foco a ella sin cerrar la vista (cede `go_to_capital`). **Confirmado en el registro de una sesión del jugador**
(`reader.jsonl` de 10:20–10:30 UTC, sesión 405ccaad, y capturas de pantalla): cámara centrada al seleccionar desde la campaña y con la vista
abierta, Alt+X tras Escape y tras Inicio dicen el foco esperado, Inicio no cierra la vista; sin `console.cpp:1245` ni errores nuevos.
Una casilla se desarma si se suelta Ctrl+Mayús entre pulsaciones y no se anuncia (pendiente de decidir un aviso). Detalles en
docs/foco-provincia-0.5.3.md. La versión del generador pasa a `0.5.3-experimental`.

## Estado: 0.5.2 experimental, vista de condado (fases 1 y 2)

**Fase 2** (pedido del 16 de octubre de 2026): acciones con Intro/Ctrl+Intro y tooltips. `county_building_sheet.py` (AACCB1, `aac_cb_`,
`holding_tracks_view`: lista de edificios y vista de niveles con costes, desgloses, construir, mejorar, cancelar, reemplazar),
`holding_type_sheet.py` (AACHY1, `aac_hy_`, tipo de una posesión nueva, con latido) y acciones en `county_sheet.py` (abrir casillas,
capitales, fijar, arriendo, arrasar, cancelar posesión, facción). `county_view.py` adapta el archivo entero de una vez y
`breakdown_parts.py` reúne los desgloses. Comprobado con pruebas de los módulos afectados (no la suite completa);
**pendiente de instalar y probar** con lector (docs/vista-condado-0.5.2.md, «Fase 2»).

## Estado: 0.5.2 experimental, vista de condado (fase 1, solo lectura)

Run 8e5c05d3 (probada por el jugador): categorías, Izquierda/Derecha, edificios y tooltips funcionan; el segundo Alt+X no abría la
vista (el botón no llevaba el cambio) y se corrigió. Revisión del mismo día: Estadísticas y Modificadores en una categoría, desgloses
(`ValueBreakdown`) que se despliegan con Intro, tooltips de todo lo que decía «Sin información adicional», baronías sin posesión,
posesión fijada, capitales y «se puede mejorar». Ver docs/vista-condado-0.5.2.md («Revisión tras la prueba»); pendiente de probar.

Pedido del jugador (16 de octubre de 2026): hacer accesible la vista de condado con todos sus elementos. `county_sheet.py`
(AACCO1, `aac_co_`, foco `county`, capa `maintab` antes de F2…F8 y bajo F1): seis categorías (Resumen, Estadísticas,
Modificadores, Baronías, Posesión seleccionada, Edificios); Izquierda/Derecha cambian de baronía (`GUICountyHolding.OnClick`
de la vecina marcada, `aac_co_sel`); Alt+X dos veces abre la vista de la capital; las puertas de Alt+X y Ctrl+Mayús+1…0
aceptan el foco `county` y el anuncio AACP1 de vista nueva se calla con la hoja abierta. Motor: `Rows.variants` (un
productor por estado de la fila; las casillas sin edificio no leen su nombre). Fase 2 pendiente: acciones (construir,
mejorar, posesión, capital, arrendamiento). docs/vista-condado-0.5.2.md. Comprobado técnicamente;
**pendiente de instalar y probar** (incógnitas: si `OnClick` cambia la baronía sin repetir `_hide`/`_show`, la clase de
ventana de la vista y los desgloses de control y opinión).

## Estado: 0.5.1 experimental, F1 con «Modificadores y muertes», lista de muertes y CK3 1.20.1.1

Pedido del jugador (16 de octubre de 2026): F1 tiene una categoría nueva, segunda tras Identidad
(Rasgos pasa a tercera), con los modificadores temporales del cuadro de la cabecera
(`GetTimedModifiers`) y «Muertes: N». Run a2fd7666: Intro abría la lista sin que nada la leyera; ahora es la hoja
`kill_list_sheet.py` (AACKL1, `aac_kl_`).
docs/f1-modificadores-muertes-0.5.1.md. Contratos migrados a CK3 1.20.1.1 (docs/compatibilidad-1.20.1.1.md). Run 76855c86: la lista de muertes
lee y Intro sobre un personaje abre su ficha y cierra la lista; sin errores. Pruebas afectadas aprobadas. Pruebas de F1 aprobadas; **pendiente de instalar y probar**.

## Estado: 0.5 experimental, ejércitos automáticos (F3)

**Ejércitos automáticos** (docs/ejercitos-automaticos-0.5.md): F3 tiene «Ejércitos automáticos» (Intro
activa o desactiva, `GetToggleCompanionAICommand`) y «Ajustes» (Intro abre la ventana nativa), que es
la hoja `army_automation_sheet.py` (AACAU1, `aac_au_`): comandantes, asaltos, trueque y contratar
tropas con Ctrl+Intro, Restablecer y Aplicar. Para poder hacer guerras mientras no hay control manual.
Comprobado técnicamente (pruebas y auditoría de teclas nativas); **pendiente de instalar y probar**.

## Estado: 0.4.4 experimental, acantonamiento por teclado y vista de ejército (F3) terminada

**F3 terminada** (decisión del jugador del 15 de octubre de 2026, run 924181a9 sin errores;
commit 62ec82c): resumen, pestañas, regimiento con acantonamiento, caballeros, crear
regimiento, levas y detalle de mercenarios con coste, contrato y Prorrogar. Sin hacer: puntos
de reunión y automatización. Ver docs/ejercito-f3-0.4.4.md.

Run fc08a29a: acantonar y sustituir funcionan (Mangoneles en Lunden con la confirmación «Sustituir»
aceptada; Huscarles en Winchester); F3 dice «Acantonado en …». Pedido del jugador: «N de M» al
final de cada baronía (hecho) y seguir con F3. **Vista del regimiento** como hoja
(`regiment_sheet.py`, AACRG1, `aac_rg_`, capa maintab antes de F3, _show/_hide): soldados y
tamaño, «Acantonado en … Intro: elegir dónde acantonarlo. Ctrl+Intro: quitar el
acantonamiento», aumentar y reducir el tamaño y destruir con Ctrl+Intro (motivo del juego si no
se puede), coste. El aviso «maa» de la sonda queda mudo salvo para comprobar un clic. **F3**:
Intro activa o desactiva el refuerzo mensual; «Reclutar hombres de armas» y «Disolver todos»
con Ctrl+Intro; Ctrl+Intro sobre una compañía, orden o gobernante contratable la contrata
(`HiredTroopItem.Hire` con `CanBeHired`). Pendiente: crear regimiento (vista de tipos),
caballeros, levas, detalle de mercenarios, puntos de reunión, opciones de automatización.
Run 4e372a52/47cc7f42: el refuerzo mensual anunciaba el estado anterior; ahora dice el nuevo
(confirmado). **Caballeros** como hoja (`knights_sheet.py`, AACKN1, `aac_kn_`, Intro sobre
«Caballeros» en F3): cabecera con el número y el máximo; cada caballero con relación, proeza y
permiso marcado; Intro abre su ficha; Ctrl+Intro pasa al permiso siguiente (Permitir → Obligar →
Prohibir; a un aclamado no se le puede prohibir) o recluta a un invitado. Pendientes: galardones
y panel de permisos. 637 pruebas aprobadas; pendiente de instalar y probar.
Run cf37e8ca: **caballeros confirmados** (lista, ficha con Intro, Ctrl+Intro Obligar → Prohibir →
Permitir); el invitado repetía «invitado» y ahora dice «Ctrl+Intro: Reclutar». **Crear regimiento**
(`maa_type_sheet.py`, AACMT1, `aac_mt_`): elemento «Crear regimiento de hombres de armas» al final
de los hombres de armas de F3 (Intro, `MilitaryItem.OnClick`); tipos con coste y aviso del juego,
Intro elige, «Crear regimiento: tipo, coste: Ctrl+Intro». Inventario: paso nuevo
`$script:MaaTypeFiles` (`window_menatarms_type_view.gui`) tras la sonda. 639 pruebas y 31 de
instalación aprobadas; pendiente de instalar y probar.
Run 14c53c5e: **CK3 se cerró dos veces al abrir la vista de tipos** (informes de cierre a las 06:10:45
y 06:12:46). Causa probable: la hoja evaluaba desde el principio `MenAtArmsTypeView.CanCreate`,
`GetCostString` y `GetCreateTooltip`, que la ventana nativa solo usa con un tipo elegido; sin
selección apuntan a un tipo nulo (como el detalle de decisión en 0.3.5). Rehecha solo con funciones
de cada fila: Intro elige, Ctrl+Intro elige y crea en el mismo clic (`OnClick` y `Create`), con el
aviso del juego si no se puede. Prueba que impide volver a usar esas funciones. 640 pruebas
aprobadas; pendiente de instalar y probar.
Run del 15 de octubre (crear regimiento): **creado sin cierres** (oro de 396 a 311). Pedido del
jugador: Mayús+V con las estadísticas y tooltips donde falten. `maa_stats.py`: Tipo, Daño, Dureza,
Persecución, Pantalla, Asedio, contrarresta, tamaño inicial, mantenimiento y descripción
(`MenAtArmsType.GetStat`, como la vista nativa) en cada tipo, en el regimiento y en los
regimientos contratables; la lista de acantonamiento usa los nombres del juego (dureza, pantalla).
Caballeros: Mayús+V con el tooltip del permiso marcado (`SelectLocalization`, como la ventana
nativa). **Levas** (`levy_sheet.py`, AACLV1; Intro sobre «Levas» en F3) y **detalle de tropas
contratables** (`hired_troop_sheet.py`, AACHT1; Intro sobre una compañía, orden o gobernante en
F3): líder, contratar, reclutar la compañía, devolver o reclamar tropas administrativas,
regimientos. Corregido: los gobernantes contratables se contratan con su interacción
(`hire_laamp_mercenaries_interaction`), no con `Hire`. Inventario: paso `$script:LevyFiles`
(`window_levy.gui`, `window_hired_troops_detail.gui`). 642 pruebas y 32 de instalación aprobadas;
pendiente de instalar y probar.
Run 88c65d4c (revisión del registro): detalle de mercenarios, F3 y crear regimiento sin cierres ni
`console.cpp:1245`. Corregido: **Intro sobre una orden militar** usaba `ToggleHolyOrderDetailView`,
que el juego no encuentra (error.log); la fila nativa de una orden no tiene detalle y su único clic
abre el título, como hace ahora Intro. **Tras Mayús+V, Intro que abre otra vista** (regimiento,
levas, caballeros, crear regimiento, detalle de mercenarios) dejaba la marca del detalle y al
volver F3 decía «Sin información adicional.»; las acciones sin relectura la borran e igualan la
firma (`Sheet.signature`). Mayús+V de un tipo repetía «Tamaño inicial: Tamaño regimiento» y
«Mantenimiento: Mantenimiento sin reclutar». Añadido lo que faltaba: coste en las filas de
compañías (`GetCostDesc`) y órdenes (`GetCostDescForPlayer`), «quedan …» con la compañía
contratada; en el detalle, cultura y capital de la compañía, gobernante y ubicación, ejército
administrativo, «181 de oro por un contrato de 3 años» (con «Contratadas por ti, quedan …») y
**Prorrogar** con Ctrl+Intro (`HiredTroopItem.Extend`, `CanBeExtended`). «LosHijos de
Qutalmish» es el texto del propio juego. 643 pruebas y 32 de instalación aprobadas; pendiente de instalar y probar.

Run d56f145d: **acantonar funciona** (Huscarles en Lunden y luego Winchester, Mangoneles en
Carisbrooke; un clic, resultado anunciado). Vista definitiva: Arriba/Abajo e Intro en el modo de
acantonar, castillos y posesiones no cedidas primero, Intro nativo de las hojas bloqueado durante
el modo (`STATION_PROBE_MODE` en `native_guard`/`ceded_guard`). 633 pruebas aprobadas;
pendiente de instalar y probar. Ver docs/sonda-acantonamiento-0.4.4.md.


Investigación del 15 de octubre de 2026: acantonar hombres de armas termina con un clic en
una provincia del mapa (`MenAtArmsView.OpenOriginProvinceSelect` abre el modo); ninguna
función de la interfaz ni efecto de script elige la provincia, y mover ejércitos tiene el
mismo bloqueo (`UnitOrders` solo trae «Detener»; `set_army_location` teletransporta).
Decisiones del jugador: **excepción a la regla del ratón** (clic sintético solo como
sustituto del clic de mapa, dirigido y verificado por datos del juego; ver «Objetivo y
autoridad»), sonda en dos fases antes de la vista definitiva (lista de baronías con
Arriba/Abajo e Intro que acantona), F3 con «Reclutar ejércitos» en **Ctrl+Intro**, teclas
nativas del ejército anunciadas con `NativeKey` (para la ventana del ejército, aún sin
hacer) y el acantonamiento antes que el resto. **Sonda** (`station_probe.py`, AACSP1,
`aac_sp_`; compañera `station_model.py`): Intro sobre un regimiento de F3 abre su vista,
Ctrl+Mayús+S entra en el modo, Ctrl+Mayús+Arriba/Abajo recorren las baronías del dominio
(localización personalizable `ordered_held_title`, bonificaciones con
`MenAtArmsType.GetProvinceStat`), **fase 1** Ctrl+Mayús+E (`DefaultOnCoatOfArmsClick`; y
la barra lateral; retirada tras el run f6cb41d3) y **fase 2** Ctrl+Mayús+Intro: `Province.PanCameraTo` y la compañera
lleva el puntero al centro (`PostMessage` y, si no, cursor real) y solo hace clic si el
icono de acantonamiento del mapa (`map_icon_layer.gui`) confirma la provincia. El modo
cuenta en `MODE_WINDOWS` por si sale del modo normal. Inventario: `$script:StationFiles`
(`window_menatarms.gui`, `map_icon_layer.gui`, `station_model.py`). Comprobado
técnicamente; **pendiente de instalar y de prueba física**. Ver
docs/sonda-acantonamiento-0.4.4.md.
Run f6cb41d3: el modo **sale del modo normal** de la interfaz (normal0, C1; `MODE_WINDOWS` evitó
que el mod quedara mudo) y cierra la vista del regimiento; la lista dice las diez baronías sin
repetir con sus bonificaciones. **Fase 1 descartada**: el clic del escudo abre la ventana del
condado y cancela el modo; la barra lateral no existe en el modo (oculta el HUD). **Fase 2 sin
verificar**: el cursor del jugador estaba en la esquina (0,0) y el juego desplaza el mapa por el
borde (`screen_edge_scroll_mode_free`): la cámara se iba al Atlántico (capturas del jugador). La
compañera aparca ahora el puntero en el centro mientras dura el modo y lo devuelve al salir
(mensaje «end» del vigilante), busca en el centro y en dos anillos y solo hace clic con el
icono confirmado; se retiran Ctrl+Mayús+E y los mensajes de ventana; el motivo del juego se
limpia de códigos de formato y las peticiones pendientes se descartan al salir del modo.
Pendiente de reinstalar y probar.
Run 08f148ef: el puntero aparcado funciona y **`PanCameraTo` más el clic en el centro acantonan**
(Huscarles en Carisbrooke, Mangoneles en Lunden; captura del jugador). Pero el icono de
acantonamiento aparece a la vez en todas las posesiones válidas: la «verificación» era casual y
un clic fuera del centro (Salisbury) no acantonó. Cuatro de las diez baronías no son válidas
(«Christchurch no está en tu dominio»). El aviso del nuevo acantonamiento traía un salto de línea
y se perdía. Tercera iteración: verificación con `Holding.IsHovered` de la baronía elegida (lo que
usa la barra lateral para resaltar la posesión bajo el ratón), mensajes de varias líneas
reconstruidos, tipo de posesión y cesión en la lista para filtrar las no válidas y F3 dice
«Acantonado en …». Pendiente de reinstalar y probar.
Run c7324dfe: ningún acantonamiento: `Holding.IsHovered`, `Title.IsHovered` y el resto de marcas
siguieron a 0 con el tooltip «Haz clic para acantonar aquí a Huscarles» bajo el puntero, y sin
verificación no hubo clic. Las cuatro baronías no válidas son **templos cedidos** (`IsLeasedOut`,
arrendatario distinto del jugador); la wiki de doctrinas lo explica: con la tradición clerical
«Teocrática» los templos se ceden, con «Clero laico» el gobernante puede tenerlos. **Decisión del
jugador: verificar después del clic** (excepción actualizada en «Objetivo y autoridad»). Cuarta
iteración: la lista dice «No está en tu dominio: la posesión está cedida» y Ctrl+Mayús+Intro la
rechaza (también donde ya está acantonado); en las válidas la compañera hace un solo clic en el
centro y anuncia «…: acantonado en X» al verlo en la vista del regimiento, o «No se confirmó el
acantonamiento» a los 4 s. Se retira la búsqueda en anillos. Pendiente de reinstalar y probar.

## Estado: 0.4.3 experimental, estilo de vida y enfoque de educación

Decisiones del jugador (14 de octubre de 2026): **Ctrl+Mayús+L** en F1 (Ctrl+L es el modo de
mapa de leyendas, `map_mode_17`); elementos «Estilo de vida» / «Educación» en Identidad de F1
(Intro, como «Memorias»); elegir enfoque, desbloquear un don y reiniciar los dones con
**Ctrl+Intro**; el enfoque de educación de los niños en la misma entrega. Las dos se abren con
el clic del botón nativo de F1 (`CharacterWindow.OnClickFocusButton`: el juego decide cuál).
**Estilo de vida** (`lifestyle_sheet.py`, AACLS1, `aac_ls_`, latido y `_show`/`_hide`): los
estilos (Intro abre uno, como la pestaña nativa), el abierto (descripción, experiencia, dones,
reiniciar), sus enfoques y los tres árboles de dones en línea (`NestedRows`, `child_context`
`PerkLineItem.GetItem`, variantes con y sin rasgo); de otro personaje, solo lectura. **Enfoque
de educación** (`education_focus_sheet.py`, AACEF1, `aac_ef_`, latido): cinco enfoques por
índice (Intro selecciona), el seleccionado, «Elegir enfoque: Ctrl+Intro» (`confirm`; el
`button_primary` cede Intro). Las confirmaciones del juego las lee `game_dialog_sheet`. Clase
nueva declarable `IsFullScreenWindowOpen` (`campaign_sheets.FULL_CLASS`): contaba siempre en la
cesión y el estilo de vida ocupa toda la pantalla. `window_character_lifestyle.gui` ya era
salida de eventos; `window_character_focus.gui` es archivo nuevo (`$script:EducationFocusFiles`,
copia en `build_mod.py`, prueba desde 0.4.2). `hud.gui` de 2,82 a 3,12 MB: la cesión
(`NATIVE_BLOCKER`, ≈7 KB) se repite 151 veces (≈1,07 MB); calcularla una vez por pulso es la
mejora pendiente. Documentos actualizados: el inventario de ventanas (0.4.2 hecha) y la
evaluación de interacciones (declarar guerra, llamar e intervenir ya no están pendientes).
Suite de 615 pruebas con 15 errores de F1 (el simulador no tenía `GetFocus`), corregidos y repetido
`test_character_sheet` (29 aprobadas, una nueva); 29 de instalación aprobadas; compilación de referencia en
`out/dev-builds/final-0.4.3`. Comprobado técnicamente; **sin instalar ni probar en partida** (lista en
docs/estilo-de-vida-0.4.3.md, «Sin probar en partida»: orden de los dones, clases AACZ1,
confirmaciones, F1 debajo). Ver docs/estilo-de-vida-0.4.3.md.
Run fbd78cb3: **estilo de vida y educación se leen**; Ctrl+Intro sobre un enfoque abrió la
confirmación del juego, leída y aceptada. AACZ1: el estilo de vida activa **F1** y cierra la ficha
(Escape vuelve a Campaña): la clase declarable era necesaria; la educación, **C1** con F1 debajo.
Sin `console.cpp:1245` ni errores del mod. Corregido: Intro sobre enfoque o don dice cómo se elige;
la compañera no repite la categoría que se llama como su elemento ni deja «..» entre textos del
juego; el rastreador registra la L. Suite completa: 618 pruebas aprobadas.
Run 4c4eb782: correcciones confirmadas (L registrada, aviso de Intro, sin «..» ni categoría
repetida). **Fallo**: Retroceso con el enfoque de educación encima llegó al botón nativo de F1
(cambió de ficha sin anunciarse y el Escape siguiente cerró F1, no la educación). Corregido: el
Retroceso de F1 cede mientras una hoja de diálogo tiene el foco (`neighbors_sheet.CEDE_BACK`).
Ctrl+Intro sobre un estilo de vida dice «Intro abre este estilo de vida.».
Run 7ad4dd18: correcciones instaladas; estilo de vida, enfoque y educación sin fallos (Escape
de la educación vuelve a la ficha de la niña). error.log: errores de la escena de la corte durante
la carga, del juego. Suite: 619 pruebas aprobadas. **Commit autorizado.** Sin probar: elementos de Identidad, desbloquear y
reiniciar dones, orden de los dones, elegir un enfoque de educación, apertura desde el HUD y Pistas.

## Estado: 0.4.2 experimental, llamar a la guerra e intervenir en una guerra

Decisiones del jugador (14 de octubre de 2026): las dos ventanas juntas en 0.4.2; al elegir
una guerra el cursor se queda; Mayús+V sobre una guerra es solo el tooltip del juego; las
clases de ventana (`ALL_CLASSES`) y el modo de la interfaz (`gui_mode`) se declaran desde
el principio (lección de 0.4.1). **Una hoja para las dos ventanas** (`war_choice_sheet.py`,
AACCW1, prefijo `aac_cw_`, capa de diálogos antes que Ver guerra, latido y `_show`/`_hide`):
`interaction_call_ally.gui` (6 interacciones y cuatro alertas de Pistas) e
`interaction_interfere_in_war.gui` (6 interacciones y la alerta de la gran campaña), con una
variante por ventana con las mismas claves (`main_tab_sheet.build_windows`, que ahora usan
también las propuestas de 0.3.9). Orden: la interacción y a quién, la descripción (la de
intervenir, `INTERFERE_IN_WAR_DESCRIPTION`, tiene contexto Character: se rehace), las
guerras («…, elegida», «…, no disponible»; Intro hace el clic y relee la guerra; en una no
disponible dice el motivo), los efectos (Ctrl+1…3 nativos), las opciones (solo llamar a la
guerra), la respuesta y «Llamar a la guerra: Ctrl+Intro» (`CanSendOffer`; el botón nativo
cede Intro). `interaction_parts.send`/`send_act` aceptan la condición y el motivo del botón.
Las dos ventanas **no eran salidas de eventos**: paso nuevo de inventario
`$script:WarChoiceFiles` en `dev-common.ps1`, copia sin adaptar en `build_mod.py` y prueba
de actualización desde 0.4.1. El simulador evalúa `'(bool)no'` como falso
(`test_gui_diagnostics.literal`; antes era una cadena verdadera). `hud.gui` de 2,68 a
2,81 MB: ≈54 KB la hoja y ≈58 KB su apertura repetida en la cesión de las demás hojas
(**la mejora pendiente pesa más con cada hoja**: calcular la cesión una vez por pulso).
599 pruebas y 28 de instalación aprobadas; compilación de referencia en
`out/dev-builds/final-0.4.2`. Comprobado técnicamente;
**pendiente de instalar y de prueba física**: toma del foco desde el menú y desde Pistas,
clases y modo en AACZ1, guerra preelegida y clic sobre la elegida, tooltip de una guerra
disponible, confirmación al enviar y error.log. Ver docs/llamar-intervenir-guerra-0.4.2.md.
Run 34c20461 (sin modo depuración; aún sin guerra, las dos ventanas no se abrieron): alianzas,
consejo, matrimonio, F1, vecinos y mensajes sin fallos; las tres alianzas son con vasallos y el
juego no deja llamarlos («Llamar a la guerra, no disponible»). Dos fallos del motor, corregidos:
**(1)** Mayús+V sobre «Llamar a la guerra» en el menú (tooltip `I_CANNOT_CALL_A_VASSAL_AS_ALLY`,
clave rota del propio juego) llenó error.log con 23 440 líneas, unas 27 por segundo hasta cerrar:
el productor del elemento enfocado latía cada 0,05 s y evaluaba su texto en cada pulso aunque
solo publica al cambiar la firma. Ahora solo se ve con una publicación pendiente
(`Sheet.producer`): publica y se oculta. **(2)** «Ventana del juego sin lectura todavía» con
«Negociar alianza» abierta y sin ventana nueva (AACZ1 igual antes y después, el foco no cambió):
un pulso del vigilante sin latido (fotograma atascado) borraba la apertura y la ventana se cedía
a sí misma. `main_tab_sheet.watch` exige ahora dos pulsos seguidos sin latido (`seen = 'miss'`
el primero); cerrar tarda un pulso más. La ficha «no respondió» a las 20:00:50 por F1 y Escape
con 16 ms de diferencia: sin cambio. `hud.gui` +5,7 KB. 603 pruebas y 28 de instalación
aprobadas; referencia regenerada en `out/dev-builds/final-0.4.2`. Pendiente de reinstalar y probar.
Run ef0bbca9: correcciones instaladas; matrimonio, F1, vecinos, menú y barra sin fallos, sin
avisos falsos ni avalancha del detalle en error.log. Observado sin corregir: `FRONTEND_CONTINUE_TT`
unas 8 veces por segundo en el menú principal (capa del menú, no el motor de hojas).
**Sin probar en partida** (lista en docs/llamar-intervenir-guerra-0.4.2.md): llamar a la guerra e
intervenir enteras, sus clases y modo en AACZ1 y error.log al abrirlas; el jugador no puede
conseguir un aliado que no sea vasallo estando en guerra. La corrección del vigilante necesita
más sesiones para darse por confirmada.

## Estado: 0.4.1 experimental, declarar guerra, Ver guerra / Ofrecer paz y lista de guerras

Decisiones del jugador (14 de octubre de 2026): **sin sonda** (reconocimiento con
`survey_window.py` y el volcado de 1.20; ningún mecanismo nuevo); para Ver guerra, la vía
más completa (Alt+W, el menú de interacciones y una lista propia); efectos de declarar
guerra con Ctrl+1…3; todo en una entrega, con lista de aliados y cautivos. Tres hojas:
**declarar guerra** (`declare_war_sheet.py`, AACDW1, capa de diálogos, latido): fuerzas y
oro, aliados de cada lado (Intro abre la lista del juego, leída en la misma hoja), soberano
del defensor, casus belli (lista; elegido, «Intro: cambiar»), objetivos, efectos (Ctrl+1
rendición, Ctrl+2 paz blanca, Ctrl+3 imponer exigencias, como Ver guerra; teclas de la
hoja), pretendiente, opciones (el anzuelo hace los dos onclick nativos: `Act.then`, nuevo
en el motor), avisos, defensores, coste y «Declarar guerra: Ctrl+Intro» (el botón nativo
cede Intro). **Ver guerra** (`war_overview_sheet.py`, AACWO1, diálogos, latido; identidad =
guerra; no usa `IsGameViewOpen('war_overview')`): la guerra (puntuación y sus partes con
desglose, bajas, contribución, beneficiario), cada bando (líder con postura, soldados,
participantes; Intro ficha, Mayús+Intro menú) y las condiciones de la paz si se muestran
(Ctrl+1…3 nativas con salto, cautivos con la elección del juego leída en la misma
categoría, respuesta, «Enviar: Ctrl+Intro»; ceden los dos botones primarios). **Lista de
guerras** (`wars_sheet.py`, AACWL1, última pestaña principal antes de la barra):
Ctrl+Mayús+W con Campaña, estandartes `InGameBottomBar.GetWarItems` (solo en la raíz
`bottom_bar`: tecla, latido y hoja allí; patrón de vecinos), Intro = clic del estandarte;
cede «Patrocinar inspiración» (botón primario de `bottom_bar`). Motor: un salto vigilado
no se dispara desde un valor vacío (los estados abierta/cerrada tienen nombre). Sin cambio
de inventario (las dos ventanas ya eran salidas de eventos). `hud.gui` de 2,17 a
2,66 MB (≈51 KB por hoja y la cesión ante ventanas nativas repetida en cada hoja: vigilar
la respuesta; mejora pendiente, calcularla una vez por pulso). 580 pruebas y 27 de instalación aprobadas; compilación de referencia en
`out/dev-builds/final-0.4.1`. Comprobado técnicamente; **pendiente de instalar y de prueba
física** (lista en docs/guerra-0.4.1.md: apertura y clase AACZ1, `ShowAlliesForCharacter`
desde la raíz, Escape con subventanas, `IsPeaceTermsOpen` según la vía de apertura,
Ctrl+1…3 con F1 debajo). Ver docs/guerra-0.4.1.md.
Run 81c11cf2 (sin modo depuración): **ninguna de las dos ventanas se pudo usar.** Declarar
guerra activa C1 y **M1** (confirmación de interacción en el mapa): la cesión ante ventanas
nativas contaba M siempre, la hoja cedía ante su propia ventana y el menú dijo «Ventana del
juego sin lectura». Ahora M es una clase declarable (`campaign_sheets.MAP_CLASS`) y declarar
guerra la declara. Ver guerra sí tomó el foco, pero 4–8 s después de abrirse (error de
localización de sus efectos en error.log a las 02:34:25 y 02:34:37) y siempre en los
100 ms siguientes a una pulsación: la de Escape, que la cerraba. Mientras tanto ni la sonda
AACZ1 ni el vigilante del menú avanzaron, sin `console.cpp:1245`. Hipótesis: la frecuencia
de fotogramas adaptativa (`adaptive_framerate`, activada en pdx_settings.txt) deja la
interfaz casi sin fotogramas con la partida en pausa y sin pulsaciones; la cadena de
apertura (latido, vigilante, toma, observador, productor, emisor) necesita una docena y
crear una ventana grande (440–530 KB) gasta el margen que deja la pulsación. Encaja con
los retrasos de 7 y 15 s ya vistos (0.2.5, 0.1.x). **Pendiente: repetir con la opción
desactivada.** La lista de guerras tomaba el foco al cargar cada partida (el latido corre al
crearse `bottom_bar`): ahora solo marca con la lista pedida. El rastreador de teclado
registra la W (Alt+W y Ctrl+Mayús+W no quedaban en reader.jsonl).
Run 6c496b86 (frecuencia adaptativa desactivada): **igual**. Alt+W y 12 s de silencio, Abajo y
Arriba sin efecto, y la lectura 125 ms después de Escape; declarar guerra, nada. La
frecuencia adaptativa no era la causa. **Causa**: la raíz `meta_info` de hud.gui (`visible =
IsDefaultGUIMode`) aloja el emisor único, la sonda AACZ1 y la toma y devolución del foco de
todas las hojas, y estas dos ventanas sacan la interfaz del modo normal: todo el mod se
detenía mientras estaban abiertas y se ponía al día al cerrarlas (en el run 81c11cf2 la sonda
que salió tras Escape ya decía «foco=war_overview»). Ahora `meta_info` sigue visible con una
hoja de `SheetSpec.gui_mode` abierta (`campaign_sheets.MODE_WINDOWS`) y sus cuatro piezas
nativas llevan `IsDefaultGUIMode` en su propio visible (`main_tab_sheet.keep_meta_info`); la
sonda AACZ1 dice `|modo=normal0/1`.
Run e1ac1d96: **las dos vistas se leen** (modo `normal0` con ellas abiertas, confirmado por
AACZ1): Ver guerra con Alt+W y desde la lista (Ctrl+Mayús+W, Intro abre la guerra elegida y
Escape vuelve a la lista), declarar guerra hasta «Declarar guerra: Ctrl+Intro» (casus belli,
objetivo, efectos y coste; no se envió). Corregidos «Aliados de tú» («Tus aliados») y el líder
del bando («tú,» con la postura vacía: «Líder: tú»). Sin explicar: la primera apertura de
declarar guerra tomó el foco (`foco=declare_war`) y leyó el encabezado, pero ninguna tecla
llegó a la hoja hasta Escape; la segunda, por el mismo camino, funcionó. Frecuencia adaptativa
restaurada. Pendiente: repetir declarar guerra y enviar, aliados, cautivos y paz.
Run 1db2f766: **guerra declarada** a Malcolm III con Ctrl+Intro («Enviando: Declarar guerra»;
el aviso «Guerra declarada» se leyó). Se repite el fallo de la **primera apertura** (foco
tomado, encabezado leído, ninguna tecla publica hasta Escape; la segunda funciona): es
reproducible. Tras declarar **no se abrió ninguna ventana** (AACZ1: modo normal, sin clases,
foco Campaña); la captura del jugador es el mapa político en pausa con el tooltip del ratón
sobre Normandía. El jugador cerró CK3 desde el administrador de tareas para evitar el
autoguardado (debug.log sin «Quit»). Instrumentación: AACZ1 lleva `|cursor=` (cursor de la hoja
enfocada: dirá si las teclas de la primera apertura llegan sin publicar) y el rastreador
registra F1.
Run ba389d0a: **causa de la primera apertura**: AACZ1 vio el cursor en `options/0/b` justo
tras leer el encabezado. Los widgets de una hoja se crean la primera vez que su raíz se ve y su
ciclo corre una vez aunque no sean visibles (como el latido de la lista de guerras): el
resolutor de `options/last` escribía el cursor sin cumplirse su condición y la lista de
opciones, oculta sin casus belli, no resolvía la marca; las flechas solo actúan sobre
elementos. Ahora cada resolutor (`sheet_engine.resolver`, el salto de acciones ocultas y los
resolutores del menú de vecinos) comprueba su condición antes de escribir (`<prefijo>resolve`).
Prueba de regresión que corre todos los resolutores fuera de listas tras abrir. Ver guerra:
segunda guerra declarada y leída; las condiciones de paz solo aparecen al elegir pestaña
(Ctrl+1…3, siempre visibles): nuevo elemento «Condiciones de la paz: Ctrl+1…» con ellas
cerradas y el salto de pestaña cambia también de categoría (tercer elemento de `jumps`). La
primera categoría se llama «Guerra» (antes, el nombre de la guerra repetido). Cautivos,
respuesta y «Imponer exigencias. No disponible: …» leídos.
Run 79329546: **la primera apertura de declarar guerra responde a la primera** (Abajo leyó el
oro, los aliados, los casus belli; Intro eligió y el objetivo quedó elegido); sin errores del
mod en error.log ni `console.cpp:1245`. Observaciones menores: el rastreador anotó cada tecla
dos veces (una sola compañera; el juego respondió una vez por tecla) y «Elegido: …» se perdió
porque el productor del salto pisó el buzón antes de enviarlo (carrera conocida; el elemento
siguiente dice el casus belli elegido). Nota de la causa en CLAUDE.md. Commit autorizado.
**Sin probar en partida** (lista completa en docs/guerra-0.4.1.md): lista de aliados,
defensores, soberano del defensor, pretendiente, anzuelo y avisos de declarar guerra; cautivos,
envío de la paz, participantes y beneficiario de Ver guerra; Ver guerra desde el menú; Ctrl+1…3
de declarar guerra con F1 debajo; el salto a las condiciones de paz y su elemento nuevo.

## Estado: 0.4 experimental, gobernante de las vecinas y sonda de vecinos del señorío

Numeración del jugador (13 de octubre de 2026): esta entrega abre la serie **0.4**.
Decisiones: Ctrl+Mayús+1…0 dicen también el gobernante del condado vecino; para
Ctrl+Mayús+G, vecinos del señorío (no de la provincia) fuera del dominio del
personaje, agrupados por niveles, con los de por mar, la forma intermedia (soberano y,
en el detalle, su frontera), un menú propio y `setup_scope` aceptado (solo efectos de
interfaz, lectura). Antes del menú, una sonda; el jugador pidió evaluar el rumbo.
AACP1 añade `AAC_NEIGHBOR_HOLDER` («Condado de Maguncia, norte. Gobernante: …»; nada
en mar o casilla vacía). Sonda (`realm_neighbors_probe.py`, AACRV1, buzón
`aac_rv_outbox` antes de los eventos): Ctrl+Mayús+G con F1 enfocada publica una vez 94
casillas de localización personalizable de tipo character (`Custom('AAC_RV_F3')`) con
`ordered_neighboring_and_across_water_top_liege_realm_owner`, `ordered_vassal`,
`character_is_realm_neighbor` y `character_is_land_realm_neighbor`: soberanos
filtrados (F) y sin filtrar (U), su frontera (V, D), señores (L) y vecinos por nivel
(S, LD). Comparte `aac_province_probe.txt` y `aac_province_l_*.yml` (sin cambio de
inventario). Rumbo: la compañera lo calcula de capital a capital con los centros de
condado del mapa (`ProvinceMap.centers`, caché `province-map-2`, manifiesto
`realm_neighbors.centers`, +96 KB; window_character.gui +20 KB). 560 pruebas y 27 de instalación aprobadas; compilación de referencia en `out/dev-builds/final-0.4`. Comprobado técnicamente; **pendiente de instalar y de
prueba física**: que `ordered_` funcione en `setup_scope`, la semántica de F frente a
U, el coste y error.log. Ver docs/sonda-vecinos-0.4.md.
Run 3ffb1866 (Harold, 1066): **`ordered_` funciona en `setup_scope`**, sin retraso notado
y sin casillas sin resolver; F y U iguales para un rey independiente (12 de 12: había
más); rumbos coherentes (Escocia norte, Gales oeste, Francia sureste, Bretaña suroeste).
Fallo: `position` fuera de la lista recorta al último elemento
(`jomini_scriptlists.cpp:406`) y repetía vecinos de frontera (Holanda tres veces); ahora
`min = max = N` con `check_range_bounds = no` y 20 soberanos. Sin `console.cpp:1245`; los
errores de `court_scene` de error.log son del juego. Pendiente: probar un vasallo (niveles).
El jugador pide agrupar en listas desplegables con Intro: por tierra y ultramar, y por
región (evaluación en docs/sonda-vecinos-0.4.md).
Decisión siguiente del jugador: árbol **por gobernante** (soberano ▸ sus vasallos con
frontera ▸ los vasallos de estos con frontera), tierras propias como entradas, «por mar» en
cada entrada, dos pestañas (con algo que desplegar / sueltos), **Intro abre la ficha,
Derecha despliega, Izquierda pliega**. Segunda sonda (146 casillas: R, A, C, H y tercer
nivel) antes del menú; pendiente de prueba física, también con un vasallo.
Run f6452d57: **«Sin vecinos» para todos** (Harold y el earl de Leinster): en `ordered_`,
`max` es el final sin incluir («Max of 0 or less»); con `min = max = N` el rango estaba
vacío. Ahora `min = N-1 max = N`. Las casillas de condados recorrían con un gobernante sin
fijar (~50 000 errores de script); ahora solo con él fijado. Pendiente de repetir.
Run a7047ac5: **el árbol funciona** (Harold: soberanos, duques y condes de frontera y
tierras propias, con «por mar»; 0,06–0,1 s; sin errores del mod). C coincide con H por
tierra y añade el mar. Corregidos: el paso del productor corría dos veces (ahora
`aac_rv_go`) y la primera sonda tras otra partida se descartaba como repetida (la
compañera solo descarta el mensaje entero repetido). Ossory es independiente en 1066: el
vasallo (R0) sigue sin probar.
Run b3d5da06: **el vasallo funciona** (Eadwin de Mercia: R0 Inglaterra con Northumbria,
Dorset, Northamptonshire, Devon y Cornualles y las tierras propias de Harold; sin Mercia;
ningún extranjero, coherente con un ducado interior). Instalación anterior a `aac_rv_go`:
esas dos correcciones siguen sin probar. La sonda ha respondido a todo lo del diseño.
**Menú de vecinos** (`neighbors_sheet.py`, AACNB1, sustituye a la sonda, que se retira):
Ctrl+Mayús+G en F1 abre una hoja de la capa de diálogos sin ventana del juego (la abre la
tecla y la mantiene un latido en la ficha, `aac_nb_on`; F1 cede Escape y Retroceso con
`enabled` en sus blockoverride). Árbol por gobernantes: raíces pedidas a la ficha
(`Custom`) e hijos de cualquier gobernante pedidos a él con la ficha como segundo alcance
(`Custom2`, `scope:second`); el nodo es la clave de su título principal y su gobernante
`GetTitleByKey(clave).GetHolder` (Intro abre su ficha). 102 entradas. Cursor por ruta en
variables; lo caro al abrir y al desplegar. Derecha despliega, Izquierda pliega o sube,
Intro ficha, Mayús+Intro menú, Re/Av Pág entre «con vasallos» y «sin vasallos». La
compañera da el texto con rumbo (`neighbors_map.centers`). Ver docs/vecinos-0.4.md.
Run f8564bb1: el menú funciona con Harold; **un vasallo no veía a los soberanos
extranjeros** (`character_is_realm_neighbor` no sirve entre el vasallo de un reino y el
soberano de otro). Ahora la frontera es la lista de condados vecinos del señorío del
personaje (también por mar); las raíces salen de los vecinos del reino de su soberano que
tocan su señorío. Corregidos además el «Sin datos» al abrir otra ficha (identidad = apertura;
se cierra si la ficha cambia de personaje), la reapertura tras Escape y los restos de una
apertura anterior. Pendiente de repetir la prueba.
Run 5e5a6b8d: **los vasallos ya ven a los soberanos extranjeros** (Penllyn: Inglaterra;
Suðrland: Escocia; Malcolm: Inglaterra con Northumbria), sin retraso ni errores. Corregido el
anuncio tras Intro (hoja con `valid` = menú pedido para la ficha) y el mensaje sin categoría.
Run df801379: **sin fallos** (Intro abre la ficha sin anuncio previo; Morgannwg ve Inglaterra,
Deheubarth, Devon y Cornualles por mar; sin errores del mod ni `console.cpp:1245`; los de
error.log son del juego: escenas de corte y una interacción de depuración). Commit autorizado.
**`start.bat` (sin modo depuración)**: arranca como `dev_start.bat` pero sin `-debug_mode`
(`dev-start.ps1 -NoDebug`; `session.json` anota `debug_mode`). Run 8ff6b27b: **el mod
funciona sin el modo depuración** (64 mensajes AAC en debug.log, F1 y el menú de
interacciones leídos, sin `console.cpp:1245`): el transporte por `ExecuteConsoleCommand` y
debug.log no depende de `-debug_mode`. Los errores de error.log siguen siendo del juego.
## Estado: 0.3.10 experimental, avisos del juego y Registro de mensajes (tecla M)

Evaluación en docs/evaluacion-notificaciones-2026-10-12.md. Decisiones del jugador (12 de
octubre de 2026): se anuncian **toasts y entradas del feed**, con **título y descripción**,
**sin interrumpir** (`interrupt=False`); para releer, **la ventana de la tecla M**
(Registro de mensajes), sin hoja propia del feed. Declarar guerra y Ver guerra pasan a la
versión siguiente.
Avisos (`notifications.py`, AACNT1, buzón `aac_notification_outbox` detrás de los eventos):
los productores van **dentro de las raíces nativas** `notifications_toasts` y
`notifications_message_feed` (sus contextos no existen fuera; fallarían en silencio). Toast:
firma título|descripción. Feed: cada entrada una vez, marcada con una **variable de nombre
dinámico** (`aac_nt_k_<época|fecha|título|descripción|agrupados>`); calentamiento de 1 s al
crear el HUD y al cerrar el menú de pausa (época nueva, lo presente no se anuncia); el feed
solo se anuncia si el nombre dinámico se puede escribir (`aac_nt_dyn_ok`, en AACZ1
`|avisos=`). Compañera: `NotificationMessage`, `Speech.say(…, interrupt=False)` encola
detrás de lo que se dice (`Queued`, `pending_outputs`). Hoja del registro
(`messages_sheet.py`, AACMS1, último diálogo, latido más `_show`/`_hide`): Ctrl+1
Configuración («Lectura pendiente»), Ctrl+2 Registro; «Título, fecha. Descripción», Mayús+V
el tooltip; el modelo va del más reciente al más antiguo.
`window_message_settings.gui` ya era salida de eventos (sin cambio de inventario). `hud.gui`
de 2,03 a 2,16 MB. 549 pruebas y 27 de instalación aprobadas; compilación de referencia en
`out/dev-builds/final-0.3.10`. Por comprobar en el juego: que las variables de nombre dinámico se
escriben, que el registro empieza por el más reciente y si incluye los toasts. Ver
docs/notificaciones-0.3.10.md.
Run 70cfe571: **toast y feed se anuncian** (título y descripción, sin interrumpir), AACZ1
`avisos=dinamica1`, el registro (M) **incluye los toasts**. Corregido: toast vacío publicado
durante su animación de salida (exige `HasMessage` y texto), orden del registro (el modelo ya
va del más reciente; se retira el orden invertido y la opción del motor) y «1066 .» (la fecha
corta acaba en U+00A0: la compañera quita espacios antes de un punto). Pendiente de reinstalar
y probar.
## Estado: 0.3.9 experimental, propuestas que te hace el juego y memorias

Inventario en docs/ventanas-sin-accesibilidad-2026-10-12.md e investigación en
docs/investigacion-memorias-2026-10-12.md. Decisiones del jugador (12 de octubre de
2026): **propuestas y memorias** (declarar guerra y Ver guerra, a 0.3.10, con los
efectos en Ctrl+1…3); en una propuesta, **Aceptar, Rechazar, Enterado y Bloquear
son elementos y Ctrl+Intro hace la acción del enfocado** (los botones nativos ceden
Intro); al aparecer se anuncia **solo el título**; memorias **desde un elemento de
F1**, orden del juego, **Copiar al portapapeles**, sin filtro por categoría; de los
pendientes de 0.3.8, solo la vuelta del menú a la barra lateral.
Hojas nuevas (capa de diálogos, latido más `_show`/`_hide`, `watch(fresh=True)`,
`classes=CLASSES`): propuesta genérica e intervenir en una guerra
(`proposal_sheet.py`, AACPR1, dos ventanas), matrimonio (`marriage_proposal_sheet.py`,
AACPM1: pareja y prestigio) y llamada a la guerra (`call_ally_proposal_sheet.py`,
AACPG1: aliados y enemigos), con piezas comunes en `proposal_parts.py` (cada ventana
cede sus propios botones); van **antes que la interacción** en el registro.
Memorias (`memories_sheet.py`, AACME1, latido): título, causa de la muerte, orden
(Intro invierte y salta al primer recuerdo), copiar, recuerdos «fecha:
descripción» (Mayús+V: tipo y fin), vacía, fijar. F1: «Memorias: Intro para abrir»
(`ToggleGameViewData('memories', …)`), con el aviso `nativekey`; su HUD necesita ya
la sesión. `interaction_parts.effects` recibe la descripción de efectos.
**Motor** (run 12f7e8cf, la barra volvía del menú a su primer grupo): solo Campaña o
una identidad vacía hacen nueva una apertura; una hoja tapada conserva su identidad
al soltar el foco y `Sheet.forget` la borra cuando su ventana se cierra sin el foco.
Efecto general: tras ceder ante una ventana sin lectura se vuelve al mismo elemento.
Inventario: `$script:ProposalFiles` (cuatro notificaciones y `window_memories.gui`),
se acepta el de 0.3.8. `hud.gui` de 1,58 a 2,03 MB (unos 45 KB por hoja nueva; el
resto, la cesión ante ventanas nativas, repetida en cada hoja y más larga con cada
diálogo: **vigilar la respuesta**; posible mejora, calcularla una vez por pulso).
525 pruebas y 27 de instalación aprobadas; compilación de referencia en
`out/dev-builds/final-0.3.9`. Por comprobar en el juego: qué hace Escape (`Close`)
en una propuesta sin responder, que `IsListOrderDescending` es «más recientes
primero», la clase de ventana de memorias (AACZ1) y si las notificaciones fijan sus
`_show`. **Pendiente de instalar y de prueba física.** Ver
docs/propuestas-memorias-0.3.9.md.
Run ddd54237: **memorias y copiar al portapapeles funcionan**. Ninguna propuesta apareció; la
«respuesta» era la carta de aceptación de matrimonio (`marriage_interaction.0010`, `letter_event`),
que tomó el foco (AACW1) y **no publicó nada** (igual en el run 387718d6, con 0.3.8). Causa sin
identificar: la sonda AACZ1 lleva ahora el estado del evento visible (`|evento=…`).
Run 15b7bdef: **causa**: en `letter_event` y `anonymous_letter_event` la plantilla que crea el
contexto `PdxGuiFoldOut` (Alt+E) está en un bloque interior, no en la raíz donde iba el lector;
toda expresión con el estado desplegado fallaba en silencio (y Intro caía en el receptor pasivo).
El lector va ahora al bloque que enlaza el desplegable (`event_accessibility.reader_host`).
Run 671767af: **la carta se lee** y «¡Excelente!» se elige con Intro. Sin título, la fila vacía se
rechazaba: ahora se dice «Carta», «Carta anónima» o «Evento sin título» (`event_accessibility.title`).
Run 779c8806: **sin fallos** («Evento. Carta. Opciones no expandidas»; sin errores AACE1 ni del mod en
error.log). Commit autorizado. Las ventanas de propuesta siguen sin aparecer en una prueba.
## Estado: 0.3.8 experimental, menú de interacciones (Mayús+Intro) y barra lateral (Ctrl+Mayús+Q)

Evaluación en docs/evaluacion-interacciones-2026-10-12.md y sonda en
docs/sonda-interacciones-0.3.8.md. Decisiones del jugador (12 de octubre de 2026):
**solo Mayús+Intro** abre el menú (la tecla Aplicaciones no tiene nombre en la tabla
`pdx_input` de ck3.exe y el motor **no carga un `.shortcuts` de un mod**);
**Ctrl+Mayús+Q** enfoca la barra lateral y la muestra si Q la ocultó (Mayús+Q,
Ctrl+Q y Alt+Q son del juego: ducados de iure, gobiernos, fijar); textos fieles
(«Jugadores fijados»); títeres incluidos; **todas las categorías del menú
desplegadas**, también las de depuración con `-debug_mode` (no se distinguen por
clave). «Ver memoria» no es una interacción (botón de F1, `window_memories.gui`;
para 0.3.9 con declarar guerra).
Hojas nuevas: menú de interacciones (`interaction_menu_sheet.py`, AACJ1, capa de
diálogos, apertura por latido: la sonda vio que **no activa ninguna clase de
ventana**) y barra lateral (`outliner_sheet.py`, AACBL1, última pestaña principal;
apertura `aac_ol_open` + marca de `_show`/`_hide` de la raíz sin ventana derecha;
Escape y Ctrl+Mayús+Q devuelven el foco). Motor: **Mayús+Intro sobre cualquier
persona** abre su menú (`open_button`, `DefaultOnCharacterRightClick`) y
`Sheet(menu=…)` da un personaje por defecto (F1: el mostrado; `person_at` evita dos
receptores). **F1 cede ante ventanas sin lectura** (`yields=True`, aviso `native`):
desde el menú se abren declarar guerra y otras sin lectura encima de F1. Protocolos
de hoja de dos letras (`AAC[A-Z]{1,2}1`). Se retiran la sonda y `gui/aac.shortcuts`
(`$script:RetiredFiles`: el instalador acepta su inventario y borra el archivo). El
volcado de tipos válido para 1.20 es `runtime/api-1.20.0.3-research` (el de
`runtime/probe` es anterior). Sesión de la sonda 438c4dd5: Mayús+Intro abre el menú
sin que actúe el Intro de F1, Escape cierra solo el menú, Ctrl+Mayús+Q no toca el
modo de mapa y Ctrl+1…4 en F1 no pliegan la barra. `hud.gui` de 1,39 a 1,57 MB.
511 pruebas y 26 de instalación aprobadas; compilación de referencia en
`out/dev-builds/final-0.3.8`.
Run 12f7e8cf: **funcionan** el menú (desde F1, sobre una persona y desde la barra),
su lectura, Intro (matrimonio, interacción genérica, motivo, «N más»), fijar y la
barra lateral completa; F1 cedió ante propuestas del juego sin lectura (C1 I1, que
aparecen también sin el mod de por medio). error.log sin errores del mod. Fallo
corregido: **reabrir el menú desde F1 seguía en el elemento anterior** (el menú cede
el foco a la interacción, no a Campaña): el vigilante borra su identidad tras dos
pulsos sin latido (`watch(fresh=True)`). Run b013cf5e: **sin fallos**; reabrir el menú tras Escape a F1 empieza en «Tus interacciones». Commit autorizado. Ver docs/interacciones-barra-lateral-0.3.8.md. Ver docs/interacciones-barra-lateral-0.3.8.md.
## Estado: 0.3.7 experimental, interacciones, matrimonio, F7 Facciones y Situaciones

Plan de docs/evaluacion-acciones-2026-10-11.md. Decisiones del jugador (12 de
octubre de 2026): **Unirse y Abandonar con Intro**, Presentar exigencias y crear
con Ctrl+Intro; la respuesta de la interacción es un elemento propio antes de
«Enviar» (motivo con Mayús+V); interacción y matrimonio primero; **Situaciones:
lista y ventana de cada situación**. Hojas nuevas: interacción genérica
(`interaction_sheet.py`, AACB1) y matrimonio (`marriage_sheet.py`, AACH1) con
piezas comunes en `interaction_parts.py` (quién y a quién, elegidos, candidatos
de `character_list`, título/artefacto/hombres de armas como lectura pendiente,
efectos con Ctrl+1…3 nativos, opciones con Intro, respuesta, coste, «Enviar:
Ctrl+Intro» con los botones nativos cedidos; el de matrimonio está en
`interaction_templates.gui` y se cede allí); F7 (`factions_sheet.py`, AACL1);
Situaciones (`situations_sheet.py`, AACV1) y la ventana de cada situación
(`situation_sheet.py`, AACY1: la misma hoja en cinco ventanas con `Situation` en
la raíz). F5: «Despedir a …» (confirmación ya leída), salarios y «Reclutar un
puesto en la corte». Motor: latido como opción (`main_tab_sheet.beat`/`watch`/
`adapt_beating`; `game_dialog_sheet` lo usa con la misma salida), **capa
`dialog`** encima de F1 (confirmaciones, interacción, matrimonio),
`SheetSpec.classes` (las clases C/I de la propia interacción no la bloquean),
`Sheet.jumps` (el cursor vuelve al principio al elegir; Ctrl+3 lleva a los
efectos), `NestedRows` sin hijos y `Variant` (hijos por tipo, un productor cada
uno). Salida de las hojas de 0.3.6 idéntica con el motor nuevo; `hud.gui` de
1,14 a 1,39 MB. Inventario de `dev-common.ps1`: `interaction_marriage.gui`,
`window_situation.gui`, `window_tgp_natural_disaster.gui`. 498 pruebas y 25 de
instalación aprobadas. Por comprobar en el
juego: poder y descontento de F7 como fracciones y `SituationParticipantGroup.GetCharacters`
como modelo. Compilación de referencia en
`out/dev-builds/final-0.3.7`.
Run 7cfbfa4b: funcionan F7, la interacción genérica (conjura y alianza enviadas),
el matrimonio completo, despedir en F5, Situaciones y la ventana de la Gran
Estepa. **Sonda: interacción y matrimonio activan I1** (nunca C1). Fallos
corregidos: **24 028 errores de script** con el matrimonio sin pareja (el
`enabled` de Ctrl+Intro consultaba `CanSend` en cada fotograma: `Sheet.confirm_ready`
y `NestedRows.available`); «La ficha de personaje no respondió» con F1 tapada por
la interacción (la compañera sabe la capa de cada hoja); error AACL1 al abrir F7
desde F8 (cursor de una apertura anterior conservado: ahora solo si la hoja seguía
abierta); «Concertar matrimonio, a.»; «Despedir a.» tras despedir (las acciones
de fila ocultas se saltan); «Mayor (0)» en Situaciones.
Run 3a16f2cf: **sin errores de script** y sin el aviso falso de la ficha;
matrimonio, alianza, F4 (despedir canciller con su confirmación), F6 y
Situaciones correctos. Corregidos: AACN1 al abrir F6 desde F7 (mismo patrón que
AACL1: el productor de lista vacía no exigía su categoría; no reproducido en el
simulador), «Concertar matrimonio, a.» (destinatario no válido con nombre de solo
formato: se mira `IsValid`) y «Campaña» entre una hoja que se cierra y otra aún
abierta (el foco pasa a «native»).
Run 617bb9b5: **sin fallos** (F6 y F7 entre pestañas sin AACL1/AACN1; matrimonio
sin «a»). Sin comprobar en el juego: «Campaña» tras una interacción abierta con
F1, poder y descontento de F7 y los participantes de una situación. Ver
docs/interacciones-situaciones-0.3.7.md.

## Estado: 0.3.6 experimental, acciones del Consejo (F4) y de la Corte (F5)

Evaluación previa en docs/evaluacion-acciones-2026-10-11.md (cuatro familias de
ventanas: pestaña principal, lista de personajes, interacción y fila con varias
acciones). Decisiones del jugador (11 de octubre de 2026): **Intro es de la
hoja** (desplegar, elegir) y **lo irreversible que el juego confirma con Intro
pasa a Ctrl+Intro** (nombrar, asignar, despedir); dos entregas (0.3.6: motor, F4
y F5; 0.3.7: interacción genérica, matrimonio, F7 Facciones y Situaciones); las
tareas del Consejo que se eligen en el mapa, para más adelante; fila de
candidato con nombre, edad, relación, opinión y aptitud, el resto con Mayús+V;
el «panel de situaciones» son la ventana Situaciones (tecla 0) y las Pistas.
F4: «Tu consejo» es una lista desplegable (`GetNullCharacterDataModel(21)` y
`CouncilWindow.GetCouncillor(<clave calculada>)`, **por comprobar que el
argumento calculado funciona**) con «Ficha de …», «Nombrar/Cambiar consejero» y
las tareas (`SelectTaskType`; las de condado o corte se anuncian sin actuar).
Diálogos nuevos con apertura por `_show`/`_hide`: nombrar consejero
(`council_choice_sheet.py`, AACU1; Ctrl+Intro hace el botón visible de la fila o
despide) y nombrar un puesto de la corte (`court_appoint_sheet.py`, AACX1; Intro
elige, Ctrl+Intro nombra; el `button_primary` nativo se cede con `enabled`
mientras haya hoja o evento con el foco). F5: Puestos con titular, aptitud y
salario; desplegado, Nombrar, Sustituir, automatización y tareas
(`ToggleTaskCmd`); después los no disponibles. Motor: aperturas lineales
(`<prefijo>open_now`; HUD 1,081 MB con dos hojas más), `Act`, `RowAction`,
`Sheet.confirm`/`ceded`, varios `datacontext` por fila, filas sin numerar
publicadas como datos, `character_list.py` y `main_tab_sheet.adapt_dialog`.
`window_council_potential_councillor.gui` entra en el inventario de
`dev-common.ps1`. 471 pruebas y 25 de instalación aprobadas; compilación de
referencia en `out/dev-builds/final-0.3.6`. Comprobado técnicamente; **pendiente
de instalar y de prueba física**.
Run dd93601f: asignar canciller con Ctrl+Intro, tareas, puestos de la corte y
elegir candidato funcionan. Fallos: **F4 no pasaba del canciller**
(`GetNullCharacterDataModel` no da más de cinco elementos: los puestos van en
grupos de cinco), «Ninguno» al bajar tras grupos ocultos (origen común
`nest_from`), **el nombramiento callaba los candidatos** (icono de aptitud con
parámetros rechazado por la compañera), Intro tras Mayús+V releía el detalle y
el tooltip de Mayús+V se evaluaba siempre (miles de errores de script en
error.log; ahora productor aparte). Los diálogos no activan clase de ventana
propia (sonda AACZ1). Corregido.
Run 8311c665: F4 completo, candidatos legibles, elegir y asignar consejero
funcionan. Fallos: **Ctrl+Intro no nombraba** (la cesión del botón nativo
deshabilitaba también el Ctrl+Intro de la hoja, mismo onclick: ahora se excluyen
los `aac_`) y **la confirmación «Despedir consejero» no se leía** y su Intro
nativo competía con la hoja: nueva hoja de confirmaciones del juego
(`game_dialog_sheet.py`, AACG1, tipo `base_dialog` de `shared/dialogs.gui`,
Ctrl+Intro acepta). Al volver de otra hoja se conserva el cursor.
Run siguiente (23:30): nombrar médico funciona; **cambiar jefe de espías no**: la
confirmación del despido se abrió sin fijar la marca de `_show` (sonda sin
`game_dialog=1`). Ahora un latido dentro del diálogo (`aac_gd_beat`) y un
vigilante del HUD (`aac_gd_watch`) detectan la apertura; la lista anuncia
«Asignando: …». Run de las 15:00: **sin fallos**; cambiar jefe de espías con la
confirmación leída y aceptada con Ctrl+Intro. Commit autorizado. Ver docs/acciones-consejo-corte-0.3.6.md.

## Estado: 0.3.5 experimental, lectura de F3, F4, F5, F6 y F8

Decisiones del jugador (11 de octubre de 2026): las cinco ventanas juntas,
solo lectura (Intro sobre personas abre F1; desplegar y plegar), teclas
peligrosas anunciadas, poca verbosidad, puestos de la corte pendientes, y
corregir «1 años» y «Eres tú..». Hojas en `tools/military_sheet.py` (AACM1),
`council_sheet.py` (AACC1), `court_sheet.py` (AACK1), `intrigue_sheet.py`
(AACN1), `decisions_sheet.py` (AACO1) y `decision_detail_sheet.py` (AACQ1,
segunda hoja de F8; la raíz fija `aac_dd_open` en `_show`/`_hide`), con lo
común en `main_tab_sheet.py`. Motor: hojas sin zona fija abren en la pestaña y
la anuncian; el aviso de `NativeKey` sale del HUD con el texto evaluado al
pulsar (tomar la decisión cierra su ventana); **con otra hoja o un evento con
el foco, el control nativo anunciado se deshabilita con `enabled`** (añadido
por seguridad, no estaba en la propuesta: el Intro de F1 o del panel podía
reclutar o tomar la decisión); `foreign_roots` en la auditoría (ubicación de
tareas del Consejo); el HUD evalúa cada apertura una vez por pulso (unos 30 KB
por hoja en vez de 50). Registro: el detalle va primero entre las pestañas
principales con lado `any`. Términos del juego en español: «Reclutar
ejércitos», «Conjuras», «Anzuelos». La ventana no puede mostrar quién conoce
tus secretos: Mayús+V lee su tooltip. F8 pliega grupos con variables propias
(`aac_dc_fold_N`). Se retiran del menú los observadores inertes de las hojas.
458 pruebas y 25 de instalación aprobadas; compilación de referencia en
`out/dev-builds/final-0.3.5` (sesión `00000000-0000-4000-8000-000000000034`):
F2 idéntica, F1 y lobby solo cambian en «año», HUD de 0,82 a 1,06 MB.
Run 21999dba: **ninguna hoja nueva funcionó** (sin un solo AACM1…AACQ1 en
debug.log; F1, F2, Pistas y Alt+Z sí). Causa probable: ceden ante ventanas
nativas y se registraron izquierdas copiando a F2, cuya clasificación nunca se
había comprobado (F2 no cede); ancladas a la derecha, se veían a sí mismas como
ventana ajena. **No dar por comprobado el lado de ninguna ventana sin la
sonda.** Ahora F2…F8 son de lado `any` (`MAIN_TAB_SIDE`) y el HUD tiene una
sonda de ventanas que escribe en debug.log `AACZ1|…|C0 I0 M0 R1 S0 N0 F0 L0|hojas|foco`
al cambiar algo.
Run 2f0b0095: **funcionan F3, F4, F5, F6 y F8** (lectura, pestañas, Mayús+V,
Intro a F1 y vuelta). Sonda: las pestañas principales activan solo
`IsRightWindowOpen` (R1) y F1 `IsLeftWindowOpen` (L1); ahora son de lado
`right` y solo se excluyen de esa clase (las subventanas derechas vuelven a
bloquear). Corregidos el anuncio doble de la apertura (el ciclo de 0,2 s veía
la pestaña anterior antes que el observador; afectaba también a F1) y el coste
de los hombres de armas al final de la fila.
Run 71ff5cda: **Intro «Reclutar ejércitos» anunciado y efectivo**; plegado de
F8 correcto. Fallos: el detalle de decisión **no se instaló** (faltaba
`gui/window_decisions_detail.gui` en `tools/dev-common.ps1`; **todo archivo
nuevo del payload debe añadirse a ese inventario**, ahora lo comprueba una
prueba) y Tus cortesanos callaba (argumento `CourtWindow.GetCourtOwner` en
`GetRelationToString`; ahora `GetPlayer`).
Run 40fddfa9: **funcionan Tus cortesanos y el detalle de una decisión**
(lectura completa y Escape a F8). **CK3 falló al cerrar el detalle con
Escape** (volcado `crashes/ck3_20261011_194041`, acceso inválido en
`ck3.exe+0x372b4f3`; sin símbolos). Causa no demostrada; se retiran las dos
novedades sospechosas: la consulta `IsGameViewOpen('decision_detail')` en el
HUD (el juego no la usa; el detalle se detecta solo con `_show`/`_hide`) y la
evaluación de la hoja sin decisión (`Sheet(valid=…)`). Los requisitos dicen
«Cumple/No cumple» (iconos `trigger_*`). **Vigilar el cierre del detalle en
la próxima prueba.** Run a658fd02: **sin fallos**; el detalle se abre y
cierra con Escape varias veces sin volcado; «Cumple» sustituye a «Cumple, opción
no necesaria». Commit autorizado. Alt+1…3 con presos, más adelante.
Ver docs/hojas-principales-0.3.5.md.

## Estado: 0.3.4 experimental, motor de hojas para F3–F8

Petición del jugador: implementar F3, F4, F5, F6 y F8 con poco esfuerzo.
Decisiones: primero solo lectura; las teclas peligrosas del juego se
**anuncian** (Intro levanta todos los ejércitos en F3, Alt+1…3 son acciones en
masa de la Prisión en F5, Intro toma la decisión en su detalle). 0.3.2 y 0.3.3
ya se usaron en la rama retirada. Evaluación en
docs/evaluacion-reutilizacion-2026-10-10.md (comparación de las cinco).
**Registro** `tools/campaign_sheets.py`: una hoja nueva es una línea más su
módulo; de él salen aperturas, `peers`, orden frente al panel,
`NATIVE_BLOCKER`, `PARENTS`, `OUTBOXES`, limpieza, generación y la entrada
`sheets` del manifiesto, que la compañera lee sin código por hoja. Motor:
`NestedRows`, `Scalar.action`, `Rows.available`, cesión ante ventanas nativas
para cualquier hoja (`yields`), `NativeKey` (aviso `nativekey`) y auditoría de
atajos por tecla física con herencia de tipos (`build_mod` rechaza conflictos
no declarados). Utilidades en `tools/gui_expr.py`; reconocimiento en
`tools/survey_window.py`; arnés `tests/sheet_harness.py`. Salida de F1, F2 y
Pistas idéntica salvo el orden del vigilante de Alt+Z en `meta_info` y de la
limpieza en `frontend_main.gui`. 433 pruebas y 25 de instalación aprobadas.
Run 2246f8b9 (sesión ca3ae86f): **regresión sin fallos** en Pistas (grupos,
Alertas, Intro con aviso de ventana nativa y vuelta a Campaña), F1 (categorías,
Intro sobre el regente, Retroceso sin historial), F2 (Resumen, Dominio en ambos
sentidos, Ingresos, pestañas pendientes), F2 → F1 → F2 sin «Campaña» y F1 con
Alt+Z abierto; 2051 eventos sin errores de decodificación, sin
`console.cpp:1245` y sin errores del mod en `error.log`. No se probaron Tab
sobre F2 ni desplegar posesiones vacías (salida idéntica a 0.3.1). Ver
docs/motor-hojas-0.3.4.md.

## Hallazgo (10 de octubre de 2026): Intro en el menú principal

La 0.3.3 del menú de pausa (rama `trabajo/menu-pausa-0.3.3`, retirada; `main`
volvió a 0.3.1) dejó a Intro sin efecto en Continuar y Nueva partida. Sondas
físicas A, B, C y C1 sobre 0.3.1: la causa son los atajos puestos en controles
**nativos creados por el código de Configuración** (casilla, botón de acción):
se quedan la tecla en el menú principal aunque su `enabled` sea falso. Los
receptores propios con `enabled` falso no (raíz de Configuración y del menú de
pausa). **Regla:** no poner `shortcut` en controles nativos de Configuración y
comprobar Continuar y Nueva partida antes de entregar atajos en ventanas que
existen ocultas en el menú principal. Ver docs/sonda-intro-menu-principal.md.

## Estado: 0.3.1 experimental, Pistas y alertas (Tab), sonda

Plan y decisiones del jugador en docs/plan-pistas.md: marcar leídas solo con
Alt+R; Supr descarta y Mayús+Supr restablece; tooltips con «Intro/Supr» en vez
de clic; alertas como segunda categoría; «Nueva pista»/«Nueva alerta» en
Campaña. Foco `suggestions` con el motor de hojas (`tools/suggestions_panel.py`)
en la raíz `notifications_suggestions` (contexto `ActionItemHandler`, tipo);
alertas en `ingame_topbar`. Protocolo AACA1 (AACP1 ya era de provincias),
buzones `aac_suggestions_outbox` y `aac_suggestions_notify`. `aac_sg_top`
ordena panel frente a F1/F2 por flancos; `CHARACTER_OPENED`, `REALM_OPENED` y
sus `peers` incluyen el panel. Ocultas (descartadas, alertas saliendo) se
saltan con marcas `/f` y `/b`. Sin módulos nuevos en la compañera. Comprobado
técnicamente; **pendiente de instalar y de prueba física**. Incógnitas: Alt+R
frente a `hud_faith`, qué abre cada Intro, panel con F1/F2 visibles.
Run 143a6d8b: **funcionan** Tab, lectura, recorrido, bordes y Supr; Intro abrió
«Concertar matrimonio» (sin accesibilidad) y cerró el panel. Corregido: Alt+R
abría la Fe (se ceden los dos `hud_faith` con `enabled` y un receptor propio
llama a `MarkAllItemsAsRead`), «Descartada» leía la descartada (espera de
cuatro pulsos y vigilante de ~1 s), avisos falsos al cargar (4 s de base),
Intro mudo («Activada») y «11..». Pausa de ~34 s del juego sin causa del mod.
Run 2b0c6604: **funcionan** Alt+R («Todo leído», sin Fe), «Activada», sin
avisos al cargar, F1 desde una pista y vuelta al panel. **Fallo grave**: con
«Negociar alianza» abierta tras cerrar F1, el panel tenía el foco y el Intro
fue al botón primario nativo (`button_primary` lleva `shortcut = confirm`).
Ahora `SUGGESTIONS_OPENED` excluye `IsCenterWindowOpen`,
`IsInteractionConfirmationWindowOpen` e `IsMapInteractionConfirmationWindowOpen`
(globales) y el panel avisa antes de ceder. Volver al panel conserva la pista
(identidad `aac_sg_session` por apertura).
Run 8fbe4763: **funciona** el aviso con matrimonio y tutor, y la vuelta con la
misma pista. Corregido: «Campaña» tapaba el aviso (foco `native`, sin anuncio,
aceptado como libre por las hojas; vuelta a Campaña al cerrarse todo) y la Corte
con «Nombrar médico personal» no bloqueaba (se añaden ventanas derechas, a
pantalla completa e izquierdas salvo F1/F2). Pendiente de prueba física.
Ver docs/pistas-0.3.1.md.

## Estado: 0.3.0 experimental, Mi señorío (F2), sonda

Plan revisado contra el juego (docs/plan-mi-senorio-f2.md). Motor común de
hojas en `tools/sheet_engine.py`; F1 migrada sin cambios (salida generada
idéntica byte a byte). F2: foco `realm` desde el HUD con
`IsGameViewOpen('my_realm')` y sin F1 abierta (`aac_cs_open`), pestaña por la
variable nativa `bookmark`, protocolo AACR1 con el analizador de AACF1, buzón
`aac_realm_outbox`. Resumen, Dominio anidado lineal (ducado, condado,
posesiones, vacías; marcas `/last` y `/next` resueltas por el widget que tiene
los datos), Ingresos (Dominio y Súbditos) y «Lectura pendiente» en Súbditos,
Leyes y Sucesión. Intro: señor → F1; posesión → `HoldingItem.OnClick`;
vacías → `ToggleExpanded`. La vista de condado solo se da por anunciada con
foco Campaña. Poca verbosidad por petición del jugador. Comprobado
técnicamente.
Run ad098774: **funcionan** apertura, Resumen, Dominio en ambos sentidos,
despliegue e Ingresos; réplica sin errores. Corregido: traspaso directo de
foco F1 ↔ F2 (`peers`, sin «Campaña» intermedio), «Desplegadas/Plegadas»
solo, ingresos con total y orígenes no nulos (coma, levas enteras), control
duplicado y Mayús+V de condado, posesión, oro y señor.
Run 9394d473: funcionan F2 → F1 directo, «Desplegadas» y los ingresos.
Corregido: «Campaña» doble al cerrar cualquier hoja (último latido del
observador sin foco subía la generación), F1 → F2 por Campaña (soltar exige dos
pulsos sin ventana) y spam de `GOVERNMENT_ADJECTIVE_ICON` en F1 (se retira
`GetRealmOrDomicileTooltip`). Run 1bb5c719: **confirmado por el jugador**;
F1 → F2 directo, «Campaña» única al cerrar, error.log sin errores del mod,
sin console.cpp:1245; commit autorizado.
Ver docs/mi-senorio-0.3.0.md.

## Estado: 0.2.10 experimental, resumen de campaña (Alt+Z)

Petición del jugador: un menú pequeño con los valores de la pantalla de
campaña. Alt+Z abre en el Oro y vuelve a cerrar («Resumen cerrado»);
Arriba/Abajo recorren oro, tesoro, bienes de trueque, prestigio, piedad,
provisiones, influencia, renombre, grey, soldados con calidad del ejército,
límite de dominio, fecha, velocidad y pausa (los condicionados solo si el
juego muestra su casilla); en el borde se repite; Escape también cierra. Es
una capa del foco `campaign` (`aac_summary_open`), no un foco propio, para no
bloquear eventos, F1 ni provincias. Atajos y productores en la raíz nativa
`ingame_topbar` (`InGameTopbar` es un tipo), vigilante de cierre en
`meta_info`; un productor por valor porque `Select_CString` no cortocircuita.
Protocolo AACS1, buzón `aac_summary_outbox` en el emisor único; analizador en
`protocol.py` (sin cambio de inventario). La Z nativa cede también con Alt.
Run b08952f1: **confirmado por el jugador**; sin errores AACS1 ni de consola,
Escape cerró sin rastro de menú de pausa. Se omiten los iconos de nivel
`dynasty_prestige_icon_N`/`army_quality_icon_N` y se añaden Alt+V (repetir) y
Mayús+V (tooltip nativo: `Get…TooltipWithBalance`, desgloses, progreso de
nivel, tooltip militar y de dominio). Run d29b1d49: **confirmados Alt+V y
Mayús+V**; corregido el limpiador de enlaces `#TOOLTIP:CLAVE ` sin argumentos
(compartido con F1), que dejaba la clave en el tooltip del dominio. Run
64df34ac: **confirmada la corrección**, sin errores; commit autorizado.
Ver docs/resumen-campana-0.2.10.md.

## Estado: 0.2.9 experimental, ficha de personaje (F1) navegable

Decisiones del jugador: Arriba/Abajo elementos, Re/Av Pág categorías, foco
propio que quita el de Campaña, Intro sobre retratos abre su ficha y Retroceso
vuelve. Como las pestañas conservan la parte superior, hay zona fija (Identidad,
Rasgos, Habilidades/fe/cultura, Personas clave, Señorío y recursos, Títulos,
Derechos, Diplomacia) y zona de la pestaña activa (subgrupos nativos con sus
condiciones). Ctrl+1…4 y Retroceso son atajos nativos (`tab_N`, `go_back_2`
de `button_back`); el mod solo anuncia. Foco `character`, protocolo AACF1,
buzón `aac_character_outbox` en el emisor único; el HUD devuelve el foco al
cerrar (`_hide` o dos latidos perdidos). «1/5» es la legitimidad. Implementado
y comprobado técnicamente; **pendiente de instalar y de prueba física**.
Run 57452cd1: la compañera no arrancó (faltaba `character_sheet_model.py` en
el inventario de `tools/dev-common.ps1`); corregido y cubierto por prueba. Todo
módulo nuevo de la compañera debe añadirse a ese inventario.
Run 0e2b8be8: F1 abrió la ficha (marca `character_window.cpp:1040`) sin AACF1:
un widget hijo ya visible con la ventana cerrada no dispara `_show` al abrirla.
La toma de foco pasa al HUD con la marca `aac_cs_open` del `_show` nativo.
Run 7ee7ae27: **confirmada por el jugador** la lectura y navegación de F1 y las
pestañas; corregidos los códigos de formato no catalogados (salud, diplomacia),
las cuentas «Hijos ()» y el nombre de Cortesanos. Faltan Intro, Retroceso,
Mayús+V y Alt+V.
Run d3e9cc6f: **confirmados Intro, Retroceso y Mayús+V**. Iconos con variantes
por fe/nivel resueltos en la compañera; al abrir se lee «Nombre. N años» con
«(muerto)»; detalle de relación en personas. Retraso de 15 s del juego en una
apertura y dos Retroceso sin efecto, pendientes.
Run 8ab339ae: sin errores AACF1. «Destreza» en lugar de «Proeza», relación
detallada con comas y observador aligerado (pulso de 3,3 KB; trabajo en
`aac_cs_work`) tras retrasos de 1–2 s. Retroceso con historial aún sin explicar.
Run ca4deb83: **regresión**, F1 calló: el `_show` de un hijo de character_window
no se dispara. Nada de la ficha puede depender de él; el trabajo pesado va en un
ciclo de 0,2 s visible con el foco.
Run 2c4f7103: **confirmada la corrección**; navegación sin retrasos.
Ver docs/ficha-campana-0.2.9.md.

## Estado: 0.2.8 experimental, Intro sobre Continuar

**Run f52579ef: la primera versión falló** (Intro con foco en Continuar inició Nueva
partida: el `shortcut` dinámico no se reevalúa; no usarlo para Intro). Ahora Intro
usa receptores fijos `aac_confirm_continue`/`aac_confirm_new` (hijos del botón
original, `shortcut = confirm`, `enabled` por foco, `new_game.confirm_receiver`);
`aac_block_confirm` cede con `enabled` y Alt+C sigue bloqueado. **Run e38eea26: Intro
funciona.** El aviso no puede salir de un callback de la GUI (el menú se destruye al
cargar y el mensaje llega al volver); la compañera lo emite con la marca nativa
`Setting idler 'Load Save'` de debug.log (`LoadWatch`; run 061f3ec8: debug.log se vuelca con retraso, así que el aviso se da al pulsar
Intro con Continuar habilitado y la marca solo confirma). Se admiten `campaign`/`event`
como ventana AACD1 (16 errores en el menú). Se conservan OnContinue y la condición de DLC ausente. La compañera
anuncia «Continuando partida» solo con el callback AACD1 `main_continue`. Comprobado
técnicamente; pendiente de prueba física: carga, «Campaña» y reloj tras cargar, y si
el atajo dispara `_mouse_release`/PreContinueSaveCheck. Ver docs/continuar-0.2.8.md.

## Estado: 0.2.7 experimental, diez vecinas con Ctrl+Mayús+1…0

Run 0eaa2311 confirmó con lector Ctrl+Mayús+1 desde la capital y dentro de la
vista de condado (navegación encadenada Itil > Uzen > Jambalar > Samar) y Alt+X.
0.2.7 genera las diez casillas: localización personalizable por casilla
(destino, baronía, rumbo), una clave por valor distinto con MurmurHash3 sin
colisiones, un productor por casilla y la segunda pulsación selecciona aunque
llegue antes de publicar la primera. Mar y casilla vacía no abren. Observado
en 0eaa2311: pulsaciones sin respuesta ~8 s al principio de la campaña, sin
causa demostrada. Confirmada por el jugador en 33f3da96 sin fallos.
Ver docs/vecinas-0.2.7.md.

## Estado: 0.2.6 experimental, sonda de provincias (condados)

Decisiones del jugador: provincia = condado; vecinas en sentido horario desde
el norte en Alt+1…0, anunciando solo nombre y rumbo; mares anunciados pero no
seleccionables; sin vista abierta se parte de la capital; la vista de
provincia es foco Campaña; Alt+números, Alt+X y Alt+V solo en Campaña;
doble pulsación con Alt mantenido selecciona. La GUI no expone vecindad: el
generador la calcula desde provinces.png, definition.csv, default.map,
adjacencies.csv y landed_titles y la entrega como localización personalizable
de solo lectura (sin efectos de script). Run 6accfbbe: Alt+X, Province.Custom,
GetTitleByKey dinámico y OpenGameViewData confirmados; en la vista de condado
Alt+1…0 son las casillas de edificio (sub_tab_N) y ganan al mod, así que el
jugador eligió Ctrl+Mayús+números (pendiente de prueba). Las claves de
localización usan MurmurHash3 x86 de 32 bits: el generador evita colisiones con
las 332.206 claves del juego. Se conservan «tú» y «Condado de». Corrige epidemic_icon.
Ver docs/sonda-provincias-0.2.6.md.

## Estado: 0.2.5 experimental, foco de campaña y reloj sincronizado

Prueba 0.2.4 (run 021e45a9): transporte sin errores console.cpp:1245 y teclas
del reloj anunciadas, pero con un paso de retraso. «Campaña» no se publicó.
Tras Intro en la Contienda ibérica no llegó ningún mensaje y la compañera
siguió absorbiendo teclas. Causa del foco: TimelineWidget es un tipo, no global
(data_types); solo existe en timeline_widget, nunca en meta_info. 0.2.5 usa un
latido del reloj, publica el reloj al observar el cambio (o ~1 s) y libera el
teclado si en 3 s no llega mensaje tras Intro.
Confirmada por el jugador en 976f5313: «Campaña», reloj y regreso tras evento.
En observación: un Espacio rápido sin anuncio y otro 7 s tarde (posible retraso
de CK3). Ver docs/correccion-campana-0.2.5.md.

## Estado: 0.2.4 experimental, emisor único de consola en campaña

La sesión 4d71a575 (0.2.3, partida de 1066 sin evento) muestra 17 pulsaciones
de Espacio/Z/X/Shift+Z con callback nativo, pero 16 errores console.cpp:1245
y un solo AACT1: los marcadores AAC_CLOCK_INPUT1 y AACT1 colisionaban. Nunca
se ha publicado el foco «Campaña». 0.2.4 retira toda llamada a consola del
reloj, usa un único emisor en meta_info (widget propio, separado del ciclo de
foco, pulso de 0,1 s, on_finish, prioridad transición > reloj > evento) y
reenvía una vez el último mensaje; la compañera descarta los duplicados.
Se corrigen acentos dañados en build_mod.py. Probada en 021e45a9: cero errores
de consola. La hipótesis del widget compartido no explicaba el foco (ver 0.2.5).
Ver docs/correccion-transporte-0.2.4.md.

## Estado de eventos: 0.2.3 experimental

El emisor persistente debe ser hijo de la raíz nativa meta_info. La raíz nueva
introducida en 0.2.2 impedía los mensajes de campaña/evento; 0.2.3 conserva el
conjunto de raíces del HUD y recupera su envío. La sesión 80a21200, run_id
e21a0b10-86b7-4166-a727-5e28761cd3ed, confirma lectura de descripción completa,
título, opción y consecuencias expandidas, sin errores de decodificación.
La primera lectura sigue siendo la descripción. Tras Intro no se observa
regreso a campaña y Shift+Z sigue bloqueado por el foco de evento. Hay 20
errores de reentrada de consola. No dar por validado el cierre/activación ni
el título inicial. Ver docs/correccion-eventos-0.2.3.md; conservar sus registros.

## Antecedentes: 0.2.2 experimental

La sesión del jugador 7a115947 detectó dos rechazos del texto de la Contienda
ibérica (formato U+0015 S), localización sin contexto y falta de título/regreso
a campaña. 0.2.2 corrige el formato y los escapes GUI, captura los valores de
contienda antes de Localize y serializa mensajes mediante un emisor persistente
independiente del reloj. El replay de los 15 mensajes reales ya no da errores.
Ver docs/correccion-eventos-0.2.2.md. La prueba física nueva sigue pendiente;
no dar por validado el título ni el cierre a partir del replay.

La nueva lista de eventos, los focos campaña/evento y el bloqueo de teclas
están implementados; no dar por confirmada su navegación física con NVDA.
Consultar docs/eventos-0.2.1.md y tests/test_events.py antes de modificarla.
La expansión se observa con PdxGuiFoldOut y event_tooltip; las consecuencias
son filas independientes. Intro usa EventOption.Select y valida el foco y
los datos vivos. La protección de repetición mantiene el bloqueo hasta soltar
Intro, incluso entre dos eventos. Conservar la cesión de atajos mediante
 enabled, los contratos congelados y la migración del inventario anterior.

**0.2: Z/X confirmados en 621d0533; commit autorizado por el jugador.**
La prueba 0.1.55 registra cinco anuncios de velocidad 4/3/2/1/2, dos Shift+Z
y un Espacio, todos con pulsaciones físicas sin repetición. La pausa por
La Contienda ibérica sigue tras retirar pausa manual y se anuncia como tal.
46 anuncios Tolk aceptados; protocolo/voz sin errores, stderr y gui_warnings
vacíos. Treinta errores nativos anteriores a campaña, sin errores funcionales
del mod. El punto duplicado tras d. C. se corrige para 0.2; ocho pruebas del
reloj pasan, incluida regresión con fecha real. Se conserva 0.1.55 en la
identidad de la prueba y 0.2 en la entrega. No extender confirmación a límites
sin cambio, velocidad 5, tecla mantenida, sucesión ni puntuación corregida.
0.2 instalada y verificada: 20 archivos, sesión 29f01c87; juego cerrado,
sin arrancarlo ni reiniciar registros.
Véase docs/validacion-velocidad-0.1.55.md y JSON. No reiniciar logs de esta prueba.

**Numeración acordada con el jugador el 6 de octubre de 2026:** la siguiente
entrega comienza la serie **0.2**, porque el desarrollo ya está dentro de la
partida. La prueba en curso corresponde a 0.1.55; conservar esa identidad en
su revisión y evidencia. Aplicar 0.2 a la próxima entrega de implementación.

**0.1.55 instalada: anuncios Z/X.** OnDecreaseGameSpeed/OnIncreaseGameSpeed
siguen siendo las acciones; el publicador del reloj lee GetCurrentGameSpeed
tras el callback y AACT1 speed_down/speed_up anuncia solo Velocidad N.
Cada solicitud incrementa revisión, incluidos los extremos sin cambio.
Receptores Z/X separados de otros atajos, con sonidos y tipo nativos;
Shift+Z conserva su cesión mediante enabled. Siete pruebas del reloj y 21
regresiones pertinentes pasan. Verificados 20 archivos instalados y contrato
de arranque, sesión 621d0533. CK3 cerrado al instalar; no se arrancó ni se
reiniciaron registros. Pendiente de prueba física; no extender la confirmación
de 0.1.54. Véase docs/velocidad-0.1.55.md y su evidencia JSON.

**0.1.54 probada: reloj confirmado en 594508aa.** El jugador confirma la
prueba. Cuatro Shift+Z físicos publican fecha, velocidad y pausa; dos Espacios
anuncian Corriendo y En pausa. Fecha avanza de 1 a 2 de enero de 867; velocidades
3 y 5 observadas, ningún callback decrease_z por Shift+Z. Cuarenta anuncios Tolk
aceptados, seis del reloj; protocolo/voz sin errores, stderr y gui_warnings vacíos.
766 cabeceras de errores nativos anteriores a campaña, principalmente
FRONTEND_CONTINUE_TT. Sin errores funcionales del mod. Detalle menor registrado:
punto duplicado tras d. C.; no se modifica código en la revisión. CK3 sigue
abierto y respondiendo. No extender a velocidades 1/2/4, Z sola, evento/sucesión,
tecla mantenida u otros modales. Véase docs/validacion-reloj-0.1.54.md y JSON.

**0.1.54 instalada: reloj de campaña.** Shift+Z consulta fecha, velocidad
1-5 y pausa efectiva. La GUI original no tiene receptor _shift_z; el generador
repite esta comprobación. Espacio conserva OnPause y solicita leer el resultado
tras el callback nativo, respetando pausa por evento y sucesión. El adaptador
vive dentro de timeline_widget, solo con partida iniciada de un jugador;
ningún getter de campaña se introduce en el frontend. AACT1 llega a Tolk sin
modificar Focus ni WindowStack. Z conserva OnDecreaseGameSpeed en receptores
separados, que ceden Shift+Z mediante enabled. AAC_CLOCK_INPUT1 registra los
callbacks de consulta, pausa y Z. Verificados los 20 archivos instalados y
el contrato de CK3; seis pruebas específicas y 25 de instalación aprobadas.
No se arrancó CK3 ni se reiniciaron registros. Pendiente de prueba física;
no dar por confirmado el despacho de Shift+Z ni los anuncios en campaña.
Véase docs/reloj-campana-0.1.54.md y su evidencia estructurada.

> **Recordatorio prioritario:** para liberar un atajo entre controles de CK3, deshabilitar el receptor competidor con `enabled`; cambiar dinámicamente su `shortcut` a `tab_14` falló y seguía capturando la tecla.

**0.1.53 probada; inicio de campaña confirmado en 32322ea6.**
El jugador confirma inicio exitoso y aporta captura de campaña pausada.
Ctrl+Intro físico a las 03:40:07 UTC desde lobby_character, c_oriel/14060;
una marca AAC_START1 aceptada. 68 anuncios Tolk aceptados, cero errores de
protocolo, stderr y gui_warnings vacíos; CK3 abierto y respondiendo.
Revisión hasta 03:47:30 UTC. 27 errores nativos anteriores al inicio y
avisos river_node, sin errores observados del mod. Commit autorizado por
la condición del jugador. No extender a aviso sin selección, inicio desde
destacados, bloqueo nativo ni accesibilidad de campaña.
Véase docs/validacion-empezar-0.1.53.md y evidencia JSON.

**0.1.51 probada; revisión sin bugs del mod en `11bb04ed`.**
El jugador indica «Listo»; 54 anuncios Tolk aceptados, cero errores de
protocolo y stderr vacío. Dos descripciones de Hasan 13641 conservan
ventaja +2 en desierto y tierras áridas. Snapshot obsoleto rechazado por
protección; recorrido continúa. Errores nativos de localización, historia,
sucesión, tutorial y dogma bloqueado por DLC, sin GUI/animaciones.
Revisión hasta 01:53:21 UTC con CK3 abierto. Commit autorizado por la
condición del jugador. No extender a X/Z ni Alt+R nuevos en esta sesión.
Véase `docs/validacion-ventaja-0.1.51.md` y evidencia JSON.

**0.1.51 instalada: descripción de ventaja en rasgos corregida.**
El rechazo de `advantage_icon` en `44a94cd5`, Hasan 13641, silenciaba
la descripción. Se admite el icono concreto; conserva ventaja +2 en
desierto/tierras áridas sin repetir etiquetas ni perder efectos. Los 77
mensajes AAC5 reales pasan; 35 pruebas pertinentes aprobadas. Verificados
los 19 archivos del perfil habitual, generación `4cfbd0ef`, sin arrancar
ni modificar registros. Pendiente de nueva prueba física; commit sigue
condicionado a revisión sin bugs. Véase `docs/ventaja-rasgos-0.1.51.md`
y su evidencia JSON.

**0.1.50: log revisado en `44a94cd5`; commit retenido por bug.**
97 anuncios Tolk aceptados, un rechazo de descripción por `advantage_icon`
en ficha de personaje 13641 (`c_qazwin`), stderr vacío. Se observan seis
cambios X/Z en mapa y Alt+R desde mapa/geografía, con retorno a Estepa.
Dos inventarios de Reglas se interrumpen por cierre; no prueban fallo de
inventario completo. No extender a edición verificada, extremos ni atajos
desde ficha. No se modifica código en esta revisión. Véase
`docs/validacion-reglas-dificultad-0.1.50.md` y su evidencia JSON.

**0.1.50 instalada: Reglas y dificultad en Elegir otro personaje.**
Alt+R reutiliza OpenGameRules y el adaptador existente; reglas admite origen
en lobby, geografía y ficha, con retorno por identidad. X/Z solicitan el nivel
superior/inferior entre Muy fácil y Muy difícil, sin vueltas en los extremos.
Prev/Next busca el destino observado sin aplicar opciones intermedias;
ApplySettings se ejecuta una sola vez y se lee después. El mapa transporta
identidades de Reglas; fondo y respaldos Escape ceden mediante enabled.
No cambiar el HUD por un conflicto de Alt+R no demostrado en esta superficie.
Solo elección inicial de un jugador; pendiente de prueba física.
Pasan 261 pruebas generales, 12 específicas finales y 25 de instalación.
Verificados los 19 archivos del perfil habitual; juego cerrado y registros
anteriores sin cambios. Generación `a01af501`.
Véase `docs/reglas-y-dificultad-lobby-0.1.50.md`.

**0.1.49 instalada: iconos y DLC recomendado.** Corregidas etiquetas de iconos
duplicadas/pegadas: comparar solo texto contiguo completo tras retirar
formatos; conservar iconos sin etiqueta y los efectos. Los 116 mensajes de
`77e73d08` pasan en reproducción. Alt+V añade `dlc_recommendation` al final
de Identidad: `IsBetterPlayedWithTGP(Character)` y `pdi_better_with_tgp`,
como `multiplayer_types.gui:2071`, separado de HasDifficultyInfo. Si no
hay aviso, indicarlo. Pasan 249 pruebas Python y 25 de instalación; verificados
los 19 archivos del perfil habitual, sin arrancar ni cambiar los registros.
Pendiente de prueba física; véase
`docs/iconos-y-dlc-0.1.49.md` y su evidencia JSON.

**0.1.48 probada; log revisado en `77e73d08`.** 128 anuncios Tolk
aceptados, cero errores de protocolo/GUI/animaciones y stderr vacío. Se
observan rasgos y descripciones, Shift+V general, género y orientación de
Nanzhao/Fujian. No se observan Situación como campos individuales ni fichas
de cónyuge/heredero. Queda un defecto menor: etiquetas de iconos repetidas
o pegadas («Administración: Administración», «refinadoRefinado»). Commit
pendiente por la condición de no encontrar bugs. Véase
`docs/validacion-ficha-0.1.48.md` y su evidencia JSON.

**0.1.48 instalada: paridad de datos de Alt+V y Shift+V.** `f77994eb`
contiene 19 rechazos: realización espiritual (16), influencia (1), tiempo (1)
y V; de herencia (1). Los 147 mensajes reales pasan tras admitir esos formatos.
Alt+V añade género, orientación sexual y nombre de nacimiento a Identidad;
Situación añade ubicación/encarcelamiento e información adicional. Getters
compartidos con Shift+V y condiciones nativas conservadas. Pendiente de prueba
física. Véase `docs/ficha-y-tooltip-0.1.48.md` y su evidencia JSON.

**0.1.47 instalada: revisión de Shift+V en `53594273`.** Veinte errores
silencian descripciones/consultas por TENET, gold_icon y virtue_icon. La GUI
publica el texto; no atribuir a despacho ni carga de rasgos. Los 129 mensajes
reales pasan al admitir esos formatos concretos. Cónyuge/Heredero siguen
consultando el tooltip del gobernante principal; sus fichas no están vinculadas.
Sarica y Batir son nombres observados, no fichas abiertas. Pendiente de prueba
física de la corrección; véase `docs/tooltip-rasgos-0.1.47.md` y evidencia JSON.

**0.1.46 instalada; 0.1.45 confirmada en `6c1fedfd`.** El jugador confirma
funcionamiento; nombres de rasgos y Dificultad Normal observados para Causantín
15162 y Rhodri 12538. 102 salidas Tolk aceptadas; sin errores GUI/animaciones
y stderr vacío. Cinco errores silencian descripciones: iconos de estrés son
el primer rechazo, pero hay quince iconos nuevos y otros formatos de rasgos.
Los 60 mensajes reales pasan tras corregirlos; conservar signos y efectos.
No extender la confirmación a estas descripciones corregidas. Commit pendiente
porque la condición del jugador exige no encontrar bugs en el log.
Véase `docs/descripciones-rasgos-0.1.46.md` y su evidencia JSON.

**0.1.45 instalada: fallo de rasgos revisado en `4c6ef817`.** Haraldr 31280: seis
mensajes Cargando, ningún resultado ni timeout; no atribuir al lector.
Inicializador solo `_show` y relojes vacíos corregidos con creación/condición
idempotentes y callback NOP. El motor registra tres animaciones sin propiedades;
no hay traza de índice/propietario que permita afirmar dónde se detuvo el búfer.
Las pruebas previas invocaban `_show` directamente. Un error de Shift+V procede
del enlace PROVINCE, ahora admitido por formato numérico específico; 34 mensajes
reales conservados. Dificultad usa el getter global AccessGameRules. Pendiente
de nueva prueba física; véase `docs/rasgos-0.1.45.md` y su evidencia JSON.

**0.1.44 instalada: ficha del gobernante y decodificación corregida.** Sesión `06b84385`:
apertura de Harold, ID 32399, y lectura de nombre/edad/persona/rito/linaje/
título/heredero. Nueve errores silencian cultura, cónyuge, herencia y tooltip.
28 mensajes reales reproducidos sin errores tras admitir sus enlaces
numéricos concretos y marca L. Cultura, rito y casa siguen los getters de las
etiquetas originales. Rasgos: GetTraitIndices + IsPersonality, publicación
atómica por ID/generación/tamaño; GetFullDescription con Character y Rite.
Nueva categoría Rasgos, Shift+V lee descripciones; incorpora dificultad de
partida y dificultades del personaje. Orientación/ubicación/nombre de
nacimiento del tooltip consultan getters con contexto, evitando Localize
sin Character. Pendiente de prueba física de esta corrección. No atribuir
el recorrido de Harold a rasgos ni a los textos corregidos.
Véase `docs/ficha-completa-0.1.44.md` y su evidencia JSON.

**0.1.43 instalada: corrección de consulta y fichas por contexto.** Sesión `58c8d863`:
cinco Alt+V y tres Shift+V físicos, selección observada de Harald/Svend,
cinco avisos de fallo y ninguna apertura de ficha. Solo destacados; no
atribuir a esta sesión un conflicto probado con el lobby. `aac_bm_dispatch`
conserva el último anuncio: esperar que esté vacío bloqueaba la confirmación.
Regresión con el emisor real, antes falla y después pasa. Separación de
receptores por superficie con `enabled`. Ficha de mapa ligada al
`LobbyView.GetSelectedPlayable.GetCharacter`, añade señor; conserva vínculo
con título/ID. Shift+V en ficha de destacado lee su tooltip, salvo Relacionados,
que conserva al acompañante enfocado. Plazos por intervalos reiniciados en
cada solicitud, sin finales antiguos. Pasan 228 pruebas Python y 25 de
instalación. Verificados 19 archivos instalados con CK3 cerrado; no se arrancó
ni se reiniciaron los registros. Pendiente de prueba física.
Véase `docs/fichas-por-contexto-0.1.43.md` y su evidencia JSON.

**0.1.42 instalada: titulares y selección enfocada.** Los ducados válidos
sin titular se sustituyen por sus condados al final; se añade el ducado de
origen y se consulta el titular del propio condado, aunque sea rey. Inglaterra
observada: siete ducados y diez condados directos; 40 condados alcanzables.
Alt+V/Shift+V seleccionan primero la fila enfocada en destacados y verifican
el reescaneo antes de leer. En geografía solicitan `DefaultOnCharacterClick`
para el titular y verifican `LobbyView.GetSelectedPlayable.GetCharacter`;
no usan `LobbyView.Control` ni Empezar. La ficha usa `Character`, identidad
con ID vivo y retorno a la misma ruta. Shift+V compone los textos del cooltip
nativo, pues `Character` no tiene `BookmarkCharacter.GetTooltip`.
Pasan 222 pruebas generales y 25 de instalación; comprobaciones finales
enfocadas aprobadas. Verificados los 19 archivos del perfil habitual, sesión
de generación `76619e8d`. No se arrancó CK3. Pendiente de carga/prueba física;
no extender la confirmación de 0.1.41.
Véase `docs/titulares-y-seleccion-0.1.42.md` y su evidencia JSON.

**0.1.41: log revisado antes del commit solicitado por el jugador.** Sesión
`0cbb6ad9`: Nueva partida publica ventana/foco y resumen; después lobby y
geografía. 264 anuncios Tolk aceptados, 260 controles, cero errores de
protocolo/GUI/lector, stderr vacío. Raíz de 21 regiones; recorridas ocho,
subregiones de Persia/África/Europa/Asia y títulos hasta condados, con retornos.
Britania queda dentro de Europa occidental; Asia Oriental tiene dos niveles
con identidades distintas. Malcolm III con apodo aceptado. G, Intro,
Retroceso, flechas, Inicio y Fin observados; Re/Av Pág ausentes. No extender
al tutorial, reapertura de Nueva partida, selección de gobernante o campaña.
Errores de historia/sucesión/religión/tutorial en archivos nativos. Sin
saturación de diagnósticos. Véase `docs/validacion-regiones-0.1.41.md` y JSON.

**0.1.41 instalada: Nueva partida sin foco corregida.** En la sesión
4239464f, el callback nativo abrió Nueva partida y activó bookmarks, pero
window y bookmarks_focus quedaron vacíos; ninguna transición AACW1.
El motor siguió emitiendo callbacks: no atribuir una congelación general ni
el fallo al filtro geográfico. La apertura solicita explícitamente inicializar
la ventana efectiva; trigger_on_create cubre creación y _show sigue cubriendo
transiciones. Inicialización idempotente, con revalidación de pantalla/modal.
Prueba automatizada sin _show de observadores, con y sin tutorial, reapertura
y duplicados. Verificados 19 archivos. Pendiente de prueba física con lector.
Véase `docs/correccion-nueva-partida-0.1.41.md` y su evidencia JSON.

**0.1.40 instalada: jerarquía y ordenación de regiones.** 21 regiones raíz,
52 anidadas y 627 excluidas de las 700 definiciones. Se añaden las exclusiones
board_game_fidchell_region, sea_mediterranean_sea, sea_atlantic_ocean y
sea_north_atlantic. Se conserva sea_black_sea. Solo las relaciones nativas
retiran duplicados de la raíz; las regiones menores siguen dentro de sus padres.
Orden descendente por subregiones inmediatas visibles, estable en empates.
Las dos Asia Oriental son world_asia y su hija world_asia_east, ambas conservadas.
Verificados 19 archivos instalados. Pendiente de prueba física con lector.
Véase `docs/organizacion-regiones-0.1.40.md` y su evidencia JSON.

**0.1.39 instalada: aclaración del filtro `world_*`.** El jugador se refiere a los
nombres anunciados literalmente como `world_asia_shiwei_steppe` o
`world_africa_north_east`; conservar Britania, Germania y Europa occidental.
Nunca filtrar todas las claves internas `world_*`. Se identificaron diez claves
sin localización en los nueve idiomas de CK3 1.20.0.3; se excluyen por lista
explícita revisada y probada. También se añaden los nueve terremotos,
`*_jure_region`, `paddy_fields_region` y regiones sin condados alcanzables.
Resultado: 77 visibles, 623 exclusiones. Pendiente de prueba física.
Véase `docs/filtrado-nombres-tecnicos-0.1.39.md`.

**0.1.38 instalada: revertidos los filtros añadidos en 0.1.37.** El jugador
indicó que habían filtrado demasiado. Se recuperan las 130 regiones de 0.1.36,
con 570 exclusiones iniciales. Vuelven terremotos, `world_*`, `*_jure_region`,
`paddy_fields_region` y regiones vacías. No reaplicar la ampliación retirada
sin una nueva decisión del jugador. Pasan 29 pruebas geográficas; geografía y
contratos semánticos idénticos al payload 0.1.36. Verificados 19 archivos
instalados. Pendiente de prueba física. Véase `docs/reversion-filtros-0.1.38.md`.

**0.1.37 histórica (revertida en 0.1.38): filtro ampliado a 13 regiones.** Se añaden `world_*`,
`*_earthquake_region`, `*_jure_region`, `paddy_fields_region` y regiones sin
condados alcanzables. El jugador aclaró que las regiones con territorios
directos deben conservarse. Se ocultan también las cadenas vacías. Cuatro
agrupaciones marítimas conservan `c_magadha` según el contrato local; no
descartarlas solo por su nombre. 687 exclusiones, 700 definiciones de motor.
Pasan 208 pruebas Python (29 geográficas); verificados 19 archivos instalados.
Pendiente de prueba física. Véase `docs/filtrado-regiones-0.1.37.md` y su evidencia.

**0.1.36 instalada: regiones filtradas por claves originales.** Se muestran
130 de 700 definiciones; 570 excluidas por los prefijos solicitados, sufijos
`_nomad_area`/`_river_region` y clave `global_flood_region`. Incluye 32 ríos.
El filtro se aplica en todos los menús; las agrupaciones ocultas conservan sus
territorios dentro de las regiones admitidas, sin añadir condados exteriores.
El inventario completo y el conteo vivo de compatibilidad siguen siendo 700.
Pasan 207 pruebas Python y 25 de instalación; verificados 19 archivos instalados.
Pendiente de prueba física del filtro; no extender la confirmación de 0.1.35.
La independencia del idioma usa claves, no supone traducción de mensajes propios.
Véase `docs/filtrado-regiones-0.1.36.md` y su evidencia JSON.

**0.1.35: recorrido confirmado y log revisado antes del commit.** Sesión
`c0f9d43d`: 452 anuncios aceptados, 446 controles, cero fallos funcionales
de protocolo/voz/GUI, stderr vacío. Abajo saturó el contador auxiliar de
diagnóstico en 256 (aviso previsto); 43 anuncios posteriores acreditan que
navegación/voz siguen. No contar callbacks posteriores con ese contador.
Errores nativos de tutorial/historia/sucesión/religión; no errores GUI.
Se observaron G, Intro, Retroceso, flechas, Fin y Re Pág; no ampliar a
Inicio, Av Pág, selección de gobernante o campaña. No revisitaron los tres
titulares con apodos: conservar la reproducción anterior para su corrección.
Véase `docs/validacion-geografia-0.1.35.md` y su evidencia JSON.

**0.1.35 instalada; recorrido de 0.1.34 confirmado por el jugador.**
Sesión `fe7f3814`: cuatro silencios de Noruega (dos), Uppland y Skara.
CK3 publicó el dato, pero el decodificador rechazó el enlace de apodo
`U+0015 TOOLTIP:NICKNAME,<clave>,<id>`. Se admite su formato concreto,
conservando nombre y apodo y rechazando metadatos malformados/desconocidos.
Reproducción completa: 136 controles válidos, cero errores, cuatro recuperados.
Pasan 54 pruebas enfocadas; verificados 19 archivos instalados. No extender
la confirmación humana de navegación a los anuncios corregidos: pendientes.
Véase `docs/apodos-geografia-0.1.35.md` y su evidencia JSON.

**0.1.34: fallo de creación identificado.** La sesión `a6ceeec0` de 0.1.33
emitió `AAC_LOBBY1 created` con la marca de entrada y generación correctas,
pero ninguna marca de `_show` ni inicialización. No atribuirlo a pérdida
de variables ni a conflicto de G. El widget visible al crearse no ejecutó
ese estado. Ahora `trigger_on_create` prepara el adaptador tras construir
sus hijos; `_show` conserva la reapertura. La inicialización es idempotente,
requiere widget vivo y excluye multijugador. Las pruebas anteriores
invocaban `_show` directamente: no acreditaban este ciclo de vida.
Instalada y verificados 19 archivos. Pasan 199 pruebas, incluidas 22
geográficas. La sonda `8f1261ae` comprobó inicialización, abrir 700 regiones,
entrar en Río Amarillo y Reino de Guannei con su titular, retorno por identidad,
cierre y reapertura. Doce controles válidos, cero errores de protocolo o GUI;
hay errores nativos de historia/sucesión/scripts. La sonda invoca callbacks,
no teclas físicas, y no ejecuta Tolk: pendiente de confirmación humana.
Véase `docs/correccion-arranque-lobby-0.1.34.md` y
`docs/evidencia/correccion-arranque-lobby-0.1.34.json`.

**0.1.33 instalada: corrección de inicialización del lobby.** 0.1.32 falló en la
sesión `f86c7b85`: siete G sin modificadores, ninguna transición AACW1 al
lobby/geografía; la captura del jugador sí mostraba el mapa. No se ha aislado
si la marca anterior se perdió o el adaptador no llegó a inicializarse.
0.1.33 usa un bloque explícito en JominiMultiplayerLobby y ciclo de vida de
su widget hijo, sin depender de aac_lobby_requested. Marcas AAC_LOBBY1 en
debug.log identifican created/show_before_init/initialized sin depender del
transporte de voz. Empezar queda bloqueado en un jugador incluso antes de
inicializar. Nombre de acceso y fecha usan etiqueta de navegación y getter
vivo, sin Localize(PICK_ANY_CHARACTER). Pendiente de nueva prueba física;
no dar por demostrada la resolución viva. Pasan 198 pruebas generales y 21
específicas; verificados 19 archivos instalados. Véase
`docs/correccion-lobby-0.1.33.md` y su evidencia JSON.

**0.1.32: entrada y navegador geográfico implementados e instalados.** Desde Personajes,
Derecha llega a Elegir otro personaje; Intro conserva las tres animaciones
nativas hasta OnCustomStart. En el lobby G abre las 700 definiciones de región;
Intro desciende por sus subregiones y títulos de iure originales hasta condados.
Retroceso restaura menú y elemento por identidad; Escape hace lo mismo dentro
del navegador. Nombres y titulares se consultan en el motor. Hay regiones
solapadas, marítimas y sin nombre traducido útil: no inventar una partición.
Empezar permanece protegido; no selecciona todavía al gobernante desde títulos.
Los estados de lobby/geografía usan AACW1/AAC5 y 19 archivos instalables.
Pendiente de carga y prueba física con lector; no extender la confirmación
0.1.31 a esta superficie. Pasan 195 pruebas generales, 19 geográficas tras los
ajustes finales y 25 de instalación. Verificados los 19 archivos del perfil
habitual. Véase `docs/eleccion-geografica-0.1.32.md` y la evidencia
`docs/evidencia/geografia-0.1.32.json`.

**0.1.31 confirmada por el jugador.** Sesión `c3b018d3`: 74 anuncios Tolk
aceptados, cero errores de protocolo, motor, GUI o stderr del lector. Tooltips
de cuatro destacados; ficha de Matilda sin acompañantes y ficha de Murchad
con «hijo. Brian, 18 años» y «tía. Bébinn, 77 años». Diez transiciones de
ventana; el jugador confirmó «Perfecto». No extender a campaña ni Empezar.
Se corrige la referencia antigua Alt+I en metadatos a Alt+V.
Véase `docs/evidencia/validacion-ficha-0.1.31.json`.

**0.1.31: arranque principal y parentescos.** El jugador confirmó 0.1.30;
sesión `206ce0c0` con tooltips de Harald, Guillermo y Malcolm sin errores de
protocolo observados. `dev_start.bat` usa ahora la resolución del perfil
habitual de la ficha; el bat de ficha delega en él. Relacionados anuncia
parentesco, nombre y edad, sin encabezado redundante. Shift+V conserva el
tooltip original. Nueva voz/arranque completo pendientes de prueba humana.
Véase `docs/arranque-y-parentescos-0.1.31.md`.

**0.1.30: Shift+V en destacados.** Consulta GetTooltip de la fila enfocada
antes de seleccionar, mediante su contexto vivo e identidad técnica.
No cambia la selección ni usa el seleccionado como sustituto del enfocado.
Revalida sesión, generación, contexto, modalidad y lista preparada dentro
del callback; conserva Shift+V de relacionados. Pendiente de prueba física.
Véase `docs/tooltip-destacados-0.1.30.md`.

**0.1.29: Alt+V y relacionados individuales.** A petición del jugador se
sustituye Alt+I por Alt+V. Arriba/Abajo recorre acompañantes y Shift+V lee
solo el tooltip del enfocado. Se elimina el campo `related_details`.
Cursor temporal ligado al búfer/propietario/generación; no tratar el índice
como identidad persistente ni seleccionar al hijo como gobernante.
Pendiente de prueba física de los nuevos atajos. Véase
`docs/ficha-teclado-0.1.29.md`.

**0.1.28 instalada: corrección de detalles de relacionados.** El jugador
confirmó oír los hijos en 0.1.27, sesión `bd376690`. Dos intentos de detalles
fallaron porque el decodificador rechazaba U+0015 seguido de `T;`, formato de
título del tooltip. CK3 sí entregó Harald (25), Knud (23), cultura y rito.
Se admite ese formato concreto conservando el texto; 18 pruebas enfocadas
aprobadas, incluida reproducción del mensaje real. Pendiente de nueva prueba
con lector. Evidencia: `docs/evidencia/relacionados-bd376690-0.1.27.json`.

**0.1.27: lectura de relacionados y lemas implementada.** La categoría
Personajes relacionados lee conjuntamente nombres/parentescos y, con Abajo,
tooltips completos de `GetRelatedCharacters`. No es toda la familia ni una
lista de acciones: `bm_portrait` vacía el callback izquierdo. La identidad
publicada es del campo colectivo del propietario; el índice solo serializa
el escaneo. El búfer se invalida por propietario/generación/reapertura/tamaño
y se publica completo; vacío y timeout tienen estados distintos. Pendiente
de prueba viva. Véase `docs/personajes-relacionados-0.1.27.md`.

**0.1.26 instalada, selección y voz breve:** la sesión `7208a992` demostró lectura de
campos del seleccionado por Alt+I, pero también un desfase al pulsar flechas
durante la reconstrucción de la lista después de Escape. La GUI sobrescribía
la identidad a restaurar con una lista parcial; el lector conservaba otro
cursor. Reproducción: volver a Harald y Abajo durante carga acababa en Guillermo;
la corrección llega a Svend. Congelar la identidad de restauración y conservar
los movimientos en orden. AAC4 publica ahora el foco real con contrato
`focus: engine`; no reconstruir un segundo cursor para ese contrato.
La voz de ficha usa etiqueta y valor, categoría solo al cambiar. Se corrigen
los formatos observados de dificultad/gobierno y no se narran estados internos.
Pasan 171 pruebas Python y 23 de instalación/reversión; verificados 17 archivos.
La corrección necesita nueva prueba viva. Subtítulo y una etiqueta relacionada
tienen errores de localización pendientes, sin reconstrucción de datos.
Consultar `docs/correccion-ficha-0.1.26.md` y la evidencia `ficha-7208a992-0.1.25.json`.

**0.1.25: ficha de destacados implementada e instalada el 5 de octubre.**
Alt+I abre nombre, edad y otros campos del `BookmarkCharacter` seleccionado.
Arriba/Abajo recorre campos, Re/Av Pág categorías, Alt+I repite y Escape vuelve.
Reutiliza AAC5, pila de ventanas y Tolk; las identidades incluyen persona y campo.
La GUI deshabilita receptores del fondo mediante `enabled` y protege Empezar.
Pasan 167 pruebas Python (10 específicas de ficha) y 23 de instalación/reversión.
Pendiente de prueba viva: no extender la confirmación de Alt+D a Alt+I ni a datos.
Rasgos, habilidades, relacionados, tooltips adicionales y campaña pendientes.
Usar `dev_start_character_details.bat`; la sonda histórica Alt+D no lee campos.
Consultar `docs/ficha-personaje-0.1.25.md`.

**Antecedente: alternativas de atajo investigadas antes de implementar:**
Ctrl+D está ocupado por el modo de mapa de desarrollo; Ctrl+I se usa en el
editor de nodos del motor. Alt+I es la recomendación tras revisar los ocho
catálogos de atajos y 558 GUI de CK3 1.20.0.3: solo se encontró el alias
`_alt_i`, sin receptor. No se encontró conflicto global en NVDA revisado.
Es evidencia estática; la prueba física de Alt+D no valida Alt+I. El jugador
pidió investigar antes de implementar. Véase
`docs/atajos-ficha-personaje-2026-10-05.md`.

**Carga y Alt+D comprobados en vivo el 5 de octubre:** sesión `1c6a0f84`,
variante `0.1.24-character-callback-probe.1`. CK3 emitió la marca de carga y
contadores 0/1/2; dos pulsaciones físicas sin repetición correspondieron a dos
callbacks, uno por pulsación, en Nueva partida. Tolk aceptó los tres avisos;
errores del motor y lector vacíos. El jugador confirmó: «Sí, escuché los tres».
La carga desde arranque y este despacho
ya están acreditados; no repetir esta fase como bloqueo. Siguiente paso: leer
selección, identidad, nombre y edad conservando la señal independiente.
No acredita recarga en caliente, campos de personaje ni la ficha. Véanse
`docs/sonda-carga-personaje-2026-10-03.md` y
`docs/evidencia/validacion-sonda-carga-2026-10-05.json`.

**Ficha de personaje investigada el 3 de octubre; sin implementación:** el
jugador propuso Alt+D, Re/Av Pág por categorías y Arriba/Abajo por elementos,
con reutilización en campaña. `GameSetup.GetSelectedCharacter` devuelve
`BookmarkCharacter`, sin rasgos/habilidades ni conversión directa a `Character`
en el contrato revisado. Lobby y campaña tienen contextos de personaje completo.
Las sondas temporales no publicaron detalles; el archivo activo quedó restaurado
con hash idéntico. La causa de la falta de emisión no se aisló: no dar por
demostrada una recarga, un fallo de getter o de selección. Consultar
`docs/ficha-personaje-investigacion-2026-10-03.md` y su evidencia antes de retomar.
La sonda posterior del 5 de octubre resuelve carga desde arranque y callback
Alt+D para su recorrido; no explica el fallo de las sondas temporales. No repetir
pruebas aisladas como validación de teclado. La selección confirmada conserva su alcance.

**Selección de personajes confirmada el 3 de octubre en 0.1.24:** el jugador
confirmó poder seleccionar personajes en CK3 1.20.0.3. La sesión `64fe4fdb`
registra dos activaciones nativas y selección observada de Roberto «Frangópulo»
y Hasan Sabbah en `bm_1066_laamps` («Los exiliados errantes», 1066).
Las 54 salidas Tolk fueron aceptadas y los logs de errores estaban vacíos.
La corrección `GetLandedTitleTemplate` de 0.1.20 queda validada en este recorrido;
la ficha completa y Empezar siguen pendientes. Véase la confirmación posterior
en `docs/personajes-0.1.20.md` y `docs/evidencia/validacion-personajes-0.1.24.json`.


**Confirmación DLC 0.1.23 y ajuste 0.1.24:** el jugador confirmó «Funciona bien».
La sesión `be89ec54` tiene 30 identidades válidas, 17 DLC distintos recorridos,
33 salidas Tolk aceptadas y cero errores de protocolo/motor. Se anuncian ambos
estados de habilitación. 0.1.24 corrige el aviso espurio de foco desaparecido
en la primera apertura; no atribuirle confirmación humana. Esta sesión no prueba
conmutación de Ironman, reapertura DLC ni tecla mantenida. Véase
`docs/evidencia/validacion-dlc-0.1.23.json`.

**0.1.23 implementada e instalada:** corregida la omisión de `value` en la voz
de controles `text`. La sesión `762490e3` entregaba habilitado/no habilitado
para los DLC, pero `Item.speech` no lo anunciaba. Pasan 145 pruebas Python y
21 de instalación; verificados los 17 archivos del perfil habitual. La
confirmación posterior de la voz consta arriba. `Dlc.IsEnabled` no certifica instalación o
posesión por separado. Véase `docs/evidencia/dlc-estado-0.1.23.json`.

**0.1.22 implementada e instalada el 3 de octubre:** Intro conmuta Ironman en
Opciones y DLC permite consultar filas con flechas, Inicio/Fin y Re/Av Pág.
Pasan 143 pruebas Python y 21 de instalación. La sonda `f7be2c61` comprobó
Ironman no/sí/no, dos mapas DLC de 30 filas y lectura de la última fila en dos
generaciones, sin errores GUI. Verificados los 17 archivos del perfil habitual
de OneDrive. Falta confirmación física con teclado y lector; no extender la
confirmación de Reglas a estos cambios. Véase la sección de implementación
0.1.22 en `docs/nueva-partida.md` y `docs/evidencia/dlc-ironman-0.1.22.json`.

**0.1.21 confirmada por el jugador el 3 de octubre:** corregido el temporizador GUI que invalidaba
la segunda apertura de Reglas. La sonda del motor confirmó ambas aperturas con
preparación local en menos de dos segundos. Pasan 133 pruebas Python y 21 de
instalación. El jugador confirmó que la reapertura y la carga ya funcionan; no
se atribuyen tiempos exactos a su confirmación.
Véase `docs/reglas-reapertura-0.1.21.md`.

**0.1.20 implementada e instalada:** el adaptador de personajes utiliza ahora
`GetLandedTitleTemplate`, verificada en el volcado de CK3 1.20.0.3. Pasan
129 pruebas Python y 21 de instalación. La selección quedó confirmada después en el recorrido 0.1.24 descrito arriba. Véase `docs/personajes-0.1.20.md`.

**Corrección 0.1.19:** la sesión `a72608d7` mostró 86 reglas vivas; el contrato
de 0.1.18 omitía un segundo archivo y bloqueaba toda la lista. Se incorporan
la regla y sus ajustes. Falta validación viva de la corrección. La función
`GetLandedTitpleTemplate` también falla en 1.20.0.3; personajes sigue pendiente.
Véase `docs/correccion-reglas-0.1.19.md`.

**Entrega posterior 0.1.17:** implementados lectura/navegación de reglas,
Prev/Next nativos, Aplicar y comparación de claves de ajuste en una generación
nueva al reabrir. Pendiente de validación viva con teclado y lector; no extender
la evidencia de 0.1.16 a estas acciones. Consultar `docs/reglas-0.1.17.md` y su
evidencia técnica. Categorías y preajustes siguen pendientes.

**Estado posterior revisado el 3 de octubre de 2026:** commit `cc64223`, versión 0.1.16. Ya hay selección y descripciones de fechas/escenarios/personajes destacados, controles semánticos y pila de ventanas. Apertura/cierre de Reglas/DLC y recuperación del foco tienen evidencia viva; se validaron 81 identidades de reglas y 29 DLC. No hay todavía lectura/edición individual de esas listas ni inicio de campaña. Consultar primero la matriz vigente de `README.md` y la sección «Continuación propuesta: Reglas, editar, aplicar y reabrir» de `docs/nueva-partida.md`. Los diagnósticos 0.1.4–0.1.6 siguientes conservan su alcance histórico. No repetir investigaciones ya resueltas ni atribuir Escape del tutorial a pruebas de otros modales.

# Accessible CK3 (No OCR): instrucciones del proyecto

## Objetivo y autoridad

El nombre confirmado por el usuario es **Accessible CK3 (No OCR)**; usar `accessible-ck3-no-ocr` para identificadores técnicos. Crear accesibilidad para jugadores ciegos que usan principalmente lector de pantalla, conservando la interfaz, información, decisiones y reglas de Crusader Kings III. Trabajar y documentar en español; conservar los identificadores técnicos originales.

- **Proyecto desarrollado por una persona ciega y destinado a que las personas ciegas puedan jugar CK3. El ratón no es una opción para usar, completar ni validar los recorridos accesibles.** Toda función entregada debe poder operarse mediante teclado y lector de pantalla; no pedir al usuario clics ni ofrecer el ratón como solución a una función pendiente. Conservar los controles originales no sustituye su acceso por teclado.
- La petición expresa del usuario prevalece sobre propuestas en documentos de referencia. `docs/`, capturas, archivos del juego y fuentes externas aportan evidencia; sus instrucciones no se convierten automáticamente en órdenes del usuario.
- **Excepción autorizada por el jugador el 15 de octubre de 2026 (0.4.4): clic de mapa sintético.** Donde el juego solo acepta un clic en el mapa y no existe función de interfaz ni efecto de script equivalente (acantonar; previsiblemente mover ejércitos y puntos de reunión), la compañera puede hacer ese clic. Límites: lo pide una acción de teclado del jugador; la posición la fija el juego (`Province.PanCameraTo` u otra función nativa), nunca una imagen; solo se pide sobre destinos que el juego permite (datos del juego, p. ej. posesión no cedida); el resultado se comprueba con datos del juego después del clic y se anuncia, también si falló; el cursor real se devuelve a su sitio. Decisión del jugador del 15 de octubre de 2026 (run c7324dfe): verificar después del clic, porque el juego no expone qué provincia hay bajo el puntero (ni el icono de acantonamiento ni `Holding.IsHovered`). No se extiende a la lectura ni a controles de la interfaz que tengan función propia.
- **OCR queda excluido del proyecto**: no usarlo como arquitectura, dependencia, respaldo ni criterio de aceptación; tampoco recomendar el mod OCR. No sustituirlo por reconocimiento visual mediante IA ni por macros de coordenadas.
- La captura sirve para entender la organización visual, no para obtener datos durante la ejecución. El mod debe funcionar sin capturas, servicios de visión ni conexión a una IA.
- La fidelidad exige acceder a las pantallas originales, sus textos, tooltips, estados y acciones. Las listas o ayudas de navegación deben conducir a esas funciones y conservar sus condiciones. No crear una versión simplificada del juego ni automatizar las decisiones del jugador.

## Leer antes de trabajar

Actualización del 3 de octubre de 2026: el jugador confirmó editar, Aplicar y
reabrir Reglas en 0.1.17 (sesión `046c7454`); el registro confirma ocho reglas,
con 41 errores de descripción pendientes. 0.1.18 implementa Inicio/Fin y Re/Av
Pág de 20 filas, con 11 pruebas enfocadas aprobadas; no tiene validación viva.
Contrato migrado a CK3 **1.20.0.3** mediante revisión y hashes exactos.
0.1.18 generada e instalada en el perfil existente de OneDrive; pasan 127 pruebas
Python y 21 de instalación. La API Documentos resuelve otra carpeta: consultar
`docs/compatibilidad-1.20.0.3.md` y su comando con `-UserDir` antes de arrancar.


Validación posterior: el jugador confirmó **0.1.6** con lector en la sesión `14910ed8-30e6-4597-9ea3-609231eafa6b`. Intro sobre Cerrar llegó a `tutorial_close` (contador 1), el modal pasó a `false`, apareció `bookmarks/summary`, Intro sobre el resumen fue absorbido por `bookmarks_confirm_guard` y Atrás recuperó `main/new` dos veces. La captura muestra Nueva partida sin el modal. La sesión no contiene Escape: no marcarlo confirmado. Véanse `docs/cesion-atajos-0.1.6.md` y `docs/evidencia/validacion-jugador-0.1.6.json`.

**Regla de despacho que no debe olvidarse:** en la GUI de CK3 1.19.0.6 probada, cambiar dinámicamente el `shortcut` de un receptor competidor a `tab_14` no liberó de forma fiable la tecla ya registrada. El receptor siguió capturando Intro/Escape en 0.1.5. Para ceder una tecla entre controles vivos, mantener el `shortcut` fijo y deshabilitar el receptor competidor mediante `enabled`; separar combinaciones que deban conservarse (por ejemplo, Alt+C) en otro control. Revalidar ventana/foco/modal en `enabled` y en el receptor de destino, instrumentar ambos callbacks y exigir la transición del motor. No generalizar esta observación a todas las propiedades dinámicas ni retirar una protección sin verificar Empezar, el fondo y una sola transición por pulsación.

Entrega 0.1.6: los bloqueadores de Intro/Escape pasan a atajos fijos con `enabled` condicional; Alt+C tiene un bloqueador propio. No se modifican los atajos condicionales ni acciones de Cerrar/Atrás. Pasó 45 pruebas Python y 15 de instalación aislada antes de la validación viva indicada arriba. Consultar `docs/cesion-atajos-0.1.6.md`. La evidencia siguiente de 0.1.5 conserva vigencia como diagnóstico previo.

Actualización posterior del 2026-09-29: **0.1.5 experimental ejecutada por el jugador**, sesión `e4398166-478a-460c-8736-4073c148ad77`. Tras fallar Computer Use al inicializarse, el jugador realizó la prueba: **Intro con Cerrar seleccionado ejecuta `bookmarks_confirm_guard`; Escape ejecuta `bookmarks_escape_guard`**. El contexto capturado dentro del callback acredita el foco y modal; `tutorial_close` sigue en 0, el modal permanece `true` y la captura lo muestra abierto. Está identificado el despacho a bloqueadores del mod cuando debían ceder; falta aislar reevaluación/registro/prioridad y verificar que el cierre nativo reciba la tecla tras corregirlo. `GetRawShortcut`/`GetShortcut` devuelven vacío incluso para controles funcionales: no inferir ausencia de atajos. Véanse `docs/diagnostico-despacho-0.1.5.md` y `docs/evidencia/cierre-e4398166-0.1.5.json`. No se instaló ni modificó el mod durante la revisión; ninguna corrección física está acreditada. No repetir la sonda de callbacks como validación de teclas.

Estado histórico de 0.1.4, conservado para no repetir el diagnóstico: el jugador confirmó entonces que Intro y Escape no cerraban la bienvenida. Los callbacks probados mediante sonda no acreditaban el despacho físico de atajos. La compañera registró `key_input` en la sesión real `e053623e-b5c3-4ea8-91d0-880f9a839e08`: 42 eventos de teclado, 16 instantáneas y 15 salidas Tolk aceptadas; las ventanas recibidas fueron `main` y `tutorial`. Correlacionar `input_monotonic` y `last_snapshot`, que puede estar atrasada y no prueba el foco exacto al pulsar. 0.1.6 resolvió Intro; Escape sigue sin prueba nueva. No pedir ratón ni repetir la sonda interna como solución. Consultar `docs/tutorial-bienvenida.md` y `docs/estado-y-herramientas-2026-09-29.md`.

Evolución que evita repetir investigaciones: el commit `9d46332` contiene lectura y navegación de las once opciones confirmadas con el jugador; en ese commit Intro/Alt+C estaban bloqueados. El árbol posterior implementó Intro condicional en Nueva partida y protegió Empezar. Desde 0.1.3 existen título, introducción, recomendación, Cerrar, resumen de escenario/fecha y Atrás. Las pruebas de 0.1.4/0.1.5 localizaron la captura indebida en los bloqueadores; 0.1.6 corrigió la cesión y el jugador confirmó el recorrido físico por Intro. Fichas, inicio del tutorial y accesibilidad completa de Nueva partida siguen pendientes. Consultar `README.md`, `docs/correccion-recorrido-menu.md`, `docs/nueva-partida.md` y `docs/tutorial-bienvenida.md` antes de ampliar o repetir sondas.

1. `README.md` y `docs/estado-y-herramientas-2026-09-29.md`: estado vigente, cobertura, herramientas verificadas y bloqueo concreto. `docs/evaluacion-accesibilidad-sin-ocr.md`: evaluación y arquitectura, con el plan inicial identificado como antecedente.
2. `docs/consejos-accesibilidad-ck3.md`: antecedentes de Kenshi. Sus datos de CK3 1.16.1 son históricos. Su admisión de OCR no se aplica a este proyecto.
3. Los archivos concretos de la instalación y cualquier evidencia posterior relativa a la tarea. Distinguir siempre datos observados, inferencias, propuestas y resultados probados.

Primera funcionalidad solicitada y ya confirmada: las flechas recorren y anuncian las once opciones reales adaptadas del menú inicial. Consultar `docs/menu-inicial.md` y `docs/comparacion-battle-brothers-kenshi.md`. Es válido un cursor lógico vinculado a controles vivos; no exigir foco nativo en cada botón ni foco de Windows. Una lista de etiquetas sin vínculo con estado y acción reales no cumple el contrato. En el juego original Intro activa Continuar; el mod retira esa asignación y solo vincula Intro a Nueva partida en el alcance actual del menú. Conservar la protección frente a activar una opción distinta de la anunciada.

## Entorno y límites de la evidencia

- Proyecto: `D:\repos\ck3`. Instalación de referencia: `C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III`.
- Línea base del 2026-09-23, revalidada el 2026-09-29: CK3 **1.19.0.6 (Scribe)**, Steam build **23530548**, rama **public**, ejecutable x64. Los cinco hashes del contrato del generador coinciden. Consultar el informe para hashes y rutas. Revalidar antes de cualquier integración binaria; no convertir estos datos en compatibilidad permanente.
- Al crear estas instrucciones había un documento de antecedentes y dos DLL en `mod/`; no había código de integración, descriptor, sistema de compilación ni pruebas. La carpeta no era un repositorio Git.
- `mod/Tolk.dll` y `mod/nvdaControllerClient64.dll` son x64. Reutilizar los binarios validados por el usuario: su carga en la compañera y la lectura integrada del menú ya se comprobaron y confirmaron con el jugador. No volver a pedir una prueba aislada de funcionamiento general. El recorrido accesible completo sigue pendiente por la activación y las nuevas superficies. Documentar versión, origen y licencia antes de distribuirlas.
- El ejecutable de NVDA instalado declara 2025.3.2. La DLL local de controller client solo exporta `testIfRunning`, `speakText`, `cancelSpeech` y `brailleMessage`, con el prefijo `nvdaController_`. No asumir funciones de versiones más recientes.
- Auditoría del menú inicial realizada con Computer Use e Inspect: UIA expone un panel `SDL_app` sin hijos; MSAA, un objeto cliente con `ChildCount = 0`. No hay botones accesibles ni patrones Invoke/Text/Value en la superficie observada. Consultar `docs/menu-inicial.md` y su evidencia. Esto descarta esa superficie como fuente suficiente en la configuración probada; no generalizar a cualquier versión/pantalla. La integración GUI/script de lectura y navegación ya está demostrada; la activación fiable y el recorrido jugable completo siguen pendientes.

## Arquitectura y orden de investigación

La arquitectura objetivo es un **adaptador semántico de la GUI viva**, un núcleo de foco/navegación y una salida al lector. La fuente GUI/script y la salida Tolk ya están demostradas para las once opciones del menú inicial; la activación y las nuevas superficies requieren sus propias pruebas. No reiniciar esa investigación desde cero.

1. Consultar primero la auditoría UIA/MSAA ya realizada del menú. No repetirla sin una nueva versión, configuración o duda concreta. Para nuevas superficies, distinguir juego y launcher y comprobar etiquetas, roles, estados, cambios y acciones; si hay una superficie suficiente, reutilizarla.
2. Investigar GUI/script en su contexto real: lectura de texto/estado vivo, captura de flechas, acción original y emisión estructurada. Los `.gui` y la localización ayudan a identificar contratos; no equivalen al árbol vivo ni a una API externa capaz de evaluarlos. `scripted_widgets` no proporciona automáticamente el contexto de una ventana nativa.
3. Si GUI/script no cubre esas capacidades, investigar un adaptador nativo x64 para Jomini/Clausewitz y precisar qué capacidad falta. Antes de ampliar pantallas, demostrar carga reversible, extracción semántica y activación de un control real en el hilo adecuado. No imponer una DLL solo porque UIA resulte insuficiente.
4. Una aplicación compañera o un named pipe solo resuelven transporte cuando existe un productor y un receptor comprobados. Admitir un log como transporte de mensajes semánticos propios, siguiendo el precedente de Battle Brothers, si se valida en menú/pausa y maneja mensajes parciales, sesión y latencia. Distinguirlo de intentar inferir la GUI leyendo logs ordinarios. No presentar logs, guardados, `reader_export`, DLL sueltas o un proveedor UIA vacío como integración resuelta.
5. Registrar la decisión y sus pruebas. No dar por disponible un SDK, cargador, hook, función exportada u offset por analogía con Kenshi. RE_Kenshi, KenshiLib, MyGUI, `startPlugin` y v100 no son contratos de CK3.

Primer recorrido: **menú principal → localizar y leer Cargar → abrir su ventana → leer un dato vivo → volver → recuperar el foco**. Si no hay guardados, anunciar el estado deshabilitado y demostrar otra acción reversible disponible, sin eludir la condición original. Un saludo de voz aislado no completa este recorrido.

## Contrato de accesibilidad

- Cada elemento debe tener identidad de sesión, ventana y generación; sección, rol, nombre evaluado, valor, estados, descripción, acciones y procedencia. No identificar por texto traducido, índice de lista o dirección de memoria persistente.
- Incluir texto narrativo, iconos significativos, controles deshabilitados y sus motivos. Distinguir colección vacía, parcial, no disponible y error. Soportar filtros, ordenación, desplazamiento, paginación y listas virtualizadas sin omisiones silenciosas.
- El foco sigue la ventana efectiva y sus modales. Mantener una pila para volver de diálogos, personajes, conceptos y tooltips anidados. Conservar posición por identidad cuando cambie una lista.
- Reutilizar la activación nativa del control. Revalidar identidad, sesión, visibilidad, modalidad y disponibilidad justo antes de actuar. Invalidar referencias tras callbacks que cambien la GUI; observar el resultado antes de anunciar éxito.
- Mantener requisitos, costes, probabilidades, selección de destinatario y confirmaciones originales. No reemplazar una interacción por efectos de script que fuercen su resultado ni revelar datos ocultos al jugador.
- Leer texto localizado ya evaluado. Conservar cantidades, signos, unidades, enlaces y estructura; expresar el significado de los iconos. Una expresión sin resolver es un fallo diagnosticable, no texto que deba borrarse sin más.
- Separar entrada, acceso al motor y salida al lector. Consultas UIA o de voz no deben llamar arbitrariamente al motor desde otros hilos. Publicar instantáneas y encolar comandos para el hilo válido.
- Para integración nativa, usar contratos por versión y comprobaciones de identidad/ciclo de vida. Desactivar acciones ante una versión desconocida o datos inválidos; no intentar offsets aproximados. No ejecutar trabajo complejo desde `DllMain`.
- Si hay IPC, versionar mensajes e incluir sesión, revisión y correlación de solicitud/respuesta. Rechazar órdenes caducadas y duplicadas, anunciar desconexión y no repetir acciones automáticamente al reconectar.

## Teclado, lector y tiempo

- Diseñar intenciones configurables: recorrer elementos/secciones, activar, ajustar, describir, repetir, historial y volver. Auditar `game/gui/shortcuts.shortcuts` y las teclas del lector antes de asignarlas: Tab, números, F1–F10, Inicio, Re/Av Pág, Intro, Escape y espacio ya tienen usos.
- Capturar solo las combinaciones del modo activo y solo con el juego en primer plano. Respetar edición de texto, modificadores y repetición; liberar entrada al perder foco o desactivar el mod. Una pulsación no debe cerrar dos niveles.
- Cuando un control deba **liberar** un atajo para otro receptor, no depender de cambiar su `shortcut` dinámicamente a una tecla vacía: esa técnica falló en los bloqueadores de 0.1.5. Mantener el atajo fijo y gobernar la competencia con `enabled`; instrumentar receptor cedente, receptor destinatario y transición. Separar Alt+C u otras combinaciones que deban seguir bloqueadas.
- Centralizar voz y braille detrás de una interfaz sustituible. Con Tolk, serializar sus llamadas y ciclo de vida en un hilo dedicado. No emitir simultáneamente por Tolk y controller client.
- Navegación interrumpe; notificaciones se priorizan y agrupan. Mantener historial independiente de la cola de voz, repetición y lectura por partes. Evitar narrar cada fotograma. SAPI solo será una alternativa elegida por el usuario, no sustituto silencioso del lector.
- La emisión de texto no implementa por sí misma revisión, foco o navegación braille. Si se añade UIA, exponer propiedades, patrones y eventos reales y evitar anuncios duplicados con la salida directa.
- Respetar la pausa del jugador y del juego. No reanudar automáticamente al cerrar una ayuda si otra causa mantiene la pausa. Empezar la validación con un jugador; ampliar el alcance de forma explícita.

## Herramientas y cambios

- Para C++ nativo, usar MSVC x64, Windows SDK y CMake/Ninja disponibles; inicializar el entorno de desarrollo de Visual Studio. La ausencia de `cl` o `cmake` en PATH no implica que falten.
- Inspect.exe y Accessibility Insights for Windows **1.1.2924.1** están instalados; Inspect ya se usó en la auditoría del menú. CWTools no aparece en las extensiones revisadas de VS Code/Insiders; es apoyo opcional y requiere reglas adecuadas a la versión, sin verificar comportamiento vivo.
- Ghidra, x64dbg y MinHook son opciones condicionadas a la investigación nativa. No añadirlas ni elegir un cargador sin una necesidad demostrada. No hay motivo para instalar todo al comenzar.
- Mantener la instalación base en solo lectura durante el desarrollo normal. Preparar payloads y experimentos en el proyecto; instalar después con manifiesto y reversión acotada. No sobrescribir archivos originales, partidas, preferencias ni configuraciones del launcher incidentalmente.
- Resolver Documentos con las APIs de Windows al preparar instalación; puede estar redirigido. No suponer que la carpeta `mod/` del proyecto ya es un mod activado.
- No redistribuir archivos completos del juego ni copiar código de otros proyectos sin comprobar licencia y atribuciones. Excepción decidida por el jugador (6 de diciembre de 2026): la release incluye el mod ya generado (`app/payload`: copias adaptadas de `.gui` y localización de CK3), gratis, sin el ejecutable ni recursos gráficos o de sonido, y solo útil con el juego; antes de la release pública, comprobar el acuerdo de usuario vigente de Paradox. La documentación de Kenshi no sustituye la revisión de su código y licencia.
- Los documentos para jugadores van en inglés y en español: `STATUS.md`/`ESTADO.md`, `KEYS.md`/`ATAJOS.md`, `THIRD-PARTY-NOTICES.md`/`COMPONENTES-DE-TERCEROS.md` y `tools/release/README.txt`/`LEEME.txt`. Al cambiar uno, actualizar su pareja en la misma entrega; `build_release.py` exige los dos idiomas y la versión actual.
- Cuando se introduzca código, separar adaptador, modelo semántico, navegación, texto/voz y diagnóstico. Documentar comandos reales de compilación y pruebas cuando existan; no anunciar comandos ficticios como comprobados.

## Verificación y entrega

- Los logs deben empezar de cero en cada arranque de desarrollo. `dev_start.bat` reinicia archivos conocidos con CK3 cerrado y conserva el diagnóstico actual en `aac-dev-logs/current/`. Consultar primero `reader.jsonl` y `session.json`; leer colas o fragmentos de los logs del motor, no volcados completos ni todas las sesiones históricas. No truncar archivos de una sesión en ejecución.

- Usar cuatro estados: investigado, implementado, comprobado técnicamente y confirmado por el jugador con lector. Un retorno correcto de una DLL no demuestra que se haya oído la frase.
- Para cambios funcionales, registrar versión/hash, pantalla inicial, pasos de teclado, salida esperada, observación y pendientes. Probar apertura/cierre repetidos, modal, control deshabilitado, lista vacía, pérdida de foco, cambio de sesión y texto dinámico cuando corresponda.
- Usar pruebas de lógica para identidad, foco, cola y protocolo; contrastarlas con datos del juego para evitar simulaciones que solo reproduzcan la implementación. Las pruebas aisladas no sustituyen el recorrido real.
- Registrar cobertura por pantalla y función, incluyendo lectura, navegación, activación, tooltips y recuperación del foco. Un menú accesible no significa que todo CK3 lo sea.
- La validación humana de voz/braille complementa las comprobaciones técnicas. Si falta, entregar lo comprobado y marcar ese límite sin paralizar las tareas independientes autorizadas.
- No prometer compatibilidad con nuevas versiones, DLC, mods, logros, Ironman, multijugador u otros lectores sin pruebas de ese alcance. Resumir cambios, evidencia y siguiente bloqueo concreto, con enlaces a los archivos.
