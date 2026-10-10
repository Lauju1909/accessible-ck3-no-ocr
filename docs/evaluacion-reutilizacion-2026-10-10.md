# Evaluación de reutilización: F1, F2, Pistas y configuración inicial

Fecha: 10 de octubre de 2026, sobre `main` en 0.3.1. Estado: **investigado**
(lectura del código y de los `.gui` de CK3 1.20.0.3). Las propuestas se
implementaron en 0.3.4 ([motor-hojas-0.3.4.md](motor-hojas-0.3.4.md)) con estos
límites: utilidades comunes solo en las hojas y Alt+Z (no en el menú); el
Dominio de F2, las Pistas y sus pruebas no se migran al código común; la
compañera conserva las ramas propias de Pistas; las claves con contexto las
señala el reconocimiento, no el generador.

Objetivo: que la próxima superficie (F3, Ejército) y las siguientes sean
sobre todo definiciones, sin repetir investigaciones ni correcciones ya
hechas.

## Resumen

- F1, F2 y el panel de Pistas ya comparten el motor de hojas
  (`tools/sheet_engine.py`) y un mismo analizador en la compañera
  (`parse_sheet`). Eso funcionó: F1 necesitó siete pruebas físicas
  (57452cd1 … 2c4f7103); F2 y Pistas, tres cada una. F2 y Pistas no
  añadieron módulos a la compañera.
- Aun así, cada hoja nueva cuesta 400–600 líneas de generador, otras tantas
  de pruebas y toca unos diez archivos para registrarse. El coste ya no está
  en leer datos, sino en cuatro cosas que cada hoja resolvió por su cuenta:
  1. listas anidadas o con elementos ocultos;
  2. traspaso de foco entre hojas;
  3. ventanas nativas sin lectura que abre Intro;
  4. atajos nativos fuera de la ventana adaptada.
  Todos los fallos físicos de F2 y de Pistas fueron de estas cuatro clases.
- La configuración inicial (menú, Nueva partida, reglas, DLC, lobby,
  geografía) usa otra arquitectura (controles AAC5 publicados por `_show`,
  tablas de navegación calculadas en Python). Está confirmada por el
  jugador: no conviene migrarla. Sí comparte fragmentos que hoy están
  copiados.
- Recomendación: antes de F3, un registro de hojas, un segmento de lista
  genérico, una auditoría de atajos que vea los heredados y un arnés de
  pruebas común. Con eso F3 se reduce a definiciones y decisiones del
  jugador.

## Lo que ya es común

| Pieza | Dónde | Usan |
|---|---|---|
| Toma y devolución del foco en el HUD, observador, ciclo de 0,2 s | `Sheet.hud_widgets`, `Sheet.window_widgets` | F1, F2, Pistas |
| Categorías fijas y de pestaña; pestaña por condición nativa | `Category`, `Tab` | F1 (`IsTabShown`), F2 (variable `bookmark`), Pistas (sin pestañas) |
| Datos sueltos, filas de un modelo, segmentos propios | `Scalar`, `Rows`, `Custom` | las tres |
| Intro: retrato (`DefaultOnCharacterClick`) o `onclick` nativo de la fila | `open_button`, `action_button` | las tres |
| Productor con firma, revisión y buzón; emisor único | `Sheet.publisher`, `campaign_emitter` | las tres y Alt+Z |
| Formato AACF1 (aviso, detalle, categoría, tipo, ordinal, tamaño, etiquetas, texto) | `parse_sheet` | AACF1, AACR1, AACA1 |
| Limpieza de códigos de formato, enlaces e iconos | `clean_sheet_text` | las tres y AACS1 |

Teclas: Arriba/Abajo, Re Pág/Av Pág, Alt+V, Mayús+V, Intro y Escape son ya
el estándar de hecho en F1, F2, Pistas y también en las dos fichas del menú
(personaje destacado y titular del lobby). Conviene declararlo como
convención y no volver a decidirlo por superficie.

## Lo que está repetido

### Entre hojas de campaña

