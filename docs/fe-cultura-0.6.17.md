# Vistas de fe (rito) y cultura — 0.6.17

Pedido del jugador (28 de octubre de 2026): «Hay que trabajar en las vistas de rito y cultura. Al presionar Intro sobre fe y cultura, se debe mostrar su vista». En F1 las filas
«Fe» y «Cultura» (categoría «Habilidades, fe y cultura») solo leían su detalle con Mayús+V y Intro no hacía nada; las ventanas del juego (`faith_window`, `culture_window`) no tenían
lectura. Ahora Intro las abre (el clic nativo de sus botones) y cada una tiene hoja propia en la capa de diálogos.

Estado: **primera prueba del jugador revisada y corregida (ver más abajo); la versión corregida está implementada y comprobada técnicamente, sin segunda prueba**. `tests/test_faith_culture_sheets.py` (14 pruebas, con la adaptación y la auditoría de atajos de las dos
ventanas reales y la comprobación de que cada función de datos figura en la GUI o la localización del juego), `test_sheet_engine` (orden del registro), `test_character_sheet`,
`test_main_tab_sheets`, `test_suggestions_panel`, `test_title_sheet`, `test_county_sheet`, `test_house_sheet`, `test_diarchy_sheet` y las tres pruebas de versión con generación
completa. Sin suite completa.

## Cómo se abren

* **F1**: Intro sobre «Fe: insular. Intro para abrir» → `OpenGameViewData('faith', Rite.Self)` con `Rite` = `Character.GetRite`; sobre «Cultura: irlandesa. Intro para abrir» →
  `OpenGameViewData('culture_window', Culture.GetID)` con `Culture` = `Character.GetCulture`. Son las expresiones exactas de `window_character.gui` (líneas 1379 y 1404): la lección de
  0.6.12 es no inventar variantes (`Culture.Self` del ledger, por ejemplo). Mayús+V sigue dando el detalle de antes.
* Cualquier otra vía (vista de condado, ledger, la lista de aliados, el título de un vasallo) abre la misma ventana y la hoja toma el foco con ella: su apertura son los `_show`/`_hide`
  de la raíz (`main_tab_sheet.adapt_dialog`), como casa y dinastía.
* Las dos ventanas son de barra lateral izquierda (`Window_Size_Sidebar`): **probablemente sustituyen a F1** al abrirse, como Ver guerra. Escape las cierra (nativo) y vuelve a
  Campaña. La fe tiene además un botón «Volver» con el historial de vistas.
* Registro (`campaign_sheets.py`): `culture` (`AACCU1`, `aac_cu_`) y `faith` (`AACFH1`, `aac_fh_`), capa `dialog`, `side='any'`, sin clases de ventana ni `gui_mode` declarados (la
  sonda AACZ1 lo dirá). Van tras `title` y `diarchy`: desde las órdenes sagradas se abre la vista de un título y esa hoja debe ganar el foco.

## Revisión de la primera prueba (sesión 62594729, 28 de octubre, cinco capturas)

`error.log` sin errores del mod ni `console.cpp:1245` (solo los de la escena de corte al cargar); `reader.jsonl` con ambas hojas leyendo desde el primer Intro y Escape de vuelta a
Campaña. Lo corregido por fidelidad a las capturas, a los textos del juego y a la ventana:

* **Orden de la cultura** (captura): título y relación, etos, «Pilares culturales» (herencia, idioma, marcialidad, estética: por filas, como la rejilla), «Tradiciones 5/6», las
  tradiciones, los botones («Formar cultura híbrida», «Crear tradición», «Divergir cultura») y **al final el líder cultural**, que ahora se llama «Líder cultural» y trae en la propia
  línea lo que dice la ventana («Tiene el mayor número de condados irlandeses en su señorío (4). Tienes 1 condados irlandeses en tu señorío»). Antes iba segundo y se llamaba «Cabeza de cultura».
* **Pestañas de la cultura**: dos categorías con las etiquetas del juego, «Tradiciones y pilares» e «Innovaciones (Alta Edad Media)». La lista de eras va justo bajo el título, como
  en la ventana, y las innovaciones de la era seleccionada siguen a la predicción en la misma categoría (antes eran una categoría aparte); el líder se repite al final.
* **Fe — Lugares sagrados** (captura): cabecera «Lugares sagrados de la fe católica en manos de los X» o «Los X no controlan lugares sagrados…», cada lugar con «Lugar sagrado
  eminente», «En posesión del rito romano» (o «Advertencia») e Intro «ver el lugar sagrado» (la ventana del lugar no tiene hoja); los de otros ritos y otras fes bajo su cabecera.
  Antes se leía «Controlado por Catolicismo» (`GetControlDesc` no es lo que muestra la ventana) y «De otro rito de la fe».
