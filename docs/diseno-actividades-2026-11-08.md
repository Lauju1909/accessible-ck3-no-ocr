# Diseño: vista de Actividades (F9) y sus detalles (8 de noviembre de 2026)

Pedido del jugador (8 de noviembre de 2026, captura de la ventana Actividades): investigar la implementación,
evaluar el diseño y hacerla lo más fiel posible a lo que ve un jugador vidente, con todos los tooltips disponibles.
Sin código todavía. Este documento recoge lo **investigado** (archivos de CK3 1.20.1.2, `data_types`, código del
mod); nada está implementado ni probado en el juego.

## 1. Estado actual

**No hay implementación.** Ningún módulo de `tools/` ni de `companion/` trata `activity_list`; F9 abre la ventana
nativa y el mod no la lee. El inventario `docs/ventanas-sin-accesibilidad-2026-10-12.md` ya la tenía pendiente
(«F9 Actividades, `window_activity_list.gui`, 10 acciones, 2 listas»; «Alt+A Actividad en curso, `window_activity.gui`»).
Lo único relacionado es la compañera: desde 0.7.3.1 retira los enlaces `ACTIVITY` de los eventos y conoce cuatro
nombres de actividad (`collection_model.py`). Qué anuncia hoy F9 exactamente no lo he comprobado en un registro.

## 2. Qué hay en pantalla (captura) y de dónde sale

`game/gui/window_activity_list.gui` contiene **tres ventanas**:

| Ventana | Vista del juego | Contexto | Se abre con |
|---|---|---|---|
| `activity_list` (la de la captura) | `activity_list_window` | `ActivityListWindow`, `GetPlayer` | F9 (atajo nativo `activity_list_window`), pestaña del HUD |
| `activity_list_detail_host` | `activity_list_detail_host_window` | `ActivityListDetailHostView.GetType` | Clic en una actividad que se puede celebrar; también desde Administración del gobierno y ciclo dinástico |
| `activity_list_detail_invite` | `activity_list_detail_invite_window` | `ActivityListDetailJoinView.GetActivity` | Clic en una invitación o actividad abierta; también desde un icono de actividad del mapa, Administración del gobierno y ciclo dinástico |

El juego dice del detalle de celebrar: «This is basically a duplication of the decision detail view». El modelo del
mod ya existe: **Decisiones (F8, `decisions_sheet.py`) y el detalle de decisión (`decision_detail_sheet.py`)**.

### Lista (lo que se ve, de arriba abajo)

1. **Cabecera**: «Actividades» (`ACTIVITY_LIST`) y la X de cerrar (`ActivityListWindow.Close`).
2. **Estado**, con ilustración de fondo:
   - sin actividad: «No tienes actividades en curso / Puedes celebrar o unirte a una actividad»
     (`ACTIVITY_LIST_NO_ONGOING_ACTIVITY`; «o unirte a» solo con el DLC `advanced_activities`);
   - asistiendo: «Estás asistiendo a {actividad}» (`ACTIVITY_LIST_INVOLVED_ACTIVITY`); como anfitrión:
     «Eres el anfitrión de {actividad}» (`ACTIVITY_LIST_HOSTING_ACTIVITY`);
   - en ambos casos, el botón redondo de la actividad (`activity_hud_button`: icono del tipo, abre la actividad en
     curso, Alt+A nativo, y un círculo de progreso del viaje,
     `Character.GetTravelPlan.GetData.GetNextDestinationProgress`), «Fase actual: …» y «Estado actual: …».
3. **Grupos plegables** (`ActivityListWindow.GetActivityGroupItems`), en el orden del juego (`sort_order`):
   «Actividades a las que unirse», «Invitaciones a actividades», «Actividades grandiosas», «Actividades»,
   «Actividades no disponibles», «Depurar actividades». Los vacíos no se muestran. La cabecera es
   `ActivityGroupItem.GetGroupTitle` = `ACTIVITY_LIST_GROUP_HEADER` («$NAME$ ($SIZE$)»): ya trae el «(7)». Todos
   empiezan desplegados (`PdxGuiFoldOut.Unfold` al crearse).
4. **Entradas** de cada grupo (`ActivityGroupItem.GetActivities`), cuatro estados visuales:

   | Estado | Condición en la GUI | Se ve | Texto |
   |---|---|---|---|
   | En curso (invitación o abierta) | `ActivityItem.IsOngoing` | Título en color de enlace, ilustración | `Activity.GetNameNoTooltip` (sin coste) |
   | Se puede planificar | `ActivityType.CanPlanActivity(GetPlayer)` | Título en color de enlace, ilustración | Nombre + «Coste medio: N» |
   | Atenuada | no `CanPlanActivity` | Título gris, ilustración en gris | Nombre + «Coste medio: N» |
   | Atenuada con aspa | además, no `CanAlwaysPlan` | Lo anterior y una **X roja** sin tooltip | Nombre + «Coste medio: N» |

   En la captura las siete están atenuadas y solo Gran boda lleva aspa (la boda declara `can_always_plan = no`,
   igual que debate, caminata, inspección y expedición monumental). Qué cambia en la práctica entre atenuada y
   aspa (si el planificador se puede abrir igualmente) está **sin comprobar**.

   Además, la entrada cuyo detalle está abierto se ve **pulsada** (`down = IsGameViewDataShown(...)`), y el clic es
   un **interruptor**: pulsar otra vez la misma entrada cierra su detalle.
