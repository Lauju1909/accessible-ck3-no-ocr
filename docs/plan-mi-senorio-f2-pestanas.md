# Mi señorío (F2): plan para las pestañas Leyes, Sucesión y Súbditos (Ctrl+2 a Ctrl+4)

Estado: **fases B (0.6.14), C y D (0.6.15) implementadas** ([sucesion-subditos-mi-senorio-0.6.15.md](sucesion-subditos-mi-senorio-0.6.15.md)); lo que sigue es el análisis de partida. Plan original para una sesión nueva: Escrito el 24 de octubre de 2026 tras el commit `226ac81` (0.6.13), que dejó terminada la
**fase A** (Dominio, Resumen e Ingresos). Quedan las fases **B (Leyes)**, **C (Sucesión)** y **D (Súbditos)**: sus pestañas dicen
hoy «Pestaña X. Lectura pendiente.» (`sheet_engine.pending`). Análisis de partida y comparación con la ventana en
[plan-mi-senorio-f2-rediseno.md](plan-mi-senorio-f2-rediseno.md); lo hecho en la fase A en [mi-senorio-0.6.11.md](mi-senorio-0.6.11.md).

## Decisiones del jugador que ya están tomadas (24 de octubre de 2026)

1. Orden de las fases: **B, C y D** (Leyes, Sucesión y Súbditos). Una entrega por fase, probada en el juego antes de la siguiente.
2. **Súbditos**: tres líneas por vasallo, **como en el matrimonio y los cortesanos** (`NestedRows` siempre desplegadas).
3. **Leyes**: promulgar con **Ctrl+Intro**. Antes hay que comprobar si `GuiLaw.Enact` pide confirmación del juego.
4. Los desgloses se despliegan con Intro, como en la vista de condado (`breakdown_parts`).
5. Intro hace lo mismo que el clic nativo; Mayús+V lee los tooltips del juego en el orden de la línea.
6. Los tooltips de las pestañas (`MY_REALM_WINDOW_BOOKMARK_*_TT`) **no** se leen.

## Cómo está F2 hoy

- Módulo `tools/realm_sheet.py` (y `tools/realm_laws.py`, 0.6.14), prefijo `aac_mr_`, protocolo `AACR1`, foco `realm`, pruebas `tests/test_realm_sheet.py` (28).
- `TABS`: domain, subjects, laws y succession, según la variable nativa `bookmark` (sin ella, Dominio). Ctrl+1…4 son nativos;
  la hoja anuncia «Pestaña X».
- `CATEGORIES = (SUMMARY, DOMAIN, pending(TABS[1]), INCOME, pending(TABS[2]), pending(TABS[3]))`. **Ingresos** no tiene pestaña
  (`tab=None`) y está disponible en Dominio y Súbditos (`INCOME_TABS`): cuidado al poner las categorías de Súbditos, deben ir
  **antes** de Ingresos para respetar el orden de la ventana (el pie va abajo).
- La hoja anuncia acciones (aviso `nativekey`); `hud_widgets(session)` necesita la sesión.
- GUI generada de F2: **0,68 MB**. Vigilarlo en cada fase (F1 llegó a 1,9 MB con los filtros).

## Fase B: Leyes (Ctrl+3) — hecha en 0.6.14 ([leyes-mi-senorio-0.6.14.md](leyes-mi-senorio-0.6.14.md))

Lo que sigue es el análisis de partida; lo implementado, la comprobación de la confirmación de promulgar y lo pendiente de la prueba del jugador están en el documento de la versión.

Ventana nativa: `vbox_my_realm_laws_body` y `vbox_law_item` en `game/gui/window_my_realm.gui` (CK3 1.20.1.2, `D:\SteamLibrary\…`).

