# Investigación de la ficha de personaje — 3 de octubre de 2026

**Implementación posterior 0.1.25:** instalada la lectura por campos y
categorías del personaje seleccionado con Alt+I. Los hallazgos siguientes son
el antecedente; la prueba viva de los nuevos campos continúa pendiente.
Véanse [la implementación y las instrucciones](ficha-personaje-0.1.25.md).

**Continuación del 5 de octubre:** la sonda de arranque `1c6a0f84` acreditó
la marca de carga y dos callbacks por dos pulsaciones físicas de Alt+D, con
contadores 0/1/2 y tres avisos Tolk aceptados. El jugador confirmó oír los tres.
Ya se puede pasar a comprobar las consultas del personaje;
no hace falta repetir el bloqueo de carga/callback para este recorrido.
Véanse [resultado y alcance](sonda-carga-personaje-2026-10-03.md).
La causa de las sondas temporales fallidas sigue sin aislar; no se ha probado
recarga en caliente ni los campos nuevos descritos debajo.

**Revisión posterior de atajos:** el jugador pidió estudiar Ctrl+D, Alt+I y
Ctrl+I antes de implementar. Ctrl+D está ocupado por el mapa de desarrollo;
Ctrl+I tiene un uso en el editor de nodos. Se recomienda Alt+I, sin acción
encontrada en los archivos revisados. No se ha cambiado la sonda ni validado
esa nueva tecla en vivo. Véase [la auditoría y su alcance](atajos-ficha-personaje-2026-10-05.md).

## Estado y petición del jugador

El jugador pidió investigar los datos del personaje seleccionado antes de
implementar la ficha. Propuso **Alt+D** para abrir un panel reutilizable también
en campaña, **Re/Av Pág** para cambiar de categoría y **Arriba/Abajo** para
recorrer sus elementos. Autorizó abrir CK3 y, después, una sonda temporal con
restauración del archivo original. Al terminar pidió conservar esta documentación.

Estado: **investigado en los archivos GUI y el volcado de tipos de CK3
1.20.0.3**. El panel no está implementado. La sonda temporal no produjo mensajes
de detalles válidos; no hay comprobación técnica viva de los campos nuevos ni
confirmación del jugador con lector para esta ficha. La selección de personajes
sí tiene su propia confirmación anterior en
[personajes 0.1.20 y recorrido 0.1.24](personajes-0.1.20.md).

Base revisada: commit `db086b1d9ccba699dd5a0a075e343eaa92bceb36`, payload
`0.1.24-experimental`. Esta investigación y su documentación no cambian la
versión del mod ni amplían la cobertura confirmada de Empezar o campaña.

## Dos fuentes de datos diferentes

La ficha de destacados en Nueva partida utiliza
`GameSetup.GetSelectedCharacter`, cuyo tipo declarado es **`BookmarkCharacter`**.
La GUI original establece ese contexto en `frontend_bookmarks.gui:1589`.
Es un objeto del escenario de inicio; no equivale al personaje completo de una
campaña. La selección nativa utiliza
`GameSetup.SetSelectedCharacter(BookmarkCharacter.Self)` y muestra la ficha lateral.

El volcado revisado contiene 39 declaraciones de `BookmarkCharacter`, contando
sus variantes Function/Promote. No declara una colección de rasgos, habilidades
ni una promoción directa a `Character`. Esto limita este contrato concreto; no
demuestra que sea imposible encontrar otra vía legítima en el motor.

| Dato | Acceso declarado de `BookmarkCharacter` | Alcance |
|---|---|---|
| Nombre | `GetName` | Nombre localizado del destacado |
| Edad | `GetAge` | Entero; pendiente de lectura mediante la sonda |
| Cultura | `GetCultureName` | Nombre localizado |
| Religión/rito | `GetReligionName` | La presentación original de esta versión usa «Rito» |
| Gobierno | `GetGovernmentType.GetNameWithIcon` | Conservar el significado del icono |
| Subtítulo | `GetSubheading` | Texto original del escenario |
| Dinastía | `HasDynastyTemplate`, `GetDynastyTemplate.GetName` | Consultar su condición original |
| Casa | `HasDynastyHouse`, `GetDynastyHouseTemplate.GetName` | Consultar su condición original |
| Título y rango | `HasTitle`, `GetTitleName`, `GetTitleTierName` | Hay personajes sin título |
| Dificultad | `GetDifficulty` | Texto del destacado |
| Historia y recomendación | `GetDescription` | Ya existe lectura de descripciones en el adaptador |
| Personajes relacionados | `GetRelatedCharacters`, `GetRelation` | Lista del escenario; no es toda la familia |
| Tooltip | `GetTooltip` | Texto localizado evaluado; no asumir que añade rasgos |
| Tipo de inicio | `StartAsExistingRuler` | Condición declarada; no inicia campaña |

