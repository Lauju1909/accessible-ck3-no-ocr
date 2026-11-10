# Menú de interacciones y barra lateral — 0.3.8

Estado: **implementado y comprobado técnicamente; pendiente de instalar y de prueba
física.** Evaluación en
[evaluacion-interacciones-2026-10-12.md](evaluacion-interacciones-2026-10-12.md) y
sonda previa en [sonda-interacciones-0.3.8.md](sonda-interacciones-0.3.8.md).

## Decisiones del jugador (12 de octubre de 2026)

1. El menú de interacciones se abre con **Mayús+Intro** (solo: la tecla
   Aplicaciones no tiene nombre en el motor y el juego no carga catálogos de atajos
   de un mod).
2. **Ctrl+Mayús+Q** enfoca la barra lateral; si Q la ocultó, primero la muestra.
   Mayús+Q (ducados de iure), Ctrl+Q (gobiernos) y Alt+Q (fijar) siguen siendo del
   juego.
3. Textos fieles al juego («Jugadores fijados»).
4. La vista de títeres entra ya.
5. **Todas las categorías del menú desplegadas**, como las muestra el juego (con
   `-debug_mode` también las de depuración).

## Teclas

| Tecla | Dónde | Qué hace |
|---|---|---|
| Mayús+Intro | F1 | menú de interacciones de la persona enfocada (cónyuge, señor, hijos…) o, fuera de una persona, del personaje mostrado |
| Mayús+Intro | cualquier persona de cualquier hoja (Consejo, Corte, facciones, situaciones, barra lateral…) | su menú de interacciones |
| Intro | interacción del menú | lo mismo que el clic: abre su ventana (la genérica y el matrimonio se leen; las demás se anuncian como ventana sin lectura). No disponible: dice el motivo |
| Intro | «N más…» | despliega la lista «Más…» y el cursor va a ella |
| Intro | «Permitir matrimonio» | lo alterna («Activado/Desactivado: …») |
| Intro | títere («Vasallo, 3 acciones») | actúa como él: el menú cambia y el cursor va a «Actuar como …» |
| Intro | «Actuar como …. Intro: volver a tus interacciones» | vuelve a tus interacciones |
| Intro | «Fijar en la barra lateral» / «Quitar de la barra lateral» | fija o quita al personaje |
| Mayús+V | interacción | su tooltip: requisitos, aceptación y aviso |
| Escape | menú | lo cierra (nativo) y vuelve a la hoja de debajo |
| Ctrl+Mayús+Q | Campaña | enfoca la barra lateral (la muestra si estaba oculta; con F2…F8 abiertas no se dibuja y no hace nada) |
| Re Pág / Av Pág | barra lateral | grupo anterior o siguiente |
| Intro | cabecera de grupo («Ejércitos (3)») | amplía o contrae, como el clic («…, contraído») |
| Intro | personaje fijado | su ficha (F1) |
| Ctrl+Intro | personaje fijado | lo quita de la barra («Quitado de la barra lateral: …») |
| Intro | ejército | lo selecciona («Ejército seleccionado.»; desde 0.8.0 su ventana se lee) |
| Intro | posesión, residencia, título fijado | lo mismo que el clic (vista de la posesión, ventana de la residencia o del título) |
| Escape o Ctrl+Mayús+Q | barra lateral | vuelve a Campaña; la barra sigue visible |

Las teclas nativas de la barra (Ctrl+1…5 pliegan grupos, Alt+N selecciona el
ejército N) siguen activas; la sonda comprobó que con F1 abierta Ctrl+1…4 son de F1.

## Menú de interacciones

`tools/interaction_menu_sheet.py` (AACJ1), ventana
`character_interaction_menu_window`, contexto `CharacterInteractionMenuWindow`,
capa de diálogos (encima de F1). Una sola categoría:

1. «Interacciones: Godwine» o «Tus interacciones». Mayús+V: la relación contigo.
2. Con la vista de un títere: «Actuar como Ragnar. Intro: volver a tus interacciones».
3. «Demasiado lejos como para interactuar» (`OutsideDiplomaticRange`).
4. La descripción del filtro (menús abiertos desde la prisión, la fe…; aún no hay
   atajos para ellos).
5. «Fijar en la barra lateral» (o «Quitar…»; el botón nativo solo fija).
6. Los títeres disponibles: tipo, número de acciones y «elegido».
7. Las categorías visibles y sus interacciones: «Influencia (conjura), dificultad:
   Fácil» (`GetSchemeOddsLevelNameFromValue`, el texto de la ventana de la conjura),
   «…, no disponible», «…, no aceptará» (la cruz del juego), «…, mediante un
   títere», «…, con aviso», «N más…» y «Permitir matrimonio, activado».
