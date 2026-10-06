# Fichas según la pantalla — 0.1.43

Implementada e instalada el 5 de octubre de 2026 para CK3 1.20.0.3.

## Diagnóstico

Las capturas del jugador muestran dos superficies originales distintas. En
destacados, Svend tiene historia, recomendación y acompañantes, obtenidos de
`BookmarkCharacter`. En «Elegir otro personaje», Leofwine tiene la ficha del
gobernante del mapa, con señor y heredero, obtenida de
`LobbyView.GetSelectedPlayable.GetCharacter`. Las imágenes sirven para
entender esa organización; no intervienen en la lectura del mod.

La sesión `58c8d863-b5f6-489c-9e19-98eb4d4343ee` registra intentos con ambos
atajos en destacados. Después de Shift+V, Harald aparece seleccionado; tras
Alt+V también se observa la selección de Svend. Sin embargo, se publican
cinco avisos de selección no confirmada y ninguna transición a la ficha.
Esta sesión no contiene un recorrido del lobby: no demuestra un conflicto
entre receptores de ambas pantallas.

Se localiza un bloqueo concreto en la comprobación posterior a seleccionar:
exigía `aac_bm_dispatch == ''`. El transporte conserva ahí el último anuncio
enviado para deduplicarlo. No es un buzón pendiente y normalmente no se vacía.
Una prueba con el emisor real reproduce el fallo de ambos atajos antes de la
corrección. Se retira solo esa condición; siguen las comprobaciones de
selección nativa, identidad enfocada, escenario, sesión, generación, colección
completa y modalidad.

## Comportamiento

| Lugar | Alt+V | Shift+V |
|---|---|---|
| Lista de destacados | Selecciona la fila enfocada y abre su ficha de destacado. | Selecciona esa fila y lee `BookmarkCharacter.GetTooltip`. |
| Ficha de destacado | Repite el campo. | Lee el tooltip del destacado; en Relacionados, el del acompañante enfocado. |
| Título en geografía | Selecciona al titular y abre su ficha de gobernante. | Selecciona al titular y lee la información nativa de `Character`. |
| Ficha de gobernante | Repite el campo. | Lee la información de ese gobernante. |

Las regiones y los títulos sin titular no seleccionan personajes. La
navegación conserva Enter para descender y Escape para regresar al territorio.
La ficha del lobby queda ligada al personaje seleccionado por el motor,
comprobando todavía que su ID coincide con el titular consultado. Añade
«Señor» con las condiciones del retrato original, incluido «Sin señor»
cuando no corresponde. No reutiliza historia ni acompañantes del destacado.

La pantalla de destacados se deshabilita cuando el lobby está activo; el
lobby se deshabilita si la pantalla de destacados aún figura activa. Los
atajos mantienen asignaciones fijas y la cesión se hace mediante `enabled`.
Se prueban también marcas antiguas y publicaciones del fondo.

La ayuda visual distingue ahora exploración geográfica y ficha de gobernante.
En destacados, navegar o repetir un campo después de Shift+V recupera la
lectura por campos sin que el campo anterior interrumpa el tooltip. Intro
también cancela una consulta pendiente y su aviso de fallo.

Los plazos de selección usan un reloj por superficie con intervalos de
0,26 segundos, hasta veinte intervalos. Cada nueva solicitud reinicia el
contador. Un temporizador antiguo ya no puede hacer caducar una petición
posterior. No reintenta acciones ni abre la ficha del seleccionado anterior.

## Comprobaciones y alcance

Pasan 228 pruebas Python (`python -B -m unittest discover -s tests -q`) y
25 de instalación/reversión (`tests/test-dev-install.ps1`). Se generó e
instaló la sesión `a238d5fb-ac52-4256-b60e-ee859e31a39b` en el perfil habitual
de OneDrive, con CK3 cerrado. Se verificaron por hash los 19 archivos del
recibo. No se arrancó el juego ni se reiniciaron los registros de la sesión
del fallo; su hash se conserva en la evidencia.

La evidencia y los resultados de entrega se guardan en
[el JSON de esta versión](evidencia/fichas-por-contexto-0.1.43.json).
Las pruebas cubren el fallo del transporte, seleccionado A/foco B, cancelación
y nueva solicitud, exclusión de receptores, proveedores distintos, señor,
retorno al territorio, tooltip del destacado y acompañantes.

La corrección requiere una nueva prueba física con teclado y lector. La
selección observada en la sesión anterior no acredita la lectura corregida.
No se modifica el orden territorial de 0.1.42 ni se habilita Empezar. Los
rasgos gráficos y las habilidades del gobernante siguen fuera de los campos
adaptados; no se presenta esta ficha como cobertura completa de la pantalla.

Para comprobarla: ejecutar `dev_start.bat`, enfocar otro destacado sin Intro,
usar Alt+V, volver con Escape y usar Shift+V. Después, entrar en «Elegir otro
personaje», abrir geografía con G y repetir ambos atajos sobre un titular.
La ficha debe corresponder a esa pantalla y a ese personaje, y Escape debe
recuperar la fila de origen.