- `DomainTree` (F2) y `TipList` (Pistas) son el mismo patrón con otros
  nombres: lista de dos o tres niveles; solo el padre enfocado muestra sus
  hijos (`aac_mr_d`, `aac_sg_g`); marcas de borde resueltas en el pulso
  siguiente por el widget que tiene los datos (`/last`, `/next`, `/f`,
  `/b`); un widget de poda sin `datamodel` para conservar el `INDEX` del
  padre; Intro que pliega o despliega con `toggled` y «Desplegado/Plegado».
  `resolver` está copiado tal cual; `size`, `has_items`, `more`, `plus` y
  `minus` también.
- Las alertas son una lista plana con elementos que salen (`IsRemoving`),
  la misma lógica de saltar ocultos que las pistas descartadas.
- `RealmSheet.quiet` y `SuggestionsSheet.quiet` añaden la misma variable
  `toggled`.
- Formato de números en tres sitios: `num`, `fixed`, `signed` (motor),
  `decimal` (F2), `tenths`, `whole`, `balance` (Alt+Z).
- `campaign_summary.py` redefine `ACTIVE`, `PLAIN`, `ALT_ONLY`,
  `SHIFT_ONLY`, `PAD` y `chain`, que ya están en el motor.

### En todo el generador

- El patrón «capturar la autorización una vez y aplicar cada cambio con
  `Select_CString`» está implementado como función en cinco módulos
  (`sheet_engine.guarded`, `geography_gui.guarded`,
  `bookmark_accessibility.guarded`, `lobby_options.updates`,
  `setup_identities.updates`) y copiado en línea en una docena de módulos
  más.
- `join`/`concatenate` existe tres veces (`shortcut_diagnostics`,
  `tutorial`, `build_mod`); `tick` tres (`sheet_engine`,
  `event_accessibility`, `province_navigation`); `chain` dos.
- El relleno de 8192 `x` está escrito en línea en 19 archivos; los
  modificadores Alt solo y Mayús solo, en 9; `ACTIVE`, en 5.

### Entre la configuración inicial y la campaña

- Hay tres fichas de personaje con la misma navegación: personaje
  destacado (`character_details.py`, `BookmarkCharacter`), titular del
  lobby (`lobby_character_fields.py`, `Character`) y F1. Las dos del menú
  tienen `destination()` casi idéntica. La del lobby y F1 repiten los textos de
  género, ubicación o encarcelamiento, orientación y personalidad.
- La ficha del menú usa `Field(categoría, etiqueta, valor, disponible,
  texto si falta)`; F1 usa `Scalar(clave, texto, disponible)` y salta lo no
  disponible. Son el mismo concepto con dos decisiones distintas sobre los
  campos ausentes.
- `semantic_gui.py` es la capa genérica del menú, pero conoce ventanas
  concretas (`if window == 'rules'`, `'dlc'`, claves `start_status` y
  `difficulty_adjustment`, ventanas del lobby). Cada superficie nueva del
  menú añadiría otra rama.

## Coste de registrar una hoja hoy

Puntos que tocó Pistas (y que tocará F3) fuera de su propio módulo:

1. `sheet_engine.py`: constantes `*_RAW` y `*_OPENED`, `NATIVE_BLOCKER`,
   `FREE_FOCUS`.
2. `peers` de cada hoja existente (`character_sheet.py`, `realm_sheet.py`)
   y la lista propia; `order_widget` solo distingue panel frente a F1/F2.
3. `window_navigation.PARENTS`.
4. `event_accessibility.OUTBOXES` y la limpieza de variables en
   `frontend()`.
5. `build_mod.py`: adaptación del HUD y de la ventana, archivo de salida y
   entrada del manifiesto.
6. `companion/protocol.py`: prefijo, `PREFIXES`, parámetro del `Decoder`,
   rama de análisis, límite de tamaño y dos etiquetas de error.
7. `companion/main.py`: lectura del manifiesto, `Decoder` y mapa `native`.
8. `companion/character_sheet_model.py`: `NOTICES` (unión de todas las
   hojas) y ramas de `speech` por superficie.