5. **Separador y casillas** de notificación, sin tooltip propio:
   - «Notificar cuando puedas unirte a torneos» (DLC `advanced_activities` y `tours_and_tournaments`; visible en la
     captura);
   - «Notificar cuando puedas unirte a debates» (solo si participas en el ciclo dinástico).

El tooltip del mapa que aparece en la captura («Gran cacicazgo de Ulster…») **no es de la ventana**: es el del
condado bajo el ratón y queda fuera de este diseño.

### Detalle de celebrar (`activity_list_detail_host`)

Título «Celebra un festín» (`ACTIVITY_LIST_DETAIL_HOST_TITLE`), X de cerrar, descripción
(`ActivityType.GetDescription`), «Efectos»: «Recompensas previstas por celebrar la actividad de festín: …» más el
aviso de enfriamiento si lo hay (`ACTIVITY_LIST_DETAIL_HOST_EFFECTS`, `GetHostDescription(GetPlayer)`,
`ActivityTypeHasCooldown`, `CalcCooldownDays`), «Requisitos» si los hay
(`ActivityListDetailHostView.GetRequirementsDescription`), el coste (`GetCostDescription`), el botón
**«Planificar festín»** (`Confirm`, habilitado con `CanConfirm`) y la casilla «Notificar cuando esta actividad esté
disponible» (`ActivityType.ToggleShouldNotifyCanHost`).

### Detalle de invitación (`activity_list_detail_invite`)

Título «Invitación a {actividad}», retrato del anfitrión (con su opinión de ti, iconos de estado y escudo), carta («Saludo… / Firmado, {anfitrión}»,
`GetInvitationText`), «Fases de la actividad» (línea de iconos, tipo `activity_phase_progress_timline_widget` de
`window_activity.gui`: «Planificación», una por fase planificada `Activity.GetPlannedPhases` con color de pasada,
actual o futura y círculo de progreso en la actual, y «Conclusión»), «Tiene lugar en {lugar}» y «Tiempo de
viaje: ~N días», «Efectos» («Te unes a … en …» y lo que gana un invitado), la fecha límite de partida («Tienes que
partir en …», o «Como {invitado especial}, la actividad no comenzará hasta que llegues», o el aviso «Puede que no
llegues a tiempo»), el botón **«Unirse a {actividad}»** y el botón redondo **Rechazar invitación** (solo si no es
una invitación abierta).

## 3. Inventario de tooltips

| Dónde | Tooltip | Contenido |
|---|---|---|
| Entrada que se puede celebrar | `SHOW_ACTIVITY_TOOLTIP` | Nombre; lo que falta para planificarla (`GetCanPlanActivityTooltip(GetPlayer)`); resumen y recompensas previstas (`GetLocalizedText('selection_tooltip')`) |
| Entrada en curso | `JOIN_ACTIVITY_TOOLTIP` | Solo el nombre de la actividad |
| Botón de la actividad en curso (estado) | `TT_ACTIVITY_WIDGET` | Es entero una instrucción de clic («Haz clic para ver {implicación}»); sin ella queda solo `Activity.GetInvolvementText(Character.Self, 'hud')`. Solo existe participando en una actividad |
| Coste del detalle de celebrar | `ACTIVITY_BASE_COST_TT` | «Coste medio» y de qué depende (`GetLocalizedText('predicted_cost')`) |
| Botón «Planificar» | `ActivityListDetailHostView.GetConfirmTooltip` | Por qué no se puede, o qué hace |
| Cada fase de la invitación (también la actual: la ventana sustituye el tooltip de progreso) | `ACTIVITY_PHASE_TOOLTIP` | Nombre y descripción de la fase |
| Extremos de la línea de fases | `ACTIVITY_TIMELINE_START`, `ACTIVITY_TIMELINE_CONCLUSION` | «Planificación», «Conclusión» |
| Rechazar invitación | `ACTIVITY_LIST_DECLINE_INVITE` | «Rechazar la invitación a {actividad}» |
| Retrato del anfitrión | Tooltip estándar de personaje | Lo que ya da Intro/Mayús+V sobre un personaje en otras hojas |
| Pestaña del HUD | `ACTIVITY_LIST_BUTTON` | Solo «Actividades» |

