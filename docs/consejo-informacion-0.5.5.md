# Información de los consejeros en F4 (0.5.5)

Pedido del jugador (16 de octubre de 2026): la tarjeta nativa de cada consejero muestra datos solo como números e iconos
(opinión bajo el retrato, mitra del obispo, corona de tierras, icono de parentesco, desglose de la habilidad) y la hoja F4 no los leía.
El jugador aclaró los iconos de parentesco (`relation.dds`): árbol verde = miembro de tu dinastía, pariente lejano; gota verde =
familiar cercano de tu dinastía; gota roja = familiar de sangre de otra dinastía. El texto exacto lo da el tooltip del juego.

## Cómo se consulta

| Dato | Fila del puesto (flechas) | Hijo del puesto desplegado (Intro), solo en tu consejo | Mayús+V |
|---|---|---|---|
| Opinión | «, opinión +51» (en las pestañas del señor, «opinión hacia su señor +51») | «Opinión de Troy hacia ti: +51» | Encabezado y desglose de modificadores |
| Parentesco | «, Tu hermano» si el juego da relación; si no, «, pariente» cuando hay icono | «Parentesco: …» con el texto del juego | — |
| Obispo | «, aprueba a su señor» o «, desaprueba a su señor», solo si es tu obispo sufragáneo | «Aprobación del obispo: …» | Tooltip del juego (motivo) |
| Tierras | «, con tierras» | — | — |
| Habilidad | ya existía («Diplomacia 17») | «Habilidad: Diplomacia 17» | Desglose (`GetSkillBreakdownTooltip`) |

En el Mayús+V de la fila del puesto (también en las pestañas del señor) se lee el efecto de la tarea, y después, si hay consejero,
el desglose de opinión y de habilidad. Los hijos de solo lectura no hacen nada con Intro y se saltan si no aplican (sin consejero, el
propio jugador, no es tu obispo, sin icono de parentesco).

## Detalles técnicos
- `council_sheet.py`: `flags()` (marcas de la fila), `opinion_detail()`, `skill_detail()`, `MODIFIER` y cuatro `RowAction` sin acción
  (`opinion`, `kin`, `bishop`, `skill`). Expresiones copiadas de `window_council.gui` (`portrait_opinion`, `church_approval_icon`,
  `coa_realm_small_crown`) y de `portrait_status_icons` (`GetPlayerDynastyRelationFrame < 9`, `GetPlayerDynastyRelationTooltip`).
- La opinión es `GetOpinionOf(Character.GetLiege)`, como la nativa: «hacia ti» si su señor eres tú.
- Los iconos de estado restantes de `portrait_status_icons` (rehén, de viaje, incapaz, ganchos, vasallo poderoso, obediencia…)
  no se leen todavía.

## Comprobación
Confirmado en el registro del jugador (runs 90592b7a, 4d765205 y 4fefe219): sin errores en `error.log`; el tooltip de parentesco se
lee con un salto de línea del propio juego («…dinastía
Tu hijo»). Correcciones tras las pruebas: «pariente» se añade también cuando
el juego da relación; el encabezado de la opinión ya termina en «:» y se une con un espacio. No se ha probado el obispo con «aprueba» ni las
pestañas del consejo del señor.
Observación sin tocar (0.5.4): una tarea de condado activa dice «en» el condado del foco, no el de su objetivo real (Oriel).

## Fallo y retirada del bonus por tarea (run 9eed0e4e, 16 de octubre de 2026)
La primera versión añadía a cada tarea «, Diplomacia +3» con `GuiCouncilPosition.GetSkillItemForTask(CouncilTaskType.Self).GetName` y
`GetSkillModifierForTask`. En el registro, las filas de tarea no se publicaron (revisiones 12 a 16 sin mensaje) aunque su Mayús+V sí
se leía: el texto de la fila se evaluaba vacío. No hay error en `error.log`. Se retiró el bonus; la lectura de la habilidad queda en el
hijo «Habilidad». Para recuperarlo habría que sondear qué parte falla (la cadena sobre `GetSkillItemForTask` o el argumento `.Self`).
Aparte, el `error.log` de esa sesión tiene «No province for council task province scope» al pulsar Mayús+V sobre «Convencer al territorio
de iure» (tarea de condado, efecto con `GetScopes`); es anterior a esta versión y no se ha tocado.
