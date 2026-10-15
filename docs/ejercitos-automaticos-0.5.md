# Ejércitos automáticos — 0.5

CK3 ofrece desde la 1.15 que la IA reclute, mueva y combata con los ejércitos del jugador
(`GetToggleCompanionAICommand`, la casilla de la cabecera de F3). Mientras no hay control manual del
ejército, es la forma de hacer guerras. Se reutiliza todo lo del juego; solo hay una hoja nueva.

## Qué se añadió

- **F3** (`military_sheet.py`, zona Resumen): «Ejércitos automáticos: activados/desactivados» (Intro cambia
  el estado y anuncia el nuevo; Mayús+V lee el tooltip del juego) y «Ajustes de los ejércitos
  automáticos» (Intro abre la ventana nativa).
- **Ajustes** (`army_automation_sheet.py`, AACAU1, `aac_au_`, `window_army_automation_options.gui`):
  interruptor general (Intro), aviso si la automatización está apagada, asignar comandantes
  (automática, limitada, manual), asaltos y trueque (solo si el juego los muestra), contratar tropas
  (contratar y prorrogar, solo prorrogar, manual), Restablecer y Aplicar. **Ctrl+Intro** pasa a la
  opción siguiente y anuncia a la que pasa; Mayús+V lee el tooltip de la opción marcada. Los cambios no
  valen hasta **Aplicar** (Ctrl+Intro, aplica y cierra); el botón nativo cede Intro y Alt+C. Escape cierra
  sin guardar.
- Inventario de instalación: paso `$script:AutomationFiles` y su prueba de actualización.

## Pendiente / sin verificar en partida

- Que el interruptor anuncie bien el estado nuevo (el juego aplica `PostCommand` tras el onclick).
- Que `ArmyAutomationOptionsView.*` no cierre CK3 al abrir la ventana (se evalúan solo con ella abierta).
- Estado por ejército (`Army.GetAIOrderDesc`, «automático: asediando…») y aviso de que `raise_armies`
  oculta «Reclutar ejércitos»: siguen sin hacer.
- Control manual del ejército (mover): siguiente entrega.