**Sin tooltip**: el «Coste medio» de la lista (`alwaystransparent`), la X roja, las cabeceras plegables y las casillas.

**Conceptos incrustados** (`[activities|lE]`, «asistiendo», «anfitrión», y en los efectos opinión, prestigio,
legitimidad, estrés…): el vidente puede pasar el ratón por ellos y ver otro tooltip. El mod hoy **no ofrece
tooltips anidados**: la compañera retira esos enlaces (`collection_model._clean_description`) y traduce sus iconos
a palabras. Es una carencia general del mod, no de esta ventana; este diseño no la resuelve.

Se quita de todos el pie «Haz clic para seleccionar» (instrucción de ratón), como en las demás hojas.

## 4. Diseño propuesto

Tres hojas del motor, como F8 y su detalle. Prefijos y protocolos comprobados libres:

| Hoja | Módulo | Prefijo | Protocolo | Apertura | Lado |
|---|---|---|---|---|---|
| Actividades | `activity_list_sheet.py` | `aac_al_` | `AACAL1` | `IsGameViewOpen('activity_list_window')` (el HUD ya la consulta) | derecho, como F8 (`MAIN_TAB_SIDE`) |
| Celebrar | `activity_host_sheet.py` | `aac_ah_` | `AACAH1` | `_show`/`_hide` propios (`aac_ah_open`), como `decision_detail` | `any`, antes de las pestañas principales |
| Invitación | `activity_invite_sheet.py` | `aac_ai_` | `AACAI1` | `_show`/`_hide` propios (`aac_ai_open`) | `any`, antes de las pestañas principales |

Los detalles no dependen de la lista: también se abren desde el mapa, la administración y el ciclo dinástico, y en
el futuro desde una pista («Puedes unirte a un torneo»).

### Lectura de la lista (orden de la pantalla)

```
Actividades.
No tienes actividades en curso. Puedes celebrar o unirte a una actividad.
Actividades no disponibles (7), desplegado.
  Gran gira, coste medio: 305 de oro, no disponible.
  Gran torneo, coste medio: 395 de oro, no disponible.
  Gran boda, coste medio: 300 de oro, no se puede planificar.
  Festín, coste medio: 135 de oro, no disponible.
  …
Notificar cuando puedas unirte a torneos: sin marcar.
```

- Las entradas en curso dicen su nombre sin coste; las planificables, nombre y coste sin marca.
- Los dos estados atenuados llevan **palabras distintas** («no disponible» y «no se puede planificar», por la X),
  sin interpretar más: el motivo está en Mayús+V. Propuesta de palabras; el jugador decide.
- Si el detalle de esa entrada está abierto, «seleccionada» (estado pulsado de la ventana).
- **Mayús+V** sobre una entrada: su tooltip (tabla de la sección 3). La línea de estado en curso lee además el
  progreso del viaje («viaje: N %»), que se ve en el círculo; su Mayús+V solo tiene
  `Activity.GetInvolvementText(..., 'hud')`.
- **Intro sobre una entrada**: su `ToggleGameViewData` nativo, también en las atenuadas (el juego lo permite; el
  detalle explica los requisitos). Pulsar de nuevo la misma entrada cierra el detalle, como en el juego.
- **Foco y Escape**: al abrirse un detalle, el foco pasa a su hoja; Escape lo cierra y el foco vuelve a la lista en
  la misma entrada (como F8 y el detalle de decisión). Intro sobre **otra** entrada con un detalle abierto cambia de
  detalle, no lo cierra (cada entrada es un interruptor de su propio dato).
- **Intro sobre un grupo**: plegar o desplegar. Como en F8, el plegado es del mod (`aac_al_fold_N`) porque el
  `PdxGuiFoldOut` nativo no es accesible desde la hoja; la ventana no cambia (divergencia ya aceptada en F8).
- **Intro sobre una casilla**: `ToggleShouldNotifyCanJoinOpenActivity` y «Marcada»/«Desmarcada».
- **Intro sobre la línea de la actividad en curso**: `Activity.OpenActivityView` (lo mismo que el botón y Alt+A),
  que abre una ventana todavía sin lectura (`window_activity.gui`).

### Lectura del detalle de celebrar

Filas: título, descripción, efectos, requisitos (si hay), coste (Mayús+V: `ACTIVITY_BASE_COST_TT`), el botón
«Planificar festín» (con «no disponible» y su motivo si `CanConfirm` es falso; Mayús+V: `GetConfirmTooltip`) y la
casilla de notificar. Como en el detalle de decisión: **Ctrl+Intro pulsa «Planificar»** desde cualquier fila, y el
botón nativo se cede con `enabled` mientras la hoja tiene el foco.

### Lectura del detalle de invitación

