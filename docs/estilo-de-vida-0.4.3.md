# 0.4.3: estilo de vida y enfoque de educación

Estado: **comprobado técnicamente**; instalada y probada en parte (runs fbd78cb3, 4c4eb782 y 7ad4dd18;
lo pendiente, al final).

Inventario en docs/ventanas-sin-accesibilidad-2026-10-12.md (sección 3). Hasta ahora la
ventana de estilo de vida y la de enfoque de educación no tenían ninguna tecla en el mod, y
abiertas desde el HUD o desde una alerta de Pistas se anunciaban como «Ventana del juego sin
lectura».

## Decisiones del jugador (14 de octubre de 2026)

1. **Ctrl+Mayús+L** en F1, no Ctrl+L: Ctrl+L es el modo de mapa de leyendas del juego
   (`map_mode_17`, botón de `hotkeys_HUD` en `hud.gui`). Ctrl+Mayús+L no lo usa ningún
   control del juego (`_ctrl_shift_l` solo es el nombre genérico de la combinación).
2. **Elementos en F1** (Identidad) que dicen el estilo de vida o la educación y la abren con
   Intro, como «Memorias».
3. Elegir enfoque, desbloquear un don y reiniciar los dones, con **Ctrl+Intro**.
4. El **enfoque de educación** de los niños, en la misma entrega.

## Las dos ventanas

| | Estilo de vida | Enfoque de educación |
|---|---|---|
| Archivo y raíz | `window_character_lifestyle.gui`, `character_lifestyle_window` | `window_character_focus.gui`, `character_focus_window` |
| Contexto | `CharacterLifestyleWindow` (+ `Character` y `Lifestyle` abierto como contextos de la raíz) | `CharacterFocusWindow` |
| Quién la abre | botón de F1 con un adulto, botón del HUD (`OpenGameViewData('lifestyle', …)`), alertas de Pistas (`action_can_choose_lifestyle`, `action_can_spend_perk_point`, `action_lifestyle_*`) | botón de F1 con un niño, alerta de Pistas `action_can_choose_lifestyle` (vista `character_focus`) |
| Ciclo de vida | `_show`/`_hide` propios (`lifestyle_open`) | ninguno |
| Tamaño | toda la pantalla (`size = { 100% 100% }`, capa media) | 520 × 880, centrada |
| Instalador | ya era salida de eventos (sus Alt+1…3 ceden en un evento) | archivo nuevo del inventario |

El botón de F1 (`open_focus_button`) llama a `CharacterWindow.OnClickFocusButton` con
`CharacterWindow.CanClickFocusButton`: el juego decide cuál de las dos ventanas abre. El mod
usa ese mismo clic, así que cubre adultos, niños y personajes ajenos (solo lectura).

## F1 (`tools/character_sheet.py`)

- **Ctrl+Mayús+L** (`aac_cs_focus_key`): con el botón nativo visible y habilitado hace su
  clic; si no, dice el motivo (`CharacterWindow.GetFocusButtonTooltip`, o «Este personaje no
  tiene estilo de vida ni enfoque.»). Misma condición de modificadores que Ctrl+Mayús+G.
- **Identidad**, tras «Memorias»: «Estilo de vida: Asuntos exteriores, 1 don por
  desbloquear. Intro para abrir» (un niño: «Educación: …»; sin enfoque: «…: sin enfoque»).
  Mayús+V: el tooltip del botón nativo. Dos elementos (con y sin enfoque) porque
  `Select_CString` no cortocircuita y el nombre de un enfoque inexistente daría errores.

## Estilo de vida (`tools/lifestyle_sheet.py`, AACLS1, prefijo `aac_ls_`)

