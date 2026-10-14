# Ventanas del juego aún sin lectura — inventario del 12 de octubre de 2026

Estado tras 0.4.1 (commit `bbe77a3`; actualizado el 14 de octubre de 2026, el inventario
original era de 0.3.8, commit `3545082`). CK3 1.20.0.3. Sirve para elegir las próximas
entregas. En curso: **llamar a la guerra e intervenir en una guerra** (0.4.2, implementada e
instalada, sin probar en partida por falta de un aliado al que llamar;
docs/llamar-intervenir-guerra-0.4.2.md, «Sin probar en partida»).

## Cómo leer las cifras

- **Interacciones**: cuántas de las 558 interacciones de personaje del juego
  (`common/character_interactions`) abren esa ventana (`interface = …`).
- **Acciones**: acciones distintas que el archivo ofrece al pulsar algo (expresiones
  `onclick` diferentes). Es una medida aproximada del trabajo: no cuenta lo que llega
  de plantillas compartidas (por ejemplo, las piezas comunes de
  `interaction_templates.gui`, ya leídas).
- **Listas**: modelos de datos (`datamodel`) del archivo: listas de personajes,
  títulos, casus belli…
- Datos sacados con un script sobre los archivos del juego; los nombres de las
  interacciones, de la localización española.

## Ya se leen

| Ventana | Archivo | Entrega |
|---|---|---|
| Ficha de personaje (F1) | `window_character.gui` | 0.2.9 |
| Mi señorío (F2), Ejército (F3), Consejo (F4), Corte (F5), Intriga (F6), Facciones (F7), Decisiones (F8) y detalle de decisión | `window_my_realm.gui`, `window_military.gui`, `window_council.gui`, `window_court.gui`, `window_intrigue.gui`, `window_factions.gui`, `window_decisions.gui`, `window_decisions_detail.gui` | 0.3.0–0.3.7 |
| Situaciones (0) | `window_situation_list.gui` | 0.3.7 |
| Nombrar consejero, nombrar puesto de la corte | `window_council_potential_councillor.gui`, `window_court_position_appoint.gui` | 0.3.6 |
| Confirmaciones del juego | `shared/dialogs.gui` | 0.3.6 |
| Interacción genérica (514 interacciones) y matrimonio (2) | `interaction_confirmation.gui`, `interaction_marriage.gui` | 0.3.7 |
| Menú de interacciones y barra lateral | `interaction_menu_window.gui`, `hud_outliner.gui` | 0.3.8 |
| Propuestas que te hace el juego: genérica, intervenir en una guerra, matrimonio y llamada a la guerra | `interaction_notification_window.gui`, `interaction_interfere_in_war_notification.gui`, `interaction_marriage_notification_window.gui`, `interaction_call_ally_notification_window.gui` | 0.3.9 |
| Memorias (elemento de F1) | `window_memories.gui` | 0.3.9 |
| Avisos del juego (toasts y feed) y Registro de mensajes (M, Ctrl+2) | `hud.gui`, `window_message_settings.gui` | 0.3.10 |
| Vecinos del señorío (Ctrl+Mayús+G en F1, menú propio) | — | 0.4 |
| Declarar guerra, Ver guerra / Ofrecer paz (Alt+W) y lista de guerras (Ctrl+Mayús+W, menú propio) | `interaction_declare_war.gui`, `window_war_overview.gui`, `hud.gui` (`bottom_bar`) | 0.4.1 |
| Eventos | `event_windows/*` | 0.2.x |
| Pistas y alertas (Tab), reloj, resumen (Alt+Z) | `hud.gui` | 0.2.5–0.3.1 |

Lectura parcial: la ventana de cada situación (nombre, fase, regiones y
participantes; lo propio de la Gran Estepa, la Iglesia cristiana, el ciclo dinástico y
el desastre natural está pendiente), la vista del condado (solo la provincia
seleccionada y sus vecinas, 0.2.6–0.2.7), las actividades y la corte real (solo sus
eventos) y Configuración de mensajes (solo la pestaña Registro; Ctrl+1 dice «Lectura
pendiente»).

