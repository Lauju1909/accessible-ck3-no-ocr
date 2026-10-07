# Ficha de personaje en campaña (F1) — 0.2.9

Estado: **implementado y comprobado técnicamente; pendiente de prueba física
con lector.** No se ha instalado ni arrancado CK3 en esta entrega.

## Primera instalación: la compañera no arrancó (run 57452cd1)

El jugador instaló 0.2.9 y el mod no habló nada. `reader.stderr.txt`:
`ModuleNotFoundError: No module named 'character_sheet_model'`. El
instalador copia la compañera desde una lista fija (`tools/dev-common.ps1`) y
el módulo nuevo no estaba en ella; `reader.jsonl` quedó vacío. El juego solo
llegó al menú (4 AAC1, 9 AACD1, sin `console.cpp:1245`; `error.log` solo tiene
el `FRONTEND_CONTINUE_TT` nativo ya conocido). La ficha no llegó a probarse.

Corrección: `character_sheet_model.py` entra en el inventario como en 0.2.6
(provincias), con migración desde el inventario de 0.2.8. Nueva prueba:
`test_installer_ships_every_companion_module` recorre los imports de `main.py`
y exige que cada módulo de la compañera esté en el inventario; falla con el
inventario anterior. 25 pruebas de instalación aprobadas.

## Segunda prueba: F1 no anunció nada (run 0e2b8be8)

La compañera arrancó: menú, «Continuando partida», «Campaña», dos Alt+X y
Mayús+Z hablaron. `debug.log` registra la apertura nativa dos veces
(`character_window.cpp:1040: Open character 'Haraldr Yngling…'`, 18:02:30 y
18:02:59), pero ningún AACF1 ni `console.cpp:1245`. Re Pág/Av Pág y las
flechas posteriores no produjeron nada: el foco nunca pasó a `character`.

Causa: la toma de foco era un widget dentro de `character_window` con
`visible` = foco Campaña. Con la ventana cerrada ya era «visible», así que al
abrirla con F1 su `_show` no se disparó. Los `Localize` evaluados al crear la
ventana oculta (18:02:17) dejaron cinco errores `pdx_data_localize.cpp:161`
(CV_TAB_COURT, DISCIPLE_LABEL…), sin efecto.

Corrección: el `_show`/`_hide` nativos marcan `aac_cs_open` y el HUD, que late
siempre, toma el foco (deja `aac_cs_char` vacío para que el observador de la
ventana, que pasa a visible y arranca con su `_show`, fije pestaña, cursor y
aviso). Si el observador no late dos pulsos, el foco vuelve a Campaña y no se
retoma hasta reabrir la ficha (`aac_cs_blocked`); el menú de pausa no cuenta
como fallo. La compañera vigila la marca nativa de apertura: si en 3 s no
llega AACF1, registra `character_sheet_unconfirmed` y dice «La ficha de
personaje no respondió».

## Tercera prueba: funciona, con cuatro fallos (run 7ee7ae27)

Confirmado por el jugador con lector: F1 anuncia «Ficha de personaje.
Identidad. Rey Haraldr IV «Hardrada» de Noruega»; Arriba/Abajo y Re/Av Pág
recorren Identidad, Rasgos (9), Habilidades, Personas clave, Señorío y
recursos («Legitimidad: nivel 3 de 5»), Títulos (6), Derechos y la pestaña
Familia; Ctrl+2/3/4 anuncian Relación, Cortesanos y Súbditos con sus filas
completas (17 cortesanos, 11 súbditos); Escape vuelve a «Campaña». Los bordes
repiten el elemento. 98 AACF1 aceptados; los 97 `character_sheet_stale_rejected`
son el reenvío previsto del emisor. Sin `console.cpp:1245`.

Fallos y correcciones:

1. Salud y Diplomacia: «No se pudo leer» (16 errores AACF1). Traen códigos de
   formato no catalogados (`Z`, `I`, `attacker_color`,
   `zero_value`, `indent_newline:6`…). La compañera retira ahora
   cualquier código de formato de la ficha, conservando el texto. Los 211
   mensajes reales de la sesión se decodifican sin errores.
2. «Hijos ()», «Hermanos ()»: la cuenta de `CV_*_HEADING` se evalúa sin su
   modelo dentro de `Localize`. Hijos, Hermanos, Concubinato y Discípulos usan
   ahora una cabecera propia con `GetDataModelSize`.
3. Cortesanos sin nombre («Pestaña 17»): `CV_TAB_COURT` usa
   `Character.Custom('GetCourtierPlural')`, que `Localize` pierde; se llama
   directamente y la compañera pone la inicial en mayúscula.
