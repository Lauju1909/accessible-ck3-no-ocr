# Ficha de los protagonistas de un evento: 0.7.7 experimental

Pedido del jugador (7 de noviembre de 2026, captura de «Médico de la corte»): el evento propone a
dos candidatos (Daniel y Máel-Mide, errantes) y solo se oían su nombre, su relación y su opinión
(«Daniel, Errante, opinión -39»; sesión ff6aa73d). Para elegir hace falta ver sus rasgos y
habilidades: Intro sobre un protagonista debe abrir su ficha (F1).

## Estado de la evidencia

| Función | Estado |
| --- | --- |
| Intro sobre un protagonista abre su ficha con el clic nativo del retrato | confirmado por el jugador (sesión 1c9fcc72) |
| F1 toma el foco del evento y se lee | confirmado por el jugador |
| Al cerrar F1 (Escape), el evento recupera el foco en la misma fila, sin «Campaña» | confirmado por el jugador |
| Comportamiento de la ventana del evento con F1 abierta (`EventWindow.IsOnTop`) | sin determinar; el traspaso funciona en cualquier caso |

## Diseño

- **Fila de protagonista** (`char/0…4`, `event_names.persons`): un botón invisible con `confirm`
  por fila. Se habilita con el foco en la fila, sin modificadores y con el retrato mostrado
  (`HasPortraitCharacter` y `ShouldShowPortraitInfo`); el personaje solo se lee en el `onclick`.
  Ejecuta el mismo callback que el retrato nativo (`portrait_base`, `shared/portraits.gui`):
  `DefaultOnCharacterClick(EventWindowData.GetPortraitCharacter('<posición>').GetID)`. Antes
  anota la consulta: `aac_event_inspect = yes`, la fila (`aac_event_inspect_cursor`) y la huella
  del evento (`aac_event_inspect_fp`).
- **Traspaso a F1**: la toma de F1 (`sheet_engine.hud_widgets`, solo la hoja `character`) acepta
  también el foco `event` con la consulta anotada. Sin ella, F1 nunca se tomaba con un evento.
- **Espera del evento**: su toma (`aac_event_claim`) no actúa mientras hay consulta y el foco lo
  tiene una hoja (F1 u otra abierta desde ella); vuelve cuando el foco es `campaign` o `native`.
- **Vuelta**: al cerrar F1, su devolución pasa por `native` (que no se anuncia) en vez de
  `campaign` si hay consulta, y la borra. El evento toma el foco y, si su huella coincide con la
  anotada, restaura la fila del protagonista en vez del título. Si la ventana del evento
  desapareciera mientras F1 está abierta, la vuelta de `meta_info` también va a `native`.
- **Compañera**: las filas `person` tienen la acción `activate`, así que `EventKeyGuard` ya no
  absorbe su Intro.
- El evento de la corte real no tiene filas de protagonistas (`portraits=False`); no cambia.

## Prueba del jugador (sesión 1c9fcc72)

Intro sobre Daniel abrió su ficha («Daniel. 36 años. Opinión hacia ti: -39.»), Escape volvió a «Evento. Daniel, Errante, opinión -39»; lo mismo con Máel-Mide. Sin «Campaña» en medio ni errores.

## Procedimiento original

Con un evento con protagonistas (por ejemplo «Médico de la corte»): bajar hasta un candidato,
Intro, recorrer su ficha, Escape. Debe oírse la ficha y, al cerrar, de nuevo el candidato.
Revisar en `reader.jsonl` la secuencia de ventanas (`campaign>event` → `campaign>character` →
`campaign>event`) y que no aparezca «Campaña» en medio.
