# Nombrar personajes y protagonistas en los eventos: 0.5.17 experimental

Implementación para CK3 1.20.1.2. Parte de la petición del jugador del 22 de octubre de 2026:
hacer accesible el evento de nacimiento («Vástagos de mi sangre»), donde se elige o se escribe
el nombre de cada hijo, y leer a los protagonistas tal y como se ven.

## Estado de la evidencia

| Función | Estado |
| --- | --- |
| Recorrido con filas de protagonistas | confirmado por el jugador (sesión 8a024325, 22:34 UTC) |
| Nombre del hijo: editar, aplicar, cancelar con Escape, eco por letras | confirmado por el jugador |
| Sugerencias (familiares, antepasado, fe, cultura) | confirmado, con acentos correctos |
| Nombre del papa (`name_pope`) | implementado y comprobado técnicamente; sin probar en el juego |
| Aplicación final del nombre al elegir la opción | sin confirmar en una ficha |
| Teclas del juego (Espacio, Z, X, números) mientras se escribe | sin comprobar |

## Qué había

Los eventos con widgets de nombre usan tres widgets nativos (`gui/event_window_widgets/`):

| Widget | Usos | Controlador |
| --- | --- | --- |
| `event_window_widget_name_child` | 18 en `birth_events.txt` (gemelos: dos widgets) | `name_character` |
| `event_window_widget_name_pope` | 1 (`pam_clergy_events.0001`) | `name_character` |
| `event_window_widget_enter_text` | 9 (mascotas, gestas, casas japonesas…) | `text` |

Hasta 0.5.16 el mod los ignoraba: el jugador oía la descripción («debemos darles nombres
dignos de su legado») y la opción, pero ningún campo (registro de la sesión e8eed62e).
`enter_text` **sigue sin adaptar**: su controlador no tiene función para leer lo escrito.

## Recorrido

Descripción → protagonistas → para cada hijo, su nombre y sus sugerencias → opciones.
Arriba/Abajo recorren todo; Inicio y Fin y Alt+V siguen como en el resto de eventos.

- **Protagonistas** (`char/0…4`: retrato izquierdo, derecho y los tres inferiores). Cada fila
  dice el nombre corto, la relación con el jugador, el título si es un gobernante extranjero sin
  relación, la opinión, y «muerto» o «encarcelado». Solo salen los retratos para los que el juego
  muestra la información (`ShouldShowPortraitInfo`). Intro no hace nada todavía. Los artefactos
  de los retratos inferiores no se leen.
- **Nombre** (`nm/0/<id>`, «Niño 1», «Niña 2»; sin número si hay un solo hijo). Intro entra en
  edición: el campo nativo toma el foco (`focus_on_visible` sobre un segundo campo que solo se
  muestra al editar), se anuncia «Editando» y cada letra añadida o borrada. Intro aplica
  («Aplicado») y Escape restaura el original con `SetCurrentName` («Cancelado»).
- **Sugerencias** (`nm/1…6/<id>`): padre o madre, abuelo/a paterno/a y materno/a (solo los que
  existen), «Un antepasado al azar», «Un nombre al azar de la fe …» y «… de la cultura …».
  Intro la elige y anuncia «Nombre: X». Las etiquetas de familiares usan `Localize` sobre la
  clave del nombre (`GetFirstNameBase` devuelve claves como `SI_thmaith`).
- **Papa**: «Nombre del papa», «Un nombre regio adecuado al azar» y el nombre cultural.

## Diseño

- `tools/event_names.py` parchea los dos widgets (copia en el mod, listados en
  `event_contract.json` con su hash) y genera las filas de protagonistas en el lector raíz.
- Los widgets no son visibles desde la raíz. Cada uno se apunta en una lista enlazada de
  variables (`aac_nm_prev/next/pos/reg`, `aac_nm_first/tail`, selladas con `aac_generation`) y
  publica `aac_nm_last/<id>`; la raíz solo consulta el primer y el último elemento
  (`description_down` y la fila previa de la opción 0). La identidad es `Character.GetID`.
- La edición es una máquina de estados de un único emisor: Intro, perder el foco y Escape solo
  dejan una bandera (`aac_nm_fin`); el ciclo del widget la resuelve (estados `aac_nm_apply` y
  `aac_nm_cancel`). Mientras `aac_nm_edit` no está vacío, `PLAIN` desactiva las flechas y las
  demás teclas del evento.
- Las etiquetas de familiares y de protagonistas se capturan en variables con estados
  disparados por `TriggerAnimation` solo si el personaje existe, porque `Select_CString` no
  cortocircuita y evaluar un familiar inexistente daría avisos.
- Protocolo AACE1: tres roles nuevos. `name` y `suggest` llevan un índice de dos cifras (widget
  y casilla; 0 = el nombre) y `person` un índice 0–4. La descripción de `name` es
  «estado;nombre» (estado `apply`, `cancel` o vacío); la de `suggest`, el nombre actual.
  La compañera (`event_model.name_speech`, `echo`) anuncia el foco, la edición, el eco por letras
  (compara el principio y el final del texto, así que sirve con el cursor en medio) y el resultado.
- Teclado: `EventKeyGuard` cede todas las teclas durante la edición, y un segundo desde que se
  pulsa Intro sobre un nombre (el estado «editando» llega con unos 0,3 s de retraso).
  **Imprimir pantalla** ya no se absorbe en los eventos (el registro del 22 de octubre mostró
  cinco pulsaciones absorbidas).

## Hallazgos de la investigación

- La primera sonda (Alt+N, mostrada en el registro de la sesión 21:12 UTC) probó que el campo
  nativo toma el foco sin ratón y recibe teclado. Que Alt+N no llegara al juego se debió a la
  lista de teclas permitidas de `EventKeyGuard`.
- No existe función GUI para dar foco a un campo (solo `Unfocus`); `focus_on_visible` al mostrar
  el campo es la vía.
- Con gemelos, dos widgets escribiendo en la misma variable alternaban la descripción y la
  compañera la volvía a leer entera («mi nuera… mi nuera…»): el nombre ya no va en la descripción.
- Los `event_stale_rejected` que salen al escribir son los reenvíos duplicados del emisor.

## Pendiente

- Confirmar en una ficha (F1 → Hijos) que el nombre final queda aplicado, y qué hace el juego con
  un nombre vacío.
- Comprobar Espacio, Z, X y números mientras se escribe.
- Probar el evento del papa (`event pam_clergy_events.0001` en `-debug_mode`).
- `enter_text`: entradas predefinidas y lectura del texto escrito.
- Intro sobre un protagonista para abrir su ficha (`DefaultOnCharacterClick`), con su efecto en
  el foco del evento; lectura de artefactos.
- Inventario del instalador: `dev-common.ps1` reconoce el receipt con y sin los widgets
  (`BeforeNameWidgetFiles`, `BeforeNamePopeFiles`).
