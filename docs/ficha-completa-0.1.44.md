# Campos y descripciones de la ficha del gobernante — 0.1.44

La sesión `06b84385` abre la ficha de Harold II, 44 años, desde el reino
de Inglaterra. El motor publica los campos del mismo ID `32399`; Tolk
acepta nombre, edad, personalidad, rito, gobierno, dinastía, casa, lema,
título y heredero. Nueve errores de decodificación silencian cultura,
cónyuge, herencia y el tooltip. La captura muestra además tres rasgos que
todavía no estaban adaptados. La sesión acredita apertura y lectura de esos
campos; no acredita el orden de ducados ni la lectura corregida de esta versión.

## Correcciones

El decodificador admite los formatos concretos observados: enlaces numéricos
de personaje, cultura y título, y la marca tipográfica `L` sin punto y coma.
Conserva las etiquetas y retira solo metadatos. Enlaces desconocidos,
identificadores malformados y expresiones pendientes siguen rechazándose.
Los 28 mensajes capturados de la ficha pasan por el parser AAC5, incluyendo
los anteriormente rechazados, sin perder Ældgyth ni los títulos heredables.

Cultura usa `GetNameNoTooltip`; rito usa el adjetivo de `RITE_LOBBY_WINDOW`;
casa usa el nombre base del panel original. La dinastía utiliza también su
nombre base. Para Harold, las etiquetas esperadas son «anglosajona»,
«cristiana romana» y «Godwin». No se fijan estos valores en el código.

La lectura general de Shift+V obtiene orientación, género, ubicación,
encarcelamiento y nombre de nacimiento directamente del personaje. Antes,
`Localize` producía encabezados con valores vacíos por falta de contexto.
Se mantienen las condiciones originales de encarcelamiento y nombre regio.

## Campos añadidos

La categoría Identidad incorpora la dificultad de partida, obtenida de la
regla `difficulty`, y las dificultades adicionales del personaje cuando
`HasDifficultyInfo` las muestra en el panel. Se consultan sin editar ajustes.

La nueva categoría «Rasgos de personalidad» tiene «Rasgos» y «Descripción
de rasgos». Recorre `Character.GetTraitIndices` y aplica `Trait.IsPersonality`,
el mismo filtro de los iconos de esta pantalla. Cada descripción usa
`Trait.GetFullDescription(Character.Self, Character.GetRite.Self)`, como el
tooltip original, con su nombre y el contexto de personaje y rito. Los iconos
de las seis habilidades se anuncian por su significado, conservando efectos,
cantidades y signos. No se sustituyen rasgos por la personalidad resumida.

El búfer se publica completo y pertenece a ID, generación y tamaño de
colección. Cambio de propietario, retorno, colección parcial, vacío y timeout
tienen comportamientos distintos; nunca se anuncia una lista parcial como
completa. El contador del plazo se reinicia al reconstruir el búfer.

Re/Av Pág recorre categorías y Arriba/Abajo sus campos. Shift+V en Rasgos
lleva a sus descripciones; en los demás campos lee la información general,
que también incorpora esas descripciones. Shift+V desde geografía espera
a que se complete el búfer del titular seleccionado antes de publicarlo.
Alt+V repite el campo y Escape vuelve al mismo territorio.

## Evidencia

Pasan 234 pruebas generales (235,168 segundos) y 25 de instalación/reversión.
Tras los ajustes finales del búfer y de los iconos, pasan las 16 pruebas
pertinentes de ficha/texto/rasgos y las cuatro de iconos. La sesión de
instalación es `0cdd7c1e-56c1-4b70-bbc7-3a2d085e7f27`; verificados por hash
los 19 archivos del perfil habitual de OneDrive. CK3 estaba cerrado. No se
arrancó el juego ni se reiniciaron los registros de la sesión revisada.

Pasan las dieciséis pruebas enfocadas de ficha, texto nativo y rasgos, además
de las cuatro de iconos de descripción. Se comprueban textos reales,
colección vacía, exclusión de rasgos no visibles, descripciones, cambios de
persona/generación/tamaño, fallo de carga y cancelación del plazo anterior.
Los resultados de la suite general y de instalación se registran en
[la evidencia JSON](evidencia/ficha-completa-0.1.44.json).

La nueva lectura requiere una prueba física con teclado y lector. Las
descripciones se obtienen del motor, sin identificar iconos mediante imágenes.
La entrega no habilita el inicio de campaña.