* **Fe — cabecera** (captura): «Insularismo. Rito separado. Tu rito», «Fe católica» y el fervor; después la divergencia, los ritos y aspirantes, el cumplimiento espiritual y «Volver»
  (que antes se oía lo primero). Familia, organizada o sin reformar y practicantes pasan al Mayús+V de la fe. La pestaña de órdenes se llama «Órdenes militares», como en el juego.
* **Fe — orden de Creencias**: preceptos centrales, **pecados y virtudes (pecados a la izquierda, primero)** y doctrinas, que es el de la GUI (antes doctrinas iban antes).
* **Divergencia de rito**: era una fracción (37 de un umbral de 65 se leía «0%»); ahora se multiplica por 100.
* Las categorías de doctrinas ya no repiten su título en Mayús+V.

## Segunda prueba (sesión 070f2ae7)

`error.log` y `debug.log` sin errores del mod ni `console.cpp:1245`. Confirmado: cabecera «Insularismo. Rito separado. Tu rito», fe y fervor, divergencia 37%, lugares sagrados con sus tres
cabeceras y «En posesión del …», pecados antes que virtudes, doctrinas plegables, cultura en el orden de la ventana con el líder al final y sus dos líneas de información, eras con Intro,
grupos de innovaciones plegables y la nota «Los irlandeses aún no han alcanzado esta era». **Fallo**: **Órdenes militares quedaba muda** (Re Pág desde Lugares sagrados no publicaba nada ni
daba error): los elementos de `FaithWindow.GetHolyOrders` son `HiredTroopItem` y la orden está en `GetHolyOrder` (la tarjeta de `window_military.gui`); la hoja leía `HolyOrder.*` sin
ese contexto. Corregido (contexto `HiredTroopItem.GetHolyOrder`; cada orden dice tipo, rito, divergencia y posesiones, e Intro abre la vista de su título), **sin probar en el juego**. Una
categoría muda sin error en el registro suele ser un contexto de fila equivocado: comprobar siempre el tipo del elemento del modelo en la GUI.

## Tercera prueba (sesión caeb0a61)

Sin errores del mod. **Órdenes militares funciona** («Caballeros del Tau, orden militar, rito Rito romano, 2 posesiones»; Intro abre la vista de su título y «Volver» regresa a la fe).
**Aceptación cultural confirmada** con la cultura noruega: el juego muestra «Aceptación: 15%» y la hoja leyó 15%, así que la escala es de 0 a 100 y `percent()` de la cultura es correcto
(la etiqueta pasa de «Aceptación cultural» a «Aceptación», como la ventana, y Mayús+V abre con «Aceptación cultural: 15%. Aceptación mutua entre la X y la Y»). La cultura ajena lee «Cultura
noruega. Cultura extranjera. Divergida de la nórdica en 1000», el líder y «Solo el líder cultural pude cambiar la fascinación».

## Cultura (`tools/culture_sheet.py`)

Dos categorías (Re Pág/Av Pág) como las dos pestañas nativas (Ctrl+1 y Ctrl+2 siguen siendo nativas y **no se sincronizan** con la hoja: cambian la pantalla en silencio).

| Categoría | Filas | Mayús+V | Intro |
|---|---|---|---|
| **Tradiciones y pilares** | «Cultura irlandesa. Tu cultura», «Volver» (si hay historial), aceptación (si no es la tuya), «Etos», «Pilares culturales», Herencia, Idioma, Marcialidad, Estética, «Tradiciones: 5/6», cada tradición, notas y botones de hibridar, «Crear tradición» y «Divergir cultura», y «Líder cultural» | personajes, condados y gobernantes; cambio, base y registro de la aceptación; efecto y descripción del pilar o la tradición; la estética; bloqueos de cada botón | Ficha del líder (cierra la ventana); los botones abren su ventana (sin hoja aún) y cierran esta |
| **Innovaciones (era actual)** | «Innovaciones de la cultura X por era», la **lista de eras** («Tribal, alcanzada, 14 de 24 innovaciones. Seleccionada»), fascinación y difusión actuales, la próxima prevista, la nota de la era seleccionada, sus grupos plegables («Militar (14 innovaciones)») con cada innovación (estado, progreso, origen de la difusión) y el líder cultural | descripción, efectos y bono de progreso de la innovación; de la era: descripción, efectos y por qué no avanza | Selecciona la era; pliega el grupo; **Ctrl+Intro elige la fascinación** (solo el líder cultural; dice el motivo) |

## Fe (`tools/faith_sheet.py`)

