# 0.9.0: el mod pasa a CK3 1.21.1 («Florin»)

Pedido del jugador (5 de diciembre de 2026): tras la actualización del juego, `dev_install.bat` se negaba a generar porque el generador exigía CK3 1.20.1.2. Esta entrega devuelve el mod a la 1.21.1 con lo esencial funcionando; las ventanas que el parche rehízo quedan portadas en parte o sin lectura, y se enumeran abajo.

## Cómo se portó

1. **Contrato de versión** (`tools/update_game_contract.py`, nuevo). `--list` enumera los archivos contratados que cambiaron (88 de los contratados); sin `--list` sustituye cada hash antiguo por el nuevo en `build_mod.py`, `new_game.py`, `province_navigation.py`, `probe_bookmark_collections.py` y `event_contract.json`, pone `GAME_VERSION = '1.21.1'` y rehace `geography_contract.json` con todos los archivos de sus carpetas (12 cambiados y 4 nuevos: `11_bounty_regions.txt`, `entrepot_regions.txt`, `01_patrician_and_merchant_families.txt`, `07_starting_merchant_families.txt`). Actualizar el contrato no porta nada: solo deja generar.
2. **Generación y comparación.** Se generó con la sesión de la 0.8.2 (`3c18d1cf…`) y se comparó con `git diff --no-index` contra el paquete instalado de la 0.8.2, de modo que las inserciones del mod se anulan y queda el cambio del juego. Se recontaron además las líneas `aac_` de cada archivo: solo bajan donde se retiró algo a propósito (construcción, instrucciones de la casa).
3. **Funciones del motor** (`tools/check_engine_api.py`, nuevo). Una función retirada no hace fallar la generación: queda muda en el juego y solo lo dice `error.log`. La herramienta busca cada nombre de función de la GUI generada como texto en `ck3.exe` (sobre la propia GUI de CK3 1.21.1 encuentra 5125 de 5138 nombres) y acepta las macros de `game/data_binding` y los `GetX('clave')` de cada base de datos, que no tienen texto propio. Resultado final: **0 funciones del mod ausentes**. Limitación: comprueba nombres, no a qué tipo pertenecen; el primer arranque lo demostró (abajo). Por eso compara también la **aridad**: si la GUI nativa llama a `Tipo.Función` siempre con argumentos y el mod sin ellos, o al revés, lo marca (sobre la instalación anterior marca los dos fallos de argumentos del primer arranque; sobre la generación corregida, ninguno).
4. **Primer arranque.** CK3 carga toda la GUI y la localización personalizable ya en el menú principal y anota en `error.log` cada función desconocida (`pdx_data_factory`) o enlace de script inválido (`jomini_eventtarget`): es la prueba definitiva tras un parche, antes de entrar en una partida.

## Errores del primer arranque

La instalación del 5 de diciembre arrancó y el menú publicó sus controles, pero `error.log` señaló cuatro expresiones del mod que CK3 1.21 rechaza al cargar (cada una deja muda toda la publicación que la contiene):

- `HoldingTypeItem.CanConstructBuilding` (14 veces): la posesión nueva se construye ahora como distrito, `CanConstructDistrict`. El nombre antiguo sigue existiendo en otro tipo, por eso `check_engine_api` no lo vio.
- `HoldingTypeItem.GetTooltip` y `HoldingView.GetHoldingUnderConstructionTooltip`: piden el personaje, `( GetPlayer.Self )`, como en la GUI nativa.
- `development_level` en el orden de los condados vecinos (`AAC_NB_c1`, 45 veces) y de las baronías de la sonda de acantonamiento: el desarrollo ya no existe; ordenan por `prosperity_level`, que el juego usa igual en sus propios `order_by`.

Corregidos en `holding_type_sheet`, `county_sheet`, `neighbors_sheet` y `station_probe`. El resto de `error.log` es del juego (`00_republic_projects.txt`).

## Segunda prueba del jugador: distritos y construcción

