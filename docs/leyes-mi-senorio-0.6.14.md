# Mi señorío (F2): pestaña Leyes — 0.6.14

Pedido del jugador (24 de octubre de 2026): continuar el rediseño de F2 con la **fase B** del plan
([plan-mi-senorio-f2-pestanas.md](plan-mi-senorio-f2-pestanas.md)). Ctrl+3 deja de decir «Lectura pendiente». Súbditos (Ctrl+2) y
Sucesión (Ctrl+4) siguen pendientes (fases D y C).

Estado: **probado por el jugador (28 de octubre de 2026)**; implementado y comprobado técnicamente (`tests/test_realm_sheet.py`, 28 pruebas; `test_sheet_engine`,
`test_suggestions_panel`, `test_main_tab_sheets` y las tres pruebas de versión con generación completa; `dev_install` sin errores).
Código en `tools/realm_laws.py`; una opción nueva del motor, `NestedRows(lazy=True)`.

## ¿Pide confirmación promulgar una ley?

Pregunta del jugador antes de programar. Lo que se encontró:

- **En el `.gui`, no.** `button_realm_law` (y las variantes de mandala, dominancia nómada y propósito del campamento) llama a
  `GuiLaw.Enact` directamente. `pass_law_tooltip` (`shared/cooltip.gui`) solo muestra requisitos, efectos, coste y «Haz clic para
  promulgar». La ventana de cambio de sucesión (`window_succession_change_law.gui`) tiene su propio botón «Cambiar» con
  `SuccessionLawChangeWindow.GetSelectedLaw.Enact` y es otra vista.
- **En los datos, sí hay una confirmación del juego, construida por el código.** `laws_l_spanish.yml` define
  `ADD_LAW_CONFIRMATION_TITLE` («Promulgar la ley X»), `ADD_LAW_CONFIRMATION_ACCEPT` («Promulgar ley»), `ADD_LAW_CONFIRMATION_TEXT`
  (`$EFFECTS$`) y `ADD_LAW_CONFIRMATION_COST` («Coste: …»). `common/laws/_laws.info` documenta `confirmation_title` y
  `confirmation_button_text` de cada ley («of the add law confirmation»); `00_realm_laws.txt` los fija en las leyes del campamento
  y de autoridad nómada, y `Law.GetAddLawConfirmationTitle`/`…ButtonText` están en `data_types`. Ningún `.gui` los usa.
- **Conclusión (sin comprobar en vivo):** `GuiLaw.Enact` abre un `base_dialog` genérico, que la hoja `game_dialog` (AACG1) ya lee y
  acepta con Ctrl+Intro. Promulgar son **dos Ctrl+Intro**: el de F2 abre la confirmación y el de la hoja de diálogos la acepta.
  Escape la cancela.
- **Cómo se comprueba en la prueba:** tras el Ctrl+Intro de F2 sobre un nivel promulgable debe aparecer en `reader.jsonl` un mensaje
  AACG1 con el título («Promulgar la ley …»), la descripción (efectos) y el coste. Si no aparece, el juego promulgó sin preguntar: en
  ese caso hay que añadir el anuncio del resultado (ahora solo se dice «Promulgando X»).

## Prueba del jugador (28 de octubre de 2026, sesión 253f1b80)

**Confirmado por el registro** (`reader.jsonl`; `error.log` sin errores del mod; sin `console.cpp:1245`): Ctrl+3 y las categorías Leyes del señorío y Leyes de sucesión; votos; Intro despliega los niveles; Mayús+V de grupo y de nivel; **Ctrl+Intro sobre «Autoridad de la corona limitada» abrió la confirmación del juego** (la hoja `game_dialog` leyó «Promulgar la ley …», sus efectos, «Promulgar ley: Ctrl+Intro» y «Escape cancela»), un segundo Ctrl+Intro dio «Aceptado: Promulgar la ley …» y la hoja releyó el nivel como «vigente»; Resumen pasó a «Ley del señorío: Autoridad de la corona limitada»; Intro sobre las leyes de sucesión abrió su ventana con el aviso. El jugador cambió de ley.