1. **Estilos de vida**: el encabezado («Tu estilo de vida. Enfoque actual: Asuntos
   exteriores. 1 don por desbloquear»; Mayús+V: `GetLifestyleTooltipForCharacter`) y una fila
   por estilo («Diplomacia, actual, abierto, 1 don por desbloquear. Dones desbloqueados: 3 de
   27»; Mayús+V: la descripción y el texto destacado del juego). **Intro abre el estilo**
   (`OpenLifestyle` y la animación `lifestyle_tabs_refresh`, como la pestaña nativa) y dice
   «Abierto: Diplomacia»; el cursor se queda.
2. **Estilo de vida Diplomacia** (con un estilo abierto; solo el tuyo, como la ventana):
   descripción, «Experiencia: 450 de 1000» (Mayús+V: el tiempo hasta el siguiente don,
   `GetLifestyleProgressTooltip`), «Dones por desbloquear: 1. Desbloqueados: 3 de 27» y
   «Reiniciar dones: Ctrl+Intro» (o «No disponible: …»; Mayús+V: los efectos).
3. **Enfoques**: «Asuntos exteriores, actual», «Majestad, no disponible». Mayús+V:
   descripción, efecto, «Experiencia de Diplomacia: 120 % al mes» y el motivo o
   «Ctrl+Intro: elegir este enfoque». `LONG_FOCUS_TEXT` tiene contextos y se rehace.
4. **Dones**: los tres árboles en línea (`NestedRows`): el árbol («Asuntos exteriores,
   completado») y sus nueve dones («Reflexivo, desbloqueado», «Conquista ducal,
   disponible», «…, bloqueado. Da el rasgo Diplomático»). Mayús+V: el efecto y el motivo
   del juego (`CanSelectPerkDesc`: «No tienes el don …», sin puntos, ya lo tienes; sin
   enfoque de ese estilo, `SELECT_PERK_NO_LIFESTYLE_FOCUS`). **Ctrl+Intro desbloquea**
   (`SelectPerk`, con la condición del botón nativo) y dice «Desbloqueando: …».

Elegir enfoque, desbloquear y reiniciar abren una confirmación del juego
(`CHOOSE_FOCUS_CONFIRM_*`, `CHOOSE_PERK_CONFIRM_*`, `REFUND_PERKS_CONFIRM_*`), que lee la hoja
de confirmaciones (`game_dialog_sheet`, encima en la capa de diálogos): Ctrl+Intro acepta,
Escape cancela. Alt+1…3 son atajos nativos de los enfoques (`SubTabShortcut`): abren esa
misma confirmación; no se ceden.

Con otro personaje la ventana es de solo lectura, como la nativa: sin descripción ni
experiencia, sin «disponible»/«bloqueado» en los dones; Ctrl+Intro dice «Solo puedes
desbloquear tus propios dones.».

## Enfoque de educación (`tools/education_focus_sheet.py`, AACEF1, prefijo `aac_ef_`)

Una categoría con el título (`GetWindowTitle`), los cinco enfoques por índice
(`GetFocus('(int32)N')`: «…, actual», «…, seleccionado»; Mayús+V: descripción y efecto;
**Intro selecciona** como el clic, `OnClickSetSelectedFocus('N')`, y dice «Seleccionado:
…»), el seleccionado con su descripción y efecto (Mayús+V: la descripción de la base de
datos y los modificadores) o `EDUCATION_FOCUS_SELECTED_EMPTY_STATE`, el aviso del juego si
lo hay y «Elegir enfoque: Ctrl+Intro» (`OnClickChangeFocus`; Ctrl+Intro de la hoja con
cualquier elemento; el `button_primary` nativo cede Intro y Alt+C mientras una hoja tiene el
foco). Sin `_show`/`_hide`: latido, como memorias.

## Registro y clases de ventana

