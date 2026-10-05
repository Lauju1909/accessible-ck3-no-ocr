# Regiones con nombres técnicos — 0.1.39

El jugador aclaró que «world_*» se refería al nombre anunciado literalmente,
como `world_asia_shiwei_steppe` o `world_africa_north_east`. Britania,
Germania y Europa occidental deben conservarse aunque sus claves originales
empiecen por `world_`. La ampliación 0.1.37 había interpretado ese criterio
como un prefijo de clave; se revirtió en 0.1.38.

## Clasificación comprobada

Se revisaron todos los archivos YML de localización de CK3 1.20.0.3 en inglés,
francés, alemán, japonés, coreano, polaco, ruso, chino simplificado y español.
Los nueve idiomas coinciden en diez claves de región `world_*` sin localización:

- `world_africa_north_east`
- `world_africa_north_west`
- `world_asia_and_india`
- `world_asia_khitan_steppe`
- `world_asia_north_east_and_korea`
- `world_asia_north_east_and_korea_weak_earthquake_region`
- `world_asia_shiwei_steppe`
- `world_asia_southeast_islands_weak_earthquake_region`
- `world_atlantic`
- `world_horse_buildings_in_hills_and_mountains`

Se excluyen estas claves concretas mediante `TECHNICAL_WORLD_REGIONS`,
sin un filtro general por prefijo `world_`. La prueba contra los archivos del
juego verifica la lista completa en cada idioma y debe revisarse si cambia
el contrato de versión. No se comparan nombres españoles para decidir.
Los nombres admitidos siguen leyéndose del motor.

El log de la sesión `4b1d72f2-0ee5-4574-91d1-b1287261d52f` contiene el
anuncio de `world_asia_shiwei_steppe` en la posición 45 de 130, aceptado por
Tolk. Las localizaciones de Britania, Germania y Europa occidental están
presentes en los nueve idiomas. Las pruebas de idioma son estáticas y mediante
el evaluador; no acreditan nueve recorridos físicos con CK3.

## Resultado

Quedan 77 regiones visibles de las 700 originales y 623 excluidas. Sobre las
570 exclusiones iniciales se añaden nueve terremotos, once claves terminadas
en `_jure_region`, `paddy_fields_region`, ocho nombres técnicos `world_*`
adicionales y 24 regiones sin territorios navegables. Las otras dos claves
técnicas `world_*` ya están incluidas entre los terremotos.

El criterio de vacío, aclarado por el jugador, conserva regiones que conducen
directamente a reinos, ducados o condados. Elimina regiones sin condados
alcanzables y cadenas de subregiones vacías. Mar Báltico, canal de la Mancha
y mar de Irlanda desaparecen. Las cuatro agrupaciones marítimas con
`c_magadha` en el contrato original conservan sus entradas navegables.

Los territorios de una agrupación oculta siguen dentro de las regiones
admitidas que los contienen. La pertenencia original, el regreso por identidad
y la comprobación de las 700 definiciones del motor se conservan.

## Comprobaciones

Pasan 209 pruebas en la suite general. Instalada 0.1.39 con CK3 cerrado en el
perfil habitual de OneDrive, sesión `76eacde6-5987-46ba-8600-35a884a7dba2`.
Verificados los 19 archivos contra el recibo y las fuentes de instalación.
El manifiesto contiene 77 regiones raíz, 1.295 menús y 5.050 entradas; no
contiene contratos de regiones excluidas. Los tres ejemplos traducidos del
jugador están presentes en los contratos instalados.
[Evidencia, clasificación y hashes](evidencia/filtrado-nombres-tecnicos-0.1.39.json).

Pasan las 30 pruebas geográficas, incluida la igualdad de la clasificación
en los nueve idiomas, la conservación de los tres ejemplos traducidos y la
exclusión de los dos ejemplos técnicos señalados por el jugador.

```powershell
python -B -m unittest discover -s tests -p test_geography.py -q
python -B -m unittest discover -s tests -q
```

Pendiente de confirmación física de 0.1.39 con teclado y lector.