4. Menor, sin corregir: «Reino de Noruega. Señorío.» pierde el adjetivo
   «feudal» (la localización personalizable lo evalúa sin el personaje). El
   gobierno sigue en el elemento siguiente («Gobierno: Feudal»).

No se probaron Intro, Retroceso, Mayús+V ni Alt+V.

## Cuarta prueba: Intro, Retroceso y Mayús+V (run d3e9cc6f)

Confirmado por el jugador: Intro abre la ficha de la cónyuge, del heredero, de
un progenitor y de un abuelo; Retroceso vuelve a la de Haraldr y, sin
historial, dice «No hay ninguna ficha anterior»; Mayús+V lee rasgos
(Codicioso, Táctico hábil, Varego, Berserker…), el desglose de habilidades,
proeza, temor, oro y límite de dominio. 224 AACF1, sin `console.cpp:1245`.

Fallos y cambios:

1. 20 errores AACF1 por iconos no catalogados al pulsar Mayús+V
   (`piety_icon_christian`, `piety_level_1_icon_christian`,
   `prestige_level_1_icon`, `control_icon`, `supply_icon`, `soldier_icon`,
   `knight_icon`, `pressed_claim`). La ficha tiene su propio diccionario con
   patrones por fe y nivel y nombres de los conceptos nativos («Nivel de
   devoción», «Nivel de fama», «Derecho reivindicado»). Un icono desconocido
   se omite (los de tropas llevan su nombre al lado) y se registra como
   `character_sheet_unknown_icons`. Los 432 mensajes reales se decodifican sin
   errores; solo quedan desconocidos huscarles, vigmen y bóndi.
2. Petición del jugador: sin «Ficha de personaje. Identidad.» al abrir; el
   primer elemento es nombre y edad («Rey Haraldr IV «Hardrada» de Noruega.
   51 años.»), con «(muerto)»/«(muerta)» si falleció; Mayús+V da las fechas de
   nacimiento y muerte. El elemento Edad desaparece. Personas clave y filas
   también marcan «(muerto)».
3. Mayús+V sobre personas (Personas clave, Familia, Relación) lee ahora la
   relación detallada contigo; antes decía «Sin información adicional».
4. Observado, sin corregir: la primera apertura de la ficha de la cónyuge tardó
   15 s en el juego (22:12:58 → 22:13:13 en debug.log, solo carga de mallas de
   retrato entre medias); el vigilante avisó «La ficha de personaje no
   respondió». Dos Retroceso tras reabrir con F1 no produjeron ningún cambio
   de ficha ni anuncio; causa pendiente.
5. Siguen sin detalle: fe, cultura, señorío, gobierno, legitimidad y títulos.

## Quinta prueba: Earl Murchad, sin errores de lectura (run 8ab339ae)

Partida nueva desde el lobby (Earl Murchad de Dubhlinn). 287 AACF1, ningún
error de decodificación ni `console.cpp:1245`. «(muerto)/(muerta)», las
cabeceras «Hijos (3)»/«Hermanos (1)», «Cónyuges secundarios. Ninguno. Huecos
libres: 3» y los tooltips con iconos de fe y nivel se leyeron bien. Solo
iconos de tropa desconocidos (`bowmen_icon`, `skirmishers_icon`), omitidos
con su nombre al lado.

Peticiones y correcciones:

1. «Proeza» y «Destreza» convivían: la etiqueta era del mod y el desglose
   nativo dice «Destreza». La ficha usa «Destreza».
2. La relación detallada (Mayús+V sobre personas) llega una por línea; se lee
   separada por comas: «heredero jugable, hijo, Administrador, Caballero.».
3. Retrasos de 1–2 s al recorrer Habilidades: dos Mayús+V leyeron el valor y
   no el detalle porque las flechas aún en cola del juego llegaron después
   (debug.log: rev 60 → 61 con detalle 0). El observador evaluaba ~49 KB de
   expresiones 20 veces por segundo; ahora el pulso ocupa 3,3 KB y solo
   decide; el cálculo de categorías corre en un hijo `aac_cs_work` que se
   muestra cuando cambia el personaje o la pestaña o el cursor está en una
   categoría vacía, y en Re/Av Pág. Pendiente comprobar si desaparecen los
   retrasos.
4. Sin explicar: dos Retroceso con historial (15:10:14, 15:14:04) no cambiaron
   de ficha ni dejaron nada en debug.log; el segundo, seguido de Escape, no
   devolvió a Campaña. Hipótesis: el historial nativo reabrió otra vista y
   Escape la cerró. Intro sobre datos que no son personas no hace nada.

## Sexta prueba: regresión, la ficha calló (run ca4deb83)