Las dos van en la capa de diálogos tras los mensajes (las confirmaciones del juego ganan
encima), con `yields`, lado `any`, `gui_mode` y todas las clases declarables (lección de
0.4.1). **Clase nueva declarable**: `IsFullScreenWindowOpen` (`campaign_sheets.FULL_CLASS`,
`DECLARABLE`). Antes contaba siempre en la cesión ante ventanas nativas; el estilo de vida
ocupa toda la pantalla y, si el juego la clasifica así, la hoja habría cedido ante su propia
ventana como declarar guerra en 0.4.1 (clase M). Ahora no cuenta mientras esté abierta una
hoja que la declara. La sonda AACZ1 dirá qué clases activan las dos ventanas (`F`, `C`…).

## Reutilización

Motor de hojas completo (`Category`, `Scalar`, `Rows`, `NestedRows` con `child_context` y
`child_variants`, `Act` con `then`, `ctrl` y `confirm`), `main_tab_sheet.adapt_beating`
(latido y `_show`/`_hide`) y `build(..., beating=True, fresh=True)`, la tecla de F1 como
Ctrl+Mayús+G de vecinos, el elemento de F1 como «Memorias», las confirmaciones de 0.3.6, la
toma del foco desde Pistas y la compañera genérica (manifiesto). Sin mecanismos nuevos salvo
la clase declarable.

## Instalador

`window_character_focus.gui` es un archivo nuevo: paso `$script:EducationFocusFiles` en
`tools/dev-common.ps1`, copia sin adaptar en `build_mod.py` y prueba de actualización desde
0.4.2 en `tests/test-dev-install.ps1`. `window_character_lifestyle.gui` ya lo gestionaba la
capa de eventos: la hoja se escribe antes y la capa de eventos la adapta encima.

## Tamaño

`hud.gui` de 2,82 a 3,12 MB: ≈56 KB por hoja y el resto la cesión ante ventanas nativas
(`NATIVE_BLOCKER`, ≈7 KB), repetida ya 151 veces (≈1,07 MB del HUD). La mejora pendiente
(calcularla una vez por pulso) ahorraría más de 1 MB; queda para una entrega propia.

## Pruebas

`tests/test_lifestyle_sheets.py` (12): orden de lectura y apertura de un estilo, enfoques
con Ctrl+Intro y su motivo, árboles en línea y desbloqueo, personaje ajeno, primer ciclo de
los resolutores, enfoque de educación (seleccionar y elegir), elementos de F1 y
Ctrl+Mayús+L, registro y clases, inventario del instalador y latido de las ventanas.
Actualizadas las listas del registro en `test_sheet_engine`, `test_notifications` y
`test_war_sheets`, y el simulador de F1 (`test_character_sheet`: enfoque del personaje y una prueba
nueva del elemento y de Ctrl+Mayús+L). Suite: 615 pruebas en la primera pasada con 15 errores de F1
(el simulador no tenía `GetFocus`), corregidos; `test_character_sheet` repetido, 29 aprobadas.
Instalación: 29 aprobadas. Compilación de referencia en `out/dev-builds/final-0.4.3`.

## Run fbd78cb3 (14 de octubre de 2026, sin modo depuración)

0.4.3 instalada. **Funcionó**: Ctrl+Mayús+L en F1 abrió el estilo de vida (el rastreador no
registraba la L) y la hoja tomó el foco; estilos, «Abierto: Marcial», descripción,
experiencia, dones, reiniciar, enfoques y árboles de dones se leyeron. **Ctrl+Intro sobre
«Caballerosidad» abrió la confirmación del juego** («Seleccionar Caballerosidad», leída por la
hoja de confirmaciones con su descripción); Ctrl+Intro la aceptó y el enfoque quedó «actual»
(los demás, «no disponible» por el plazo de cambio). En F1 de una hija de 11 años, la misma
tecla abrió el **enfoque de educación**, que se leyó. Sin `console.cpp:1245`; error.log solo
con `FRONTEND_CONTINUE_TT` (menú principal, conocido).

Sonda AACZ1: el estilo de vida activa **F1** (pantalla completa) y **cierra F1** (la ficha):
Escape vuelve a Campaña. Sin la clase declarable nueva la hoja habría cedido ante su propia
ventana. El enfoque de educación activa **C1** y deja F1 debajo (L1). Modo de la interfaz
normal en las dos (`normal1`).

