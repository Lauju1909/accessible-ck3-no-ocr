# Actividades (F9), detalle de celebrar e invitación (0.7.15)

Pedido del jugador (8 de noviembre de 2026, captura de la ventana Actividades): hacerla lo más fiel posible a lo que
ve un jugador vidente, con todos los tooltips. Diseño en [diseno-actividades-2026-11-08.md](diseno-actividades-2026-11-08.md).
Decisiones del jugador (9 de noviembre de 2026): «Unirse» y «Rechazar invitación» con Ctrl+Intro sobre su propia
fila; palabras «no disponible» (atenuada) y «no se puede planificar» (con la X roja). El planificador queda fuera de
esta entrega (fase 2): «Planificar» abre una ventana sin lectura.

## Implementado

Tres hojas sobre `window_activity_list.gui`, adaptadas juntas por `tools/activity_window.py` (como `county_view`):

| Hoja | Módulo | Prefijo / protocolo | Apertura |
|---|---|---|---|
| Actividades | `activity_list_sheet.py` | `aac_al_` / `AACAL1` | `IsGameViewOpen('activity_list_window')`, lado derecho |
| Celebrar | `activity_host_sheet.py` | `aac_ah_` / `AACAH1` | `_show`/`_hide` (`aac_ah_open`), lado «any» |
| Invitación | `activity_invite_sheet.py` | `aac_ai_` / `AACAI1` | `_show`/`_hide` (`aac_ai_open`), lado «any», `valid` |

- **Lista**: estado sin actividad (`ACTIVITY_LIST_NO_ONGOING_ACTIVITY`) o, con actividad, «Estás asistiendo a…» /
  «Eres anfitrión de…» (Intro: `Activity.OpenActivityView`; Mayús+V: `GetInvolvementText`), fase, estado y «Viaje:
  N %»; todo ello en Scalar `lazy` con la actividad como datacontext. Grupos con su recuento (plegado propio
  `aac_al_fold_N`, como F8; los vacíos no salen). Cada actividad: nombre, «coste medio: …», «no disponible» o «no se
  puede planificar», «seleccionada» si su detalle está abierto; Mayús+V: nombre, lo que falta para planificarla y su
  resumen (`SHOW_ACTIVITY_TOOLTIP` sin «Haz clic»); Intro: `ToggleGameViewData` nativo. Invitaciones y abiertas: su
  nombre. Casillas de torneos (con sus DLC) y debates (ciclo dinástico).
- **Celebrar**: título, descripción, efectos con enfriamiento, requisitos, coste (Mayús+V: `predicted_cost`), botón
  «Planificar …» (Ctrl+Intro desde cualquier fila; si no se puede, su motivo) y la casilla de notificar.
- **Invitación**: título, anfitrión con opinión (Intro: su ficha), carta firmada, Planificación, una fila por fase
  (pasada, en curso, próxima; Mayús+V: su descripción), Conclusión, lugar y tiempo de viaje, efectos, plazo de
  partida / invitado especial / aviso de retraso, y las filas «Unirse» y «Rechazar invitación» con Ctrl+Intro.

## Comprobado técnicamente

`tests/test_activity_sheets.py` (7 pruebas con el evaluador de GUI), `test_sheet_engine`, `test_main_tab_sheets`,
`test_war_sheets` y la generación completa (`test_interaction_menu_outliner.RegistryAndPayloadTests`). La compañera ya
conoce los iconos de oro, opinión, prestigio, estrés, legitimidad y alerta.

## Sin comprobar

- Que ninguna de las tres ventanas cambie el modo de la interfaz ni active clases de ventana (sonda AACZ1).
- Que el detalle de celebrar no cierre CK3 al cerrarse con Escape (no hay `IsValid` de `ActivityType` para `valid`).
- El texto real de `GetUiPredictedCost`, del grupo y de los tooltips (iconos desconocidos rechazarían la fila).
- El pico de memoria de arranque con las tres hojas nuevas.
- Prueba del jugador.
