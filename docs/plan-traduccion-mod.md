# Plan: traducir el mod al inglés (para una sesión nueva)

Escrito el 6 de diciembre de 2026, tras 0.9.1. Antes de empezar, leer `AGENTS.md` (reglas y estado) y [documentacion-ingles-0.9.1.md](documentacion-ingles-0.9.1.md) (registro con el juego en inglés).

**Estado (0.9.2)**: fase 1 implementada (catálogos `tools/gui_text*.py` y `companion/voice_text*.py`, `.yml` de los nueve idiomas, marca `AACLANG` tras `|AAC_END|`, `pdx_settings.txt` como respaldo y la guarda de literales con `tests/translation_pending.json`), más el resumen de campaña, el reloj, los estados de los controles, los encabezados del menú principal y los decimales y edades de `gui_expr`. Cómo traducir el resto y qué falta: [traduccion-infraestructura-0.9.2.md](traduccion-infraestructura-0.9.2.md). Sin probar en el juego.

## Objetivo y decisiones del jugador

- La comunidad es sobre todo anglófona: **el inglés es el mínimo**, y el español se conserva.
- El mod debe hablar **en el idioma del juego si está disponible y, si no, en inglés**.
- **Solo inglés y español por ahora** (decisión del jugador del 6 de diciembre de 2026). Los otros siete idiomas de CK3 quedan para más adelante; mientras tanto, con el juego en esos idiomas el mod habla en inglés.
- **El instalador, solo en inglés**: `install.bat`, `start.bat`, `uninstall.bat` y sus mensajes de error, sin depender del idioma de Windows ni del juego.
- **Los textos que vienen del juego, siempre en el idioma del juego**. «Catolicismo» con el juego en inglés es un fallo que hay que corregir (ver «Fallos que corregir»).
- La documentación para jugadores ya está en los dos idiomas (`STATUS.md`/`ESTADO.md`, `KEYS.md`/`ATAJOS.md`). Al cambiar textos que el jugador oye o teclas, actualizar los dos.
- El trabajo interno sigue en español: commits, `AGENTS.md`, documentos de entrega y comentarios.

## Situación actual

Con CK3 en inglés (run `dd736d45`), lo que viene del juego ya sale en inglés. Lo que pone el mod sale en español y se mezcla con lo del juego, por ejemplo «Cultura: Norse-Gael», «Rasgos. Lustful. 1 de 4.», «Oro: 16, +1,7 al mes», «Velocidad 3. En pausa.» o «Intrigue: Intriga. +2».

Los textos en español salen de tres sitios:

1. **La GUI generada** (`tools/`). Son unos 1.570 literales en 142 archivos, metidos en las expresiones como `"'Rito: '"`. Los archivos con más: `character_sheet.py` y `county_sheet.py` (unos 100 cada uno), `title_sheet.py`, `culture_sheet.py`, `house_sheet.py`, `faith_sheet.py`, `personal_beliefs_sheet.py` y `county_building_sheet.py`. Llegan ya montados en los mensajes (`AACS1|…|AAC_TEXT|Oro: 16, +1,7 al mes|`).
2. **La compañera** (`companion/`). Son unos 270 literales. Los archivos con más: `collection_model.py` (96), `event_model.py`, `protocol.py`, `province_model.py`, `gui_diagnostics.py`, `character_sheet_model.py`, `main.py` y `station_model.py`. Incluye la tabla que da nombre a los iconos, que es la causa de «Intriga» en «Intrigue: Intriga».
3. **Los nombres de teclas** dentro de los mensajes y del manifiesto: «Intro», «Mayús», «Espacio», «Re Pág».

Los recuentos son aproximados: salen de buscar caracteres y palabras españolas en las cadenas del código.

## Diseño propuesto

**GUI: claves de localización.**

- Cada literal propio pasa a `Localize('AAC_…')`. La GUI ya usa `Localize` con claves del juego, por ejemplo en `activity_host_sheet.py`, y está en `runtime/probe/logs/data_types/data_types_common.txt`.
- El generador escribe `localization/<idioma>/aac_ui_l_<idioma>.yml` para los nueve idiomas de `province_navigation.LANGUAGES`: el español en `spanish` y el inglés en `english` y en los otros siete, que quedan con el texto inglés hasta que se traduzcan. El juego carga el de su idioma, así que el inglés por defecto sale sin detectar nada. Hay que tener en cuenta que, si falta una clave, CK3 muestra la clave en vez de usar el inglés.
- Los archivos se escriben en UTF-8 con BOM (`utf-8-sig`), como `aac_province` y `aac_events`.
- Fuente única de textos: dos catálogos, inglés y español, por ejemplo `tools/i18n/en.py` y `tools/i18n/es.py`, o un JSON, con el mismo conjunto de claves. El inglés es el de referencia: una clave sin texto en español usa el inglés.
- **Hecho en 0.9.3** ([traduccion-gui-0.9.3.md](traduccion-gui-0.9.3.md)): las frases que los generadores escriben en español no se cambian una a una en el código. `tools/gui_phrases_english.py` las traduce (frase española → inglesa) y `gui_text.localize_output` las cambia por `Localize('AAC_p…')` al final de la generación. `tools/translate_gui.py <generación>` lista las que faltan. Para traducir una ventana basta con añadir sus frases a ese módulo.

