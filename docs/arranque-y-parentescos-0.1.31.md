# Arranque principal y anuncios de parentesco — 0.1.31

Instalada en el perfil habitual. Pasan 177 pruebas Python y 23 de instalación
y reversión; verificados 17 archivos, sin arrancar CK3 ni cambiar sus registros.
[Evidencia técnica](evidencia/arranque-y-parentescos-0.1.31.json).

El jugador confirmó que 0.1.30 funciona perfectamente. La sesión `206ce0c0`
contiene consultas de tooltip de Harald, Guillermo y Malcolm; no hay errores
de protocolo observados en reader.jsonl. Esta confirmación corresponde a ese
recorrido, no a todas las pantallas o personajes del juego.

La ficha ya se generaba en la variante normal. La diferencia entre lanzadores
era la resolución del perfil: `dev_start.bat` llamaba directamente a
`dev-start.ps1`, mientras que el lanzador de ficha prefería la instalación
registrada de OneDrive. Esa misma resolución pasa ahora al arranque principal:
consulta Documentos, prefiere el perfil habitual si tiene recibo propio y
respeta siempre `-UserDir` explícito. El antiguo `dev_start_character_details.bat`
delega en `dev_start.bat`, conservando argumentos y código de salida.

No se abre el juego durante la preparación. Se comprobó la resolución real
con la cuenta del jugador, ejecutando solo el bloque que elige la ruta, y que
un `-UserDir` explícito se conserva. La cuenta aislada de herramientas devuelve
su propio UserProfile; no se tomó ese resultado como el perfil del jugador.

En Personajes relacionados, el anuncio empieza por el parentesco localizado
del motor, seguido del nombre y la edad: «hijo. Nombre, 25 años» o «hermano.
Nombre, 30 años». No se antepone «Relacionados» ni el nombre de la categoría.
Los paréntesis exteriores de GetRelation se retiran solo de ese campo; no
se traduce ni se infiere el parentesco. Nombre y edad se consultan en el mismo
objeto vivo del acompañante. No se usan las edades de la captura.

Shift+V conserva el tooltip nativo del enfocado, anunciado bajo el parentesco,
sin añadir otra copia del nombre/edad antes del texto original. Las flechas,
Re/Av Pág, Alt+V y Escape mantienen sus funciones.

Para probar: cerrar CK3, abrir NVDA y ejecutar `dev_start.bat`. Seleccionar un
personaje con Intro, Alt+V y Av Pág hasta los acompañantes. Comprobar los
anuncios de hijo/hermano y la edad; Shift+V debe conservar la información
completa. La nueva voz y el arranque completo por el principal quedan pendientes
de esta confirmación humana.

## Confirmación del jugador

El jugador confirmó «Perfecto» después de la sesión `c3b018d3`. Los 74 anuncios
Tolk fueron aceptados, sin errores de protocolo; error.log, gui_warnings.log y
reader.stderr.txt están vacíos. Se consultaron cuatro destacados, se leyó la
ausencia de acompañantes de Matilda y los anuncios de Brian (hijo, 18 años)
y Bébinn (tía, 77 años) en la ficha de Murchad. Diez transiciones de ventana
registradas. La revisión corrigió la referencia antigua Alt+I en metadatos
a Alt+V; no cambia la GUI ni el despacho probado.

[Evidencia de la sesión](evidencia/validacion-ficha-0.1.31.json). Esta confirmación
no se extiende a campaña, Empezar ni todas las localizaciones.