Cuatro aperturas con F1 (`character_window.cpp:1040`) y ningún AACF1; el
vigilante avisó cuatro veces «La ficha de personaje no respondió». El foco sí
pasaba a la ficha (Escape anunciaba «Campaña»). Causa: en 8ab339ae el trabajo
de apertura se movió a un hijo `aac_cs_work` que solo actuaba en su `_show`;
igual que la primera toma de foco, ese `_show` no se disparó, el cursor quedó
vacío y ningún productor era visible. Corrección: el cambio de personaje vuelve
al pulso rápido (7,6 KB) y las categorías, la pestaña y las listas tardías se
recalculan en un segundo ciclo `aac_cs_work` cada 0,2 s, visible con el foco.
Regla: **ningún trabajo de la ficha depende del `_show` de un hijo de
character_window**; hay prueba que lo impide.

`error.log` tiene dos `New data types does not contain a 'Character' data
context` al abrir la ficha (00:42:39); origen sin identificar. También el
`GOVERNMENT_ADJECTIVE_ICON` de la localización del señorío.

## Séptima prueba: corregida (run 2c4f7103)

F1 vuelve a hablar al instante; Re Pág recorre todas las categorías a ~1 s por
pulsación sin retrasos; Intro y fichas de familiares correctas. 36 AACF1, sin
errores ni `console.cpp:1245`. Los `New data types does not contain a
'Character' data context` aparecen siempre junto a `GOVERNMENT_ADJECTIVE_ICON`
(2:1): los produce la localización personalizable `GetRealmOrDomicileTooltip`
del elemento de señorío, que pierde el personaje. Conocido, sin efecto en la
lectura salvo el adjetivo «feudal» ausente.

## Decisiones del jugador

- Arriba/Abajo recorren los elementos; Re Pág/Av Pág cambian de categoría.
- La ficha quita el foco a Campaña: mientras está abierta no funcionan Alt+X ni
  Ctrl+Mayús+cifras (vecinas). El reloj (Espacio, velocidades, Mayús+Z) sigue.
- Las pestañas conservan la parte superior de la ficha. Por eso hay dos zonas:
  la **zona fija** (siempre las mismas categorías) y la **zona de pestaña**
  (los subgrupos de la pestaña activa). Re Pág/Av Pág recorren ambas sin
  saltar a otra pestaña.
- Intro sobre un retrato abre su ficha. Retroceso vuelve a la ficha anterior.

## Teclas

| Tecla | Acción |
|---|---|
| Arriba / Abajo | Elemento anterior o siguiente de la categoría; en el borde se queda. |
| Re Pág / Av Pág | Categoría disponible anterior o siguiente; en el borde repite la actual. |
| Ctrl+1…4 | Pestañas (atajo nativo `tab_1…4`). El mod anuncia la pestaña y lleva el cursor a su primera categoría. |
| Intro | Sobre una persona: abre su ficha con la acción nativa del retrato, `DefaultOnCharacterClick`. Respeta el bloqueo `disable_clicking_portraits` del tutorial. |
| Retroceso | Botón nativo `button_back` (`OpenFromViewHistory`, atajo `go_back_2`). Sin historial, el mod dice «No hay ninguna ficha anterior». |
| Alt+V / Mayús+V | Repetir el elemento / leer su detalle (tooltip nativo, descripción del rasgo, desglose…). |
| Escape | Cierre nativo; el foco vuelve a Campaña y se anuncia «Campaña». |

Re Pág/Av Pág usan los nombres de atajo `zoom_out`/`zoom_in`, como la ficha
del lobby; en el mapa son el zoom de cámara. Las flechas no tienen receptores
GUI en campaña (auditado en los `.gui` y `shortcuts.shortcuts`). Si la cámara
del mapa también se moviera con ellas, no cambia el estado de la partida; está
pendiente de observar.

## Categorías

**Zona fija**

1. **Identidad**: nombre (sin «tú»), edad, salud (o fallecimiento), relación
   contigo con personalidad o jugador, orientación y género, casa (y si es
   cabeza), ubicación o encarcelamiento.
2. **Rasgos**: personalidad y después el resto, uno por elemento; Mayús+V lee
   la descripción completa (`Trait.GetFullDescription`, como el lobby).
3. **Habilidades, fe y cultura**: las seis habilidades (`CharacterWindow.GetSkills`,
   Mayús+V da el desglose), proeza, temor (si tiene tierras), fe y cultura.
4. **Personas clave**: cónyuge (`GetSecondaryText` nativo), heredero jugable o
   principal, señor feudal o tutor, soberano, superior religioso, anfitrión,
   carcelero y corte de origen, con las condiciones de cada retrato. «Opinión
   hacia ti» es la del retrato nativo; para señor, soberano y anfitrión se lee
   la opinión del personaje hacia ellos, como hace la ficha.
