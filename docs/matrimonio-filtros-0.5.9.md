# Matrimonio: ordenación, fe, cultura y alianza militar (0.5.9)

Pedido del jugador: ampliar Concertar matrimonio con los controles de elecciones, siguiendo la captura.

## Orden y navegación

Se reutiliza `character_list_controls.py`. En la sección principal: interacción y participantes, Matrilineal, Gran boda,
indicación del juego, Invertir orden y las cinco habilidades, candidatos y contador. Las habilidades siguen los iconos de izquierda
a derecha: Diplomacia, Marcial, Administración, Intriga y Aprendizaje. Intro ejecuta SortBySkill con los índices nativos 0…4;
Invertir orden llama a RevertSortOrder. Ambos actúan sobre MatchmakerInteractionWindow.GetCharacterList.

Página abajo abre Filtros de matrimonio: Fe (`religion_filter`), Cultura (`culture_filter`), Alianza militar (`alliance_filter`),
en el orden del panel de filtros nativo. Arriba/Abajo recorre cada filtro y sus opciones; la opción activa dice «seleccionado»;
Mayús+V lee su descripción; Intro selecciona. No se sustituyen las opciones por comparaciones o filtros propios del mod.

Al final aparece «Predeterminados. Restablecer filtros. Intro», igual que el botón inferior de
`window_character_filter.gui` (`drop_filters`, CHARACTER_RESET_FILTERS). Ejecuta
`CharacterSelectionList.OnResetFilters`, sin argumentos; el juego decide los valores predeterminados.
La misma pieza está disponible en elecciones. No se añade una ordenación propia al restablecer.

Cada candidato conserva una fila breve (nombre, edad, relación, opinión y alianza posible), con fe, cultura, fuerza militar y
habilidades en Mayús+V. Intro sigue eligiendo pareja y Ctrl+Intro sigue enviando la propuesta, con sus condiciones originales.
Las opciones de filtro no eligen pareja ni envían. Los controles de selección se ocultan con la pareja elegida; su previsualización
permanece en la sección principal. Mientras se reconstruye la lista se anuncia Cargando candidatos y no se pueden elegir filas viejas.

## Contrato de selección encontrado

El volcado local de CK3 1.20.0.3 en `runtime/api-1.20.0.3-research/logs/data_types/data_types_uncategorized.txt` declara:

- `CharacterListFilter.GetCurrentFilterIndex` → CVector2i (líneas 42745–42747).
- `CharacterListFilterOption.IsSelected` → bool (42845–42847).
- `CharacterListFilterOption.OnClick` → void, sin argumentos (42851–42853).

El callback de cada opción permite seleccionar sin fabricar el evento del desplegable SetCurrentFilterFromIndex.
Se usa dentro del datamodel de opciones, con el filtro en el padre. Es la misma pieza para matrimonio y elecciones;
estas últimas dejan de ser de solo lectura. El jugador confirma después que ordenar y filtrar sí afecta a los candidatos;
la captura muestra Intriga y 4 de 130 personajes. Restablecer filtros queda pendiente de prueba real.

## Comprobaciones

37 pruebas específicas aprobadas (`test_interaction_sheets`, `test_vassal_election_sheets`), sin suite completa:
orden y callbacks de habilidades, selección de Fe/Cultura/Alianza sin enviar propuesta, marca seleccionada y tooltip,
ocultación tras elegir pareja, protección durante carga, recorrido existente de matrimonio y contratos de GUI.
Se comprueba además llegar con Abajo desde la última opción a Predeterminados, ejecutar su callback,
recuperar la marca de opción predeterminada y no elegir pareja ni enviar una propuesta.
La adaptación pasa la auditoría de atajos de la ventana original. No se añade una ventana ni un archivo al inventario del instalador.

Para probar: abrir Concertar matrimonio sin pareja elegida; revisar los controles sobre la lista; Intro sobre una habilidad;
Página abajo; seleccionar una opción en cada filtro, comprobar su estado y volver con Página arriba para revisar candidatos y contador.
Probar «sin alianza» y «con alianza» según los nombres que dé el juego. Mayús+V describe cada opción. Escape cierra.

Instalada con dev_install.bat y arrancada con start.bat, sin depuración. Sesión `04df2773-beda-4fd4-81a7-57702f214191`.
Hashes de las GUI instaladas de matrimonio y elecciones verificados contra el payload. Selección confirmada por el jugador.
Esta sesión es anterior al botón Predeterminados.

Botón Predeterminados instalado con dev_install.bat y arrancado con start.bat en la sesión
`8b47af79-f210-428b-aeaf-b75fa5a85827`. Hash de matrimonio igual al payload; reader.stderr vacío al arranque.
Restablecimiento confirmado después por el jugador.

## Ficha completa de un candidato

Alt+V sobre un candidato abre su ficha nativa mediante DefaultOnCharacterClick, sin seleccionarlo.
Mayús+V conserva el resumen; Intro selecciona; Ctrl+Intro envía la propuesta con sus condiciones.
Al evaluar, matrimonio permanece abierto con su cursor e identidad. La ficha toma el foco mediante
SheetSpec.character_inspection; el botón Cerrar de matrimonio cede Escape. El cierre nativo de la ficha
limpia la marca de evaluación y matrimonio recupera la misma fila. Fuera de los candidatos, Alt+V sigue repitiendo.

88 pruebas específicas aprobadas de interacciones, motor, ficha y vistas; sin suite completa.
Incluyen abrir el segundo candidato, no seleccionar ni enviar, cesión del foco, cierre generado de F1,
recuperación del índice y selección posterior con Intro. La prueba física posterior queda acreditada abajo.
Instalada con dev_install.bat y arrancada con start.bat, sesión `b5cb4805-c91a-4148-9154-74e5791c8e49`.

## Validación del jugador y revisión del registro

La sesión `b5cb4805-c91a-4148-9154-74e5791c8e49` acredita dos recorridos:
Uta (índice 2) y Stella Carrick (índice 6). Alt+V abre la ficha del personaje correspondiente;
Escape devuelve la lectura de matrimonio al mismo índice. En Stella, a las 23:58:26 UTC se recupera
el índice 6; Arriba lee Ælflæda (5) y Abajo vuelve a Stella (6). Después Intro selecciona a Stella,
se leen los efectos y Ctrl+Intro publica «Enviando: Concertar matrimonio» a las 23:59:12 UTC.
Las salidas se registran en la compañera con lector; no se infieren acciones del motor únicamente por sus callbacks.
Muestras: [matrimonio-0.5.9-validacion-jugador.json](evidencia/matrimonio-0.5.9-validacion-jugador.json).

No es un registro sin errores: tras enviar la propuesta aparece una carta cuya descripción contiene
`TOOLTIP:GLOSSARY,DOUGHTY_GLOSS`. El receptor AACE1 la rechaza dos veces por caracteres de control;
la descripción de esa carta queda pendiente de adaptar. También hay avisos CourtWindow/COURT_WINDOW_NO_COURTIERS
al abrir otra vista y errores nativos de escenas/culturas y red. No se atribuyen al recorrido de retorno de matrimonio
ni se presentan como resueltos por esta entrega. reader.stderr está vacío.

Revisión final autorizada por el jugador: **718 pruebas Python y 61 PowerShell aprobadas**, incluida la suite completa
y las cuatro baterías del instalador, arranque, registros y rutas de Steam. Se actualizaron dos expectativas de pruebas
(registro de vistas y proceso simulado); el código instalado y probado con lector no cambió por esa revisión.