9. El entorno simulado de las pruebas de las demás hojas (cada función
   global nueva, p. ej. `IsCenterWindowOpen`, se añadió a las tres).

Los `peers` y las condiciones de apertura crecen con el cuadrado del número
de hojas: cada una nombra a todas las demás.

## Lecciones que aún dependen de la memoria

| Lección (run) | Dónde está hoy | Debería estar |
|---|---|---|
| Ningún trabajo en el `_show` de un hijo (0e2b8be8, ca4deb83) | motor | ya resuelto |
| Pulso ligero, cálculo en 0,2 s (8ab339ae) | motor | ya resuelto |
| Listas que se construyen tarde (Cortesanos) | motor (`healing`) | ya resuelto |
| `Localize` pierde el contexto (7ee7ae27, 9394d473) | cada hoja a mano | comprobación del generador: avisar si la clave usa `[Character.`, modelos o localización personalizable |
| Traspaso directo entre hojas (ad098774, 9394d473) | `peers` y `order_widget` | registro de hojas |
| Ventana nativa sin lectura con `button_primary` (2b0c6604, 8fbe4763) | solo Pistas | motor, para toda hoja cuyo Intro abra algo |
| Atajo nativo fuera de la ventana: `hud_faith` (143a6d8b) | solo Pistas | auditoría de atajos |
| Atajos en controles nativos ocultos del menú (hallazgo del 10 de octubre) | AGENTS.md | auditoría de atajos |
| El modelo tarda un pulso tras la acción nativa (143a6d8b) | solo Pistas (`hold`) | opción del segmento de lista |
| Avisos falsos al cargar (143a6d8b) | solo Pistas (`warm`) | aviso genérico, si otra hoja anuncia novedades |

## Propuestas, por orden

1. **Utilidades de expresiones en un solo módulo** (`join`, `chain`,
   `any_of`, `conjunction`, `has`, `guarded`, `tick`, modificadores,
   `ACTIVE`, relleno, números, `size`/`more`/`plus`/`minus`). Sin cambio de
   salida: comprobar byte a byte, como en el refactor de F1 en 0.3.0. Riesgo
   bajo; empezar por las hojas y Alt+Z, no por el menú.
2. **Registro de hojas.** Cada hoja declara clave, foco, ventana, protocolo,
   buzón, condición nativa de apertura y capa (lateral como F1, pestaña
   principal como F2/F3, panel como Pistas). De ahí salen los `peers`,
   `*_OPENED`, `PARENTS`, `OUTBOXES`, la limpieza de `frontend()`, la
   exclusión en `NATIVE_BLOCKER` y una entrada `sheets` del manifiesto.
   `order_widget` se generaliza a N hojas: la última que se abre (flanco de
   subida) queda encima; al cerrarse, vuelve la anterior aún abierta. La
   compañera construye prefijos y categorías desde `sheets`, sin tocar
   `protocol.py` ni `main.py` por hoja. AACF1, AACR1 y AACA1 no cambian de
   formato. Cambia la salida generada: pide prueba de regresión de F1, F2 y
   Pistas y una prueba física.
3. **Segmento de lista genérico** (`NestedRows` o similar): padre, hijos y
   nietos opcionales; condición de visibilidad por elemento (saltar
   ocultos); marcas de borde; plegado con Intro y anuncio del estado;
   espera de N pulsos tras una acción nativa. `DomainTree` y `TipList` son
   sus dos primeros casos; migrarlos solo con salida idéntica o con sus
   pruebas actuales. Usarlo primero en F3.
4. **Cesión ante ventanas nativas en el motor**: `NATIVE_BLOCKER`, foco
   `native`, aviso «Ventana del juego sin lectura» y retorno, hoy solo en
   Pistas, como opción de cualquier hoja.