8. La lista «Más…», solo cuando el juego la despliega.

Apertura: latido en la raíz (la sonda vio que no activa ninguna clase de ventana y
que la raíz no tiene `_show`/`_hide` propios). Saltos del cursor: al elegir o dejar
un títere y al desplegar «Más…».

**Solo una interacción del juego se envía sin ventana** (`needs_confirmation` en
`00_tributary_interactions.txt`): con Intro se enviaría como con el clic. Las demás
abren su ventana y se envían con Ctrl+Intro desde ella.

## Barra lateral

`tools/outliner_sheet.py` (AACBL1), raíz `outliner_window` de `hud_outliner.gui`,
contexto `Outliner`, última de las pestañas principales (F2…F8 la ocultan). Grupos
como categorías, en el orden del juego: «Jugadores fijados», «Ejércitos»,
«Posesiones de dominios», «Residencia» (con residencia), «Posesiones fijadas» y
«Títulos fijados» (con algo fijado). «Jugadores» (multijugador) no se lee: el mod
no actúa en multijugador.

Filas:
- Personaje fijado: «Bjorn, 30 años, opinión +12, en guerra, Aliado, fuerza militar
  2,1 mil». Mayús+V: la relación detallada.
- Ejército: «1.º Ejército de Seaxe Central, soldados: 0, sin comandante», más
  desgaste, estado y aviso del juego. Mayús+V: su estado.
- Posesión: «Wiltshire, impuestos +1,4, levas 200» (o «asediada», «saqueada», «en
  construcción»). Mayús+V: el título del condado.
- Residencia: nivel y construcción en curso.
- Título fijado: «Normandía, titular: Guillermo».

Apertura: `aac_ol_open` (Ctrl+Mayús+Q) y barra dibujada (marca de `_show`/`_hide`
de la raíz, `aac_ol_shown`, sin ventana derecha). Si deja de dibujarse (Q, una
ventana derecha), un vigilante del HUD cierra la hoja.

## Cambios comunes

- **Mayús+Intro en el motor** (`Sheet.open_button`): toda persona con Intro a su
  ficha abre también su menú con Mayús+Intro (`DefaultOnCharacterRightClick`, el
  clic secundario). `Sheet(menu=…)`: personaje por defecto (F1, el mostrado); la
  persona enfocada deja su cursor en `<prefijo>person_at` para que el receptor por
  defecto no actúe a la vez.
- **F1 cede ante ventanas del juego sin lectura** (`yields=True`): desde el menú se
  abren declarar guerra, conceder títulos, modificar contrato… encima de F1, y su
  Intro sería de la ventana. Se anuncia «Ventana del juego sin lectura» y F1 vuelve
  al cerrarla. Nuevo aviso `native` en F1.
- Protocolos de hoja de dos letras (`AAC[A-Z]{1,2}1`): no quedaban letras libres.
- Se retira la sonda (`interaction_probe.py` y su parte del AACZ1) y
  `gui/aac.shortcuts`: el instalador acepta la instalación de la sonda y borra ese
  archivo (`$script:RetiredFiles`).
- `keyboard_trace` registra Q (Ctrl+Mayús+Q).

## Prueba del jugador: run b013cf5e (sesión 0282f310)

**Sin fallos.** F1 → Mayús+Intro → «Tus interacciones» → bajar hasta «Destruir
artefacto» → Escape (vuelve a F1) → Mayús+Intro de nuevo: «Tus interacciones», ya no
el elemento anterior (con F1 abierta debajo el menú no se soltaba hacia Campaña y
conservaba el cursor). Sin `console.cpp:1245`; error.log solo con los errores de
depuración del propio juego (dos aperturas del menú). Commit autorizado.

## Prueba del jugador: run 12f7e8cf (sesión 19cf2414, 12 de octubre de 2026)

Sin `console.cpp:1245`; error.log sin errores del mod (solo los 7 errores de script
del propio juego por cada apertura del menú en `-debug_mode`:
`debug_change_the_christian_church:is_valid`, de una interacción de depuración).
Los «stale_rejected» de reader.jsonl son el reenvío normal del último mensaje.

Funcionó:
- **Mayús+Intro desde F1** («Tus interacciones») y **sobre una persona** (el hijo
  Godwine desde Familia: «Interacciones: Príncipe Godwine Haroldson»), y desde la
  barra lateral sobre el personaje fijado.