| Elemento | Datos | Lectura propuesta |
|---|---|---|
| Barra de votos de vasallos poderosos | `MY_REALM_WINDOW_LAWS_PROGRESS_BAR_*`, visible con `GetPowerfulVassalLawVoteCount > 0`, no nómada y sin la regla `deny_powerful_vassal` | Una fila: a favor y en contra, con la descripción en Mayús+V |
| Votos del kurultai (nómadas) | `MyRealmWindow.GetKurultaiSuccession`, `MY_REALM_WINDOW_KURULTAI_APPROVES/OPPOSES/OBEDIENT` | Igual que la anterior |
| Leyes del señorío | `MyRealmWindow.GetRealmLaws` → `GuiLawGroup` (`GetLawGroup.GetNameSingular`, `GetCurrentLevel.GetLaw.GetName`, `GetLaws` → `GuiLaw`), `IsAvailable`, sin la bandera `realm_law` | **Un grupo por línea**, como los filtros de 0.6.10: «Autoridad de la corona: limitada». Mayús+V: tooltip de la ley vigente (`general_law_tooltip`: `GetNameNoTooltip`, `GetSubName`, `GetEffectDescription`). Intro despliega los niveles (un grupo desplegado a la vez) |
| Cada nivel (`button_realm_law`) | `GuiLaw.GetLaw`, `GuiLaw.Enact`, `pass_law_tooltip` | «Limitada, vigente» / «Alta, se puede promulgar» / «no disponible». Mayús+V: `pass_law_tooltip` rearmado (coste, efectos, requisitos: ver `shared/cooltip.gui`). **Ctrl+Intro** promulga |
| Leyes de sucesión (orden, género, política imperial y eclesiástica) | grupos con banderas `succession_order_laws`, `succession_gender_laws`, `imperial_policy`, `church_policy`; botón «Cambiar» → `OpenGameViewData('succession_law_change', GuiLawGroup.Self)`, `tooltip_when_disabled = GuiLawGroup.GetCanChangeTooltip` | Una fila por grupo con su ley; Intro abre el cambio (**sin hoja**: `window_succession_change_law.gui`, avisar «Su ventana aún no tiene lectura; Escape la cierra») o dice el motivo |
| Votar y leyes por título | `MyRealmWindow.CanVote`, `GetTitlesCanVote` → `OpenGameViewData('title_election', Title.Self)` | Intro abre la elección (**hoja `title_election`**, 0.5.9) |
| Leyes provinciales (administrativos) | `ProvincialLawCharacter`, bandera `admin_law` | Como las leyes del señorío |
| Presupuesto del tesoro | `HasTreasury`, `HasBudgetLaws`, bandera `treasury_budget_law`, `OpenGameViewData('treasury_budget_change', …)` | Fila con Intro (**sin hoja**: avisar) |
| Variante nómada | `mandala_laws`, `button_realm_law_nomad_dominance` | Misma lectura que las leyes del señorío |

**Antes de implementar promulgar**: comprobar en el `.gui` y en el juego si `GuiLaw.Enact` abre una confirmación (la leería la hoja
`game_dialog`, `AACG1`) o aplica la ley directamente. Si la aplica sin confirmar, Ctrl+Intro y anunciar el resultado. Revisar
`Law.GetEnactCostForPlayer`, `GetEnactBreakdownForPlayer` y `GetEnactEffectDescriptionForPlayer` (están en `data_types`, pero
**que una función figure en `data_types` no garantiza que la GUI la acepte**: 0.6.12, `Title.IsHeldBy`; preferir las que usa
algún `.gui` del juego).

## Fase C: Sucesión (Ctrl+4) — hecha en 0.6.15

Ventana nativa: `vbox_my_realm_succession_body_top`, `vbox_succession_content_default`, `vbox_succession_content_kurultai`.