5. **Auditoría de atajos que vea lo heredado**: `check_shortcuts` solo
   mira propiedades literales de la propia ventana. Debe resolver los
   `type` (p. ej. `button_primary` hereda `confirm` y `confirm_2` de
   `shared/buttons.gui:25`), incluir Intro cuando la hoja lo use y revisar
   también `hud.gui`. El resultado es la lista de receptores que hay que
   ceder con `enabled`. Es factible: un recorrido de los `type` de
   `game/gui` encuentra siete tipos que heredan `confirm`
   (`button_primary`, `button_primary_big`, sus `_placeholder`,
   `confirmation_popup`, `decision_confirm_button` y
   `ending_decision_button`).
6. **Arnés de pruebas común** (`tests/sheet_harness.py`): `walk`, `live`,
   `step`, `settle`, `press`, `publish`, `speak` y un entorno base
   (aritmética, ventanas nativas cerradas, modificadores). Hoy cada archivo
   de pruebas repite unas 150 líneas y cada global nueva se añade en tres.
7. **Compañera**: sustituir las ramas `if self.surface == 'suggestions'`
   por una política por superficie (verbosidad, cómo se leen los avisos).
8. **Herramienta de reconocimiento** (`tools/survey_window.py <gui>`):
   imprime raíz, contextos (tipo o global según `data_types`), condición de
   apertura en `hud.gui`, pestañas y su fuente, atajos propios y heredados,
   modelos con su anidamiento, `onclick` nativos y claves de `Localize` con
   contexto. Es la ficha de investigación de cada ventana, automática.

Para la configuración inicial, solo extraer sin cambiar comportamiento:

- un módulo de textos de personaje (género, ubicación o encarcelamiento,
  orientación, personalidad, «(muerto)/(muerta)», persona con edad), común a
  F1 y a la ficha del lobby;
- una `destination()` común para las fichas por campos;
- si se añade otra superficie del menú, pasar las excepciones de
  `semantic_gui.py` a parámetros del control.

Decisión pendiente del jugador: Re Pág/Av Pág saltan 20 filas en reglas,
DLC y geografía, pero cambian de categoría en fichas y hojas; Inicio/Fin
existen en el menú y en eventos, no en las hojas.

## F3 (Ejército): lo ya investigado

Leído en los archivos de 1.20.0.3; nada probado.

- **Ventana**: `military_view` en `game/gui/window_military.gui`. Contexto
  `MilitaryView`, que es un tipo (`data_types_uncategorized.txt:83141`):
  raíz `MilitaryView.GetCharacter`. Mismo tamaño y anclaje que F2
  (`Window_Size_MainTab`, `top|right`).
- **Apertura**: `IsGameViewOpen('military')` (`hud.gui:501`), atajo nativo
  `military_window` (F3). Misma técnica que F2, sin depender de `_show`.
- **Pestañas**: `MilitaryView.IsTabActive('owned_armies' | 'title_troops' |
  'mercenary')`. `title_troops` solo con mecánica `administrative`. Atajos
  `tab_1`, `tab_2` y uno dinámico (`Select_CString` en `shortcut`, línea
  329): 0.2.8 vio que un `shortcut` dinámico no se reevalúa, así que hay
  que comprobar Ctrl+2 y Ctrl+3 con y sin gobierno administrativo.
- **Subpestañas**: Mercenarios usa la variable `military_view_mercenaries`
  (`mercenaries`, `hireable_rulers`, `holy_orders`; el `_show` la fija a
  `mercenaries`) con atajos `sub_tab_1…3`; Ejércitos usa
  `military_view_armies` (`personal`, `imperial`). El motor ya lo admite:
  cada subpestaña es un `Tab` con condición compuesta, como `bookmark` en
  F2.
- **Listas**: `GetHeldTitleItems` → `MilitaryItem.GetOwnedMaa` (anidada),
  `GetHiredMercenaries` y `GetHiredHolyOrders` → `HiredTroopItem.GetRegiments`
  (anidada), `GetEventTroops`, `AccessAllAdministrativeArmies`,
  `GetAllMercenaries`, `GetAllHireableRulers`, `GetAllHolyOrders`,
  `GetRallyPoints`. Dos listas anidadas: primer uso del segmento genérico.