**Compañera: catálogo por idioma.**

- El idioma lo dice el juego: una clave `AAC_LANGUAGE` («es», «en»…) en cada `.yml`, que la GUI publica en un mensaje temprano (menú principal o arranque de campaña).
- Como respaldo antes de ese mensaje, el valor `language` de `pdx_settings.txt` en la carpeta del perfil, hoy `l_english`.
- Catálogos de inglés y español; cualquier otro idioma usa el inglés.

**Formato**: el separador decimal (hoy siempre coma, «+1,7») y las unidades («de oro», «al mes») según el idioma.

**Teclas**: en inglés, Enter, Shift, Space y Page Up/Page Down, con el mismo criterio que `KEYS.md`.

## Fases sugeridas

1. **Infraestructura**:
   - catálogo y escritura de los `.yml`;
   - detección del idioma en la compañera;
   - catálogo de la compañera;
   - prueba que falle si queda un literal en español fuera de los catálogos (lista de excepciones explícita).
2. **Superficies más usadas**: menú principal y Nueva partida, reloj y resumen de campaña (Mayús+Z, Alt+Z), mapa (Alt+X y vecinos), F1, eventos y avisos comunes («Campaña», «Ventana del juego sin lectura todavía»).
3. **El resto de hojas**, por grupos y según el orden de `ESTADO.md`.
4. **Instalador**: los mensajes de `dev-*.ps1` y `launch_manifest.py`, hoy en español, pasan a inglés. Afecta también a los `.bat` de desarrollo, que usan los mismos scripts; las pruebas `test-dev-*.ps1` que comprueban mensajes tendrán que cambiar.

Cada fase es una entrega con su sección en `AGENTS.md` y `README.md`, su `docs/<tema>-<versión>.md` y la versión subida en `build_mod.VERSION`. Los cuatro documentos de jugador deben nombrar la nueva versión, porque `build_release.check_docs` lo exige.

## Riesgos y restricciones

- **Memoria del HUD**: en 0.7.14 las expresiones largas causaron un pico de memoria al arrancar. `tests/test_expression_budget.py` limita cada expresión a 64 KB en el HUD. `Localize('AAC_X')` es más largo que un literal corto, así que las claves deben ser breves, y hay que mirar el presupuesto tras cada fase.
- **Ciclos y nulos**: no tocar la lógica de estados al cambiar textos; solo sustituir literales (ver «Restricciones del motor» en `CLAUDE.md`).
- **Pruebas que comparan texto en español**: muchas pruebas de `tests/` esperan frases exactas. Decidir si siguen comprobando el español (catálogo `es`) o la clave.
- **Gramática**: concatenar trozos traducidos no siempre funciona en inglés («1 de 4» frente a «1 of 4»; orden de adjetivos). Preferir plantillas completas por frase cuando el orden cambie.
- **Fidelidad al juego**: los textos del juego no se traducen ni se reescriben, solo los propios del mod.

## Cómo comprobarlo

- Pruebas de los módulos afectados y `test_expression_budget`.
- Generar y revisar que los `.yml` de los nueve idiomas tengan las mismas claves.
- Prueba del jugador con CK3 en inglés y en español: en `reader.jsonl` (eventos `tolk_output`) no debe quedar español con el juego en inglés, ni inglés con el juego en español, salvo lo que el propio juego tenga sin traducir.

## Fallos que corregir

- **Resuelto en 0.9.4 (sesión 649b589e): no es del mod.** La partida guardada lleva los nombres de las fes y los ritos en el idioma con que se empezó (`catholic` → «Catolicismo», «católica»). Con una partida empezada en inglés saldrán en inglés.
- **«Catolicismo» con el juego en inglés** (run `dd736d45`, anuncio de Alt+X: «Rito: Catolicismo»). Los textos del juego deben salir siempre en el idioma del juego. El nombre no está en el mod generado. Empezar por averiguar de dónde sale: la expresión del rito en `county_sheet.py` o en la consulta de provincia (`province_navigation`, `companion/province_model.py`), alguna tabla de nombres generada desde la localización española, o la partida guardada, creada con el juego en español. Después, comprobar con el juego en inglés que dice «Catholicism».