**Corregido tras la prueba** (sin repetir): (1) el grupo de autoridad salía como `crown_authority_singular` (`GetNameSingular` devuelve la clave sin resolver); la fila usa solo el nombre de la ley y el nivel, como la ventana; (2) el coste se leía dos veces en la fila (`GetShortCostString` y `GetCostDescription`); la descripción queda en Mayús+V; (3) el título del tooltip decía «Pass …» (`GetPassLawPhrase` es inglés en el español del juego); ahora «Promulgar …». **Confirmado** en la segunda prueba (sesión 5be88b0f, 28 de octubre): los tres textos corregidos, promulgar de punta a punta, sin errores en `error.log`. Sin ver: provincial, presupuesto y elecciones (probablemente no se muestran en esa partida).

## Decisiones del jugador (24 de octubre de 2026, ya tomadas en el plan)

1. Cada grupo de leyes en una línea con su ley vigente; Intro despliega sus niveles.
2. Promulgar con **Ctrl+Intro**, nunca con Intro.
3. Mayús+V lee los tooltips del juego en el orden de la línea.
4. Los tooltips de las pestañas no se leen.

## Qué se lee (una categoría por sección de la ventana; Re Pág/Av Pág cambian de categoría)

| Categoría | Filas | Mayús+V | Intro | Ctrl+Intro |
|---|---|---|---|---|
| **Leyes del señorío** | Un grupo por línea: «Autoridad de la corona limitada, nivel 2» (autoridad de la corona, dominancia nómada, propósito del campamento y, con gobierno de mandala, sus leyes) | Tooltip de la ley vigente (`general_law_tooltip`: nombre, subnombre, efectos) | Despliega sus niveles (uno a la vez); «Desplegado»/«Plegado» | — |
| (niveles) | «Limitada, nivel 2, se puede promulgar. Ctrl+Intro: promulgar. Coste: 150», «…, vigente», «…, no disponible» | `pass_law_tooltip` armado con funciones: título, requisitos (`GetCanEnactDescription`), efectos, efectos al promulgar, coste y su descripción | — | Promulga (`GuiLaw.Enact`); no disponible dice el motivo; vigente dice «Es la ley vigente» |
| votos | «Aprobación de vasallos poderosos: 3 a favor, 2 en contra, de 5» (si hay votos y no eres nómada ni `deny_powerful_vassal`); nómadas: «Aprobación de sucesión de kurultái: N aprueban, M se oponen, de T» | La descripción de la ventana | — | — |
| **Leyes de sucesión** | Orden, género, política imperial y eclesiástica: «Orden de sucesión: Primogenitura. Intro: cambiar» o «No se puede cambiar» | Tooltip de la ley vigente y, si no se puede, el motivo (`GetCanChangeTooltip`) | Abre la ventana de cambio de ley (`succession_law_change`, **sin hoja**: se avisa «Su ventana aún no tiene lectura; Escape la cierra»); si no se puede, dice el motivo | — |
| (elecciones, con `CanVote`) | «Ver elección: <título primario>»; cabecera «Leyes de sucesión específica»; un título por línea con sus leyes | «Proponer heredero…» | Abre la hoja de elección de título (`title_election`) | — |
| **Leyes provinciales** (administrativos) | Descripción «Solo el rey de X puede cambiar las leyes provinciales» y un grupo por línea | Ley vigente y, con señor, quién puede cambiarlas | Como las de sucesión; con señor dice por qué no | — |
| **Leyes de presupuesto del tesoro** | Grupos de solo lectura y «Gestionar presupuesto del tesoro. Su ventana aún no tiene lectura» | Ley vigente | — (la hoja **no** abre `treasury_budget_change`: ver Riesgos) | — |

Los votos usan `GetPowerfulVassalLawOpposes` (la clave de localización del juego en español repite `…Approves` en «lo rechaza»; la
inglesa usa `…Opposes`). El kurultai no se consulta si no eres nómada: su contenedor es perezoso y la ventana lo oculta sin votos,
la hoja lo lee siempre que seas nómada.

