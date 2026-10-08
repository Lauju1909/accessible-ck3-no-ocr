# Plan: panel de Pistas (situación actual y sugerencias) y alertas

Estado: **implementado en 0.3.1** ([pistas-0.3.1.md](pistas-0.3.1.md));
decisiones del jugador del 8 de octubre de 2026. Protocolo AACA1 (AACP1 ya era
de provincias). Aviso «Nueva alerta» añadido a petición del jugador.

## Superficie nativa (CK3 1.20.0.3)

- **Panel Pistas**: raíz `notifications_suggestions`, instanciada por nombre en
  `hud.gui` y definida como tipo en `hud_notification_templates.gui:1404`.
  Contexto `ActionItemHandler` (tipo, no global: solo existe en esa raíz).
  - Tab (`action_list`) abre y cierra (`ActionItemHandler.ToggleList`);
    Escape cierra (`close_window`); Alt+R (`mark_actions_read`) marca todo
    leído (`MarkAllItemsAsRead`); «Restablecer» (`ResetAllDismissed`) no tiene
    atajo. Alt+R también es `hud_faith`.
  - Lista `GetGuiActionItems`. `GuiActionItem` simple → `ImportantActionItem`
    (`GetLabel`, `GetTooltip`, `OnClick`, `Dismiss`, `IsRead`, `IsUnimportant`,
    `GetActionType.IsDangerous`). Grupo (`HasMultipleActions`):
    `GetCombinedGroupLabel`, `GetNumberOfVisibleItems`, `GetCombinedTooltip`,
    `OnClick` (despliega), hijos `GetImportantActionItems` →
    `GuiActionImportantActionItem.GetImportantAction`.
  - Lista vacía: `CURRENT_SITUATION_SUGGESTIONS_EMPTY` («Ninguna disponible»).
  - El juego marca leído al pasar el ratón (`onmousehierarchyenter`).
  - `ActionItemHandler.ActionsWentUp` dispara el brillo y el sonido cuando
    aparecen pistas nuevas; `GetNumberOfUnreadActions` es el número del botón.
- **Alertas** (iconos superiores): `InGameTopbar.GetAlertItems` en la raíz
  `ingame_topbar` (la de Alt+Z). `GUIAlertItem`: `GetTooltip`, `OnClick`,
  `OnRightClick`, `GetImportantActionType`. Son los 65 tipos `type = alert`
  de `common/important_actions`, distintos de los 30 `type = action` de Pistas.

## Decisiones del jugador

1. Las pistas **solo se marcan leídas con Alt+R** (nativo). Moverse por la
   lista no las marca; «nueva» se anuncia mientras no estén leídas.
2. **Supr** descarta; **Mayús+Supr** restablece las descartadas.
3. En los tooltips, «Haz clic…» pasa a «Intro…» y «Clic secundario…» a «Supr…».
4. **Alertas como segunda categoría** del mismo foco (Re Pág / Av Pág).
5. Aviso **«Nueva pista»** en Campaña cuando suben las pistas (sin fila en Alt+Z).

## Foco

- Foco propio `suggestions`, ventana `suggestions` hija de `campaign`
  (protocolo **AACA1**, analizador de AACF1, buzón `aac_suggestions_outbox`
  en el emisor único). Por defecto el foco sigue siendo Campaña.
- La raíz del panel copia `IsListVisible` a una variable global; el HUD toma
  el foco al abrirse y lo devuelve al cerrarse (dos pulsos sin panel y
  respaldo por latidos perdidos, como las hojas).
- Desde F1/F2 abiertas, Tab también abre el panel: toma el foco guardando el
  anterior y lo devuelve al cerrar; F1/F2 no lo reclaman mientras el panel
  esté abierto. Si Intro sobre una pista abre F1/F2, la hoja toma el foco y el
  panel lo recupera al cerrarla (`peers` ampliado a pila corta).
- Los eventos siguen por encima; el reloj no depende del foco.

## Teclas con foco Pistas

| Tecla | Acción |
|---|---|
| Tab (nativo) | Abre/cierra. Al abrir: «Pistas, 6, 2 nuevas» y la primera fila. |
| Arriba / Abajo | Fila anterior/siguiente; hijos de un grupo desplegado tras él; en el borde repite. |
| Re Pág / Av Pág | Categoría: Pistas, Alertas. |
| Intro | Pista: `ImportantActionItem.OnClick`. Grupo: `GuiActionItem.OnClick` («Desplegado»/«Plegado»). Alerta: `GUIAlertItem.OnClick`. |
| Supr | Descartar: `Dismiss` / `GUIAlertItem.OnRightClick`; «Descartada» y lee la siguiente. |
| Mayús+Supr | `ResetAllDismissed`; «Restablecidas». |
| Alt+R (nativo) | Marca todo leído; el mod anuncia «Todo leído». |
| Alt+V / Mayús+V | Repetir / tooltip nativo con las instrucciones traducidas a teclas. |
| Escape (nativo) | Cierra y devuelve el foco anterior. |

Ctrl+R queda descartado (`map_mode_18`).

## Anuncios

- Pista: etiqueta nativa evaluada (iconos resueltos en la compañera) más
  «peligro» si `IsDangerous` y «nueva» si `Not(IsRead)`; nada en las demás.
- Grupo: «Etiqueta, N, plegado/desplegado».
- Alerta: nombre del tipo y, con Mayús+V, el tooltip.
- Vacía: texto nativo «Ninguna disponible» (y su equivalente en Alertas).
- Cursor por etiqueta y posición; si la fila enfocada desaparece, se lee la
  que ocupa su lugar.
- En Campaña, con `ActionsWentUp`: «Nueva pista» (prioridad baja de
  notificación, agrupada).

## Arquitectura

- `tools/suggestions_panel.py` sobre `sheet_engine.Sheet`, segmento `Custom`
  anidado (como `DomainTree`). Adapta `hud_notification_templates.gui`
  (productores dentro de los `item`; nuevo hash en el contrato) y `hud.gui`
  (puente de visibilidad, toma/devolución del foco). Alertas: productores en
  `ingame_topbar` que leen el cursor global (técnica de Alt+Z).
- `check_shortcuts` debe incluir `_delete` y `_shift_delete`.
- Compañera: ventana `suggestions`, traducción de instrucciones de clic; un
  módulo nuevo va al inventario de `tools/dev-common.ps1`.
- Reglas de F1: nada depende del `_show` de un hijo; pulso ligero y ciclo de
  0,2 s; `on_finish` con duración.

## Incógnitas de la sonda

1. Si `IsListVisible` llega al HUD a tiempo.
2. Quién recibe Alt+R con el panel abierto (Pistas o Fe).
3. Qué abre `OnClick` en cada tipo de pista y alerta, y si el panel sigue
   abierto (registrar en `reader.jsonl`).
4. Si `GuiActionItem.OnClick` en un grupo solo despliega.
5. Si Escape con F1 encima del panel cierra solo F1.
6. Si `ActionsWentUp` se observa desde un estado del mod sin el botón visible.