Prueba del 5 de diciembre de 2026 (sesión `8961bccb`, `error.log` limpio). En la vista de condado, Av Pág no pasaba de «Posesión seleccionada» y no había forma de construir: la 0.9.0 había retirado la categoría de edificios sin decirlo. Además, dos fallos de navegación:

- **Un elemento mudo tras «Terreno».** `GetHoldingStatuses` conserva en 1.21 los estados que la ventana ya no enseña (terreno, invierno…); la hoja recorría el modelo entero y uno sin variante no decía nada. Ahora lee solo los últimos del modelo, los que la ventana muestra (epidemias y leyendas, `holding_rare_statuses`: `DataModelSkipFirst` con el tamaño de `GetEpidemics` y `GetLegends`), y los modificadores temporales salen de `GetHoldingModifiers`.
- **Derecha hasta una baronía sin titular (Bangor) no decía nada.** El cambio de baronía ponía el cursor en el nombre de la posesión, oculto sin titular; ahora va a «sin titular» en ese caso.

**Distritos en la vista de condado** (`county_sheet.DISTRICTS`, nueva categoría tras «Posesión seleccionada»). El distrito de la posesión, las casillas fijas que tenga (recursos, puesto comercial, capital ducal, edificio especial, gran edificio, entrepot; cada una con la condición nativa de `holding_view_buildings_area`) y los distritos normales (`GetDistricts`, «Distrito N»). Cada casilla tiene un productor por estado (vacía y disponible, vacía sin poder construir con el motivo del juego, en cola, en construcción, en ruinas, construida con sus avisos de mejora o construcción posible); ninguna rama de una casilla vacía lee el distrito. Intro hace el clic nativo (`GUIDistrictItem.OnClick`) y Ctrl+Intro cancela una obra o la quita de la cola. Las casillas fijas llaman a sus acciones dentro de su datacontext, como las de edificio desde 0.5.2.

**Construcción** (`county_building_sheet`, AACCB1, de nuevo en el registro). La hoja late dentro de la subventana `district_view` (`county_view.root_block` la encuentra por `widgetid`) y la vista de condado le cede el foco. Cada estado de la subventana es una categoría y la hoja abre en la del estado actual y salta a la nueva cuando cambia:
- **Distrito**: nombre y casillas ocupadas, el edificio principal (el primero de `GetBuildingItems`), las demás casillas de edificio, reemplazar el distrito y cerrar. Intro sobre un edificio lo elige; sobre una casilla vacía abre los edificios posibles.
- **Edificio** (`GetTrack`): niveles, descripción, efectos, costes con desglose y Ctrl+Intro para construir, mejorar o poner en cola (`CanQueueNextBuilding`), cancelar, reemplazar y reconstruir un gran edificio (`RebuildGreatDistrict`).
- **Distritos posibles** y **Edificios posibles**: coste, tiempo y Ctrl+Intro para construir o poner en cola (`Queue`, el mismo para los dos botones nativos); los edificios bloqueados y «Volver al distrito».

Los botones nativos de esas acciones se ceden mientras la hoja tiene el foco; los de construir y mejorar toman su onclick de la plantilla `Main_Construction_Button`, que es la que queda protegida.

La subventana se crea con `holding_view` aunque esté oculta, y su ciclo corre al crearse (CLAUDE.md, 0.4.1): sin protección, el latido marcaría la hoja abierta al entrar en el condado y le robaría el foco a la ficha. Por eso `main_tab_sheet.beat` admite una condición (`DistrictSheet.beat_condition`, `IsBuildingTracksViewShown`) y todos los estados de la hoja la exigen. Si el juego vuelve a la vista del distrito después de `Queue`, la hoja salta de categoría y publica el distrito 0,2–0,4 s después de «Construcción iniciada»; la compañera lo decía con interrupción y cortaba la confirmación. Ahora un salto de categoría (`category`) de la misma hoja que llega menos de 1,5 s después de una confirmación (`nativekey`) se dice detrás (`character_sheet_model.follows_confirmation`; vale para todas las hojas). Comprobado con los mensajes decodificados de la prueba; que el juego cambie de vista tras `Queue` está sin confirmar.