0.4.1 está confirmada por el jugador en lo esencial; lo comprobado solo con el
simulador (aliados, cautivos, envío de la paz, avisos, Ctrl+1…3 con F1 debajo) está en
docs/guerra-0.4.1.md, «Sin probar en partida».

## 1. Ventanas especiales de interacción

Las que el menú de interacciones (0.3.8) abre y hoy se anuncian como «Ventana del
juego sin lectura». Quedan **41 interacciones** de las 558 (declarar guerra y Ver
guerra ya se leen, 0.4.1). Todas comparten con la genérica el contexto
`CharacterInteractionConfirmationWindow` (quién y a quién, respuesta, coste, enviar),
así que cada una solo necesita sus piezas propias.

| Ventana | Archivo | Interacciones | Acciones | Listas | Qué tiene de propio |
|---|---|---:|---:|---:|---|
| **Modificar pacto de vasallaje** | `interaction_modify_vassal_window.gui` | 8 | 6 | 12 | Las obligaciones del pacto (impuestos, levas, derechos…), cada una con sus niveles; la mayor en listas |
| **Llamar a la guerra** (0.4.2, sin probar en partida) | `interaction_call_ally.gui` | 6 | 3 | 1 | Elegir la guerra. También la abren cuatro alertas de Pistas (Tab): llamar a un aliado, a un miembro de la dinastía, de la casa o a un tributario |
| **Unirse o intervenir en una guerra** (0.4.2, sin probar en partida) | `interaction_interfere_in_war.gui` | 6 | 3 | 1 | Elegir la guerra (con el icono del casus belli). La abre también la alerta de Pistas de la gran campaña (`join_war_interaction`) |
| Revocar título | `interaction_revoke_title.gui` | 3 | 2 | 0 | Elegir el título |
| Otorgar o retraer vasallo | `interaction_transfer_vassal.gui` | 3 | 2 | 0 | Elegir el vasallo |
| Conceder títulos | `interaction_grant_titles.gui` | 2 | 5 | 1 | Lista de títulos que se pueden conceder |
| Comenzar facción pretendiente | `interaction_create_claimant_faction.gui` | 2 | 5 | 6 | Pretendiente, títulos y miembros posibles |
| Chantaje y exponer un secreto | `interaction_blackmail.gui` | 2 | 3 | 1 | Elegir el secreto |
| Concubina/o | `interaction_concubine.gui` | 2 | 2 | 1 | Lista de candidatos (como el matrimonio) |
| Pedir o exigir puesto en el consejo | `interaction_council_task.gui` | 2 | 3 | 1 | Elegir el puesto |
| Pedir o conceder puesto en la corte | `interaction_court_task.gui` | 2 | 3 | 1 | Elegir el puesto |
| Migrar (nómadas, oculta en el menú) | `window_migration.gui` | 1 | 16 | 4 | Destino y condiciones de la migración |

Interacciones de cada ventana:
- **Modificar pacto** (8): Modificar pacto de vasallaje (como señor y como vasallo),
  Modificar la administración de… (administración, como señor y como vasallo),
  Modificar pacto de vasallaje (nómadas, como señor), Solicitar un cambio de pacto
  (nómadas, como vasallo), Imponer cambio de pacto (a un tributario), Solicitar un
  cambio de pacto (como tributario).
- **Llamar a la guerra** (6): Llamar a la guerra, Llamar a seguidor a la guerra,
  Llamar a miembro de la dinastía, Llamar a miembro de la casa, Pedir asistencia
  militar y `bargain_fealty_interaction` (sin nombre propio en la localización española).
- **Intervenir en una guerra** (6): Ofrecer unirse a la guerra, Proteger vasallo,
  Detener guerra de vasallos, Exigir la rendición en guerra de vasallos, Ofrecer
  asistencia militar, Imponer tregua.
- **Revocar título** (3): Revocar título, Revocar título como diarca, Exigir tierra de
  pastos.
- **Otorgar o retraer vasallo** (3): Otorgar vasallo, Retraer vasallo, Retraer
  vasallo como diarca.