Filas: título, anfitrión con su opinión de ti (Intro abre su ficha F1, como los personajes de otras hojas), carta y
firma, fases (una fila por icono: Planificación, cada fase con «pasada», «en curso» o «próxima», y Conclusión;
Mayús+V: su tooltip), lugar y tiempo de viaje, efectos, plazo de
partida o aviso, y los dos botones. Hay **dos acciones irreversibles** («Unirse» y «Rechazar»); propuesta: una fila
para cada una y Ctrl+Intro sobre la fila (no «Ctrl+Intro desde cualquier fila»), para que no se pueda rechazar por
error. Pregunta abierta al jugador.

## 5. Riesgos y restricciones conocidas

1. **Objetos nulos (crash, lección de Ver guerra en 0.6).** El estado de la captura es justo el caso en que
   `Character.GetInvolvedActivity` es nulo. Fase, estado, anfitrión y `TT_ACTIVITY_WIDGET`
   (`Activity.GetCurrentPhase.GetPhase.GetName`, `Activity.GetHost`, `Character.GetActivityStateText('short')`,
   `Activity.GetInvolvementText`) y el progreso del viaje (`Character.GetTravelPlan`, nulo sin viaje) solo se leen desde un ciclo con `trigger_when` seguro (`domicile_guard.guarded`)
   que exponga variables; nunca confiando en `visible`, porque el ciclo corre al crearse aunque no se vea, y
   `And`/`Select_CString` no cortocircuitan. Lo mismo para la casilla de debates
   (`GetSituation('dynastic_cycle').GetParticipantGroupByCharacter(...)`) y para la invitación
   (`ActivityListDetailJoinView.GetActivity`, `Activity.GetSpecialGuestTypeForCharacter(GetPlayer)`).
2. **Claves con contexto.** `ACTIVITY_BASE_COST`, `SHOW_ACTIVITY_TOOLTIP`, `ACTIVITY_LIST_DETAIL_HOST_EFFECTS`,
   `ACTIVITY_LIST_CURRENT_*` y `TT_ACTIVITY_WIDGET` usan `ActivityType`, `Activity` o `Character`: no pasan por
   `Localize` en la raíz; se componen con sus funciones. Comprobadas en `data_types`: las globales
   `GetActivityType`, `GetSituation`, `ActivityTypeHasCooldown`, `GetTimeDifferenceWithDays`, `IsDateAfter`,
   `HasDlcFeature`, `IsGameViewDataShown`, `ToggleGameViewData`; y `ActivityType.GetUiPredictedCost`,
   `GetCanPlanActivityTooltip`, `GetLocalizedText`, `CalcCooldownDays`, `CanPlanActivity`, `CanAlwaysPlan`,
   `Activity.GetCurrentPhase`, `GetHost`, `IsValid`, `OpenActivityView`, `DeclineInvite`, `IsSpecialGuest`,
   `Character.GetInvolvedActivity`, `GetActivityStateText`. Todos los métodos de `ActivityListWindow`,
   `ActivityGroupItem`, `ActivityItem`, `ActivityListDetailHostView` y `ActivityListDetailJoinView` existen.
3. **Iconos desconocidos.** El coste trae el icono de oro y los efectos `[opinion_i]`, `[prestige_i]`,
   `[stress_loss_i]`, `@alert_icon!`… Un icono que la compañera no conozca rechaza la fila entera (0.7.8.1). Hay
   que comprobarlos con el texto real antes de la prueba.
4. **Modo de la interfaz.** No consta que la lista ni los detalles cambien el modo; el planificador elige lugar en
   el mapa y probablemente sí (`SheetSpec.gui_mode`). La sonda AACZ1 lo dirá.
5. **Memoria.** Cada hoja suma al pico de arranque (el resumen de batalla, unos 0,4 GB). Tres hojas: medir tras
   generarlas, como en 0.7.13.

## 6. Fases y alcance

- **Fase 1**: lista, detalle de celebrar y detalle de invitación (este documento).
- **Fase 2**: planificador (`window_activity_planner.gui`, el archivo mayor del grupo: 27 acciones, 6 listas,
  2.267 líneas, más `activity_planner_widgets/` y la elección de intención). Sin él, el jugador puede leer las
  actividades y unirse a invitaciones, **pero no celebrar ninguna**: «Planificar» abre una ventana sin lectura.
- **Fase 3**: actividad en curso (Alt+A, `window_activity.gui`), lista de invitados, registro y lugares.

## 7. Preguntas abiertas para el jugador

1. ¿La primera entrega incluye el planificador, o termina en «Planificar festín» con el aviso de ventana sin
   lectura?
2. En la invitación, ¿Ctrl+Intro sobre la fila de cada botón (propuesta), o Ctrl+Intro desde cualquier fila para
   «Unirse» y otra tecla para «Rechazar»?
3. ¿Las palabras «no disponible» (atenuada) y «no se puede planificar» (con aspa) le sirven?
