# Pestes — 0.7.4

Estado: **probado por el jugador (runs 1778463e y 9533b34f); fallo abierto: la ventana se reabre sola tras Escape.**

Pedido del jugador (6 de noviembre de 2026): hacer accesible la vista de pestes a partir de una
captura, lo más fiel posible a la imagen (texto, orden y tooltips). Decisiones del jugador:

1. Cada peste es una fila con su cabecera y debajo una fila por cada línea de su ficha.
2. Se leen la lista y el detalle que abre la lupa.
3. El tooltip del modo de mapa de pestes («Úlster / No infectada por ninguna epidemia») queda para
   más adelante, dentro de la navegación por provincias.

## Cómo se abre

- **P** (atajo nativo `explore_plagues`) o **Ctrl+3** en Situaciones (tecla 0).
- Ctrl+1 vuelve a Situaciones, que se anuncia sola. Ctrl+2 abre Leyendas, aún sin lectura: el
  control de la pestaña es un tipo de `window_situation_list.gui` y no se puede anunciar desde
  `window_epidemics.gui`; al abrirse, la hoja de Pestes se cierra.

## Qué se lee (orden de la ventana)

Lista (sin peste enfocada):

| Fila | Texto | Mayús+V | Intro |
|---|---|---|---|
| Sección | «Pestes del señorío», «Pestes cercanas», «Pestes mundiales» (con «, plegado» si lo está) | — | Plegar o desplegar (variables del juego `expand_epidemics_*`); dice «Plegado» o «Desplegado» |
| Vacía | «No hay pestes en tu señorío» (y las de cercanas y mundiales) | — | — |
| Peste | «Gripe del humor frío, Tuberculosis, Menor» | Tooltip del icono (rasgo de la enfermedad) y «Intro: Ver peste» | La lupa: cámara y detalle |
| Línea | «El brote comenzó el Ráth Bhoth» | — | — |
| Línea | «El 11 enero 870» | — | — |
| Línea | «Fallecidos: 0» | Concepto «Fallecidos» | — |
| Línea | «Modificadores afectados:» | — | — |
| Icono | El rasgo de la enfermedad («Tuberculosis») | Su descripción | — |
| Icono | «Modificadores del señorío» (si la peste los tiene) | Título, peste, «Peste», explicación y «Por encima del N%: efecto» por nivel | — |
| Icono | «Modificadores de baronía y condado» (si los tiene) | Igual, con los modificadores de baronía y los condales | — |

Detalle (tras la lupa; el cursor salta al encabezado):

- «Ir a la enfermedad» (Intro: cámara; dice «Cámara en …») y «Volver a Pestes» (Intro; también
  Retroceso o B, atajos nativos del botón). Al volver, el cursor salta a «Pestes del señorío».
- Encabezado de zona (`GetFocusedAreaHeading`).
- La misma ficha, en filas.
- «Infecciones del dominio»: cada baronía con «Capital del señorío» si lo es y su índice de
  infección; Mayús+V da el tooltip de la barra (actual, mañana, máximo, resistencia a la peste).
  Intro abre la vista de la baronía y mueve la cámara, como su escudo.
- «Infecciones de señorío» e «Infecciones mundiales» (plegada al abrir, como en el juego): cada
  señorío con «Baronías infectadas: N» y el índice medio; Intro despliega sus baronías.

## Implementación

- `tools/epidemics_sheet.py`, registrada en `campaign_sheets.SHEETS` (`epidemics`, `AACEP1`,
  `aac_ep_`, `maintab`, lado `any`, `gui_mode=True`).
- **Apertura por latido** (`main_tab_sheet.beat`/`watch`, `fresh=True`): el juego no consulta
  `IsGameViewOpen('epidemics')` (lección del run 40fddfa9) y la raíz solo tiene `_show`.
- Las líneas de la ficha son `RowAction` de una `NestedRows` sin hijos del modelo
  (`GetNullCharacterDataModel('(int32)0')`): el modelo vacío del juego no da más de cinco filas.
- Los niveles de infección se acumulan con `list_text` (`aac_ep_lvr_*`, `aac_ep_lvl_*`) solo para
  la fila de modificadores enfocada; en el detalle, desde `focus_readers`, que cuelga del Epidemic
  enfocado.
- `And` no cortocircuita: la visibilidad de las líneas de modificadores del detalle no lee
  `GetFocusedEpidemic.GetType` (sin peste enfocada sería nulo). `focus_readers` copia esos dos datos
  a `aac_ep_focus_realm` y `aac_ep_focus_local` desde dentro de su contexto.
- Situaciones ya no anuncia «Pestes: lectura pendiente» con Ctrl+3.
- Compañera: `tidy_stops` no añade punto tras dos puntos («Modificadores afectados:»).
- Instalador: `window_epidemics.gui` en `dev-common.ps1` (`EpidemicsFiles`) y en la lista sin
  adaptar de `build_mod` (generación sin hojas).

## Por comprobar en el juego (antes de la primera prueba; ver las pruebas abajo)