- **Conceder títulos** (2): Conceder títulos, Conceder nombramiento.
- **Facción pretendiente** (2): Comenzar facción pretendiente, Comenzar la facción a
  favor del pretendiente ceremonial.
- **Chantaje** (2): Chantaje, Exponer un secreto.
- **Concubina/o** (2): Convertir en concubina/o, Encontrar concubina/o.
- **Consejo** (2): Exigir puesto en el consejo, Pedir puesto en el consejo.
- **Corte** (2): Solicitar puesto en la corte, Conceder puesto en la corte.
- **Migrar**: Migrar.

## 2. Propuestas que te hace el juego

**Hechas en 0.3.9** (las cuatro ventanas; ver «Ya se leen» y
docs/propuestas-memorias-0.3.9.md).

## 3. Ventanas que se abren desde lo que ya se lee

Hoy se abren con Intro y se anuncian como «lectura pendiente» o «ventana sin
lectura».

| Ventana | Archivo | Acciones | Listas | Desde dónde |
|---|---|---:|---:|---|
| Ejército | `window_army.gui` | 35 | 8 | Barra lateral (Intro selecciona el ejército) |
| Título | `window_title.gui` | 32 | 10 | Barra lateral (títulos fijados) |
| Vista del condado (parcial) | `window_county_view.gui` | 41 | 9 | Barra lateral (posesiones); Alt+S |
| Residencia | `window_domicile.gui` | 42 | 17 | Barra lateral; Alt+D |
| Lucha | `window_struggle.gui` | 10 | 4 | Situaciones (0) |
| Leyendas | `window_legends.gui` | 16 | 10 | Situaciones (Ctrl+2); L |
| Epidemias | `window_epidemics.gui` | 16 | 8 | Situaciones (Ctrl+3); P |
| Añadir miembros a una facción | `window_intrigue_potential_faction_member.gui` | 1 | 0 | F7 («Añadir miembros», `FactionItem.ShowPotentialMembers`) |
| Estilo de vida y foco | `window_character_lifestyle.gui`, `window_character_focus.gui` | 7 + 7 | 6 + 0 | Botones de F1 (sin tecla en el mod) |
| Dinastía y casa | `window_dynasty_house.gui` | 22 | 16 | Casa en F1 (sin tecla en el mod) |
| Artefactos | `window_inventory.gui`, `window_artifact_details.gui` | 26 + 10 | 6 + 2 | F1 (sin tecla en el mod) |

## 4. Vistas del HUD con atajo propio, sin lectura

| Tecla | Vista | Archivo | Acciones | Listas |
|---|---|---|---:|---:|
| Alt+F1 | Administración del gobierno | `window_government_administration.gui` | 48 | 14 |
| Alt+G | Colegio cardenalicio | `window_cardinals.gui` | 6 | 3 |
| F9 | Actividades | `window_activity_list.gui` | 10 | 2 |
| Alt+A | Actividad en curso | `window_activity.gui` | 9 | 8 |
| Alt+R | Fe | `window_faith.gui` | 36 | 37 |
| Ctrl+Alt+R | Creencias personales | `window_personal_beliefs.gui` | 9 | 7 |
| Alt+T | Cultura | `window_culture.gui` | 17 | 5 |
| Mayús+F1 | Libro de cuentas | `window_ledger.gui` | 97 | 77 |
| Alt+S | Capital (vista de la posesión) | `window_county_view.gui` | 41 | 9 |
| Alt+D | Residencia | `window_domicile.gui` | 42 | 17 |
| C | Buscador de personajes | `window_character_finder.gui` | 1 | 1 |
| V | Buscar título | `window_find_title.gui` | 2 | 1 |
| L / P | Leyendas / Epidemias | `window_legends.gui`, `window_epidemics.gui` | 16 / 16 | 10 / 8 |
| M (Ctrl+1) | Configuración de mensajes (parcial: el Registro ya se lee) | `window_message_settings.gui` | 22 | 6 |

Alt+W (Ver guerra) ya se lee desde 0.4.1.