Corregido tras el run:
- Intro sobre un enfoque o un don no hacía nada y no se decía: ahora dice «Ctrl+Intro para
  elegir este enfoque.» (o «… desbloquear este don.», o el motivo del juego).
- «Elegir enfoque de educación. Elegir enfoque de educación.» al pasar de categoría (también
  «Seleccionar Caballerosidad» en la confirmación): la compañera no repite una categoría que se
  llama como su elemento.
- «…ganar guerras.. Gracias a tu educación…»: la compañera quita el punto doble entre dos
  textos del juego.
- El rastreador de teclado registra la L.

Sigue sin probar: el elemento de Identidad, los dones desbloqueados y su orden, desbloquear un
don, reiniciar los dones, Retroceso, elegir un enfoque de educación, personajes ajenos y la
apertura desde el HUD y Pistas.

## Run 4c4eb782 (15 de octubre de 2026, sin modo depuración)

Correcciones del run fbd78cb3 confirmadas: la L queda registrada, Intro sobre un enfoque dice
«Ctrl+Intro para elegir este enfoque.», sin «..» en la descripción y sin la categoría repetida
en la confirmación. Elegir Caballerosidad, otra vez con confirmación, leída y aceptada. Segunda
apertura del estilo de vida: «Tu estilo de vida. Enfoque actual: Caballerosidad» y «Marcial,
actual, abierto». Enfoque de educación de dos hijas. Sin `console.cpp:1245`; error.log solo con
`FRONTEND_CONTINUE_TT`.

**Fallo**: en el enfoque de educación de Gunhild, Retroceso llegó al botón nativo de F1 (la
ventana de educación no tiene retroceso): la ficha volvió al personaje anterior sin anunciarse
y el Escape siguiente cerró F1 (AACZ1: L0 con la educación abierta), no la educación; el
segundo Escape la cerró. Corregido: el Retroceso nativo de F1 cede mientras una hoja de la capa
de diálogos tiene el foco (`neighbors_sheet.CEDE_BACK`, junto a la cesión del menú de vecinos).
Menor: Ctrl+Intro sobre un estilo de vida callaba; ahora dice «Intro abre este estilo de vida.».

## Run 7ad4dd18 (15 de octubre de 2026, sin modo depuración)

Correcciones instaladas. Estilo de vida (Ctrl+Mayús+L registrado), «Abierto: Marcial», enfoques y
elegir Caballerosidad con la confirmación del juego, otra vez sin fallos. Enfoque de educación de
Gunhild dos veces: **Escape vuelve a su ficha** y la ficha conserva el elemento («Intriga: 6»);
Retroceso en F1 vuelve a la ficha anterior, como en el juego. Sin `console.cpp:1245`. error.log:
errores de script de la escena de la corte (`gfx/court_scene/scene_cultures`, personaje vacío) a
las 00:10:28, durante la carga de la partida y antes de que el mod hablara; el mod no toca esos
archivos. Sin fallos del mod. Commit autorizado por el jugador.

## Sin probar en partida

- Ctrl+Mayús+L en F1 de un personaje sin enfoque ni educación; los elementos de Identidad.
- Que la hoja tome el foco al abrirse desde el botón del HUD y desde las alertas de Pistas.
- Retroceso dentro del estilo de vida y en el enfoque de educación (cesión de 4c4eb782).
- **Orden de los dones** en cada árbol (`PerkGuiTree.GetItems`): no se sabe si va de
  arriba abajo.
- Desbloquear un don y reiniciar los dones (sus confirmaciones); `OnClickChangeFocus` de la
  educación (¿confirma o aplica?).
- Textos: «120 %» de la experiencia al mes, el rasgo del último don, los motivos con iconos
  (`@warning_icon!`).
- error.log al abrir y recorrer las dos ventanas.