La ventana muestra **un rito** (`FaithWindow.GetSelectedRite`) dentro de su fe. Siete categorías en el orden de la ventana:

| Categoría | Filas | Mayús+V | Intro |
|---|---|---|---|
| **Rito** | «Insularismo. Rito separado. Rito herético. Tu rito», «Fe católica», «Fervor: 54 %, en descenso», «Divergencia de rito: 37%» (rito separado), ritos separados, aspirantes, cómo se consideran los ritos o tu cumplimiento espiritual, «Volver» | descripción del rito; familia, organizada y practicantes; cambio y registro del fervor; umbral de herejía | Volver |
| **Cabezas y aspirantes** | Cabeza de la fe (o «Sin cabeza de la fe» / «vacante»), cabeza del rito y cada aspirante | relación | Ficha (cierra la ventana) |
| **Preceptos centrales** | Cada precepto | efectos y descripción | — |
| **Pecados y virtudes** | «Pecado: Lujurioso», después «Virtud: Casto» | descripción del rasgo | — |
| **Doctrinas** | Categorías plegables y «Grupo: doctrina» | efectos, descripción y divergencia | Pliega la categoría |
| **Lugares sagrados** | Cabeceras y lugares como la pestaña | efectos del lugar | Abre la ventana del lugar |
| **Órdenes militares** | Nombre, tipo y posesiones | rito de la orden | — |

## Sin lectura todavía (siguiente fase)

* Fe: comparar fes (Alt+D; subventanas de religión, rito y precepto), santos, reformar o crear un rito, modificar rito, convertirse y buscar un fiel; las posesiones y el líder de cada
  orden sagrada y abrir su título; ir al lugar sagrado en el mapa. Alt+D y Alt+F (compactar) quedan nativos.
* Cultura: reformar, añadir o sustituir una tradición, hibridar y divergir (ventanas propias); adoptar el idioma de la corte; el modo de reforma.

## Lecciones aplicadas

* Los nulos (`Culture.GetCultureHead`, `GetFascination`, `GetSpread`, la predicción, `GetReformation`; `Faith.GetReligiousHead`, `Rite.GetHeadOfRite`) se leen en contextos `lazy` que solo
  existen con su condición. Nada se resuelve con `Select_CString` sobre un nulo.
* Fervor, aceptación y divergencia son CFixedPoint: se pasan por `whole`/`decimal` y un formato de dos decimales propio, no por `IntToString` (lección de 0.6.8).
* El volcado de tipos (`runtime/api-1.20.0.3-research`) **no es la versión instalada**: `HasBonusProgress` figura en él y la GUI no lo usa. La prueba
  `test_uses_only_gui_functions` exige que cada función aparezca en los `.gui` o la localización del juego; sustituí `HasBonusProgress` por `StringIsEmpty(GetBonusProgressDescription)`.
* Las claves de localización con contexto (aceptación, siguiente difusión, estado de rito) se montan con sus getters; solo se usa `Localize` en las que no llevan contexto.
* No hace falta tocar `event_contract.json` ni el instalador: `window_culture.gui` y `window_faith.gui` ya son salidas de la capa de eventos (ya están en el inventario).
* GUI generada: cultura 0,35 MB y fe 0,41 MB de widgets (F1 llegó a 1,9 MB y F2 a 1,95 MB).

## Por comprobar con el jugador

1. Que Intro sobre «Fe» y «Cultura» abre la ventana y la hoja la lee desde el principio, y que Escape devuelve a Campaña (o a F1).
2. Si la ventana sustituye a F1 y el foco vuelve bien; clases de ventana y modo en AACZ1.
3. La lectura de los tres grupos de la fe (preceptos, doctrinas y lugares sagrados), la lista de eras y Ctrl+Intro de la fascinación en una cultura propia.
4. `error.log` limpio y sin `console.cpp:1245`.
5. **Escala de los porcentajes**: la aceptación cultural se lee sin multiplicar por 100 (el juego la compara con 100 en `window_county_view.gui`); la divergencia de rito
   (`CalcDivergencePercent`, formato `|%0`) se supone igual. Si se oye «0 %» o «5000 %», ajustar `percent()` en `culture_sheet.py` y `faith_sheet.py`.
6. Los modelos de **Lugares sagrados** y **Órdenes sagradas** viven en pestañas nativas con `visible_at_creation = no`: comprobar que se leen sin haber abierto antes
   esas pestañas con Ctrl+2/3 (si salen vacíos, abrirlas desde la hoja o declarar la pestaña).
7. Cultura: que el nombre de la categoría («Cultura») y el del rito («Rito») no repiten el nombre, y que «Fe católica» se oye con el adjetivo y no con el sustantivo («Catolicismo»).
