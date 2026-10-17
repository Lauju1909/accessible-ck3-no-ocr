# Vistas de Pistas, 0.5.9

Pedido del jugador: transferir un vasallo a otro señor, elecciones del Reino de Inglaterra y modificar el pacto de Eadgifu.
Las capturas sirven para el diseño; los datos y las acciones proceden de las ventanas originales de CK3. Implementación sobre
el motor de hojas existente; no usa imágenes en ejecución. Las primeras revisiones se validaron solo con pruebas específicas;
el jugador autorizó después la suite completa y el commit. Los apartados de entrega inferiores conservan esa historia.

Estado de la validación viva: elecciones tiene lectura acreditada de nombres, puntos y habilidades mediante Mayús+V;
transferencia y pacto recibieron un comentario favorable del jugador, pero no se acredita cada acción de envío ni todos
los diseños de gobierno. Matrimonio sí tiene dos aperturas de ficha con regreso al mismo índice y envío posterior,
detallados en [matrimonio-filtros-0.5.9.md](matrimonio-filtros-0.5.9.md).

## Revisión de cierre

Se revisaron los generadores, los callbacks nativos, las condiciones de envío, la cesión de teclas y la conservación
del cursor al evaluar candidatos. La suite del instalador terminó con **37 pruebas aprobadas**, incluidas las migraciones
históricas y la incorporación de transferencia/pacto desde 0.5.8 sin perder elecciones. Pasan además **11 de arranque**,
**6 de registros** y **7 de detección de Steam** (61 pruebas PowerShell en total), sobre perfiles desechables o simulados.
Los lanzadores resuelven la biblioteca de Steam en C o D y respetan -GameRoot explícito.

La primera pasada completa de Python ejecutó 718 pruebas y encontró una expectativa antigua de ventanas que cambian
el modo de interfaz. Se incorporan las tres vistas nuevas y se comprueba que el emisor siga visible con ellas. También
se actualizó el proceso simulado de registros con HandleCount=1 para representar un CK3 vivo. No cambian acciones del
juego por estas correcciones de las pruebas. La pasada completa final termina **718/718 aprobadas** en 581,622 segundos
(`python -B -m unittest discover -s tests -v`, runtime/full-suite-0.5.9-python-final.log). Las cuatro baterías PowerShell
son tests/test-dev-install.ps1, test-dev-start.ps1, test-dev-logs.ps1 y test-dev-game-root.ps1. Resultado total: 779 pruebas
aprobadas. `git diff --check` no señala errores; los avisos LF/CRLF describen la normalización de Git en Windows.

## Transferir vasallo (AACTV1)

`transfer_vassal_sheet.py`, `transfer_vassal_interaction_window`, `interaction_transfer_vassal.gui`.
Reutiliza `interaction_parts` y `character_list`: acción y participantes, personaje elegido o candidatos, efectos, respuesta,
opciones y enviar. La lista usa **TransferVassalWindow.GetAllianceItems**, no GetCharacterList de la interacción genérica.
Los candidatos añaden señor legítimo, fe y cultura. Intro elige o cambia el personaje y alterna opciones. Ctrl+Intro llama a
**TransferVassalWindow.Send**, tras validar HasPickedCharacters y CanSend; no envía con Intro. Mayús+V lee descripciones y motivos.

## Elecciones (AACTE1)

`title_election_sheet.py`, `title_election`, `window_title_election.gui`.
Resumen en el orden visible: título, ley, electores y candidatos admitidos, tu candidatura (o ninguna), situación sucesoria,
grado y puntos, y fuerza de voto. Ctrl+1/Ctrl+2 conserva las pestañas nativas Candidatos/Electores. Re Pág/Av Pág recorre
Resumen, Candidatos, Filtros de candidatos o Electores, según la pestaña visible.

Cada candidato ocupa una fila: nombre, edad, relación, opinión, puntos y marca de candidatura propia. Arriba/Abajo pasa al
personaje anterior o siguiente, como en la corte; Intro abre su ficha. Ctrl+Intro sobre la candidatura llama a
**Title.OnPlayerNominatesSuccessor**, dentro del contexto Title, cuando el jugador puede votar y no es ya su candidatura.
Mayús+V da grado, electores que aportan puntos, habilidades, parentesco completo y advertencias. Las habilidades, casa, fe y rasgos
ya no interrumpen el recorrido como subfilas; la ficha permite revisar la información completa del personaje.
No se expone la relevancia de depuración.

