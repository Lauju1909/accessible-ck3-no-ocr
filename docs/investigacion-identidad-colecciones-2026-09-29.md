# Identidad y navegación de colecciones en Nueva partida

Investigación estática del 2026-09-29 sobre CK3 **1.19.0.6 (Scribe)**. Esta revisión no modifica el mod, no instala archivos y no ejecuta una partida. Su objetivo es resolver, hasta donde permiten las fuentes, el bloqueo de identidad de fechas, escenarios y personajes descrito en [nueva-partida.md](nueva-partida.md).

## Resultado

**Actualización posterior comprobada:** la revisión `.4`, sesión `51a70912`, resolvió identidades de grupos, escenarios y personajes y reconstruyó las fichas al cambiar de `bm_1066_rags_to_riches` a `bm_1066_hastings`, sin errores de transporte o GUI. La cadena correcta termina en `BookmarkCharacter.GetLandedTitleTemplate.Self`. Véanse [resultado y límites](resultado-sonda-colecciones-2026-09-29.md) e [informe](evidencia/colecciones-51a70912-revision4.json). Las conclusiones estáticas y el fallo inicial siguientes se conservan como historial.

Actualización de ejecución: la primera sonda instalable fue rechazada por el motor al evaluar `BookmarkCharacter.GetLandedTitleTemplate` y no publicó filas. La identidad candidata de personajes queda **sin validar y bloqueada**, aunque figure en el volcado estático. Véase [resultado vivo y diagnóstico](resultado-sonda-colecciones-2026-09-29.md).

La GUI/script dispone de identidades estables candidatas para las tres colecciones principales de la pantalla:

| Colección | Identidad candidata | Estado |
|---|---|---|
| Grupos de fechas | Clave de `BookmarkGroup`, cotejada con `ObjectsEqual(BookmarkGroup.Self, GetBookmarkGroup(key))` | Contrato estático suficiente; evaluación viva pendiente |
| Escenarios | Clave de `Bookmark`, cotejada con `ObjectsEqual(Bookmark.Self, GetBookmark(key))` | Contrato estático suficiente; evaluación viva pendiente |
| Personajes destacados | Clave del escenario + clave de título, cotejando `BookmarkCharacter.GetLandedTitleTemplate` con `GetLandedTitpleTemplate(title_key)` | Viable para las fichas visibles de la instalación base; evaluación viva pendiente |

El nombre `GetLandedTitpleTemplate` conserva la errata declarada por el motor. No corregirla al formar una expresión.

Esta conclusión elimina la necesidad inmediata de identificar las fichas por texto traducido, posición visual o índice. No acredita todavía que las expresiones se evalúen correctamente dentro de cada fila viva ni que el método cubra contenido añadido por mods.

## Evidencia observada

Los volcados locales de tipos declaran:

- `GetBookmark(key) -> Bookmark` y `GetBookmarkGroup(key) -> BookmarkGroup`.
- `ObjectsEqual(Arg0, Arg1) -> bool`.
- `BookmarkCharacter.GetBookmark -> Bookmark`.
- `BookmarkCharacter.GetLandedTitleTemplate -> LandedTitpleTemplate`.
- `GetLandedTitpleTemplate(key) -> LandedTitpleTemplate`.
- `PdxGuiWidget.GetIndexInDataModel -> int32`.

La instalación define tres grupos: `bm_group_867`, `bm_group_1066` y `bm_group_1178`. Define 19 escenarios, todos agrupados en esta versión. Cinco dependen de `all_under_heaven`, dos de `khans_of_the_steppe` y uno de `landless_adventurer`. La GUI conserva además una rama separada para escenarios sin grupo, aunque la instalación base examinada no contiene ninguno.

Se analizaron las 110 entradas `character` de nivel superior de `00_bookmarks.txt`:

- 97 tienen `display` distinto de `no` y representan las fichas que pueden mostrarse según la definición base.
- Las 97 tienen `title`.
- Dentro de cada escenario, las 97 claves de título son únicas.
- Las trece colisiones de título pertenecen a entradas de prueba de animación con `display = no` en `bm_1066_iberia`.
- La entrada de creación `bookmark_china_1066_new_noble_family` también tiene un título propio, `c_nf_new_noble_dynasty`, y además `target_title = h_china`.

En `bm_1066_rags_to_riches`, correspondiente a la captura revisada, las cinco fichas visibles tienen títulos distintos: `d_munster`, `d_toscana`, `d_toledo`, `d_bohemia` y `d_apulia`. El orden de definición coincide con Murchad, Matilda, Yahya, Vratislav y Roberto. El texto visible puede variar por localización y forma de nombre; las claves técnicas no dependen de ello.