El tooltip original usa `BOOKMAR_CHARACTER_TOOLTIP`, en
`game/localization/spanish/bookmark/bookmark_l_spanish.yml`. Incluye los datos
de nombre, edad, título, cultura, rito y descripción según la variante utilizada.
Los modelos de relacionados se encuentran en `frontend_bookmarks.gui:1706` y
`:1778`; la GUI contempla grupos de uno y dos acompañantes.

En la selección de **cualquier gobernante**, la GUI del lobby usa
`LobbyView.GetSelectedPlayable.GetCharacter` (`multiplayer_lobby.gui:175`).
Ese contexto sí es **`Character`**. El panel original de esa pantalla utiliza:

- `Character.GetAge` para edad (`:456`).
- `Character.GetTraitIndices` → `GetTraitForIndex(int32.GetInt)` y condición
  `Trait.IsPersonality` para rasgos de personalidad (`:486`, `:494`, `:495`).
- `Character.GetRite`, `GetFaith` y `GetCulture` (`:515`, `:527`, `:543`).

En campaña, `window_character.gui` accede a
`CharacterWindow.GetTraitArrays` (`:1205`) y `CharacterWindow.GetSkills`
(`:1249`). La ficha ampliada utiliza `TraitArrays.GetPersonalityTraits` y
`TraitArrays.GetTraits` (`:3817`, `:3850`). Estos son accesos del contexto de
la ventana, no getters intercambiables con `BookmarkCharacter`.

El tooltip de rasgos utiliza
`Trait.GetNameNoTooltipWithDefault(Character.Self)` y
`Trait.GetFullDescription(Character.Self, Character.GetRite.Self)` en
`shared/cooltip.gui:194` y `:203`. Es relevante conservar esa descripción
evaluada, incluidos efectos y condiciones ligados al personaje y su rito.
La presencia en código no acredita todavía su extracción, navegación o voz.

## Lo observado en la sesión del jugador

El jugador abrió su perfil habitual y seleccionó Harald Hardrada en
`bm_1066_hastings` («El destino de Inglaterra», 1066). La sesión del adaptador
era `83fa350d-35fd-4e40-b037-5d1244fb39bd`. El registro semántico previo a las
sondas identificaba `bm_1066_hastings:k_norway`, `selected=true`, generación 2,
revisión 26, posición 3 de 5, nombre y descripción. Esta es evidencia de la
selección y de los campos que ya publicaba el adaptador.

La captura aportada muestra edad 51, cultura noruega, Rito romano, gobierno
feudal, dinastía Yngling y los acompañantes Olaf e Ingegerd. Es **contexto visual
aportado por el jugador**; esos valores no se obtuvieron mediante la sonda
semántica nueva. No usar capturas, OCR o reconocimiento visual como fuente
durante la ejecución del mod.

La revisión UIA de esta pantalla devolvió un panel `Crusader Kings III` sin
controles hijos. No hubo una superficie suficiente para leer sus campos con
UIA en esta observación. No repetir la auditoría del menú principal como si
fuera una investigación nueva ni generalizar este resultado a todo CK3.

## Sondas temporales y restauración

Se prepararon primero perfiles aislados. Uno abrió un diálogo de autenticación
de Steam, que el jugador descartó manualmente. El intento visible con marcador
`d37175b0-bd74-4b85-beca-4feabfe9f196` quedó en la fase de selección automática;
no publicó la ficha esperada. No contar ese intento como selección, lectura o
validación de teclado. Los intentos aislados no resolvieron la investigación.

Después se instrumentó temporalmente un único archivo del mod activo:

```text
C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III\mod\alfreds-accessible-ck3\gui\frontend_bookmarks.gui
```

La autorización expresa del jugador fue «Sí, sonda y restauración». Una copia
anterior había sido rechazada por revisión automática porque faltaba esa
autorización frente a «No escribas nada aún» y la restauración no formaba parte
del comando. Tras la autorización, cada aplicación se ejecutó dentro de un
mismo proceso con comprobaciones de hash, ventana de 50 segundos y restauración
en `finally`. No se modificó la instalación base del juego.

Marcador de investigación: `3f269aaf-790c-46ae-ac35-00185e01cc97`. Hubo tres
variantes: publicación por el transporte existente con `_show`, disparador
`trigger_on_create` y emisión directa por `ExecuteConsoleCommand` con receptor
temporal Alt+D. **Las tres operaciones terminaron con cero mensajes capturados
de detalles y restauración verificada**. En sus intervalos de captura no hubo
nuevos bytes en `error.log`. La ausencia de errores no acredita la ejecución
correcta de la sonda ni de sus getters.

Durante la investigación se observó la ficha lateral cerrada, cambios de foco
entre CK3 y otras ventanas y periodos sin mensajes del transporte. Más tarde
reaparecieron mensajes del adaptador original. No se aisló la causa de los
fallos: **no está demostrado que la recarga estuviera inactiva, que hubiese
perdido la selección, o que un getter fallase**. Las explicaciones de progreso
sobre recarga/transporte eran hipótesis, no un diagnóstico confirmado.