## 5. Ventanas de la guerra en curso (añadida tras 0.4.1)

No estaban en el inventario original por secciones. Aparecen al librar una guerra
ya declarada.

| Ventana | Archivo | Acciones | Listas | Cuándo |
|---|---|---:|---:|---|
| Resumen de batalla | `window_battle_summary.gui` | 18 | 36 | Al terminar una batalla |
| Combate en curso | `window_combat.gui` | 3 | 12 | Batalla en marcha |
| Asedio | `window_siege.gui` | 5 | 1 | Asedio en marcha |
| Resultado de la guerra | `window_war_results.gui` | 2 | 0 | Al terminar la guerra |
| Guerra declarada | `window_war_declared_overview.gui` | 1 | 1 | Por comprobar (resumen al empezar una guerra) |

## Prioridades sugeridas (actualizadas tras 0.4.1)

Hechas: propuestas recibidas y memorias (0.3.9), declarar guerra y Ver guerra (0.4.1).

1. **Llamar a la guerra e intervenir en una guerra** (0.4.2, implementada): 12
   interacciones y cinco alertas de Pistas; cierran el ciclo de 0.4.1 (declarada la
   guerra, el juego propone llamar a los aliados y hoy no se puede).
2. **Ejército** (barra lateral): sin él una guerra declarada no se puede librar.
   Mover tropas por el mapa sin ratón necesitará un estudio propio.
3. **Modificar pacto de vasallaje**: la que más interacciones abre (8) y más listas tiene.
4. Las demás ventanas de interacción pequeñas por familias: elegir título (revocar,
   conceder), elegir vasallo, elegir puesto (consejo, corte), chantaje, concubina/o,
   facción pretendiente.
5. **Título**, **vista del condado** y **residencia**, las que más se abren desde lo
   ya leído; las ventanas de la guerra en curso (sección 5).
6. Las grandes vistas: fe, cultura, dinastía, administración, libro de cuentas.

## Apéndice: todas las ventanas sin lectura

Estado tras 0.4.1: 135 archivos `window_*.gui` e `interaction_*.gui` sin lectura (eran
142 tras 0.3.8; se retiran declarar guerra, Ver guerra, memorias y las cuatro
propuestas; Configuración de mensajes sigue, marcada como parcial), sin contar los ya
leídos, los parciales y los de depuración o edición (`window_situation_debug.gui`,
`window_situation_participation_debug.gui`, `window_court_scene_editor.gui`,
`window_royal_court_screenshot.gui`). Suman unas 1259 acciones distintas (eran 1311).
Ordenados por acciones.