Tipos sin comprobar: `GetRemainingConstructionTime`, `CalcNumOccupiedBuildSlots` y `EstimateTotalNumAvailableBuildSlots` se leen como texto y enteros; si no lo son, `error.log` lo dirá al arrancar. La posición en la cola (`GetLocalQueuePosition`) no se lee por la misma duda.

El parche 1.21.1.1 llegó durante esta corrección: solo cambia `ck3.exe` (contrato reescrito con `update_game_contract.py`).

## Qué cambió en el juego y qué se hizo

| Superficie | Cambio de CK3 1.21 | Estado en 0.9.0 |
|---|---|---|
| Menú principal | Los botones pierden sus teclas nativas: 1 Nueva partida, 2 Cargar, 3 Hospedar, 4 Unirse y 0 Configuración ya no hacen nada (el menú de pausa conserva las suyas); la suscripción solo se muestra activa (`IsSteamSubscriptionActive`, «Suscripción activa») | Portado: el mod no dependía de esas teclas, Intro sobre cada opción sigue funcionando |
| Vestíbulo y reglas | Nuevo botón del diseñador, tipos de domicilio (finca, mansión japonesa, compañía), las reglas mínimas pasan a `hbox`; dos escenarios nuevos de mercaderes (1066 y 1178: 22 escenarios, 113 personajes) | Sin cambios necesarios; el mod no lee ese botón |
| Geografía (G en el vestíbulo) | 78 regiones nuevas, casi todas de mecánicas (recompensas, recursos especiales, ruinas, partidos, Hansa, entrepots); las innovaciones nuevas declaran como subregiones a Asia, la Estepa, Asia Menor y el Tíbet | Excluidas con la política de siempre (`geography_inventory`: prefijos, sufijo `_bounty_region`, `MECHANICAL_REGIONS` y dos claves `world_` sin localizar); la raíz vuelve a ser la de 1.20 (21 regiones, mismo orden, 73 visibles) |
| Eventos | Iconos de motivo nuevos (propósitos, edificios de domicilio), decoración de intrigas comerciales, retiro como jefe de casa en la sucesión | Sin cambios necesarios; el mod no lee los iconos de motivo |
| Ficha (F1) | Reestructurada: comerciantes, puestos comerciales, tamaño de compañía, arrendatario teocrático | Generada y auditada sin fallos; las filas nuevas no se leen todavía |
| Mi señorío (F2) | El desarrollo desaparece: entra la **prosperidad**; el dominio se agrupa por **mercados** | Portado: los grupos son los mercados («Mercado X. Condados con mercado: N, desplegados»), Intro pliega; cada condado lee prosperidad, control y opinión popular, con su detalle en Mayús+V; las posesiones dicen su tamaño |
| Vista de condado | Desarrollo → prosperidad, opinión popular con niveles; invierno, terreno y regimiento acantonado dejan de ser estados de la lista y pasan a ser datos propios; aparecen los caminos; los edificios pasan a **distritos** con cola de construcción | Portado: opinión, control y prosperidad en el orden de la ventana; invierno, terreno y acantonamiento tras el nombre de la posesión (el acantonamiento solo se crea con regimiento); modificadores de la posesión (`GetHoldingModifiers`); categoría **Distritos** tras «Posesión seleccionada» (abajo). **Sin caminos** |
| Construcción | `holding_tracks_view` queda vacía; la construcción es la subventana `district_view` (instancia de `window_county_sub_window` dentro de `holding_view`), con cuatro estados y cola de obras | Portada (abajo); **sin probar en el juego** |
| Tipo de posesión nueva | Se construye como distrito (`CanConstructDistrict`), el tooltip pide el personaje | Portado tras el primer arranque |
| Corte (ahora F6) | La lista de puestos mezcla corte y consejo (`GetCourtOrCouncilPositionItems`) | Portado: se leen los puestos de corte; el puesto de consejo del cónyuge que aparece en la lista no se lee, y por eso los puestos **ya no dicen «1 de N»** (contarían el oculto). Leerlo exige recorrer `GetCouncillor('councillor_spouse')`, que puede ser nulo: queda para cuando pueda probarse en el juego |
| Casa dinástica | Desaparece el texto de instrucciones de las acciones de unidad | Fila de instrucciones retirada |
| Menú de interacciones | El juego corrige su `AreMoreInteractionsVisisble` | Portado |
| Tipo de hombres de armas | `GetCreateWarning` → `GetCostTooltip` | Portado |
| Barra lateral y señorío | `IsConstructionInProgress` → `IsHoldingConstructionInProgress` | Portado |
| Título | Botón de crear título de república deshabilitado de forma fija (`enabled = no`) | El motor de hojas lo reconoce |
| Domicilio, libro mayor, caballeros, inventario | Cambios grandes en sus ventanas | Generadas y auditadas sin fallos; **sin revisar a fondo ni probar** |
| Comercio (F5, nueva) | Ventana nueva | **Sin lectura** |
| Cola de construcción (coma, nueva) | Panel nuevo del HUD | **Sin lectura** |