- **Acciones nativas**: `MilitaryItem.OnClick`, `OnClickTitle`,
  `HiredTroopItem.Hire`, `MilitaryView.ShowLevies`, `ShowKnights`,
  `OnAddRallyPoint`, `Regiment.ToggleMaaView`, entre otras.
- **Riesgo de Intro**: el `button_primary` «Levantar todos» (`RAISE_ALL`,
  `PlayerRaiseAllRegiments`, línea 159) hereda `shortcut = confirm` y
  `confirm_2`. Con F3 abierta, Intro levanta todos los ejércitos, y el
  jugador no lo sabría. F1, F2 y el panel no tienen ningún receptor de
  Intro heredado, por eso `check_shortcuts` nunca lo ha necesitado. Ver
  la sección siguiente para las demás pestañas principales.
  Decisión del jugador: ceder ese receptor con `enabled`
  mientras el cursor esté en otra fila, o exponerlo como elemento
  «Levantar todos» con anuncio del resultado.
- Atajo nativo propio `knights` (comprobar su tecla).
- **Ventanas nativas**: con el mismo anclaje que F2, F3 probablemente cuenta
  como ventana izquierda; al registrarla hay que excluirla de
  `NATIVE_BLOCKER`, o el panel la tratará como ventana sin lectura.
- **Por comprobar**: si F2…F6 se excluyen entre sí (comparten el hueco de
  pestaña principal). Si es así, solo F1 y el panel se superponen a F3.

## F3, F4, F5, F6 y F8: comparación

Leído en los archivos de 1.20.0.3 con un reconocimiento automático (raíz,
contexto, pestañas, atajos con herencia de tipos, modelos y acciones); nada
probado. F7 (Facciones) y F9 (Actividades) quedan fuera por ahora.

Lo común, ya resuelto por el motor: las cinco son pestañas principales como
F2 (`Window_Size_MainTab`, anclaje `top|right`); el HUD las abre con
`ToggleGameView(Data)` y su estado se observa con `IsGameViewOpen`; su
contexto es un tipo con métodos (`data_types`); las pestañas son
condiciones nativas con los atajos Ctrl+1…3; según el reconocimiento,
ninguna usa Arriba, Abajo, Re Pág, Av Pág, Alt+V ni Mayús+V.

| Tecla | Vista (`IsGameViewOpen`) | Raíz y contexto | Pestañas |
|---|---|---|---|
| F3 | `military` | `military_view`, `MilitaryView` | `IsTabActive('owned_armies'/'title_troops'/'mercenary')`; subpestañas por variable |
| F4 | `council_window` | `council_window`, `CouncilWindow` | `IsPlayerCouncilShown`, `IsLiegeCouncilShown`, `IsTopLiegeCouncilShown` (sin `diarchy_tab`) |
| F5 | `court_window` | `court_window`, `CourtWindow` | `IsShowPositions`, `IsShowCourt`, `IsShowPrison` |
| F6 | `intrigue_window` | `intrigue_window`, `IntrigueWindow` | `IsTabShown('schemes'/'hooks_and_secrets'/'puppets')`; el `_show` vuelve a Intrigas |
| F8 | `decisions` | `decisions_view`, `DecisionsView` | variables `decision` y `great_projects` |

Contenido de cada una:

- **F3 Ejército**: unas diez listas; dos anidadas (títulos → hombres de
  armas; tropas contratadas → regimientos). Es la más grande (4210 líneas).
- **F4 Consejo**: puestos fijos (`CouncilWindow.GetCouncillor('councillor_…')`,
  más visir, kurultái y ministros según el gobierno); cada puesto tiene su
  tarea activa y su consejero (`GetActiveCouncilTask.GetCouncillor`) y una
  lista de tareas posibles que se despliega (`ShowHideTasks`), igual que las
  posesiones vacías de F2. Sencilla.