El proceso del juego consultado llevaba `-debug_mode` y el perfil de OneDrive.
No se demostró que copiar el archivo bastase para cargar y ejecutar la sonda
dentro de los 50 segundos. Tampoco quedó acreditado el callback físico Alt+D.
La captura de una tecla por la compañera no prueba su recepción por CK3.

SHA-256 del archivo instalado original y restaurado:
`C96C97B80B444EADD53FFF8ACC6AFD944DAE0FF4EEC6A0CFF72D388AF2FFF022`.

Artefactos locales, **ignorados por Git y no garantizados en otra máquina**:

- `runtime/character-details-live/prepare.py` y `prepare-direct.py`.
- `runtime/character-details-live/run-temporary-probe.ps1`.
- `runtime/character-details-live/3f269aaf-790c-46ae-ac35-00185e01cc97/`:
  `original.gui`, `instrumented.gui`, `receipt.json` y capturas de logs.
- Los archivos `observed-debug.log` y `observed-error.log` conservan únicamente
  el último intento y estaban vacíos; los intentos anteriores los sobrescribieron.

No copiar archivos completos del juego a documentación o al repositorio para
preservar esta investigación. La evidencia resumida y los hashes quedan en
[el registro de evidencia](evidencia/ficha-personaje-investigacion-2026-10-03.json).

## Diseño propuesto para retomar

La navegación solicitada está decidida por el jugador. La distribución concreta
de categorías y Escape para cerrar son propuestas pendientes de implementación.
Un núcleo común puede conservar categoría, posición, historial, voz y vuelta al
foco anterior, con proveedores distintos para `BookmarkCharacter` y `Character`.
Revisar `companion/window_state.py`, `tools/window_navigation.py`,
`tools/setup_windows.py` y los modelos de controles/colecciones antes de crear
una pila o un cursor paralelos. No reutilizar una ruta de ventana como identidad
de cada personaje sin considerar historial y contexto.

La fuente debe ser **el personaje seleccionado realmente**, que puede diferir
de la fila anunciada mientras el jugador navega. Conservar sesión, generación,
identidad, procedencia y condiciones originales. Para destacados, los rasgos
sin fuente deben figurar como no disponibles en este contexto, no como una
lista vacía ni como datos reconstruidos desde archivos de historia.

En `game/gui/shortcuts.shortcuts`, Re Pág y Av Pág son `zoom_out`/`zoom_in`
(`:8`, `:9`). Alt+D está asignado a `domicile`, `faith_details`,
`holy_site_inventory` y `mass_directives` (`:183`, `:204`, `:205`, `:213`), además
del alias `_alt_d` (`:604`). Auditar los receptores vivos de cada contexto.
Al abrir el panel, ceder las teclas de los controles competidores con `enabled`;
no repetir la técnica fallida de cambiar dinámicamente `shortcut` a `tab_14`.
Al cerrar, devolver navegación, foco y estado de pausa conforme al contexto.

## Siguiente comprobación concreta

1. Confirmar el perfil habitual, el contrato 1.20.0.3 y el hash del archivo
   instalado antes de preparar otra sonda. Los hashes de esta sesión no son un
   contrato permanente para futuras instalaciones.
2. Demostrar primero que la instrumentación temporal se cargó y que un callback
   diagnóstico inocuo emite un marcador desde CK3. Mantener el juego en primer
   plano durante la prueba y distinguir entrada, callback y emisión. Resolver
   la carga/recarga antes de aumentar la cantidad de getters.
3. Leer `HasSelectedCharacter`, identidad, nombre y edad de una selección ya
   establecida; contrastar el cambio al seleccionar un segundo personaje con
   teclado. Después añadir rito, cultura, gobierno, descripción y relacionados.
4. Si la recarga no ofrece un recorrido fiable, preparar una sonda para cargar
   desde un arranque controlado, con restauración acotada y manifiesto. No
   iniciar campaña ni repetir la selección automática aislada como prueba de
   accesibilidad. No truncar logs de una sesión viva.
5. Investigar la transición nativa a «cualquier gobernante» y el contexto
   `LobbyView.GetSelectedPlayable.GetCharacter` para los rasgos. No sustituirla
   por `StartGame`/`OnStart`. La existencia de
   `GetScriptedCharacterByHistoryID` o `GetTitleByKey` no demuestra que devuelvan
   aquí un personaje utilizable; no se probaron durante esta investigación.
6. Tras disponer de una fuente viva, implementar el panel reutilizable y
   comprobar apertura/cierre repetidos, cambio de selección, categorías no
   disponibles, competencia de atajos y recuperación del foco. Conservar los
   datos visibles al jugador y los tooltips originales. La prueba humana de
   teclado y lector debe registrarse por separado de las pruebas técnicas.

No hay pruebas funcionales nuevas de esta ficha. Los resultados anteriores de
145 pruebas Python y 21 de instalación pertenecen a las entregas documentadas
de 0.1.23/0.1.24, no a esta investigación.
