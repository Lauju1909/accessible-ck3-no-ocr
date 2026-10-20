# Concertar matrimonio: lectura completa de la ventana (0.5.11)

Detectado al comparar una captura de la ventana con la hoja (`tools/marriage_sheet.py`): con la pareja elegida faltaban
prestigio, opinión, rasgos congénitos, alianzas y el cambio de relación entre casas, y la casa de los hijos y la
probabilidad de descendencia solo estaban en Mayús+V. La hoja ahora lee todo, en el orden en que aparece en la ventana
(`game/gui/interaction_marriage.gui` e `interaction_templates.gui`, tipo `vbox_marriage_interaction_marriage_details`).

## Orden de lectura con la pareja elegida

| Fila | Texto | Mayús+V | Origen nativo |
| --- | --- | --- | --- |
| `heading` | «Concertar matrimonio, a Bjorn» | descripción de la interacción | cabecera |
| `sender` | «Remitente: Harold» (+ «, opinión +N» si no eres tú) | | retrato pequeño izquierdo (INTERACTION_SENDER) |
| `recipient` | «Receptor: Bjorn, opinión +15» | | retrato pequeño derecho (INTERACTION_RECIPIENT) |
| `ours` | «Tu lado: Énna, opinión +75. Intro: cambiar» | | retrato central izquierdo |
| `theirs` | «Otro lado: Ylva, opinión -10. Intro: cambiar» | | retrato central derecho (INTERACTION_SPOUSE) |
| `prestige_ours` | «Énna consigue: +N de prestigio» | `GetActorPrestigeDesc` | esquina inferior izquierda |
| `prestige_theirs` | «Ylva consigue: +N de prestigio» | `GetRecipientPrestigeDesc` | esquina inferior derecha |
| `info` | «Matrimonio» o «Compromiso» | | `MARRIAGE_INFO` |
| `children_house` | «Los hijos nacerán en la casa X» | | `children_house_info` |
| `matrilineal_desc` | descripción matrilineal, si la hay | | `matrilineal_desc` |
| `children_chance` | «Posibilidad de descendencia: Media» | `GetChanceOfChildrenTooltip` | `children_chance_info` |
| `inbreeding` | aviso de consanguinidad, si hay riesgo | | `inbreeding_risk` |
| `traits_header` y `traits` | «Rasgos congénitos» y uno por rasgo («Fuerte, garantizado» o «puede mejorar») | `GetInheritanceInfo` | `traits` |
| `no_traits` | «Sin rasgos congénitos» | | `no_traits` |
| `alliances_header` y `alliances` | «Alianzas» y «Svend, 655 similar» (Intro abre la ficha) | | `alliance_grid` |
| `no_alliances` | «Este matrimonio no conllevará una alianza» | | `MATCH_OFFER_NO_ALLIANCES` |
| `house_relation` | «La relación de casa A-B mejorará un +10% (Neutral)» | | `MARRIAGE_IMPACT_ON_HOUSE_RELATION` |

Después siguen, como antes, efectos, opciones, respuesta, coste y «Enviar propuesta».

## Decisiones

- **Opinión**: la que dibuja el retrato nativo, `Character.GetOpinionOf(GetPlayer)`. No se dice para el jugador.
- **Remitente y receptor** solo se dicen si no son ya el personaje de su lado (misma condición que los retratos pequeños).
  Antes de elegir, el receptor aún no es válido y no se lee.
- **Rasgos y alianzas** son listas del motor (`Rows`) con el contexto del elemento (`MatchmakerTraitInfo`, `AllianceInfo`).
  La fuerza militar es `GuiMilitaryStrength.GetTargetTotal` con el formato `|0` y la comparación `GetRatioName`.
- **Filas con `lazy=True`** (remitente, receptor, prestigio, hijos, relación entre casas): dependen de personajes u objetos
  que no existen antes de elegir pareja, y un widget de la hoja ejecuta su ciclo al crearse aunque no sea visible
  (0.5.2, ver CLAUDE.md).
- `INFO_DETAIL` desaparece: la casa de los hijos, la descendencia y la consanguinidad ya son filas propias.
- El helper `prestige` pasa de `marriage_proposal_sheet.py` a `interaction_parts.py` y la propuesta recibida lo reutiliza.

## Estado

Implementado y comprobado con las pruebas del módulo (`MarriageTests`, `test_proposals_memories`). **Pendiente de
confirmar en el juego**: el texto real de `GetInheritanceInfo`, del cambio de relación entre casas (se lee con
`Localize('MARRIAGE_IMPACT_ON_HOUSE_RELATION')` dentro del contexto `MarriageInfo`) y que ninguna fila nueva produzca
errores de script al abrir la ventana; revisar `error.log` y `reader.jsonl` tras la prueba.