- **F5 Corte**: listas de personajes (`CharacterSelectionList`,
  construcción tardía como Cortesanos en F1); Intro sobre un personaje abre
  F1, ya accesible. Sencilla en Corte y Prisión; los puestos de corte
  (`window_court_positions.gui`, anidados) cuestan más.
- **F6 Intriga**: cuatro grupos fijos de intrigas
  (`GetPersonalSchemes`, `GetHostileSchemes`, `GetPoliticalSchemes`,
  `GetContractSchemes`), intrigas conocidas, ganchos (dos listas), secretos
  (anidados: quién los conoce), contramedidas y títeres (anidados).
- **F8 Decisiones**: grupos → decisiones (dos niveles, siempre visibles) y
  tres listas de grandes proyectos. Intro (`DecisionsViewItem.OnSelect`)
  abre otra ventana, el detalle (`decisiondetail_view`, `decision_detail`,
  contexto `DecisionDetailView`: título, descripción, requisitos, coste,
  efectos, `CanConfirm`, `Confirm`). Sin el detalle, F8 solo informa: hace
  falta una segunda hoja pequeña, solo de datos sueltos.

Teclas nativas peligrosas (el jugador no las percibiría):

- **F3**: Intro levanta todos los ejércitos (`button_primary`
  «Levantar todos», hereda `confirm`). Q abre los caballeros.
- **F5, pestaña Prisión**: Alt+1, Alt+2 y Alt+3 son las acciones en masa
  sobre los prisioneros (pedir rescate, liberar y **ejecutar** a todos),
  heredadas de `hbox_mass_prison_actions`.
- **Detalle de F8**: Intro toma la decisión (`decision_confirm_button`
  hereda `confirm`; `enabled = CanConfirm`).
- **F4**: la ventana principal no tiene ninguna; su subventana de ubicación
  de tarea (`potential_task_location_window`) tiene un `button_primary_big`
  «Atrás» que recibe Intro.

Acciones que abren ventanas sin lectura (necesitan la cesión del panel en
el motor): elegir consejero (F4), interacciones de personaje (F3, F5, F6),
cancelar una intriga y elegir agentes (F6), contratar mercenarios y la
intención de saqueo (F3).

Huecos del motor que comparten las cinco (hacer una vez):

1. Registro de hojas (cinco hojas nuevas no caben en `peers` a mano).
2. Lista anidada genérica: F3, F4, F6 y F8.
3. Intro sobre un dato suelto (`Scalar` con acción): desplegar las tareas
   de un puesto (F4) y confirmar una decisión (detalle de F8).
4. Cesión ante ventanas nativas para todas las hojas.
5. Auditoría de atajos con herencia de tipos y teclas fuera del estándar
   (Intro, Alt+1…3, Q).
6. `pending()` de F2 al motor, para entregar primero la lectura y dejar
   categorías «Lectura pendiente».

Lo que no se puede ahorrar: decidir con el jugador qué se lee en cada fila
y qué hace Intro, y comprobar los getters de cada tipo de fila. Muchas filas
usan plantillas de otros archivos (p. ej. `widget_decision_item`); la
herramienta de reconocimiento debe seguir los tipos para listar su texto.

## Lista de comprobación para cualquier ventana nueva

1. Raíz y contexto: ¿tipo o global? (`runtime/probe/logs/data_types/`).
2. Condición de apertura observable desde `meta_info` (`IsGameViewOpen` o
   variable puesta en `_show`/`_hide` de la raíz, nunca de un hijo).
3. Origen de la pestaña y de las subpestañas; atajos nativos de pestaña.
4. Atajos de la ventana, heredados por tipo y del HUD que compitan con las
   teclas de la hoja.
5. Modelos, anidamiento, elementos ocultos o que salen, listas tardías.
6. `onclick` nativos que reutilizará Intro y qué ventana abre cada uno.
7. Claves de `Localize` que pierden contexto.
8. Iconos y códigos nuevos (`character_sheet_unknown_icons` en
   `reader.jsonl`).
9. Exclusión mutua o superposición con las otras hojas.
10. Decisiones del jugador: categorías, orden, verbosidad, qué hace Intro.
