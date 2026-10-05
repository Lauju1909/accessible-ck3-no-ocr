# Shift+V sobre personajes destacados — 0.1.30

Instalada en el perfil habitual. Pasan 177 pruebas Python y 23 de
instalación/reversión; verificados 17 archivos y registros conservados.
Evidencia: [tooltip-destacados-0.1.30.json](evidencia/tooltip-destacados-0.1.30.json).
Pendiente de confirmación del jugador con teclado y lector.

Shift+V consulta `BookmarkCharacter.GetTooltip` del personaje enfocado en la
lista Personajes destacados de Nueva partida. No depende de
`GameSetup.GetSelectedCharacter`, no llama a `SetSelectedCharacter` y no
simula ratón ni activa el botón original. Intro conserva la selección y
Alt+V conserva la lectura por campos del seleccionado.

Se utiliza el contexto de cada fila del modelo vivo
`GameSetup.GetSelectedBookmarkCharacters`. El receptor requiere la identidad
enfocada, lista preparada, contexto y generación vigentes, visibilidad,
sesión correcta y ventana efectiva sin modales. Solo acepta Shift+V, sin
Ctrl ni Alt. Captura y publica AAC5 dentro del callback, sin diferir una
consulta que pudiera terminar atribuida a otra fila. La identidad del mensaje
es `aac_character_tooltip/<escenario>:<título>`. El diagnóstico independiente
registra el callback `bookmark_tooltip`.

Dentro de la ficha permanece el receptor de Shift+V para el relacionado
enfocado. Ambos contextos son excluyentes. El tooltip es texto del motor;
no se construye a partir de la captura ni se añaden datos históricos.

Prueba con lector: cerrar CK3, ejecutar `dev_start_character_details.bat`,
entrar en Nueva partida y recorrer Personajes destacados. Antes de pulsar
Intro, pulsar Shift+V. Bajar a otro personaje y repetir: debe describir al
nuevo enfocado sin cambiar la selección del juego. Intro y Alt+V deben
seguir funcionando; dentro de Relacionados, Shift+V debe describir al hijo.

Pruebas de lógica: consulta sin selección, repetición, identidad distinta,
lista no preparada, modal, sesión y generación caducadas; mensaje real
decodificado por AAC5. No sustituyen la prueba física del nuevo receptor ni
certifican todos los formatos posibles del tooltip. No se arrancó CK3.
