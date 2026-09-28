# Cesión de Intro y Escape — 0.1.6 experimental

Preparada e instalada por el usuario el 2026-09-29. **Intro, cierre del modal, resumen y retorno quedaron confirmados por el jugador con lector** en la sesión `14910ed8-30e6-4597-9ea3-609231eafa6b`. Los once archivos gestionados coinciden con el manifiesto. Escape no fue pulsado en esta sesión y conserva validación pendiente.

## Resultado vivo

El recorrido registrado fue `Continuar → Nueva partida → título → introducción → recomendación → Cerrar → Del arroyo al trono/15 de septiembre de 1066 → Atrás → Nueva partida`. Intro sobre Cerrar ejecutó `tutorial_close` una vez; `bookmarks_confirm_guard` no recibió esa pulsación. El motor publicó el resumen con `ShouldShowTutorialPrompt=false`. Intro sobre Atrás ejecutó `bookmarks_back` y recuperó `main/new`.

Una segunda entrada llegó directamente al resumen porque el estado nativo ya no mostró la bienvenida. Allí Intro fue absorbido por `bookmarks_confirm_guard`, sin transición, y después Intro sobre Atrás ejecutó el retorno por segunda vez. Esto acredita tanto la cesión en Cerrar como la protección de Empezar fuera del modal.

El registro contiene 54 eventos de teclado (27 pulsaciones completas), 27 instantáneas, 27 salidas Tolk aceptadas y 128 diagnósticos. Se observaron los 14 destinos AACD1, sin errores de protocolo ni salidas Tolk rechazadas. La captura aportada muestra Nueva partida sin el modal y concuerda con el resumen publicado. [Evidencia compacta](evidencia/validacion-jugador-0.1.6.json).

La conclusión se limita a Intro y al recorrido observado. No hubo Escape, tecla mantenida ni modificadores en esta sesión. Los getters de atajo siguieron sin aportar una enumeración fiable.

## Regla conservada para cambios futuros

El fallo de 0.1.5 no estaba en el callback nativo: el receptor competidor permanecía registrado aunque su expresión de `shortcut` evaluara una tecla vacía. Por tanto, para **liberar** una tecla entre controles vivos en esta versión:

1. Mantener fijo el `shortcut` del receptor que bloquea.
2. Deshabilitarlo con `enabled` cuando el receptor de destino deba actuar, usando el estado vivo de ventana, modal, foco y modificadores.
3. Separar en otro control las combinaciones que deban continuar bloqueadas; aquí, Alt+C.
4. Revalidar también el destino y conservar su acción original.
5. Instrumentar ambos callbacks y observar la transición posterior. La ausencia del callback equivocado no demuestra por sí sola que el correcto actuó.

No extrapolar que todo `shortcut` dinámico sea inválido: lo demostrado es que no sirve como mecanismo fiable de cesión para estos receptores competidores en CK3 1.19.0.6. Esta regla figura también en `AGENTS.md` y está cubierta por `tests/test_shortcut_handoff.py` con los contextos de la sesión que falló.

## Problema observado

En [la prueba real de 0.1.5](evidencia/cierre-e4398166-0.1.5.json), Intro con Cerrar seleccionado ejecutó `bookmarks_confirm_guard` y Escape ejecutó `bookmarks_escape_guard`. El contador de `tutorial_close` permaneció en cero. El contexto capturado por los callbacks y la captura del jugador confirmaron que el modal seguía abierto.

Los bloqueadores intentaban ceder cambiando `shortcut` entre la tecla y `tab_14`, sin deshabilitar el botón. Esa cesión no funcionó en los estados observados. El menú principal ya emplea un bloqueador con atajo fijo y `enabled` condicional, y Nueva partida recibió Intro en la misma sesión. Esto justifica aplicar ese mecanismo al destino; no prueba todavía su funcionamiento en el modal.

## Implementación

`tools/tutorial.py` mantiene fijo el atajo de cada bloqueador y controla su disponibilidad con `enabled`, evaluado a partir del estado vivo:

| Contexto activo, sin modificadores | Bloqueador de Intro | Bloqueador de Escape |
|---|---|---|
| Inicialización o ventana todavía no identificada | Habilitado | Habilitado |
| Título, introducción o recomendación del tutorial | Habilitado | Deshabilitado |
| Cerrar del tutorial | Deshabilitado | Deshabilitado |
| El modal acaba de desaparecer, antes de publicar el fondo | Habilitado | Habilitado |
| Resumen de Nueva partida | Habilitado | Habilitado |
| Atrás seleccionado, sin modal | Deshabilitado | Deshabilitado |
| Superficie inactiva | Deshabilitado | Deshabilitado |

Alt+C queda en un bloqueador independiente, activo durante Nueva partida, para conservar su protección cuando Intro cede. Los bloqueadores de las teclas simples se deshabilitan con Alt, Ctrl o Mayús. Empezar sigue sin Intro ni Alt+C.

Se conservan las asignaciones condicionales de los botones originales Cerrar y Atrás, sus callbacks nativos y sus condiciones de disponibilidad. No se ejecutan efectos de script ni se añaden copias de la acción de cierre. La selección de Atrás sigue siendo necesaria antes de volver al menú desde el fondo. El paso del estado del modal al resumen y el comportamiento con tecla mantenida requieren comprobación física: las pruebas de lógica no garantizan la precedencia del motor.

Se añade `bookmarks_alt_guard` a AACD1: once receptores de controles y tres observadores de estado. El manifiesto y `gui_diagnostic_started` identifican `guard_policy = fixed-shortcuts-live-enabled-v1`. Es la política generada, no una lectura universal del estado `enabled` del motor. Los getters de atajos continúan marcados como no validados.

Las variantes de investigación ahora parten de 0.1.6. En `root-escape`, el receptor inerte de la raíz se habilita mientras está activa Nueva partida, incluso con modal, para que pueda seguir contrastando recepción. No cierra y el instalador habitual sigue rechazando variantes distintas de `baseline`. Las otras variantes conservan las diferencias descritas en [el diagnóstico anterior](diagnostico-despacho-0.1.5.md#variantes-aisladas).

## Comprobaciones

Ejecutado contra la instalación local de CK3 1.19.0.6; el generador verificó sus cinco hashes de contrato:

```powershell
python -B -m unittest discover -s tests -v
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
python -B tools/build_mod.py --output out/cesion-atajos-0.1.6
```

- **45 pruebas Python aprobadas.** Seis nuevas comprueban los contextos de los callbacks reales fallidos, separación de Alt+C, estados de texto/cierre/resumen/retorno, transición del modal, desactivación, modificadores y conservación de condiciones nativas. El evaluador no simula registro o despacho de atajos de CK3.
- **15 pruebas de instalación aprobadas**, exclusivamente en perfiles desechables bajo `runtime/dev-install-tests/3facc97a-02e7-42ee-b7c6-cc119dee1931`. Se conserva el inventario de archivos de 0.1.5.
- Payload preparado en `out/cesion-atajos-0.1.6`, sesión `f50cae26-8d85-4483-b5d0-fff29de617f7`. Los lanzadores generan otra identidad al instalar/arrancar. [Manifiesto y hashes de entrega](evidencia/cesion-atajos-0.1.6.json).

No se arrancó otra sesión, no se truncaron logs y no se ejecutó la sonda de cierre por animación. La instalación base y el perfil habitual no se modificaron.

## Validación restante

Cuando la bienvenida vuelva a aparecer de forma nativa, probar Escape por separado: se espera cierre del modal sin regresar también al menú. No modificar preferencias para forzarla. Quedan además tecla mantenida, modificadores, pérdida de primer plano y nueva sesión.

El criterio de éxito incluye callback **y** transición observada. Si el bloqueador deja de recibir pero el cierre sigue sin callback, el siguiente dato pendiente será la asignación o precedencia del botón nativo; no repetir el saludo de voz ni la sonda interna como demostración del recorrido.

Estados: **investigado** el receptor incorrecto en 0.1.5; **implementada** la cesión mediante `enabled`; **comprobados técnicamente** generación y pruebas; **confirmados por el jugador con lector** Intro, cierre, resumen, protección de Empezar y retorno. Escape y los casos de robustez indicados siguen pendientes.