- Que la hoja toma el foco al abrir con P y con Ctrl+3, y la clase de ventana (sonda AACZ1).
- Escala de los porcentajes: se supone de 0 a 100 (`|%/^`, umbrales 10, 50 y 80 en
  `common/epidemics`). Si se oye «0%» o «1000%», cambiar `percent`.
- Nombre y descripción del rasgo con `GetNullCharacter` como argumento.
- `error.log`: `GetProvinceModifierDesc`/`GetCountyModifierDesc` se evalúan también en niveles sin
  ese modificador (Select_CString no cortocircuita).
- La lupa: que elige la peste correcta (índice dentro de su sección) y el salto al detalle.
- Tamaño: la ventana generada ocupa ~1 MB.

## Verificación técnica

`tests/test_epidemics_sheet.py` (5 pruebas): recorrido de la lista con secciones, vacías y líneas
de la ficha en ambos sentidos; plegado con la variable del juego; lupa → detalle → baronía (vista y
cámara) → Volver; tooltip de modificadores con los niveles acumulados; registro, generación e
inventario del instalador.

Módulos afectados: `test_epidemics_sheet`, `test_sheet_engine`, `test_war_sheets`,
`test_interaction_sheets`, `test_interaction_menu_outliner`, `test_neighbors_sheet`,
`test_station_probe`, `test_suggestions_panel`, `test_character_sheet`, `test_main_tab_sheets` y
`test_proposals_memories`, aprobados. `tests/test-dev-install.ps1` falla en el caso «actualizar la
sonda 0.3.8…» con «Inventario de instalación incompatible»; **falla igual en 7ea8cff (0.7.3.1, sin
estos cambios)**: `window_diarchy.gui` está en el contrato de eventos y además se retira en esa
prueba. Pendiente de corregir aparte. Instalado con `dev_install.bat` (sesión 638d154c) y lanzado
con `start.bat`.

## Primera prueba del jugador (run 1778463e, sesión 638d154c)

Confirmado: P y Ctrl+3 abren la hoja («Pestes del señorío»); la lista se lee en el orden de la
imagen con las líneas de cada ficha («Sudores de Cacicazgo de Ashli, Tifus, Menor», el nombre que
tapaba el tooltip en la captura); «Modificadores afectados:» sin punto añadido; plegar y desplegar
dicen «Plegado»/«Desplegado» y la cabecera plegada lo dice; Mayús+V en «Fallecidos» lee el
concepto; Intro sobre la peste abrió el detalle y se recorrió hasta «Volver a Pestes»; Ctrl+1 y
Ctrl+2 cambian de pestaña. Sin `console.cpp:1245` y sin errores del mod en `error.log`.

Fallos corregidos:
- **Mayús+V en la cabecera de una peste no dijo nada** (la revisión se gastó sin mensaje en
  `debug.log`). El nombre del rasgo con `GetNullCharacter.Self` sí se leyó; la descripción con
  `GetNullCharacter.GetFaith.Self` no. Ahora `GetFullDescription(GetPlayer.Self, GetPlayer.GetRite.Self)`.
- **Al abrir el detalle solo se oía «Pestes cercanas»** (su encabezado), igual que la sección de la
  lista. Intro sobre la peste anuncia antes «Ver peste: <nombre>» y «Volver a Pestes» se anuncia.

Sin probar aún: Mayús+V de los modificadores (niveles), las secciones de infecciones del detalle,
Intro sobre una baronía y los porcentajes.

## Segunda prueba del jugador (run 9533b34f, sesión 3b40209c)

Confirmado: Mayús+V en la cabecera lee el rasgo («Tuberculosis. Diplomacia: -2 … sufre
tuberculosis. Intro: Ver peste»; con el jugador como sujeto dice su nombre, «Cathalán sufre»);
Mayús+V en «Modificadores de baronía y condado» lee el tooltip con los tres niveles («Por encima del
10%: Modificadores de baronía: Declive del desarrollo: -2.00/mes…»); la escala de los porcentajes es
correcta (umbrales 10, 50 y 80; infección 6%); Intro sobre la peste dice «Ver peste: Gripe del humor
frío» y el detalle se lee; «Infecciones mundiales» se despliega y el señorío («Gran cacicazgo de
Meath. Baronías infectadas: 1, Índice de infección medio 6%») despliega su baronía. La sonda AACZ1
clasifica la ventana como derecha (`R1`). Sin `console.cpp:1245` y sin errores del mod en `error.log`.

**Fallo nuevo: la ventana vuelve a abrirse sola.** Escape la cierra («Campaña», sonda `R0`, `ep 0`) y
unos dos segundos después está otra vez abierta (`R1`, `ep 1`, «Pestes del señorío»); pasó tres
veces, y también al cerrar el menú de pausa sin haber pulsado P. El mod no abre vistas ni cambia el
modo de mapa salvo en F1. Hipótesis: el juego vuelve a abrir la vista mientras el modo de mapa sigue
en Pestes («Mostrando: Pestes»; su botón «back_to_realms» de `shared/mapmodes.gui` también usa Escape,
pero la ventana se lo lleva antes). Por decidir con el jugador.

Sin probar: Intro sobre una baronía, las infecciones del dominio y de tu señorío (no había).
