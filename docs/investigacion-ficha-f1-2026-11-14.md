# Investigación: qué falta por leer en la ficha F1 (14 de noviembre de 2026)

Pedido del jugador (captura de la ficha de Cathalán mag Indrechtach de Úlster, pestaña Familia): comprobar que F1 muestra todo lo de la
ventana, incluidos los tooltips de Mayús+V.

**Estado: investigado.** No se cambió código. Método: comparación de `game/gui/window_character.gui` (y los tipos compartidos de
`shared/portraits.gui` y `shared/misc_components.gui`) con `tools/character_sheet.py`. **Sin comprobar en partida**: el `reader.jsonl` del día
(run 9274e133) solo tiene una apertura de F1 sin recorrido.

## Lo que ya se lee de la captura

| Zona de la ventana | En F1 |
|---|---|
| Cabecera: nombre, edad, salud, «Eres tú», orientación, estrés, muertes, memorias, estilo de vida | Identidad y Modificadores y muertes, con Mayús+V |
| Rasgos | Rasgos, con la descripción completa |
| Habilidades, destreza, temor | Habilidades, fe y cultura, con el desglose |
| Fe, cultura, casa y dinastía | Fila con tooltip; Intro abre su vista |
| Cónyuge y heredero jugable | Personas clave, con opinión y su desglose |
| Oro, prestigio, piedad, límite de dominio, fuerza militar | Señorío y recursos (nivel de fama y devoción, soldados) |
| Nombre del señorío, gobierno, títulos, Diplomacia | Señorío y recursos, Títulos, Diplomacia (Alt+D) |
| Pestañas con su cuenta y secciones de Familia | Ctrl+1…4 y una categoría por sección |

## Huecos en esta ficha

1. **Iconos de estado de los retratos.** Las filas de Familia, Relación y Personas clave (`row_person`, `person`) solo dicen nombre, edad y
   opinión. La ventana pone sobre cada retrato los iconos de `portrait_status_icons` (`shared/portraits.gui:2651`): heredero jugable, pariente
   de tu dinastía, con ganchos, viajando, rehén, incapaz, títere, castigable, vasallo poderoso, tributario, cabeza de la dinastía, muerto. La
   pestaña Cortesanos ya los lee (`courtier_item.py`, líneas 51-75); las demás no.
2. **Casillas «+».** Cónyuges secundarios muestra tres en la captura (`window_character.gui:2355-2400`, `marry_off_interaction`, tooltip
   `CHARACTER_WINDOW_FIND_SPOUSE_SELF`). F1 dice «Ninguno. Huecos libres: N» solo con la sección vacía, sin Intro ni tooltip. Igual con
   `find_concubine` (2440), `educate_child_interaction` (2775), `offer_ward_interaction` (2800) y `offer_guardianship_interaction` (3050).
   `find_spouse` de Personas clave solo aparece sin cónyuge principal.
3. **Modificadores.** Mayús+V lee `ModifierItem.GetStaticModifier.GetDescWithEffects`. El tooltip nativo (4195-4330) usa
   `TimedModifierSingleItem.GetDesc`, `TimedModifierPreviewList` y `TimedModifierScaledSingleItem`, con `GetExpirationDate`: la caducidad y la
   descripción escalada no se leen.
4. **Puntuación de guerra en Diplomacia.** La ventana muestra `DiplomacyItem.GetWarScoreFraction` sobre el escudo (4103; «35%» en la captura).
   La fila lee `DiplomacyItem.GetTooltip`; **por comprobar** si ese texto incluye el porcentaje.
5. **Botones de la cabecera.** Personalizar retrato (`open_barbershop`, `CV_CUSTOMIZE_PORTRAIT`, línea 136) y fijar personaje (`button_pin`,
   475) no tienen fila ni atajo.
6. **Tooltips menores.** `AI_PERSONALITY_TT` y `SEXUALITY_TT` no se leen (solo su texto); un personaje sin casa no dice «plebeyo»
   (`[lowborn|E]`, 1569).

## Falta, pero no aplica a esta ficha

- Señor y contrato: señor no legítimo (`MRW_TT_NOT_RIGHTFUL_LIEGE`), icono de diarca (`DIARCH_ICON_TOOLTIP`), contrato de tributario
  (`CONTRACT_NAME`).
- Gobiernos concretos: eficiencia de gobernador, radiancia, arrendamiento teocrático, ingresos de jefe religioso.
- Otros botones: corte real (`OPEN_ROYAL_COURT_TOOLTIP`), organización, flechas de cónyuge anterior y siguiente.
- Pestaña Relación: sección del diarca (`HasActiveDiarchy`, 2836) y límite de discípulos (`disciples_limit_value`).
- Pestaña Súbditos: ordenar, filtrar, lista compacta (`MY_REALM_COMPACT_SUBJECT_LIST`) y `REALM_WINDOW_SIZE_TT`.
- Legitimidad: desglose del cambio mensual (ya anotado en 0.7.9).

El panel derecho (ejércitos, posesiones fijadas) y la barra superior no son de F1; tienen sus hojas.

## Recomendación

Empezar por 1 y 2: son los que más información quitan en la pestaña Familia, y el 1 reutiliza la lista de iconos de `courtier_item.py`.

## Nota

`tools/survey_window.py` falla sin `--game`: busca `shortcuts.shortcuts` en `C:\Program Files (x86)\Steam`, y CK3 está en `D:\SteamLibrary`.