La GUI original usa `BookmarkCharacter.ShouldDisplay` en cada fila. En las definiciones base examinadas, el único campo que oculta personajes es `display = no`; las condiciones de DLC están en el escenario padre. Esta observación permite excluir de la tabla generada las trece entradas ocultas de prueba. No debe generalizarse a contenido de otros mods o versiones.

## Consecuencias para la navegación

`PdxGuiWidget.GetIndexInDataModel` es útil como posición transitoria para recorrer una colección, pero no satisface por sí solo el contrato de identidad. El índice puede cambiar al seleccionar otro escenario, filtrar u ocultar elementos. La identidad publicada debe ser la clave estable y la posición debe viajar por separado dentro de una generación de colección.

Para grupos y escenarios, las condiciones de disponibilidad pueden evaluarse desde objetos recuperados por clave. En particular, `GetBookmark(key).HasRequiredDLC` permite calcular qué escenario es visible sin depender de que una fila oculta reciba entrada.

Para personajes no existe un getter por clave de personaje. La alternativa candidata es generar, por escenario conocido, una tabla de claves de título y resolver cada fila con `ObjectsEqual`. Tras cambiar de escenario debe empezar una nueva generación, descartar las fichas anteriores y enfocar una identidad perteneciente al nuevo escenario.

La navegación propuesta sigue separando foco y selección:

1. Arriba/Abajo recorren fichas y anuncian nombre, título, estado seleccionado y dificultad.
2. Enfocar no llama a `SetSelectedCharacter`.
3. Intro sobre la ficha anunciada reutiliza la secuencia nativa: animación, `SetSelectedCharacter(BookmarkCharacter.Self)` y apertura de información.
4. Tras el callback se invalida la referencia anterior y se observa `IsCharacterSelected` antes de anunciar éxito.
5. La lectura detallada usa los getters evaluados de edad, gobierno, casa o dinastía, cultura, fe, dificultad, descripción y personajes relacionados.

No se debe usar la posición `position = { x y }` de las definiciones. Es disposición visual sobre el mapa, no identidad ni orden accesible.

## Compatibilidad visual

La solución candidata se inserta en las filas y botones originales. No requiere reemplazar el mapa, las tarjetas o sus callbacks. Un foco accesible puede activar las animaciones de resaltado de la fila, pero eso necesita una prueba específica: la animación original de hover también llama a `SetHoveredBookmarkCharacter` y cambia información visual. No se debe asumir que mover el foco accesible pueda ejecutar esos efectos sin consecuencias.

La interfaz de ratón puede conservarse porque la investigación no propone deshabilitar los controles originales. Los receptores de teclado añadidos deberán habilitarse solo en la sección y ventana efectivas. Cuando cedan Intro o Escape, se aplicará la regla confirmada en 0.1.6: mantener el atajo fijo y deshabilitar mediante `enabled` el receptor competidor.

## Límites y siguiente prueba

El análisis es estático. Todavía no demuestra:

- que `ObjectsEqual` con los tres getters globales se evalúe en el contexto vivo de las filas;
- que `GetIndexInDataModel` numere las entradas antes o después de aplicar `ShouldDisplay`;
- que el orden vivo coincida siempre con el orden de definición;
- que seleccionar otra fecha o escenario reconstruya la colección en el momento supuesto;
- que las identidades por título sigan siendo únicas con otros mods o versiones.

El siguiente experimento mínimo debe ser una sonda aislada, sin habilitar inicio de campaña. En una sola sesión debe publicar para cada fila visible: clave resuelta de grupo, clave resuelta de escenario, clave de título resuelta, índice, nombre evaluado, `ShouldDisplay` y estado seleccionado. Después debe cambiar una vez de escenario mediante su callback nativo, exigir una generación nueva y comprobar que ninguna identidad anterior se publique como perteneciente a la colección nueva.

La sonda debe registrar cada candidato desconocido o ambiguo como error y deshabilitar su activación. No debe caer a nombre, índice o coordenadas. Solo si la comparación de título falla o resulta ambigua en una fila visible quedará justificada una investigación nativa de identidad de `BookmarkCharacter`.

## Estado

- **Investigado:** contratos estáticos de claves, igualdad, títulos y visibilidad; inventario completo de las definiciones base.
- **Implementado:** nada en esta revisión.
- **Comprobado técnicamente:** unicidad de título dentro de cada escenario para las 97 fichas visibles de los archivos examinados.
- **Confirmado por el jugador con lector:** nada nuevo; conserva vigencia la cobertura de 0.1.6.
