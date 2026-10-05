# Reversión de los últimos filtros — 0.1.38

El 5 de octubre de 2026 el jugador pidió revertir la ampliación de 0.1.37
porque había filtrado demasiado. Se recupera la política de 0.1.36:
130 regiones visibles y 570 exclusiones iniciales.

Vuelven los nueve terremotos, `world_*`, `*_jure_region`, `paddy_fields_region`
y las regiones vacías, incluidos los mares. Las exclusiones iniciales por
clave se conservan. La revisión de nuevos filtros queda pendiente de una
nueva decisión del jugador.

Pasan 29 pruebas geográficas, incluidas comprobaciones explícitas de las
categorías restauradas, navegación, lista vacía y retorno. El manifiesto generado
tiene una geografía y unos contratos semánticos idénticos a los del payload
0.1.36 conservado. No se repitió la suite general; la comprobación se centró en
la reversión y en esa equivalencia.

Instalada 0.1.38 en el perfil habitual de OneDrive con CK3 cerrado, sesión
`04d44a3d-d09f-4000-b28c-5a205d7953f7`. Se verificaron los 19 archivos contra
el recibo y las fuentes de instalación. La nueva versión permite distinguir
la reversión en los registros. Pendiente de prueba física con teclado y lector.

[Evidencia y hashes](evidencia/reversion-filtros-0.1.38.json).
