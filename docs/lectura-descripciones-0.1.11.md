# Lectura de descripciones de escenarios y personajes — 0.1.11

## Implementación

La fila viva de un escenario conserva `Bookmark.GetName` para el título y resuelve su descripción localizada mediante la identidad técnica ya verificada: `Localize('<clave>_desc')`. La implementación no selecciona el escenario enfocado para obtener el texto y no usa `GameSetup.GetBookmarkDescription`, que corresponde al escenario seleccionado. Las 19 claves de escenario de la instalación verificada tienen su correspondiente clave `_desc` en la localización base.

La fila viva de un personaje evalúa `BookmarkCharacter.GetDescription` en su propio contexto, la misma fuente que usa `frontend_bookmarks.gui` para la ficha original. Los grupos de fechas conservan descripción vacía porque `BookmarkGroup` solo expone el nombre en el contrato observado.

AAC4 añade la descripción al mensaje transaccional de cada fila. Nombre y descripción se separan mediante `AAC_DESCRIPTION`, por lo que ambos pueden contener barras. El receptor conserva párrafos, retira únicamente marcas tipográficas de CK3, rechaza expresiones sin resolver y no acepta texto de una fila oculta. AAC3 sigue admitiéndose sin descripción para poder leer mensajes anteriores que aún estén en el búfer.

Al construir el anuncio, la compañera mantiene nombre, posición, selección, disponibilidad y acción, y añade después el texto narrativo completo. La navegación sigue operando sobre la instantánea ya recibida; mover las flechas no selecciona controles ni vuelve a cargar la colección.

## Comprobaciones

- `python -B -m unittest discover -s tests -v`: 76 pruebas aprobadas.
- `powershell -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1`: 19 pruebas de instalación aislada aprobadas.
- Generación contra CK3 1.19.0.6: el payload contiene las 19 claves de descripción de escenarios, `BookmarkCharacter.GetDescription` y mensajes AAC4; `git diff --check` no detectó errores.

Las pruebas cubren fragmentación en cualquier byte UTF-8, barras dentro de nombre y descripción, párrafos, formato tipográfico, descripción ausente, texto sin resolver, filas ocultas, compatibilidad AAC3 y conservación del foco y la activación nativa.

## Límite de evidencia

La implementación está comprobada técnicamente, pero todavía no está instalada ni confirmada por el jugador con lector. La validación viva debe recorrer al menos un escenario y un personaje con varios párrafos, comprobar que una nueva flecha interrumpe el anuncio anterior y verificar que Intro continúa seleccionando exactamente el elemento anunciado sin alcanzar Empezar.