- Lectura del menú: categorías («Diplomacia», «Personal», «Hostil», «Señorío y
  corte», «Reparto de poder», las de depuración), «no disponible», «dificultad: Muy
  fácil», el texto del anzuelo («Concertar matrimonio, Puedes usar tu anzuelo para
  hacer que acepte»), «N más», Mayús+V con requisitos y avisos.
- Intro: «Concertar matrimonio» abrió el matrimonio leído; «Destruir artefacto» y
  «¡Matar al personaje!», la interacción leída; sobre «Exigir excomunión, no
  disponible», el motivo; sobre «2 más», la lista «Más…» («Desheredar»,
  «Denunciar», «Exigir excomunión»). Escape vuelve a F1, a la barra o a Campaña.
- «Fijar en la barra lateral» → «Fijado en la barra lateral»; después aparece en
  «Jugadores fijados (1)» y el menú ofrece «Quitar de la barra lateral».
- **Barra lateral**: Ctrl+Mayús+Q, grupos con Re Pág/Av Pág, ejércitos con «sin
  comandante», comandante y estado («Reuniendo: faltan 7 días»), posesiones con
  impuestos y levas; Ctrl+Mayús+Q y Escape vuelven a Campaña; Q con la barra
  enfocada vuelve a Campaña y Q seguido de Ctrl+Mayús+Q la muestra y la enfoca.
- **F1 cedió ante ventanas del juego sin lectura** («Ventana del juego sin lectura
  todavía…») cuatro veces. Esas ventanas (clases C1 e I1, sin hoja) aparecieron
  también sin F1 abierta: no las abrió el mod; por la clase, propuestas que el juego
  te hace (notificaciones de interacción), aún sin lectura.

Fallo corregido:
- **Al reabrir el menú desde F1 empezaba en un elemento antiguo** («Coaccionar la
  contribución», «Borrar las casillas de agentes de conjura», «Obligar a la
  conversión» con su detalle). El menú cede el foco a la interacción que abre, no a
  Campaña, y conservaba su identidad. Ahora el vigilante del HUD la borra tras dos
  pulsos sin latido (`main_tab_sheet.watch(fresh=True)`).

Observado sin cambio: Arriba desde el primer elemento de «Más…» lleva al último de
la lista principal (la lista «Más…» va al final); al volver del menú a la barra
lateral, la barra empieza otra vez por su primer grupo. No se probó declarar guerra.

## Comprobar en la prueba física

- F1 → Mayús+Intro → menú leído; recorrer categorías; Mayús+V; Escape vuelve a F1
  en el mismo elemento.
- Mayús+Intro sobre el cónyuge en F1 (menú del cónyuge, no del mostrado).
- Intro sobre «Concertar matrimonio» (se lee la ventana), sobre una interacción no
  disponible (motivo), sobre «N más…» (lista «Más…»).
- **Declarar guerra** desde el menú: F1 debe decir «Ventana del juego sin lectura» y
  no responder a Intro mientras está abierta.
- Ctrl+Mayús+Q: grupos, Intro sobre una cabecera, un personaje fijado (F1 y Escape
  vuelve a la barra), Ctrl+Intro para quitarlo, un ejército, una posesión; Escape.
- Q con la barra enfocada (vuelve a Campaña); Q y después Ctrl+Mayús+Q (la muestra).
- `reader.jsonl` sin errores AACJ1/AACBL1; `error.log` sin errores del mod (vigilar
  `GetCommander`, `GetHolder` y `GetSchemeOddsLevelNameFromValue`); `debug.log` sin
  `console.cpp:1245`.

## Verificación técnica

`tests/test_interaction_menu_outliner.py` (12 pruebas): menú con categorías ocultas,
interacciones disponibles, no disponibles, con aviso y de conjura, casilla de
matrimonio, lista «Más…» con salto, títeres y vista de títere, latido y ventana
generada; barra lateral con grupos, filas, acciones (ficha, menú, quitar,
seleccionar ejército, ampliar), Escape, Ctrl+Mayús+Q (enfocar, mostrar, ventana
derecha, otra hoja) y marca de la raíz; Mayús+Intro sobre persona y personaje por
defecto; variables, manifiesto y compilación completa. `test-dev-install.ps1`:
retirada de `gui/aac.shortcuts`. Suite completa: 511 pruebas aprobadas tras la corrección del run 12f7e8cf (510 antes); 26 pruebas
de instalación aprobadas. Compilación de referencia en `out/dev-builds/final-0.3.8`
(sesión `00000000-0000-4000-8000-000000000038`).