| Elemento | Datos | Lectura propuesta |
|---|---|---|
| Heredero jugable | `MyRealmWindow.HasHeir`, `GetCharacter.GetPlayerHeir`, `MRW_YOUR_PLAYER_HEIR`, o `MY_REALM_WINDOW_NO_HEIR_FLAVOR` | Fila con el retrato (pieza `courtier_item.portrait`/`portrait_detail`, 0.6.13). Intro abre su ficha, Mayús+Intro su menú |
| Preferido por | `GetVassalStancesThatPrefer( Character.Self )` | En la fila del heredero o en Mayús+V |
| Designar heredero | `OpenGameView('designate_heir')`, `MRW_DESIGNATE_HEIR_TT`, `MyRealmWindow.CanDesignateHeir`, `GetDesignateTooltip` | Fila con Intro; la ventana (`window_succession_designate_heir.gui`) **no tiene hoja**: avisar |
| Aviso de heredero distinto | `MY_REALM_WINDOW_NOT_PRIMARY_HEIR` (condición en la línea 2537 del `.gui`) | Fila de aviso |
| Títulos que heredará | `GetMyPartitionShare` (`TitleItem`) | Lista; Intro abre la vista del título (`DefaultOnCoatOfArmsClick`, hoja `title`) |
| Títulos que se perderán | `GetTitleSuccession` (desplegable) → `TitleSuccessionItem.GetHeir`, `GetPartitionTitles`, `GetExceptionTitles`, `GetRequiredGovernmentTitles`, `MY_REALM_WINDOW_HEIR_NOT_MY_DYNASTY` | `NestedRows`: heredero (con «no es de tu dinastía») y sus títulos |
| Excepciones | `GetSuccessionExceptions` (`TitleItem`), `Title.GetTitleLawsTooltip`, `Title.GetHeir` | Fila por título con su ley y su heredero |
| Línea de sucesión | `MyRealmWindow.HasSingleHeir`, `GetLineOfSuccession` → `LineOfSuccessionItem.GetCharacter`, `GetTraitArrays`, `MRW_HEIR_PREFERRED` | Personas con el retrato (como la línea de sucesión de la vista del título, 0.6.13); Intro ficha |
| Kurultai (nómadas) | `GetKurultaiSuccession`: `IsStable`, `GetStatusTooltip`, `GetElectors`, `GetVoteCount` | Sustituye a «Heredero»: estable o caótico con su tooltip, electores y votos |

Ojo con los nulos: sin heredero `GetPlayerHeir` es nulo (usar `Variant`/`lazy` o el guardián de `title_sheet.TitleSheet.extra_keys`).

## Fase D: Súbditos (Ctrl+2) — hecha en 0.6.15

Desviaciones del plan (la diarquía de la pestaña Resumen tiene hoja desde 0.6.16): los filtros de gobierno y de postura no se pueden cambiar (solo tienen `onselectionchanged`); «Nombrar heredero» solo se anuncia (su botón primario hereda Intro); la circunscripción fiscal del clan solo se dice si está asignada. Ver el documento de la versión.

Ventana nativa: `vbox_my_realm_subjects_top` y `vbox_my_realm_subjects_body`; tarjeta `widget_vassal_list_item` en `shared/lists.gui`.

**Cabecera**: opinión media de los vasallos (`MY_REALM_WINDOW_VASSAL_OPINION` y su tooltip), temor (`GetPlayer.GetDread`,
`GetDreadBreakdown`), límite de vasallos (`MY_REALM_WINDOW_VASSAL_LIMIT_VALUE`, `Character.GetVassalLimitTooltip`, aviso si se
supera) y vasallos por postura (`GetAllVassalStances`, `GetNumVassalsWithStance`, `MY_REALM_WINDOW_VASSAL_STANCE_COUNT` y su
tooltip). Las directivas masivas tienen `visible = no` en el juego: fuera. El interruptor de lista compacta: fuera (la hoja no la
necesita).

**Listas** (cada una `CharacterSelectionList`, se construye tarde: comprobar `IsBuildingList` como en Cortesanos):
`GetPowerfulVassals`, `GetTributaries` y `GetRegularVassals`; vacío: `MY_REALM_WINDOW_SUBJECTS_NO_SUBJECTS`. Contexto de cada
fila: `CharacterListItem.GetCharacter`, `MyRealmWindow.GetVassalInfo( Character.Self )` (`MyRealmWindowVassalItem`) y
`MyRealmWindowVassalItem.GetContract`.

**Tres líneas por vasallo** (decisión del jugador), con `NestedRows` y `GetNullCharacterDataModel('(int32)2')` como
`courtier_item.courtiers` y `marriage_sheet`:

| Línea | Texto | Mayús+V |
|---|---|---|
| 1 | Nombre, relación, retrato (`courtier_item.portrait`), obediente o desobediente, «vasallo poderoso», directiva vigente | Relación, opinión desglosada, iconos, `widget_obedience_tooltip` rearmado, `VASSAL_DIRECTIVE_ICON_TOOLTIP` |
| 2 | Señorío: título principal, tamaño (`REALM_WINDOW_SIZE`), impuestos y levas que te aporta (`GetVassalInfo`, `GetCachedTax`, `GetCachedLevies`) | `REALM_WINDOW_SIZE_TT` rearmado y desglose |
| 3 | Contrato: grupo (`SubjectContract.GetContractGroup`), posición (`MY_REALM_WINDOW_SUBJECT_STANDING`), lealtad del título (`MRW_TITLE_ALLEGIANCE`); en tributarios, probabilidad de dejar de pagar (`MY_REALM_WINDOW_CEASE_PAYING_TRIBUTE_CHANCE`) | Sus tooltips |

Intro abre la ficha desde cualquier línea y Mayús+Intro el menú (ya existe). Acciones de fila (`RowAction` o Ctrl+Intro):
modificar el contrato (`liege_modify_vassal_contract_interaction` y la variante `admin_…`, abre la hoja `vassal_contract`),
dar directiva (`give_vassal_directive_interaction`), circunscripción fiscal (`tax_slot_assign_vassal`, **sin hoja**) y liberar
tributario (`release_tributary_interaction`). Cada una con su tooltip y el motivo si no está disponible.

**Ordenar y filtrar**: los filtros de gobierno y de postura (`GetGovernmentTypeFilters`, `GetVassalStanceFilters`) son
**desplegables propios** (`selectedindex = GetActiveGovernmentTypeFilterIndex`, texto `MRW_GOVERNMENT_FILTER`), **no** los
`CharacterListFilter` que usa `character_list_controls.filters`: hay que leer el `.gui` completo (líneas ~3515–3575) y adaptar la
pieza o escribir una propia, manteniendo «un filtro por línea con su valor» y Intro para desplegar.

## Reglas y lecciones que aplican

- Leer primero `CLAUDE.md` y `AGENTS.md` (reglas del proyecto y estado por versión).
- **And y Select_CString no cortocircuitan** y la disponibilidad de un dato se evalúa siempre: los datos de objetos que pueden
  ser nulos (heredero, señor, ley del señor, construcción) van con `Variant`, `lazy` o un widget guardián (`domicile_guard`,
  `title_sheet.TitleSheet.extra_keys`). Un nulo puede cerrar el juego (0.6).
- **El ciclo de un widget corre una vez al crearse aunque no sea visible**: todo estado que escriba variables comprueba su propia
  condición (`resolver` del motor).
- `Localize` pierde el contexto de las claves con `Character`, `HoldingItem`, etc.: rearmarlas con funciones.
- El árbol del Dominio (`DomainTree`) es un `Custom` de cuatro niveles; las pestañas nuevas no lo necesitan: usar `Rows`,
  `NestedRows`, `Scalar`, `Act` y `Variant` del motor.
- Las pruebas nuevas importan `generate` de `tests/generation_cache.py`, no de `build_mod`.
- Cada entrega: sección al principio de `AGENTS.md` y de `README.md`, `docs/<tema>-<versión>.md`, `VERSION` en
  `tools/build_mod.py` y en las tres pruebas que lo comprueban (`test_interaction_menu_outliner`, `test_neighbors_sheet`,
  `test_station_probe`).
- Probar solo los módulos afectados (`test_realm_sheet` y los de las piezas tocadas); suite completa solo si el jugador lo pide.
- Tras cada cambio: `dev_install` y `start.bat` sin preguntar (si CK3 está cerrado; nunca cerrarlo sin permiso). Tras la prueba
  del jugador, revisar `reader.jsonl`, `error.log` y `debug.log` (`console.cpp:1245`). Commit solo cuando el jugador lo autorice.

## Pendientes de la fase A sin comprobar en el juego

Desplegar los desgloses con Intro (desarrollo, control, oro, levas, pago al señor), la diarquía, los contratos del pie y, en la
vista del título (0.6.13), la línea de sucesión con opiniones, «Tu personaje» y las interacciones con el titular.