## Mecanismo

- **Motor** (`sheet_engine.NestedRows(lazy=True)`): con filas ocultas (`visible`), el texto, las acciones y el productor de cada
  grupo cuelgan de un contenedor visible solo con el filtro. El ciclo de un widget corre una vez al crearse aunque no sea visible y
  evaluaría `GuiLawGroup.GetCurrentLevel.GetLaw.GetName` de **todos** los grupos, también de los no disponibles para este jugador
  (política eclesiástica sin Iglesia…), cuya ley vigente puede ser nula. La navegación y los resolutores de marcas quedan fuera del
  contenedor para saltar los grupos ocultos. `test_unavailable_group_text_is_never_evaluated` lo vigila con un grupo sin
  `GetCurrentLevel`.
- **Un grupo desplegado a la vez**: variable `aac_mr_law_open` («authority/<índice>»), como los filtros de 0.6.10; no se usa `current=`,
  que es un espejo por lista.
- **Perezosos y nulos**: los niveles se leen dentro de `datacontext = GuiLaw.GetLaw`; el kurultai, dentro del suyo y solo con
  gobierno nómada.
- **Pruebas del banco**: `settle()` resuelve hasta 16 marcas seguidas (cada grupo oculto cuesta un pulso del resolutor «/f»); el
  banco añade `GuiLawGroup`, `GuiLaw` y `TitleItem` a los contextos. `test_laws_use_only_gui_functions` exige que cada función
  `Law*`/`GuiLaw*` figure en `window_my_realm.gui`, `shared/cooltip.gui`, la ventana de cambio de sucesión o `laws_l_spanish.yml`, y
  que no se use `Law.GetEnact*ForPlayer` (ningún `.gui` lo usa).
- **Tamaño**: la GUI de F2 pasa de 0,68 MB a 1,08 MB (la hoja generada, de 676 a 952 KB). F1 llegó a 1,9 MB.

## Riesgos de las ventanas sin hoja

`button_primary` hereda `shortcut = confirm` (Intro) en `shared/buttons.gui`, y las dos ventanas tienen un botón primario que cambia
cosas: `window_treasury_budget_change.gui` (`EnactBudget`, habilitado con `CanEnact`) y `window_succession_change_law.gui`
(`GetSelectedLaw.Enact`, habilitado con `GetSelectedLaw.CanEnact`). F2 no cede el foco ante ventanas sin lectura, así que con una de
ellas abierta una segunda pulsación de Intro llegaría también al botón nativo.

- **Presupuesto del tesoro**: se habilita sin elegir nada (puede estarlo al abrirse), así que la hoja **no abre la ventana**; la fila
  solo dice que aún no tiene lectura. Se abrirá cuando tenga hoja propia.
- **Cambio de ley de sucesión y provincial**: Intro la abre porque lo pide el plan; en ella el botón solo se habilita si hay otra ley
  seleccionada (hace falta el ratón), lo que no se ha podido comprobar. **Con esa ventana abierta, pulsar solo Escape.**

## Pendiente de la prueba del jugador

Ctrl+3 y las cuatro categorías; desplegar un grupo y recorrer sus niveles; Mayús+V de grupo y de nivel; Ctrl+Intro sobre un nivel
promulgable (¿aparece AACG1?, ¿se aplica tras aceptar?); Ctrl+Intro sobre vigente y no disponible; Intro sobre una ley de sucesión
(la ventana de cambio sin hoja y que Escape la cierre sin tocar F2); Ver elección y las elecciones por título; el gobierno nómada
(dominancia y kurultai), de mandala y de aventurero no se han podido simular con datos reales. `error.log` sin errores del mod y sin
`console.cpp:1245`.

## Sin lectura todavía

La ventana de cambio de ley de sucesión y provincial (`window_succession_change_law.gui`), la gestión del presupuesto del tesoro
(`treasury_budget_change`, que la hoja no abre) y la balanza de la diarquía. No hay hoja para ellas.