5. **Señorío y recursos**: título principal y tipo de señorío (o sin tierras),
   gobierno, oro, tesoro, prestigio, piedad, rebaño, influencia, legitimidad
   (el «1/5» de la captura: nivel 1 de 5), bienes de trueque, fuerza militar y
   límite de dominio. Mayús+V lee los tooltips con balance.
6. **Títulos**, 7. **Derechos** (titular actual o «título aún no creado»;
   Mayús+V da el tooltip nativo), 8. **Diplomacia** (tooltip de cada pacto).
   Estas tres solo aparecen si tienen contenido, como en el original.

**Zona de pestaña** (solo la pestaña activa)

- Familia: Progenitores, Abuelos, Cónyuges secundarios (si se permiten más de
  uno; vacío indica huecos libres), Concubinato (si hay consortes), Hijos,
  Hermanos. Listas completas, sin el límite visual de siete.
- Relación: Pupilos y Amantes (adultos), Tutor, Flechazos, Abusones y Víctimas
  (menores), Anciano, Discípulos y Rencores (si existen), Amigos, Rivales.
  Pupilos vacío indica huecos libres.
- Cortesanos, Súbditos y Subordinados: la lista ordenada del juego
  (`CharacterSelectionList.GetList`), con nombre, edad, relación, opinión,
  cultura y fe, o poder y tamaño del señorío en los súbditos.

Una categoría disponible y vacía dice «Ninguno.»; si su lista llega después
(Cortesanos se construye en segundo plano), el cursor pasa solo a la primera fila.

## Arquitectura

- `tools/character_sheet.py` añade a `character_window` (contexto
  `CharacterWindow`) un widget de toma de foco, un observador y un productor por
  elemento. Las expresiones de la raíz usan `CharacterWindow.GetCharacter`
  explícito porque en las filas `Character` es la persona de la fila.
- El HUD toma el foco `character` cuando `_show` nativo marca
  `aac_cs_open` y el foco es `campaign`; lo devuelve al cerrarse la ventana o
  si el observador deja de latir dos pulsos. Un evento sigue quitando el foco y, al terminar, la ficha
  lo recupera.
- El observador precalcula por categoría la primera entrada, la disponibilidad
  y las vecinas disponibles; así Re Pág/Av Pág son lineales. También detecta el
  cambio de personaje (nueva generación, aviso «Ficha de personaje») y de
  pestaña (aviso «Pestaña…»).
- Cada productor publica AACF1 en `aac_character_outbox`; solo el emisor único
  de la partida llama a la consola (orden: transición, reloj, provincia, ficha,
  evento). El relleno de 8 KB y el centinela de revisión se guardan una vez.
- La compañera (`companion/character_sheet_model.py`) valida categoría, tipo y
  ordinal, retira los metadatos de cualquier enlace y compone la frase:
  «Ficha de personaje. Identidad. …», «Pestaña Familia 10. Hijos (3). … 1 de 3.»

## Pendiente

- Prueba física: apertura con F1, recorrido, pestañas, Intro, Retroceso con y
  sin historial, cierre, evento con la ficha abierta y Escape del menú de pausa.
- Comprobar en el motor: índice de fila desde un hijo con `datacontext`
  (Cortesanos/Súbditos), `CharacterWindow.GetCourt.GetList` encadenado, y
  `Localize` de las cabeceras en la raíz.
- No incluidos aún: ordenación de Cortesanos/Súbditos, habilidades y rasgos de
  cada fila (Intro abre su ficha), modificadores temporales, eficiencia de
  gobernador, diarca e Intro sobre títulos.
- La ventana adaptada crece unos 650 KB; vigilar el tiempo de apertura.

## Evidencia

- `tests/test_character_sheet.py` (18 pruebas): toma de foco y anuncio, saltos de
  datos no disponibles, Alt+V, Mayús+V, filas entre segmentos, bordes de
  categoría, Intro sobre personas, cambio nativo de pestaña, cambio de
  personaje, Retroceso sin historial, lista tardía, devolución del foco por
  `_hide` y por latidos perdidos, protocolo AACF1 y nombres de funciones
  comprobados contra `data_types` y las GUI nativas.
- Suite completa: 360 pruebas aprobadas (282 s). Instalación y reversión en
  perfiles desechables: 25 pruebas aprobadas.
- Generación completa en `out/dev-builds/f1-check`: `window_character.gui`
  de 823 KB, 28 categorías en el manifiesto y el buzón en el emisor del HUD.
