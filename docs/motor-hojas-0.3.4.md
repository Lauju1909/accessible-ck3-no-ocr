# Motor de hojas para F3–F8 — 0.3.4

Estado: **implementado, comprobado técnicamente y sin fallos en la prueba de
regresión del jugador** (run 2246f8b9: F1, F2, Pistas y Alt+Z). No añade nada audible:
prepara el motor para leer Ejército (F3), Consejo (F4), Corte (F5), Intriga (F6)
y Decisiones (F8) con poco esfuerzo. Análisis previo en
[evaluacion-reutilizacion-2026-10-10.md](evaluacion-reutilizacion-2026-10-10.md).

Decisiones del jugador (10 de octubre de 2026): primero solo lectura de cada
ventana; las teclas peligrosas del juego (Intro que levanta todos los
ejércitos en F3, Alt+1…3 de la Prisión en F5, Intro que toma la decisión en su
detalle) **se anuncian**, no se desactivan.

Numeración: 0.3.2 y 0.3.3 se usaron en la rama retirada del menú de pausa.

## Qué cambia

1. **Registro de hojas** (`tools/campaign_sheets.py`). Cada hoja declara foco,
   ventana, prefijo, protocolo, buzón, condición nativa de apertura, capa
   (`maintab`, `sidebar`, `panel`), lado (izquierda o derecha) y si cede ante
   ventanas nativas. De él salen las condiciones de apertura, los `peers`, el
   orden frente al panel (`aac_sg_<hoja>_was`), `NATIVE_BLOCKER`,
   `window_navigation.PARENTS`, `event_accessibility.OUTBOXES`, la limpieza al
   volver al menú, la generación en `build_mod` y la entrada `sheets` del
   manifiesto. Antes una hoja nueva tocaba unos diez archivos.
2. **Compañera sin código por hoja**: `Decoder` y `main.py` leen `sheets` del
   manifiesto (protocolo, categorías, avisos y procedencia). Cada hoja valida
   solo sus avisos. Se conservan los parámetros antiguos de `Decoder`.
3. **Lista de dos niveles** (`NestedRows`): padre, hijos y padre siguiente en
   línea; salta elementos ocultos en ambos sentidos; plegado con Intro que
   anuncia solo «Desplegado/Plegado»; Intro de padre o hijo con acción nativa o
   retrato; contextos de fila. Generaliza el Dominio de F2 y las Pistas, que no
   se migran (salida confirmada por el jugador).
4. **Intro sobre un dato suelto** (`Scalar.action`, con aviso opcional, p. ej.
   «Activada») y **listas condicionales** (`Rows.available`, p. ej. tareas de un
   puesto desplegado).
5. **Cesión ante ventanas nativas para cualquier hoja** (`yields`): aviso
   «Ventana del juego sin lectura todavía…», foco `native` y vuelta. Antes solo
   el panel de Pistas.
6. **Teclas nativas anunciadas** (`NativeKey`): el control nativo conserva su
   tecla y su acción; el mod añade antes de su `onclick` un aviso que la hoja
   publica con el aviso `nativekey` (la compañera dice el texto).
7. **Auditoría de atajos con herencia**: `Sheet.audit` compara por tecla física
   (`shortcuts.shortcuts`) los receptores de la hoja con los nativos de la
   ventana, también los heredados de tipos (`button_primary` hereda Intro y
   Alt+C). `build_mod` rechaza conflictos no declarados (`shared_keys`,
   `native_keys`). F1 y F2 no tienen ninguno; F1 declara Retroceso compartido.
8. **Utilidades comunes** (`tools/gui_expr.py`): modificadores, números,
   modelos y ciclos que estaban copiados en el motor, F2, Pistas y Alt+Z.
9. **Reconocimiento de ventanas** (`tools/survey_window.py`): ficha automática
   de cualquier `.gui` en menos de dos segundos.
10. **Arnés de pruebas común** (`tests/sheet_harness.py`) para las hojas nuevas.

## Sin cambios en lo ya confirmado

Compilación completa de 0.3.1 y 0.3.4 con la misma sesión: 147 archivos;
`window_character.gui`, `window_my_realm.gui` y todos los demás idénticos byte a
byte, salvo:

- `hud.gui`: el vigilante de cierre del resumen Alt+Z queda antes que el de F1
  en `meta_info` (mismo texto; solo cambia el orden). Efecto posible: con Alt+Z
  abierto, F1 lo cierra un pulso (≤0,15 s) después; sus teclas ya estaban
  inactivas sin foco Campaña.
- `frontend_main.gui`: las mismas 3175 líneas en otro orden (limpieza de
  variables al volver al menú).
- `aac-manifest.json`: versión, entrada `sheets` y lista `notices` de cada hoja.

## Receta para una hoja nueva (F3…F8)

1. `python tools/survey_window.py window_military.gui` y decidir con el jugador
   categorías, orden, qué se lee de cada fila y qué hace Intro.
2. Una línea en `campaign_sheets.SHEETS` (capa `maintab`, `yields=True`; lado
   izquierdo salvo que la prueba física diga otra cosa).
3. Un módulo con `SHEET` (`Sheet(**sheet_options(SPEC), …)`), `VARIABLES`,
   `adapt_window`, `adapt_hud`, `build(game, hud, session, bindings)` y
   `contract()` (con `categories` y `notices`), como `realm_sheet.py`.
4. Declarar las teclas nativas que chocan: `native_keys` (se anuncian) o
   `shared_keys`. La auditoría impide generar si falta alguna.
5. Pruebas con `tests/sheet_harness.py` y su ventana real.

## Prueba del jugador: run 2246f8b9

Sesión `ca3ae86f`, partida de 1066 con el conde Rostislav de Tikhvin. **Sin
fallos de regresión.** Funcionaron:

- Pistas: Tab, recorrido, grupos con «Desplegado/Plegado», Alertas, Mayús+V,
  Intro sobre una alerta («Activada», aviso de ventana del juego sin lectura y
  «Campaña» al cerrarla).
- F1: todas las categorías, Intro sobre el regente (abre su ficha), Mayús+V,
  Alt+V, Retroceso sin historial («No hay ninguna ficha anterior») y Escape.
- F2: Resumen, Dominio en ambos sentidos entre ducados, Ingresos y las
  pestañas pendientes con Ctrl+2…4; Intro sobre el señor abre F1 y Escape
  vuelve a F2 sin «Campaña».
- Alt+Z y después F1 con el resumen abierto: F1 se abre y se recorre.

Registros: 2051 eventos sin errores de decodificación ni rechazos de fondo;
sin `console.cpp:1245`; `error.log` sin cambios desde antes de la partida y
solo con errores del juego. No se probaron Tab sobre F2 ni desplegar las
posesiones vacías (su salida generada es idéntica a la de 0.3.1).

Detalles anteriores a 0.3.4 observados: «1 años» en singular y «Eres tú..»
(Mayús+V sobre uno mismo). Iconos sin significado ya conocidos (decorativos).

## Pendiente

- Por comprobar cuando exista F3: si el juego clasifica las pestañas
  principales como ventanas izquierdas (como F2) y si F2…F8 se excluyen entre
  sí.

## Verificación técnica

`tests/test_sheet_engine.py` (15 pruebas): recorrido lineal de la lista
anidada con ocultos en ambos sentidos, bordes, Intro de hijo, plegado,
retrato, dato con acción y aviso, lista condicional, cesión a `native` y
vuelta, auditoría de una ventana sintética y de las reales (F1, F2, F3 y las
acciones en masa de la Prisión), aviso de tecla nativa de punta a punta,
registro con una F3 hipotética (capas, panel encima, cesión, lado derecho) y
compañera genérica. `tests/test_survey_window.py` (2). Las 90 pruebas de F1,
F2, Pistas, Alt+Z y provincias pasan sin cambios. Suite completa: 433 pruebas
aprobadas; `tests/test-dev-install.ps1`: 25 pruebas de instalación aprobadas.
Compilaciones de comparación en `out/dev-builds/ref-0.3.1` y
`out/dev-builds/final-0.3.4` (sesión `00000000-0000-4000-8000-000000000034`).