## Teclas que el parche dio a modos de mapa

1.21 añade modos de mapa con teclas que el mod ya usaba. Ctrl+Mayús+S (tamaño de asentamiento) coincidía con acantonar en la ventana del regimiento, y Ctrl+Mayús+T (producción de bienes) con abrir la lección del tutorial: las dos cosas habrían pasado a la vez, y el cambio de mapa no se anuncia. Los dos modos de mapa ceden (`event_accessibility.CEDED_SHORTCUTS`, con `enabled`): el primero con la ventana del regimiento abierta, el segundo con un tutorial visible. Los demás atajos nativos nuevos no coinciden con teclas del mod (comprobado cruzando los receptores de la generación con `shortcuts.shortcuts`).

## Teclas F

Las hojas siguen a la ventana nativa que se abre, no a la tecla, así que siguen funcionando con las teclas nuevas del juego:

- F1 personaje, F2 Mi señorío, F3 ejército, F4 consejo (sin cambios).
- **F5 abre Comercio**, una ventana nueva sin lectura.
- **Corte pasa a F6, Intriga a F7, Facciones a F8 y Decisiones a F9.**
- **Actividades se queda sin tecla**: el juego solo la abre con su botón del HUD (Alt+A abre la actividad en curso, no la lista). Desde 0.9.1 el mod le da Mayús+F9.

## Pruebas

Módulos afectados ajustados: versión (`0.9.0-experimental`, `game_version` 1.21.1), suscripción y teclas del menú, Mi señorío (mercados, prosperidad, opinión popular, tamaño), vista de condado (orden de los datos, invierno y terreno), corte, menú de interacciones, tipo de hombres de armas, registro de hojas, geografía (778 regiones, 705 excluidas) y escenarios (22). Las pruebas de la hoja de construcción y de las casillas de edificio se saltan con un motivo (`test_county_building_sheet.PENDING`); las del tipo de posesión siguen activas. `test_realm_sheet` lee ahora `window_change_law.gui` (1.21 retira `window_succession_change_law.gui`). Los consejos del tutorial (`reactive_advice.KEYS`) siguen la lista de 1.21: seis nuevos (edificios, cola de construcción, mercaderes, compañía, patrocinio, república) y uno retirado (planificar viajes). Cambian por el juego las cifras de `test_description_icons` (22 escenarios) y `test_survey_window` (línea de la ventana militar). `test_notifications` no se había actualizado cuando el resumen de batalla volvió al registro en 0.7.13: corregida la expectativa. Resultado: todos los módulos de prueba pasan (1116 pruebas en dos tandas, 7 saltadas a propósito); no se ha ejecutado `tests/test-dev-install.ps1`. Las cuatro pruebas de `test_house_sheet` fallaban desde la 0.8.2 (los iconos de estado de la cabecera de la casa no estaban simulados): corregido el simulacro, no el mod.

## Pendiente

