# Ficha y personajes relacionados — 0.1.27

## Corrección posterior 0.1.28

El jugador confirmó escuchar los nombres de los hijos. La sesión `bd376690`
registró dos errores al entrar en los detalles: el motor había entregado los
tooltips, pero el decodificador rechazaba la marca de título U+0015 `T;`.
0.1.28 admite esa marca concreta sin eliminar su contenido. El mensaje real
ya se decodifica conservando ambos nombres, parentescos, edades (25 y 23),
cultura y rito. Pasan 18 pruebas enfocadas. Instalada en el perfil habitual;
pendiente de comprobación física con lector. No se arrancó CK3.

La historia y recomendación también fueron enviadas a Tolk en la sesión;
esto no certifica que se escucharan completas. Están en la categoría Historia,
anterior a Personajes relacionados: Re Pág vuelve a ellas. Abajo dentro de
Relacionados consulta sus tooltips, no el texto visual situado bajo los retratos.


Implementada e instalada en el perfil habitual de OneDrive. Pasan 174 pruebas
Python y 23 de instalación/reversión; verificados los 17 archivos gestionados.
No se arrancó CK3 y se conservaron los registros de la sesión anterior.
Evidencia: [personajes-relacionados-0.1.27.json](evidencia/personajes-relacionados-0.1.27.json).

Se amplía la ficha de destacados de Nueva partida con la colección viva
`BookmarkCharacter.GetRelatedCharacters`: nombres, parentescos y tooltips de
los acompañantes que CK3 muestra junto al retrato. No representa todos los
hijos o familiares del personaje; no se consulta historia ni se deducen datos
de una imagen. También se añaden los lemas de dinastía y casa, condicionados a
la existencia de esos objetos.

## Teclado y lectura

Con CK3 cerrado y NVDA abierto, ejecutar `dev_start_character_details.bat`.
En Nueva partida, recorrer Personajes y seleccionar con Intro. Alt+I abre la
lectura; Av Pág recorre Identidad, Cultura/rito/gobierno, Linaje/títulos,
Historia y Personajes relacionados. En esta última categoría:

- La primera lectura enumera los nombres y parentescos, de forma breve.
- Abajo consulta los tooltips completos de esos acompañantes en el orden del
  modelo del juego; Arriba regresa a los nombres. Es lectura conjunta de la
  colección, no navegación individual ni selección de un hijo.
- Alt+I repite; Escape vuelve a la navegación de Nueva partida.

Probar Svend en 1066, «El destino de Inglaterra», contrastando los dos hijos
de la captura; después cerrar, seleccionar otro personaje y volver a entrar.
Comprobar también alguien sin acompañantes: debe anunciar que no hay
personajes relacionados en esa ficha. Los lemas se consultan con flechas en
Linaje y títulos. No se recorta la historia para abreviar la voz.

## Implementación y límites

Se reutilizan AAC5, la identidad del personaje seleccionado, las generaciones
de ventana y Tolk. El listado se prepara en un búfer y solo se publica al
completar todos los elementos. El índice del modelo serializa el recorrido;
no se usa como identidad persistente de una persona. La identidad semántica
pertenece al campo colectivo `related` o `related_details` del seleccionado.
El número de elementos procede del motor, sin límite fijo de dos.

Cambiar de propietario, generación, número de elementos o reabrir la ficha
invalida el búfer. Un plazo de tres segundos distingue carga incompleta de
colección vacía. No se publica la parte acumulada como si fuera completa.
Los textos siguen pasando por el decodificador habitual, que rechaza las
expresiones sin resolver y los mensajes demasiado largos.

La GUI original `frontend_bookmarks.gui:1706,1778` declara la colección y sus
retratos. `BOOKMARK_RELATED_CHARACTER` usa `GetName` y `GetRelation`; el
tooltip del retrato usa `GetTooltip`. La plantilla `bm_portrait` vacía el
callback izquierdo: no se inventa una acción para abrir o seleccionar al hijo,
ni se simulan clics. Se mantienen los bloqueadores del fondo mediante `enabled`.

Comprobación técnica: pruebas del generador y decodificador, colección vacía,
publicación atómica, cambio de propietario, callback atrasado, modal y timeout;
contraste de los getters con GUI/localización instaladas. Esto no prueba el
despacho físico ni la evaluación viva de los nuevos getters. Pendiente de
confirmación del jugador con teclado y lector.

El fallo de localización del subtítulo observado en 0.1.25 sigue pendiente;
no se sustituye por información inventada. Historia y recomendación siguen
siendo el texto conjunto que devuelve CK3. Empezar, ficha de campaña, rasgos,
habilidades, enlaces a conceptos y menú de interacciones no se implementan
en esta entrega.
