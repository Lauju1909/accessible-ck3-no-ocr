# Ampliación del filtro de regiones — 0.1.37

**Revertida en 0.1.38 a petición del jugador por filtrar demasiado.** Véase [reversión](reversion-filtros-0.1.38.md). El resto conserva la evidencia histórica.

El jugador pidió el 5 de octubre de 2026 ocultar también los terremotos,
`world_*`, `*_jure_region` y `paddy_fields_region`. Aclaró que las regiones
sin subregiones deben ocultarse cuando no contienen ningún territorio navegable;
las que conducen directamente a reinos, ducados o condados deben permanecer.

## Resultado

Quedan 13 regiones visibles de las 700 definiciones originales. Se excluyen
687 en total: 663 por clave y otras 24 por carecer de condados alcanzables.
Los nueve terremotos quedan excluidos; dos de ellos también coinciden con
`world_*`. Todos los filtros se aplican en la raíz y los niveles interiores,
sin depender del nombre localizado.

Se conserva el criterio territorial de 0.1.36: se calcula primero la pertenencia
completa, se validan las referencias y después se construyen los menús visibles.
Una cadena de subregiones vacías tampoco se muestra. Los territorios de grupos
ocultos siguen disponibles desde los grupos admitidos que originalmente los
contenían. El conteo de compatibilidad con el motor continúa siendo 700.

Permanecen `sea_atlantic_ocean`, `sea_north_atlantic`, `sea_mediterranean_sea`
y `sea_black_sea`: el contrato local asigna a las cuatro el condado `c_magadha`,
mediante sus provincias y subregiones originales. Se aplica la condición pedida
de territorio navegable, sin inventar una clasificación por el nombre del mar.
Mar Báltico, canal de la Mancha y mar de Irlanda sí quedan ocultos.

## Comprobaciones

Pasan 29 pruebas geográficas y 208 pruebas Python en la suite general.
Instalada en el perfil habitual de OneDrive con CK3 cerrado, sesión
`a2287ed0-41af-4ae3-8395-4bcc9385c0fb`. Se verificaron los hashes de los
19 archivos instalados contra el recibo y sus fuentes. El manifiesto contiene
13 regiones raíz, 249 menús, 837 entradas y cero contratos de regiones excluidas.
[Evidencia](evidencia/filtrado-regiones-0.1.37.json).

Las pruebas geográficas comprueban las nuevas claves y sus límites, los 13
elementos reales, la ausencia de regiones vacías en cualquier nivel y que cada
región admitida conserva exactamente sus condados. Una prueba adicional cubre
cadenas vacías y regiones que acceden a territorios a través de grupos ocultos.
Se mantienen las pruebas de navegación, retornos, listas totalmente filtradas,
conteos del motor y nombres en distintos idiomas mediante el evaluador.

Comandos:

```powershell
python -B -m unittest discover -s tests -p test_geography.py -q
python -B -m unittest discover -s tests -q
```

Pendiente de confirmación física de 0.1.37 con teclado y lector. Las pruebas
del evaluador no acreditan una ejecución de CK3 en otros idiomas.