| Archivo | Acciones | Listas | Líneas |
|---|---:|---:|---:|
| `window_ledger.gui` | 97 | 77 | 10224 |
| `window_ruler_designer.gui` | 90 | 18 | 4225 |
| `window_government_administration.gui` | 48 | 14 | 4281 |
| `window_domicile.gui` | 42 | 17 | 4548 |
| `window_faith.gui` | 36 | 37 | 6087 |
| `window_army.gui` | 35 | 8 | 2408 |
| `window_barbershop.gui` | 35 | 12 | 1968 |
| `window_royal_court.gui` | 32 | 7 | 2143 |
| `window_title.gui` | 32 | 10 | 2708 |
| `window_hybridize_culture.gui` | 28 | 2 | 1562 |
| `window_activity_planner.gui` | 27 | 6 | 2267 |
| `window_inventory.gui` | 26 | 6 | 1726 |
| `window_knights.gui` | 23 | 5 | 1249 |
| `window_dynasty_house.gui` | 22 | 16 | 3081 |
| `window_message_settings.gui` (parcial) | 22 | 6 | 1116 |
| `window_rite_creation.gui` | 19 | 12 | 1863 |
| `window_battle_summary.gui` | 18 | 36 | 2159 |
| `window_culture.gui` | 17 | 5 | 2591 |
| `window_diverge_culture.gui` | 16 | 7 | 1001 |
| `window_epidemics.gui` | 16 | 8 | 947 |
| `window_legends.gui` | 16 | 10 | 1644 |
| `window_migration.gui` | 16 | 4 | 1712 |
| `window_create_accolade.gui` | 15 | 2 | 623 |
| `window_admin_vassal_detail.gui` | 14 | 5 | 1290 |
| `window_character_filter.gui` | 14 | 4 | 772 |
| `window_army_automation_options.gui` | 13 | 0 | 275 |
| `window_silk_road.gui` | 12 | 11 | 1107 |
| `window_succession_event.gui` | 12 | 10 | 1725 |
| `window_holy_site.gui` | 11 | 6 | 1279 |
| `window_activity_list.gui` | 10 | 2 | 1049 |
| `window_artifact_details.gui` | 10 | 2 | 743 |
| `window_confederation.gui` | 10 | 3 | 1076 |
| `window_hired_troops_detail.gui` | 10 | 3 | 804 |
| `window_rally_points.gui` | 10 | 1 | 487 |
| `window_struggle.gui` | 10 | 4 | 1753 |
| `window_tax_slot_vassals.gui` | 10 | 3 | 1261 |
| `window_travel_planner.gui` | 10 | 6 | 1416 |
| `window_diarchy.gui` | 9 | 4 | 1146 |
| `window_ghw.gui` | 9 | 2 | 1704 |
| `window_legend_chronicle.gui` | 9 | 1 | 571 |
| `window_personal_beliefs.gui` | 9 | 7 | 1135 |
| `window_plan_great_project.gui` | 9 | 2 | 570 |
| `window_accolade.gui` | 8 | 3 | 867 |
| `window_artifact_helper.gui` | 8 | 3 | 247 |
| `window_dynasty_tree.gui` | 8 | 2 | 651 |
| `window_holy_site_creation.gui` | 8 | 8 | 901 |
| `window_legend_creation.gui` | 8 | 0 | 323 |
| `window_task_contract.gui` | 8 | 0 | 985 |
| `window_activity_intent_selection.gui` | 7 | 2 | 466 |
| `window_character_focus.gui` | 7 | 0 | 309 |
| `window_character_lifestyle.gui` | 7 | 6 | 1620 |
| `window_court_positions.gui` | 7 | 4 | 1142 |
| `window_manage_tax_slots.gui` | 7 | 1 | 787 |
| `window_struggle_involvement.gui` | 7 | 3 | 635 |
| `window_travel_route_edit.gui` | 7 | 2 | 442 |
| `interaction_modify_vassal_window.gui` | 6 | 12 | 1486 |
| `window_cardinals.gui` | 6 | 3 | 919 |
| `window_court_amenities.gui` | 6 | 6 | 1972 |
| `window_title_appointment.gui` | 6 | 1 | 623 |
| `window_title_election.gui` | 6 | 3 | 1048 |
| `window_tutorial.gui` | 6 | 0 | 353 |
| `interaction_create_claimant_faction.gui` | 5 | 6 | 625 |
| `interaction_grant_titles.gui` | 5 | 1 | 220 |
| `window_great_project.gui` | 5 | 2 | 530 |
| `window_house_aspiration.gui` | 5 | 7 | 611 |
| `window_menatarms.gui` | 5 | 0 | 675 |
| `window_siege.gui` | 5 | 1 | 3781 |
| `window_treasury_budget_change.gui` | 5 | 1 | 512 |
| `window_add_tradition.gui` | 4 | 1 | 319 |
| `window_appoint_tax_collector.gui` | 4 | 3 | 729 |
| `window_barter.gui` | 4 | 0 | 389 |
| `window_inspirations.gui` | 4 | 3 | 300 |
| `window_menatarms_type_view.gui` | 4 | 3 | 885 |
| `window_raid.gui` | 4 | 0 | 560 |
| `window_raid_intent_selection.gui` | 4 | 1 | 230 |
| `window_resign_confirmation.gui` | 4 | 0 | 145 |
| `window_save_game.gui` | 4 | 1 | 177 |
| `window_situation_participation.gui` | 4 | 2 | 357 |
| `window_tax_slot_assign_vassal.gui` | 4 | 1 | 629 |
| `interaction_blackmail.gui` | 3 | 1 | 177 |
| `interaction_call_ally.gui` | 3 | 1 | 163 |
| `interaction_council_task.gui` | 3 | 1 | 316 |
| `interaction_court_task.gui` | 3 | 1 | 345 |
| `interaction_interfere_in_war.gui` | 3 | 1 | 159 |
| `window_accolade_attribute_selection.gui` | 3 | 1 | 160 |
| `window_activity_guest_list.gui` | 3 | 5 | 621 |
| `window_army_select_commander.gui` | 3 | 2 | 330 |
| `window_artifact_reforge.gui` | 3 | 0 | 222 |
| `window_combat.gui` | 3 | 12 | 2407 |
| `window_court_types.gui` | 3 | 1 | 281 |
| `window_dynasty_legacy.gui` | 3 | 4 | 491 |
| `window_find_vassal.gui` | 3 | 1 | 257 |
| `window_geographical_regions.gui` | 3 | 2 | 141 |
| `window_ghw_change_target.gui` | 3 | 2 | 168 |
| `window_languages.gui` | 3 | 1 | 409 |
| `window_lease_out_baronies.gui` | 3 | 1 | 101 |
| `window_replace_pillar.gui` | 3 | 1 | 258 |
| `window_ruler_designer_load.gui` | 3 | 6 | 757 |
| `window_ruler_designer_save.gui` | 3 | 1 | 295 |
| `window_situation_sub_region.gui` | 3 | 1 | 163 |
| `window_succession_change_law.gui` | 3 | 5 | 467 |
| `window_tax_slot_obligations.gui` | 3 | 1 | 611 |
| `window_title_add_law.gui` | 3 | 1 | 248 |
| `window_title_customization.gui` | 3 | 0 | 215 |
| `window_title_selector.gui` | 3 | 1 | 100 |
| `interaction_concubine.gui` | 2 | 1 | 297 |
| `interaction_revoke_title.gui` | 2 | 0 | 181 |
| `interaction_transfer_vassal.gui` | 2 | 0 | 204 |
| `window_court_visuals.gui` | 2 | 1 | 170 |
| `window_faith_conversion.gui` | 2 | 0 | 178 |
| `window_find_title.gui` | 2 | 1 | 97 |
| `window_kill_list.gui` | 2 | 1 | 184 |
| `window_message_popup.gui` | 2 | 0 | 243 |
| `window_succession_designate_heir.gui` | 2 | 1 | 182 |
| `window_travel_option_selection.gui` | 2 | 1 | 153 |
| `window_war_results.gui` | 2 | 0 | 502 |
| `window_activity_log.gui` | 1 | 1 | 154 |
| `window_character_finder.gui` | 1 | 1 | 230 |
| `window_dynasty_house_members.gui` | 1 | 1 | 104 |
| `window_house_relation_history.gui` | 1 | 1 | 420 |
| `window_intrigue_potential_faction_member.gui` | 1 | 0 | 174 |
| `window_intrigue_potential_scheme_agent.gui` | 1 | 2 | 218 |
| `window_levy.gui` | 1 | 0 | 183 |
| `window_lineage.gui` | 1 | 1 | 179 |
| `window_move_domicile.gui` | 1 | 0 | 138 |
| `window_organization.gui` | 1 | 1 | 120 |
| `window_potential_great_project_contributors.gui` | 1 | 2 | 172 |
| `window_puppet_selection.gui` | 1 | 2 | 178 |
| `window_select_men_at_arms_origin.gui` | 1 | 0 | 48 |
| `window_select_raise_troops_at_location.gui` | 1 | 0 | 48 |
| `window_select_title_troop_assignment.gui` | 1 | 0 | 48 |
| `window_title_claimants.gui` | 1 | 1 | 196 |
| `window_title_history.gui` | 1 | 1 | 153 |
| `window_war_declared_overview.gui` | 1 | 1 | 128 |
| `window_family_attribute.gui` | 0 | 1 | 46 |