Cada elector ocupa también una fila, con nombre, edad, relación, opinión y fuerza de voto. Intro abre su ficha; Mayús+V lee
habilidades, parentesco, fuerza y desglose, candidatura apoyada, grado y puntos y, cuando corresponden, preferencia y motivos.
Ctrl+Intro abre Obligar a votar cuando el juego muestra y permite esa interacción. No se leen motivos de IA para jugadores humanos.
Abrir una ficha cierra elecciones para que F1 pueda tomar el foco.

`character_list_controls.py` comparte los botones nativos de ordenación por las cinco habilidades, inversión de orden y los diez
filtros de la ventana. Las opciones conservan su modelo, nombres, estado seleccionado y descripciones. **Intro selecciona** con
`CharacterListFilterOption.OnClick`, encontrado junto a `IsSelected` en el contrato local de tipos al ampliar matrimonio.
El error.log de la primera prueba reveló que SetCurrentFilterFromIndex espera cero argumentos y el evento del desplegable;
la llamada con un índice no era válida y se retiró. La selección actual ya no usa ese evento ni convierte GetCurrentFilterIndex
(CVector2i) a entero. Las notas de «solo lectura» de las pruebas históricas inferiores corresponden a las revisiones anteriores.
**Límite pendiente:** el desplegable de ordenación general (Relevancia, etc.) no expone su selector en la plantilla GUI revisada;
se conserva el orden inicial del juego y se adaptan los botones de habilidades. No se inventó un callback para ese desplegable.

## Pacto de vasallaje (AACVC1)

`vassal_contract_sheet.py`, `modify_vassal_contract_interaction_window`, `interaction_modify_vassal_window.gui`.
Dos secciones: Obligaciones y derechos (columna izquierda) y Resultado del pacto (columna derecha). Conserva los tres contextos
del contenido original, incluidos el pacto previsualizado y el destinatario.

Izquierda: grupos de obligaciones mayores en el orden del modelo (impuestos y levas en la captura), niveles de cada grupo,
pactos especiales, derechos en el orden del modelo, firmas y Reiniciar. Cada nivel dice actual, seleccionado y no disponible.
Mayús+V usa **GetObligationLevelTooltipFor**, con los efectos, diferencias de opinión y motivo de bloqueo, incluida la adyacencia.
Intro selecciona con SelectObligationLevel. Las casillas ejecutan ambos callbacks en el orden nativo: seleccionar el nivel opuesto
y ToggleSelection. Reiniciar usa ResetToCurrent y conserva la condición IsPreviewSameAsCurrent.

Derecha: identidad, aviso de señor no legítimo, efectos o aviso de pacto actual, impuestos (con signo y dos decimales), levas,
opinión, anzuelo, limitación de un cambio y envío. Intro despliega los desgloses de impuestos, levas y opinión, reutilizando
`breakdown_parts`. Ctrl+Intro llama a **ModifySubjectContractInteractionWindow.Send**, condicionado por CanSend y con su motivo.
El alcance de validación de esta versión es el pacto feudal de la captura; los diseños de clan y administrativos no están probados.

## Foco, instalación y validación

Tres entradas en `campaign_sheets`, con latido y _show/_hide. Las interacciones quedan encima de elecciones, para leer la que abre
Obligar a votar. Sus clases y modo de interfaz se declaran preventivamente como en declarar guerra; la sonda AACZ1 debe acreditar
las clases reales. No se afirma validación con lector hasta observar el recorrido del jugador.

Dos salidas nuevas en el inventario de instalación (transferencia y pacto); elecciones ya pertenecía a eventos. La actualización
acepta el inventario anterior 0.5.8. Las sondas con accesibilidad de campaña desactivada reciben las ventanas originales.

Pruebas específicas: `tests/test_vassal_election_sheets.py`, motor, interacciones e instalación. Cubren generación contra la GUI
real, auditoría de atajos, orden de lectura, ausencia de candidatura, lista vacía, cambio de pestaña, nominación bloqueada,
selección y envío de transferencia, lectura del pacto, centésimas de impuestos y nivel deshabilitado.

Prueba del jugador: abrir cada pista con Intro; recorrer y describir filas; elegir sin enviar; comprobar Ctrl+Intro y las
confirmaciones originales cuando se desee efectuar la acción; Escape; reabrir. Revisar `reader.jsonl`, `session.json` y los
errores nuevos del motor. La generación y los simuladores no prueban despacho de teclado ni salida audible en CK3.

