# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Alfred's Accessible CK3** (`alfreds-accessible-ck3`): accesibilidad de Crusader Kings III para jugadores ciegos con lector de pantalla. Trabajar, documentar y escribir commits en español.

**El mod lo desarrolla una persona ciega**, además de estar destinado a jugadores ciegos. El jugador solo percibe lo que el mod ya anuncia: no puede comprobar visualmente la pantalla, el oro, ventanas abiertas ni efectos que el mod no lea. No pedirle observaciones visuales; verificar mediante registros (`reader.jsonl`, `debug.log`, `error.log`) y, si hace falta, añadir instrumentación o lecturas al mod. Al diseñar, considerar que una acción nativa no anunciada (p. ej. un atajo que activa un botón del juego) pasa inadvertida para él.

**Leer primero `AGENTS.md`**: contiene las reglas obligatorias del proyecto (sin OCR ni ratón, fidelidad al juego original, contrato de accesibilidad, cesión de atajos mediante `enabled`) y el estado vivo por versión, con las sesiones que acreditan cada resultado. Cada entrega añade una sección al principio de `AGENTS.md` y otra al principio de `README.md`, y crea `docs/<tema>-<versión>.md`.

## Comandos

```powershell
python -m unittest discover -s tests -p "test_*.py"     # suite completa (~4-5 min; usa los archivos reales de CK3)
cd tests; python -m unittest test_province_navigation test_events   # solo los módulos afectados por el cambio
cd tests; python -m unittest test_events.CampaignTransportTests.test_priority_one_command_per_pulse_and_single_retry   # una prueba
powershell -NoProfile -File tests/test-dev-install.ps1  # instalación/reversión en perfiles desechables
python -B tools/build_mod.py --game "C:/Program Files (x86)/Steam/steamapps/common/Crusader Kings III" --output out/dev-builds/<nombre>   # solo generar
```

No hay pytest. Flujo recomendado: durante el desarrollo, ejecutar solo los módulos de prueba afectados; antes de entregar, la suite completa y `tests/test-dev-install.ps1`, en segundo plano. Una generación completa cuesta ~50 s: las pruebas la reutilizan con `tests/generation_cache.py` (una por combinación de opciones y proceso, sustituyendo el UUID de sesión); las pruebas nuevas deben importar `generate` desde ahí, no desde `build_mod`. El mapa y los hashes de localización se guardan en `out/cache/` por huella de los archivos del juego; subir `CACHE_VERSION` en `tools/province_navigation.py` al cambiar su cálculo. Las pruebas importan módulos de `tools/` y `companion/` directamente; muchas leen la instalación de CK3 (ruta `GAME` en `tools/build_mod.py`) y fallan si cambia su versión. El generador verifica la versión `1.20.0.3` y hashes exactos de los archivos de juego que adapta.

El jugador usa los `.bat` de la raíz: `dev_install.bat` (genera e instala; se niega si CK3 está abierto), `dev_start.bat` (reinicia registros, arranca CK3 en `-debug_mode` y la compañera), `start.bat` (lo mismo sin `-debug_mode`) y `dev_uninstall.bat`. **No cerrar CK3, instalar ni reiniciar registros sin que lo pida el jugador.** El perfil real está en Documentos redirigido a OneDrive (`C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III`); resolverlo con las API de Windows (`tools/dev-common.ps1`), no suponerlo.

## Arquitectura

Tres capas, sin DLL inyectada en CK3:

1. **Generador (`tools/`)**: `build_mod.py` lee los `.gui` originales de CK3, los analiza con `gui_source.py` (parser propio con offsets y `apply_edits`) y escribe versiones adaptadas en un payload (`out/dev-builds/…`) con `aac-manifest.json`. Cada superficie tiene su módulo (`new_game.py`, `lobby_*.py`, `geography_*.py`, `rules_*.py`, `campaign_clock.py`, `event_accessibility.py`…). Las hojas de campaña (F1, F2, Pistas y las siguientes) usan el motor `sheet_engine.py` y se registran con una línea en `campaign_sheets.py` (las pestañas principales F3…F8 comparten `main_tab_sheet.py`; docs/hojas-principales-0.3.5.md; acciones con `Act`/`RowAction`, listas de personajes en `character_list.py` y diálogos con `adapt_dialog`, docs/acciones-consejo-corte-0.3.6.md); `survey_window.py <archivo.gui>` hace el reconocimiento de una ventana nueva (docs/motor-hojas-0.3.4.md). Las adaptaciones añaden widgets invisibles con atajos, estados animados (`state`/`on_finish`) y variables `GetVariableSystem`. Se conserva siempre el callback nativo.
2. **Transporte**: la GUI no tiene canal de salida. Cada mensaje es un `ExecuteConsoleCommand('help help AAC…|sesión|…|AAC_END| xxxx…')`, que CK3 escribe en `logs/debug.log`; el relleno fuerza el volcado. Protocolos: `AAC1`/`AAC5` controles, `AACW1` ventanas, `AACE1` eventos, `AACT1` reloj, `AACF1`/`AACR1`/`AACA1` hojas F1, F2 y Pistas, `AACM1`/`AACC1`/`AACK1`/`AACN1`/`AACO1`/`AACQ1` hojas F3, F4, F5, F6, F8 y detalle de decisión, `AACU1`/`AACX1` diálogos de nombrar consejero y puesto de la corte, `AACG1` confirmaciones del juego, `AACJ1`/`AACBL1` menú de interacciones (Mayús+Intro) y barra lateral (Ctrl+Mayús+Q), `AACDW1`/`AACWO1`/`AACWL1` declarar guerra, Ver guerra y lista de guerras (Ctrl+Mayús+W), `AACCW1` llamar a la guerra e intervenir en una guerra, `AACLS1`/`AACEF1` estilo de vida y enfoque de educación (Ctrl+Mayús+L en F1), `AACSP1` sonda de acantonamiento (la compañera hace el clic de mapa verificado, `station_model.py`), `AACZ1` sonda de ventanas, `AACD1` diagnóstico. Generación (`g…`) y revisión (`r…`) se codifican como repeticiones de letras.
3. **Compañera (`companion/`)**: `main.py` sigue `debug.log` y lo decodifica con `protocol.py`. Mantiene la pila de ventanas y el foco (`window_state.py`), rechaza mensajes obsoletos o duplicados por sello `(generación, revisión)` y habla con Tolk/NVDA (`speech.py`, DLL en `mod/`). `keyboard_trace.py` es un hook de teclado que registra pulsaciones y, en eventos, absorbe teclas del fondo (`event_model.py`). Escribe el diagnóstico en `aac-dev-logs/current/reader.jsonl`.

### Restricciones del motor ya aprendidas

- **Consola:** dos `ExecuteConsoleCommand` próximos hacen que CK3 rechace el segundo (`console.cpp:1245 You can't add new commands while the console is still running commands`) y el mensaje se pierde en silencio. Cada superficie tiene un **único emisor** con buzones: `shortcut_diagnostics.transport()` en el menú y `event_accessibility.campaign_emitter()` en la partida. Los productores escriben en buzones (`aac_event_pending`, `aac_clock_outbox`…) y nunca llaman a la consola. En la partida el relleno de 8 KB (`CONSOLE_PAD`) lo añade solo el emisor al emitir (0.5.15): un productor nuevo termina en `|AAC_END|` sin relleno, porque `Select_CString` no cortocircuita y lo construiría en cada latido. El emisor de campaña separa los comandos con un reloj de 0,05 s (5 pasos, al menos 0,2 s).
- Usar `on_finish` con duración explícita; `on_start` se ejecutaba dos veces.
- Las raíces de `hud.gui` se instancian por nombre desde C++ con su propio contexto de datos. `TimelineWidget` solo existe dentro de `timeline_widget`, no en `meta_info`. Comprobar en `runtime/probe/logs/data_types/` si una función es global o un tipo antes de usarla en otro contexto.
- **El ciclo de un widget corre una vez al crearse aunque no sea visible** (0.4.1, runs ba389d0a y 79329546). Los widgets de una hoja se crean la primera vez que su raíz se ve: un resolutor de marcas escribió el cursor sin cumplirse su condición y la primera apertura de declarar guerra dejó de responder; el latido de la lista de guerras abrió la hoja al cargar. Todo estado que escriba variables debe comprobar su propia condición dentro de las sentencias (`Select_CString(condición, valor, valor_actual)` o una bandera como `<prefijo>resolve`), no confiar en su `visible`.
- `meta_info` (emisor único, sonda AACZ1 y toma del foco de las hojas) solo se ve con `IsDefaultGUIMode`; una ventana que cambie el modo (Ver guerra, declarar guerra) detiene todo el mod hasta cerrarse. Marcarla con `SheetSpec.gui_mode` (`main_tab_sheet.keep_meta_info`).
- `trigger_on_create` cubre la creación y `_show` cubre las reaperturas. Los ciclos periódicos se hacen con pares de estados `wait`/`step` encadenados con `next`.
- Los callbacks nativos (velocidad, pausa) se aplican después del `onclick`: capturar el estado previo y esperar el cambio observado, en vez de leer a tiempo fijo.
- Para ceder un atajo, deshabilitar el receptor competidor con `enabled`; cambiar su `shortcut` en tiempo de ejecución no funciona.

## Verificación

- `tests/test_gui_diagnostics.GuiEvaluator` evalúa las expresiones GUI generadas en Python para simular estados y callbacks. No sustituye la prueba física del jugador.
- Tras una prueba del jugador, revisar `reader.jsonl` y `session.json` del perfil, y las colas de `logs/debug.log` y `logs/error.log`; buscar `console.cpp:1245`. Distinguir siempre entre investigado, implementado, comprobado técnicamente y confirmado por el jugador.
- Commits: título breve en español en imperativo de tercera persona con la versión («Corrige … en 0.2.5»), más un párrafo de resumen. Sin coautoría. Solo cuando el jugador lo autorice, normalmente tras revisar el log sin encontrar fallos.
