# Base de controles, identidades y ventanas — 0.1.14 experimental

**Resultado posterior, consolidado el 3 de octubre de 2026:** las menciones siguientes a falta de prueba viva corresponden a la preparación original. La ejecución de 0.1.14 confirmó apertura/cierre de Reglas y DLC y recuperación del foco, y validó 29 identidades DLC. [0.1.15](correccion-diagnostico-identidades-0.1.15.md) corrigió AACD1; [0.1.16](correccion-reglas-0.1.16.md) corrigió el contexto `CVector2i` y completó 81 identidades de reglas. Siguen pendientes navegación y edición individuales.

## Alcance solicitado

Implementar la base de los puntos 1, 2 y 3 de la investigación: controles con
estados/valores/acciones, identidades técnicas de las nuevas listas y gestión de
la ventana efectiva con recuperación del foco. La versión anterior confirmada
con el jugador sigue siendo **0.1.13**. Esta entrega no acredita accesibilidad
completa de Reglas, DLC, sus preajustes ni selección libre de gobernante.

Se conserva la selección nativa de fechas, escenarios y personajes. Empezar sigue
sin Intro/Alt+C. No se habilita inicio de campaña ni se cambia Ironman o una regla
durante la preparación o las pruebas.

## Implementación

- `companion/control_model.py`: AAC5 añade texto, botón, casilla, ajuste, edición y
  elección; transmite visibilidad, disponibilidad, marcado, selección, ocupado,
  valor y acciones. Valida identidad, ventana, sección y rol contra el manifiesto.
  Un control oculto no puede publicar texto; uno no operable no puede ofrecer acciones.
- `companion/protocol.py`: conserva AAC1–AAC4 y añade AAC5, AACW1 y AACI1.
  La procedencia se obtiene del contrato local, no de un texto libre enviado por
  una fila. Los estados de una casilla se anuncian a partir de la observación del
  motor. No se predice el resultado de una acción.
- `tools/setup_identities.py`: extrae claves de los archivos de reglas y DLC
  protegidos por hash; compara objetos vivos con `AccessNamedGameRule` y `GetDlc`.
  Cuenta las coincidencias: cero es desconocido y más de una es ambiguo.
  Los índices sirven para recorrer y comprobar completitud, nunca como identidad.
- `tools/identity_gui.py` y `companion/identity_model.py`: inventario pasivo AACI1
  por generación dentro de los contextos de Reglas y DLC. Serializa inicio,
  filas y fin mediante el emisor existente. Rechaza duplicados, desconocidos,
  cambios de tamaño/categoría durante el inventario y lecturas incompletas.
  Expira a los 60 segundos. Una validación de identidad **no habilita acciones**.
- `companion/collection_model.py`: permite ventanas y colecciones declaradas en
  el manifiesto, además de las tres anteriores. Conserva la identidad del cursor
  durante un modal y descarta los datos que deben reconstruirse.
- `tools/window_navigation.py`: arbitra Nueva partida, tutorial, Reglas,
  preajuste de reglas, lista DLC y ficha DLC. Observa `ShouldShowTutorialPrompt`,
  `show_dlc_list` y los ciclos nativos `_show`/`_hide`; solicitar una apertura no
  basta para anunciarla. Publica AACW1 antes del contenido de la nueva ventana.
- `companion/window_state.py`: valida la jerarquía y la sesión, conserva el foco
  de los padres y rechaza instantáneas del fondo o generaciones anteriores.
- `tools/semantic_gui.py`: productores de estados con detección de cambios y
  receptores de teclado con atajo fijo y `enabled`. Una consulta que termina
  después de abrir un modal no publica el estado del fondo.
- El generador y el instalador incluyen los módulos nuevos y las dos GUI
  adicionales. La migración reconoce inventarios anteriores y preserva archivos
  ajenos, partidas y configuración. No se modifica la instalación base de CK3.

El adaptador de colecciones de Nueva partida también restaura por identidad en
el motor: si cambian los índices, el cursor sigue al mismo elemento. Si este
desaparece, motor y lector usan el primer elemento y el lector anuncia el cambio.

## Superficies mínimas conectadas

Izquierda/Derecha recorre ahora resumen, fechas, escenarios, personajes,
**Opciones** y Atrás. Dentro de Opciones, Arriba/Abajo recorre:

1. Reglas de juego: Intro solicita `OpenGameRules`.
2. Ironman: lectura de la casilla mediante `IsIronmanEnabled`, sin conmutación.
3. DLC: Intro solicita la apertura de la lista nativa.

Los modales de Reglas y DLC anuncian su cabecera y el límite actual de cobertura.
Abajo enfoca Cerrar; Intro o Escape sobre Cerrar ejecuta la acción nativa de cierre.
El padre recupera su sección y control. **Escape fuera de Cerrar no cierra estas
superficies en esta entrega.** Se aplica también esta política a la bienvenida:
el nuevo reparto de teclas de 0.1.14 necesita validación del jugador, aunque el
recorrido anterior por Intro estuviera confirmado en 0.1.13.

Cerrar Reglas llama a `Hide`, no a `ApplySettings`. No se afirma que ello descarte
cambios: la semántica de edición/aplicación está fuera del alcance entregado.
Los atajos nativos de Reglas fuera del recorrido gestionado de Nueva partida se
conservan mediante receptores de respaldo, deshabilitados cuando el adaptador
posee la entrada. Los nuevos receptores de cierre y los de Atrás/bienvenida usan
atajos fijos y `enabled`; no intentan ceder la tecla cambiándola a `tab_14`.

La ficha DLC tiene lector de nombre/descripción y cierre, pero aún no se ofrece
su apertura desde una fila de la lista. El diálogo de preajustes tiene lectura
del nombre y cierre; edición, guardar, sobrescribir y borrar siguen pendientes.
No se ofrece el ratón para completar ninguna de estas funciones.

## Límites de identidad y de validación

El código genera y comprueba estáticamente las expresiones de identidad contra
las definiciones de esta instalación. **Falta ejecutar las comparaciones en el
motor y revisar `identity_observation` / `identity_validation`.** El manifiesto
las identifica como `implemented-unvalidated`; la activación permanece deshabilitada.
No se transforma el índice del desplegable de categorías en identidad: solo se
usa para invalidar un inventario que esté cambiando. Su selección accesible y
su contrato de identidad requieren trabajo posterior.

No se entregan todavía navegación/ajuste de las listas de reglas, navegación
por los DLC, conmutación de Ironman ni selección de cualquier gobernante.
Los tipos y receptores están preparados para añadirlos sin inferir estados.
Los atajos rápidos propuestos en la investigación tampoco se asignan todavía.

## Comprobaciones y prueba viva pendiente

Pruebas de lógica y generación: encuadre UTF-8 fragmentado, estados contradictorios,
sesiones ajenas, pila anidada, mensajes atrasados, cesión del fondo, prioridad del
emisor, lectura de cambios de Ironman sin navegar, conservación de callbacks,
restauración por identidad tras reordenar y validación completa/incompleta/ambigua
de inventarios. Los callbacks generados se ejecutan en un evaluador de pruebas;
esto **no acredita el despacho físico de teclas ni la evaluación de CK3**.

Comandos usados:

```powershell
python -B -m unittest discover -s tests -q
powershell -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
python -B tools/build_mod.py --output out/controles-0.1.14
git diff --check
```

La evidencia de preparación recoge el resultado final y los hashes en
`docs/evidencia/base-controles-0.1.14.json`: **99 pruebas Python y 21 de instalación
aislada aprobadas**, generación y `git diff --check` correctos. No se instaló en el perfil habitual,
no se arrancó CK3 y no se emitió voz durante esta implementación.

Prueba pendiente, desde Nueva partida con un personaje seleccionado: recorrer
hasta Opciones; abrir Reglas, leer cabecera, enfocar Cerrar y volver; repetir con
DLC; comprobar que se recupera cada botón y que personajes conserva su foco.
Repetir aperturas/cierres, revisar el inventario de identidades, contrastar
Ironman con el motor, mantener teclas, probar modificadores y Alt+Tab. Ninguna
pulsación debe cerrar dos niveles ni activar Empezar. La aceptación requiere
teclado y lector del jugador, además de los registros de transición.

Estado: **implementado y comprobado técnicamente en pruebas aisladas**;
**sin comprobación viva del motor ni confirmación del jugador para 0.1.14**.
