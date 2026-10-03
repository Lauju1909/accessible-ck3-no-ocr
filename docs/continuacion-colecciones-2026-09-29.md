# Continuación: colecciones accesibles de Nueva partida

**Relevo histórico, actualizado el 3 de octubre de 2026:** este documento parte
de la sonda anterior a la navegación y selección ya confirmadas. No repetirla.
Consultar el [estado vigente](../README.md) y la [continuación de Reglas](nueva-partida.md#continuación-propuesta-reglas-editar-aplicar-y-reabrir).

**Continuación posterior:** se ha implementado el primer enlace AAC3 y la navegación de lectura en 0.1.7. Consultar [lectura de colecciones](lectura-colecciones-0.1.7.md) para pruebas y pendientes. El resto de este documento conserva el punto de partida de la sonda `.4`.

Documento de relevo para iniciar una sesión nueva. Leer primero `AGENTS.md`; después este documento y los enlaces indicados. La petición expresa del usuario sigue prevaleciendo sobre propuestas históricas.

## Estado vigente

La sonda instalable de identidades y colecciones quedó **implementada, comprobada técnicamente y ejecutada por el jugador**. La revisión confirmada es `0.1.6-collections-probe.4`, sesión `51a70912-4884-4f6c-8748-0fc113745437`.

El comprobador devolvió `passed=true`, sin fallos, errores de consola ni errores de carga GUI. Se recibieron 27 filas:

- generación `g`: 3 grupos, 7 escenarios y 5 personajes;
- generación `gg`: 7 escenarios y 5 personajes reconstruidos;
- cambio de escenario: `bm_1066_rags_to_riches` → `bm_1066_hastings`;
- ninguna identidad de personaje se arrastró entre generaciones;
- un único evento `collection_rebuilt_after_scenario_change`;
- `bm_1066_china` y `bm_1066_japan` se observaron como ocultos, con activación deshabilitada y nombre vacío;
- todas las identidades observadas fueron `known`.

Evidencia completa: [colecciones-51a70912-revision4.json](evidencia/colecciones-51a70912-revision4.json). Diagnóstico y evolución: [resultado-sonda-colecciones-2026-09-29.md](resultado-sonda-colecciones-2026-09-29.md). Contrato estático y decisiones: [investigacion-identidad-colecciones-2026-09-29.md](investigacion-identidad-colecciones-2026-09-29.md).

No pedir al jugador que repita esta sonda. Su alcance ya está cerrado para el recorrido observado. No generalizar el resultado a todas las fechas, DLC, mods o versiones.

## Qué acredita y qué no

La ejecución acredita en CK3 1.19.0.6:

- identidad técnica de grupos mediante claves `bm_group_*`;
- identidad técnica de escenarios mediante claves `bm_*`;
- identidad técnica de personajes destacados mediante `escenario:título`;
- la expresión viva correcta `BookmarkCharacter.GetLandedTitleTemplate.Self`;
- índice, visibilidad y selección de las filas observadas;
- invalidación y reconstrucción de personajes tras cambiar de escenario;
- deshabilitación de las filas ocultas;
- emisión serializada sin colisiones de consola.

La sonda no acredita todavía navegación accesible de estas colecciones, anuncios por lector, activación física de grupos/escenarios/personajes, lectura de fichas, inicio del tutorial ni campaña. Los casos desconocido y ambiguo están cubiertos por lógica y pruebas aisladas, pero la ejecución viva no provocó uno.

## Instalación actual y restauración

Al terminar la validación quedó instalada en el perfil habitual la variante `0.1.6-collections-probe.4`. Antes de desarrollar o validar una función normal, restaurar la instalación base con CK3 cerrado:

```powershell
.\dev_start.bat
```

Ese comando instala la variante normal y arranca CK3. Si solo se necesita instalar sin arrancar:

```powershell
.\dev_install.bat
```

No ejecutar `dev_start_collection_probe.bat` de nuevo salvo que aparezca una duda nueva y concreta sobre la sonda.

## Siguiente trabajo de código

Convertir el modelo ya comprobado en navegación accesible de Nueva partida, manteniendo **Empezar deshabilitado para Intro/Alt+C** y sin iniciar campañas. El primer incremento debe permitir leer y recorrer las colecciones; la activación se añadirá después de comprobar el foco y el despacho físico.

Orden recomendado:

1. Definir un mensaje de colección para la compañera con sesión, ventana, generación, colección, identidad, índice, visibilidad, selección, nombre, disponibilidad y procedencia. Rechazar sesiones, generaciones o identidades caducadas.
2. Añadir a la compañera un modelo de colección separado del historial de voz. No convertir el índice en identidad. Conservar posición por identidad al reconstruir; si desaparece, elegir de forma explícita el siguiente destino válido y anunciar el cambio.
3. Implementar foco lógico y lectura para grupos, escenarios y personajes destacados. Empezar con navegación, repetición y descripción; no seleccionar automáticamente un escenario al enfocarlo.
4. Reutilizar los modelos vivos y las condiciones de visibilidad de la sonda. Las filas ocultas pueden diagnosticarse, pero no deben ofrecerse como destinos navegables ni revelar su texto.
5. Mantener un solo emisor de consola para voz, diagnóstico y colecciones. La revisión `.3` produjo dos errores `console.cpp:1245`; la `.4` los resolvió mediante buzones y arbitraje en el emisor de Nueva partida.
6. Antes de añadir activación, definir y probar la transición de sección y el retorno de foco. Después, insertar el atajo en el control original y reutilizar su secuencia completa de callbacks.
7. Para ceder Intro/Escape entre receptores vivos, conservar el atajo fijo y gobernar la competencia con `enabled`. No volver a usar un `shortcut` dinámico a `tab_14`; falló en 0.1.5.
8. Revalidar justo antes de activar: sesión, ventana, generación, identidad, visibilidad, modal y disponibilidad. Una identidad desconocida o ambigua debe producir diagnóstico y mantener deshabilitada la acción.

Una primera entrega razonable es: entrar en Nueva partida, cerrar la bienvenida, recorrer por teclado los tres grupos visibles, los cinco escenarios disponibles de 1066 y los cinco personajes de `bm_1066_rags_to_riches`, oyendo nombre, posición, selección y disponibilidad; volver al resumen y después al menú. No debe cambiar la selección ni iniciar una campaña en ese incremento.

## Archivos relevantes

- `tools/bookmark_inventory.py`: inventario técnico y expresiones de identidad. No usar nombres traducidos ni índices como identidad.
- `tools/bookmark_probe_gui.py`: observadores de modelos, fases, buzones y reconstrucción.
- `tools/probe_bookmark_collections.py`: instrumentación del payload y único emisor compartido.
- `tools/check_bookmark_collections_probe.py`: criterios de éxito y diagnóstico de errores GUI/consola.
- `tools/build_mod.py`: variante normal y variante de sonda; `COLLECTION_PROBE_VERSION` está en `.4`.
- `tools/shortcut_diagnostics.py`: transporte único; `transport(collection_probe=True)` añade los buzones de la sonda sin cambiar la variante normal.
- `companion/protocol.py` (incluye `Focus`) y `companion/main.py`: puntos probables para incorporar el modelo y foco de colección.
- `tools/tutorial.py`: ventana efectiva, foco actual de tutorial/resumen y regla de cesión por `enabled`.
- `tests/test_bookmark_collections_probe.py`: identidad, aislamiento, filas ocultas, emisor único y comprobador.
- `tests/test-dev-install.ps1`: instalación, regreso a la variante normal y rechazo de contratos manipulados.

## Pruebas vigentes

La última revisión pasó:

```powershell
python -B -m unittest discover -s tests -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
```

Resultado: 56 pruebas Python y 17 pruebas de instalación aislada. El informe vivo satisfactorio se conserva en `docs/evidencia/colecciones-51a70912-revision4.json`.

Al ampliar la compañera, añadir pruebas de protocolo y modelo para: mensajes fragmentados, generación nueva, orden distinto, fila desaparecida, identidad duplicada, desconocida o ambigua, colección vacía y mensajes de otra sesión. No escribir pruebas que solo reproduzcan literalmente el generador.

## Estado del árbol de trabajo

El árbol está sucio y contiene todo el desarrollo posterior al último commit histórico, además de documentación previa del usuario. No revertir, borrar ni sobrescribir cambios ajenos. Al redactar este relevo, los archivos modificados o nuevos incluyen la implementación 0.1.6, la sonda, sus pruebas, lanzadores y evidencias. Consultar `git status --short` antes de editar y tratar `docs/nueva-partida.md` y el resto del árbol como trabajo que debe preservarse.

No hay un commit de cierre de esta sonda. No asumir que los archivos sin seguimiento son prescindibles: varios son la implementación y la evidencia actual.

## Límites que se mantienen

- Operación completa por teclado y lector; no pedir clics.
- No OCR, visión, coordenadas ni macros de posición.
- No identificar por nombre localizado, índice o dirección persistente.
- No revelar nombres de filas ocultas.
- No habilitar Empezar ni iniciar campaña hasta completar su recorrido y validación separados.
- Conservar callbacks, condiciones, tooltips, DLC y reglas originales.
- La instalación base del juego permanece en solo lectura.
- Distinguir implementado, comprobado técnicamente y confirmado por el jugador con lector.

## Texto sugerido para abrir la nueva sesión

> Lee `AGENTS.md` y `docs/continuacion-colecciones-2026-09-29.md`. Continúa desde la sonda `.4` ya comprobada; no la repitas. Restaura primero la variante normal si vas a ejecutar CK3. Implementa el primer incremento de navegación y lectura de grupos, escenarios y personajes de Nueva partida, manteniendo Empezar protegido y sin usar nombres, índices o coordenadas como identidad. Conserva el árbol de trabajo existente y ejecuta las pruebas pertinentes.