## Entrega para probar (17 de octubre de 2026)

48 pruebas específicas de vistas, motor e interacciones aprobadas (9 de las vistas nuevas). No se pasó la suite completa.
La batería histórica de migraciones del instalador se interrumpió tras sus primeros casos aprobados: no se marca completa.
`dev_install.bat` terminó correctamente y se verificaron versión 0.5.9, los tres contratos habilitados y sus tres GUI instaladas.
`start.bat` terminó correctamente, sin depuración: CK3 PID 6180, compañera PID 22456; NVDA detectado, stderr de la compañera vacío.
Sesión del payload `511efc8e-f269-404d-9aec-8b9b464e6702`, ejecución `1312845d-22af-4361-ae90-f5fc7b3e655b`.
El arranque no confirma todavía lectura ni acciones en las tres vistas de campaña.

## Corrección tras la prueba del jugador

El jugador informó de personajes sin nombre, demasiadas subfilas y movimientos mudos en elecciones. El registro de la sesión
anterior confirma que las flechas llegaban y el cursor pasaba por las cabeceras, pero estas no publicaban; sí se leían Ficha,
habilidades, casa, fe y rasgos. También faltaba la fila de tu candidatura en el resumen.
Se conserva una muestra antes de reiniciar los registros en `evidencia/elecciones-0.5.9-primera-prueba.json`.

Se reutiliza Rows de las listas de la corte, eliminando todos esos pasos intermedios. Los puntos GetScore son uint32 en la GUI
nativa (NotEqualTo_uint32); se convierten con UIntToString en filas, detalles y resumen, en lugar de IntToString. Esto evita que
una conversión incorrecta silencie la expresión completa. Se mantiene la 0.5.9. Las dos correcciones siguen pendientes de una nueva
prueba real: las pruebas anteriores no acreditan el nuevo comportamiento en CK3.

12 pruebas específicas aprobadas, sin suite completa: recorrido directo entre dos nombres, habilidades únicamente en Mayús+V,
apertura de ficha, nominación condicionada, conversión uint32 estricta, elector sin candidatura y ausencia del callback inválido
de filtros, además de los contratos nativos y los recorridos de transferencia/pacto. El jugador cerró CK3 para actualizar.
Revisión instalada y arrancada: sesión `8c243686-61d2-4568-9fbd-4727b364ef18`, ejecución
`652f6504-6c06-4a07-89b9-4992b3713e05`. Se verificó el hash de la GUI instalada contra el payload. El registro nuevo no contiene
el error de firma de filtros al comprobar el arranque; stderr de la compañera vacío. Pendiente volver a elecciones con lector.

## Tercera sección sin anuncio

La siguiente prueba de la sesión `8c243686-61d2-4568-9fbd-4727b364ef18` acredita lectura de nombres y puntos de Eadmund, Godwine,
Magnus y Gytha y sus habilidades con Mayús+V. El jugador señaló la tercera sección muda. AACZ1 muestra el foco en opciones
`filter_range_filter/0`, `/1`, `/2`, `filter_ruler_filter/0…4` y otras, pero reader.jsonl no contiene anuncios de Filtros.

Se añade una cabecera fija a Filtros, independiente de sus modelos, y se cambia el enlace de datos: el contexto CharacterListFilter
queda en el padre, y GetOptions crea los hijos CharacterListFilterOption, como en la plantilla nativa. Cada filtro tiene su propio
nombre y debajo sus opciones con su descripción en Mayús+V. Ya no se combina el nombre del filtro, la opción y la comparación
de índices en una sola expresión. El cambio de opciones por teclado sigue pendiente y la cabecera lo indica.

13 pruebas específicas aprobadas; no se ejecutó la suite completa. La nueva prueba entra con Página abajo dos veces desde el resumen,
exige anuncio de la tercera sección, recorre Alcance y sus opciones, lee Mayús+V y vuelve con Arriba. Pendiente confirmar en CK3.
Actualización instalada y arrancada con dev_install.bat y start.bat; sesión `5486a78a-b33e-42d5-8715-aaab0cf5d309`.
Se conserva la evidencia anterior en `evidencia/elecciones-0.5.9-filtros-mudos.json`.