- Prueba en el juego de los distritos y la construcción; la cola de construcción del HUD (coma) y los caminos de la vista de condado.
- El puesto de consejo del cónyuge en la Corte, y con él «1 de N» en los puestos.
- Comercio (F5) y la cola de construcción.
- ~~Una tecla para Actividades~~: hecho en 0.9.1, Mayús+F9 en el botón nativo del HUD ([tecla-actividades-0.9.1.md](tecla-actividades-0.9.1.md)).
- Revisar a fondo domicilio, libro mayor, caballeros, inventario y las filas nuevas de F1.
- Prueba en el juego: grupos de escenarios, Mi señorío y vista de condado en una partida, y `error.log` sin funciones desconocidas tras la reinstalación.

## Tercera prueba (run f3092a33, 5 de diciembre de 2026)

**Cierre del juego (03:31:53).** debug.log y reader.jsonl se cortan en el mismo segundo, sin `game_disconnected`, sin volcado en `crashes/` ni error de aplicación de Windows. A las 03:31:54 la app de Claude cerró su conexión (`C:\ProgramData\Claude\Logs\cowork-service.log`) y a las 03:31:55 Windows reinstaló el paquete (18.19841.1.0 → 18.35363.2.0). CK3 se había lanzado con `Start-Process start.bat` desde la terminal de Claude, cuyo shell está en un job object: el juego y la compañera murieron con la app. Un proceso creado con `Win32_Process.Create` (WMI) queda fuera del job (padre WmiPrvSE).

**Confirmado en los registros:** Distritos de la vista de condado, la hoja de construcción (niveles, efectos, costes, desglose, distritos posibles, «Obra en cola»), la propuesta de tutor desde Pistas con su notificación, los filtros de Concertar matrimonio («11 de 46 personas») y F1.

**Corregido:**

- `county_building_sheet`: `cancel` exige `GUITrackItem.IsConstructing` (en la ventana, `abort_button` está dentro de `vbox visible = "[GUITrackItem.IsConstructing]"`); salía en Lonja II y Templo II sin obra, con «Ctrl+Intro: cancelar». `blocked` exige `SELECTED_COSTS_SHOWN`, el contenedor donde vive `cant_construct`; con el edificio actual elegido decía dos veces «Ya se ha construido Templo II».
- `neighbors_sheet.CEDE`: el Escape nativo de F1 cede mientras una hoja de la capa de diálogos tiene el foco, como ya hacía Retroceso (`OVER_F1`, 0.4.3). Al activar la pista del obispo el juego abrió su ficha y «Comenzar conjura»; el Escape cerró la ficha (sonda `L1`→`L0`) y la interacción siguió abierta (`I1` de 03:27:55 a 03:28:53) mientras la compañera leía Pistas; la pista del tutor dijo «Activada» dos veces sin abrir nada.
- Compañera (`LoadWatch.expired`): a los 15 s sin la marca `Setting idler 'Load Save'` tras «Continuando partida» dice «La partida no ha empezado a cargar. Pulsa Intro en Continuar otra vez» (registro `game_load_missing`); si la carga llega después, «Cargando partida». El Intro de las 03:07:52, un segundo después de traer CK3 al frente, no llegó al juego.

**Sin corregir:**

- «Obra en cola» se decide antes del efecto y la hoja no lee la cola: sonó tres veces (03:22:19, 03:23:10, 03:23:11) en Carraig Fhearghais, ciudad que no es del jugador, y la hoja seguía ofreciendo «Poner en cola».
- La primera apertura de la construcción (distrito de pesca, 03:16:31) no publicó la revisión 2; las siguientes sí.
- En Distritos posibles, la primera pasada omitió «(no puedes pagarlo)» en las filas 1 a 5 (8 de oro, coste 50); al volver sí lo dijo.
- Intro sobre «Posesión seleccionada» no hace nada ni lo dice.
- La fila «Fe… Alianza posible» de Concertar matrimonio tarda unos 3 s (la línea AACH1 sale tarde: el retraso está en el juego).
- 19 iconos de 1.21 sin traducir en la compañera (impuestos, recursos, cargos); el texto se lee bien.
- 03:18:39–42: una ventana central sin identificar (sonda `C1`) sin tecla registrada; la hoja cedió y Escape la cerró.

