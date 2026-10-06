# Revisión de la prueba de 0.1.48

Sesión `77e73d08-e701-4798-a28d-88e2649b3843`. Se registran 128 anuncios
Tolk aceptados, 116 controles y ocho transiciones de ventana. No hay errores
de protocolo, rechazos de voz, errores GUI ni animaciones vacías. Stderr
está vacío y los contadores de diagnóstico no están saturados.

La ficha de Méng Shìlóng de Nanzhao, ID 15442, publica género, orientación
sexual, ausencia de nombre de nacimiento distinto, rasgos y descripciones
completas. Shift+V publica su información general. También se observa la
ficha del titular de Fujian, ID 10033, con género, orientación, estado de
nombre de nacimiento y rasgos. No se observan ubicación/información adicional
como controles individuales; no extender a ellos la confirmación de lectura.

Los dos anuncios Cargando pertenecen a la reconstrucción del navegador
geográfico; hay controles posteriores, sin carga detenida de rasgos ni avisos
de fallo de selección. Los errores nativos corresponden a tutorial, historia
de personajes, sucesión y religión, según sus ubicaciones en archivos del juego.

Queda un defecto menor de presentación en la voz de las descripciones:
el significado del icono repite su etiqueta precedente, como «Administración:
Administración», y puede quedar pegado, como «refinadoRefinado». Los mensajes
se aceptan y conservan sus efectos, pero esta repetición/concatenación debe
corregirse. Por ese pendiente no se da por cumplida la condición anterior
de commit sin bugs.

Véase [la evidencia JSON](evidencia/validacion-ficha-0.1.48.json).
La revisión no acredita campaña ni fichas individuales de cónyuge/heredero.
