# Vista de un título (0.6.7)

Archivos: `tools/title_sheet.py`, `tools/county_sheet.py`, `tools/campaign_sheets.py`, `tests/test_title_sheet.py`. Pedido del jugador (23 de octubre de 2026): poder abrir los títulos de iure de la vista de condado (ducado de Munster, reino de Irlanda, imperio…) y que la vista que se abre sea accesible.

## Hallazgo
- Los escudos de la jerarquía de iure de la vista de condado son `coa_title_tiny_crown`, que heredan `DefaultOnCoatOfArmsClick(Title.GetID)` (abre `title_view_window`) y el tooltip `LandedTitleTooltip`. La hoja de condado solo los leía: sin acción.
- `title_view_window` (`window_title.gui`, 2899 líneas) no tenía hoja: F1 y la barra lateral la abrían con un aviso («su ventana aún no tiene lectura»).

## Cambios
- **Vista de condado**: Intro sobre una fila «De iure: …» abre la vista de ese título (`JURE_OPEN`); el texto lo dice.
- **Hoja del título** (protocolo `AACTI1`, prefijo `aac_ti_`, foco `title`, capa `dialog`: va encima de F1 y de la vista de condado, justo tras la elección de título). Identidad `TitleViewWindow.GetTitle.GetKey`: el clic en un título cambia el de la misma ventana sin `_hide`/`_show` y la hoja relee (probado).
  - **Resumen**: nombre (y si está fijado), titular con su relación (Intro: ficha), arrendatario, «Es tu título» o tu reclamación, de quién es parte de iure (Intro: abrir ese título), capital de iure (Intro: abrirla) y la posesión (Intro: ir a ella).
  - **Vasallos**: descripción, títulos de iure por debajo agrupados por dueño (lista de dos niveles; Intro sobre uno lo abre) y los vasallos que juran al título (Intro: ficha).
  - **Sucesión**: la regla, la elección (Intro: ventana de elección, que tiene hoja) y la línea de sucesión (Intro: ficha).
  - **Acciones**: personalizar, fijar a la barra lateral, reclamantes (su lista tiene hoja desde 0.6.8), historia, volver, buscar vasallo, leyes (Intro; salvo reclamantes, abren ventanas sin hoja); y con **Ctrl+Intro** y la confirmación del juego: quitar leyes, hacer primario, destruir, usurpar y crear el título (con los requisitos de iure, oro o piedad y títulos del rango, cumplidos o no). La decisión de los nómadas abre el detalle de decisión.
- El Intro nativo de «Crear título» y de la decisión de los nómadas (`button_primary`) se cede a la hoja (`ceded`).
- F1 (`OPEN_TITLE`, `realm_name`) deja de decir «su ventana aún no tiene lectura»: la hoja se anuncia sola.

## Sin lectura todavía
- Regiones eclesiásticas, órdenes sagradas y compañías mercenarias: la hoja lo dice al abrirlas y no lee sus partes.
- Sucesión por nombramiento (`ShowAppointment`) y las comprobaciones de fe de los imperios (`empire_faith_gate_*`).
- Ventanas que abre sin hoja propia: historia del título, leyes, buscar vasallo y personalizar título (la hoja solo abre y los avisos nativos las cubren).
- Tooltip de los títulos de iure (`LandedTitleTooltip`): se lee `GetCOADefaultTooltip` con Mayús+V.

## Riesgos sin probar en el juego
- Clase de ventana y modo de la interfaz de `title_view_window` sin comprobar (se declaran todas las clases, sin `gui_mode`): si el modo cambia, la sonda AACZ1 lo dirá.
- Cesión de ventana nativa: con foco `native` sobre ella (p. ej. F1 sin hoja), la ventana se ve sin foco hasta que la hoja lo toma.
- `GetTypeOfLanded` y `GetHolding` de un título sin posesión (barony vacía): se leen solo con titular y tierras.
