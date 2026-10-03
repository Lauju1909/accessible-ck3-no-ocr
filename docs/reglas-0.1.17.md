# Reglas: lectura, edición, Aplicar y comprobación — 0.1.17 experimental

Actualización: **recorrido confirmado por el jugador** en la sesión `046c7454`.
El log confirma dos inventarios de 81 reglas y coincidencias al reabrir para ocho
reglas. Quedan 41 errores de descripción; no hay cobertura completa de lectura.
Véase [validación y continuación 0.1.18](navegacion-reglas-0.1.18.md).

Preparación anterior del 3 de octubre de 2026. Estado entonces: **implementado**; los resultados de
pruebas técnicas se registran en [la evidencia](evidencia/reglas-0.1.17.json): **117 pruebas Python (14 nuevas de reglas) y 21 de instalación aislada aprobadas**. Generación del payload y `git diff --check` correctos. **Pendiente de
ejecución viva y confirmación del jugador con teclado y lector.** La evidencia
de identidades de 0.1.16 no valida por extensión estas acciones nuevas.

## Recorrido implementado

Desde Nueva partida, llegar a Opciones, enfocar Reglas y pulsar Intro. La ventana
anuncia la ayuda. Abajo entra en la lista; durante el inventario anuncia carga.
La identificación completa de 0.1.16 tardó unos 12 segundos en su prueba viva;
la latencia de esta versión aún no está medida en CK3. Mientras carga, Abajo
permite llegar a Aplicar (no disponible) y Cerrar. No se encolan movimientos por
filas durante esa carga: esperar al anuncio de una regla para recorrerlas.

- Arriba/Abajo recorre las reglas visibles, conservando el orden del modelo vivo.
  Arriba desde la primera vuelve a la ayuda; Abajo desde la última llega a Aplicar,
  y otro Abajo llega a Cerrar. Arriba permite volver desde estas acciones.
- Cada regla anuncia su nombre, valor, descripción y aviso de bloqueo de logros
  cuando corresponde. Un estado no editable conserva lectura y explica el límite.
- Izquierda/Derecha solicita el ajuste anterior/siguiente mediante `GuiGameRule.Prev`
  y `Next`. El adaptador espera un pulso posterior para leer el resultado. Durante
  esa observación no admite otra edición; anuncia también si el valor no cambió.
- Intro sobre Aplicar ejecuta `JominiGameRules.ApplySettings` y `Hide`, conservando
  las condiciones originales de edición. El retorno usa la pila existente.
- El jugador reabre Reglas desde Opciones. Se reconstruye el inventario en una
  generación nueva y se restaura la regla enfocada por identidad. Para cada regla
  editada, al enfocarla se compara su clave de ajuste viva con la esperada y se
  anuncia coincidencia o discrepancia. No se reaplica automáticamente ningún cambio.
- Cerrar conserva `Hide`, con Intro o Escape únicamente sobre ese control. No se
  presenta como Cancelar ni se promete que descarte cambios.

Aplicar no guarda un preajuste con nombre ni una partida. La comprobación cubre
reapertura en la misma sesión de Nueva partida, no persistencia tras reiniciar CK3.
Categorías, preajustes, restablecer valores, conmutación de Ironman e inicio de
campaña siguen fuera de esta entrega. Empezar conserva sus protecciones.

## Implementación y contratos

- `tools/rules_inventory.py` amplía el escáner de identidades de 0.1.16 con un mapa
  de posiciones temporales y claves, comprobación de duplicados y recuperación
  del cursor por identidad. La lista debe estar completa y sin ambigüedades para
  habilitar acciones. Tamaño y ambos componentes de categoría se revalidan.
- `tools/rules_accessibility.py` genera los receptores y productores en el contexto
  de `JominiGameRules.GetVisibleSettings`. Extrae los callbacks de las flechas de
  la GUI original y verifica su condición. Usa los nombres, descripciones e iconos
  del ajuste vivo. `GameRuleSetting.GetKey`, declarado en el volcado de tipos local,
  permite comparar ajustes sin utilizar nombres traducidos.
- Las claves de ajustes proceden de las definiciones protegidas por hash. Una
  clave desconocida, un cambio de objetos o un inventario interrumpido deshabilita
  la edición. Tras 60 segundos sin completar, se anuncia inventario no disponible
  al enfocar la lista. Cerrar sigue disponible. Reabrir permite otro inventario.
- Los atajos permanecen fijos; la competencia se gobierna con `enabled`. No se
  cambia ningún receptor a `tab_14`. El foco modal y las condiciones se comprueban
  antes de la acción y al publicar resultados diferidos.
- AAC6 extiende AAC5 con clave actual, anterior, esperada, resultado, correlación
  de solicitud y generación de Aplicar. `companion/control_model.py` rechaza claves
  desconocidas, comparaciones contradictorias y verificaciones en una generación
  que no sea posterior a Aplicar. `control_state` conserva esta evidencia en
  `reader.jsonl`; las transiciones permanecen en `window_transition`.
- La entrada en una nueva sesión de Nueva partida limpia expectativas, solicitudes
  y foco guardado. La compañera sigue siendo receptora; no envía teclas ni órdenes.
  No se añaden dependencias, binarios ni archivos nuevos a su inventario instalado.

## Comprobación técnica y prueba viva

Comandos de preparación:

```powershell
python -B -m unittest discover -s tests -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
python -B tools/build_mod.py --output out/reglas-0.1.17
git diff --check
```

Las pruebas nuevas ejecutan los callbacks generados en el evaluador y usan las
81 reglas de la instalación de referencia. Cubren cambio y ausencia de cambio,
varios ajustes, Aplicar, coincidencia/discrepancia al reabrir, nueva generación,
restauración tras reordenar o desaparecer una regla, estado no editable,
modificadores, modal hijo, contexto cambiado, datos parciales, duplicados, lista
vacía, caducidad y aislamiento de nueva sesión. **No simulan el registro físico
de atajos de CK3 ni demuestran audición.**

Para validar con el jugador: con CK3 cerrado y NVDA abierto, `dev_start.bat`
generará e instalará esta versión mediante el procedimiento habitual. Entrar
en Nueva partida y abrir Reglas. Anotar una regla y su valor A; cambiarlo por
teclado y escuchar B. Recorrer hasta Aplicar, pulsar Intro una vez, comprobar
retorno a Opciones y reabrir. La misma regla debe anunciar B y coincidencia.
Repetir con otro ajuste y, cuando la regla lo permita, restaurar A por el mismo
recorrido. Revisar `session.json` y `reader.jsonl` de esa ejecución, incluidos
`key_input`, `control_state` y `window_transition`.

Comprobar además pérdida de primer plano, modificadores, tecla mantenida,
cierre repetido y ausencia de acciones del fondo. Documentar cualquier tecla
absorbida durante una edición pendiente; no declarar fiabilidad por los tests
aislados. La entrega no inicia CK3 ni instala en el perfil habitual por sí misma.
