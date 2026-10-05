# Filtrado de regiones — 0.1.36

Petición del jugador del 5 de octubre de 2026: retirar agrupaciones técnicas
concretas del navegador, independientemente del idioma seleccionado en CK3.
El último commit de referencia era `e81662e`.

## Evidencia y alcance

El log actual de la sesión `c0f9d43d-811b-4267-8003-80ade2498882` anuncia
un total de 700 regiones. Su registro completo contiene 816 anuncios de filas
de la lista raíz y 610 claves distintas recorridas. Por ejemplo,
`region_amur_river_region` se anuncia como «Río Amur, 8 de 700» y
`region_custom_aragonese` como «Aragón, 158 de 700». El nombre localizado
no permite reconocer de forma fiable las categorías que deben ocultarse.

Se excluyen por prefijo `hunt_animal`, `custom_`, `seasonal_region`, `et_867`,
`et_1066`, `et_1178`, `tgp_`, `material_`, `graphical_`, `special`,
`ghw_region_`, `dlc_`, `heritage_`, `mpo_` y `cp4_`; por sufijo
`_nomad_area` y `_river_region`; y por clave exacta `global_flood_region`.
La instalación verificada contiene 570 coincidencias, incluidos 32 ríos,
y deja 130 regiones visibles. Mares y regiones de terremotos permanecen,
pues no forman parte de las exclusiones solicitadas.

## Implementación

`tools/geography_inventory.py` aplica una política central por clave original
al construir todos los menús. Conserva el orden de las regiones admitidas.
Las subregiones ocultas se omiten; sus descendientes visibles se incorporan
al menú padre sin repetir una misma clave. Sus condados que no estén cubiertos
por otra subregión visible se agrupan por reino y ducado dentro del padre.
No se añaden condados exteriores a su pertenencia regional original.

En los datos reales, tres regiones conservadas hacen referencia directa a
agrupaciones excluidas: `world_innovation_elephants`, `israel_region` y
`paddy_fields_region`. Las pruebas comprueban que todas las regiones conservadas,
incluidas estas tres, permiten alcanzar exactamente sus condados originales.

El inventario completo sigue validándose antes del filtrado: hashes, referencias
y ciclos. `GetAllGeographicalRegions` se compara con 700; la posición y los
movimientos se calculan sobre los menús visibles. El manifiesto registra
`regions`, `visible_regions` y `excluded_regions` con la regla de cada exclusión.

Los nombres de las regiones admitidas siguen evaluándose en CK3. El filtro
no consulta traducciones y no añade soporte multilingüe a los mensajes propios
del mod, que siguen en español.

## Verificación

Pasan 207 pruebas Python y 25 pruebas de instalación y reversión. Instalada
0.1.36 en el perfil habitual de OneDrive con CK3 cerrado. Se verificaron los
19 archivos gestionados contra el recibo y sus fuentes (payload generado y
archivos de la compañera y DLL del repositorio), sesión
`85ebc714-e367-499e-ab85-d5923856d2a5`.
El resultado contiene 1.432 menús, 5.502 entradas, 130 contratos de región raíz
y cero contratos de regiones excluidas en cualquier nivel.
[Evidencia y hashes](evidencia/filtrado-regiones-0.1.36.json).

Las pruebas cubren los patrones solicitados y sus límites, referencias inválidas
en regiones ocultas, descendientes compartidos, conservación de territorios,
ausencia de entradas excluidas en todos los menús y contratos, conteos visibles
y del motor, navegación, retorno por identidad y lista completamente filtrada.
Se comprueba la publicación con nombres en español, inglés, alemán y chino
mediante el evaluador de expresiones; esto no es una ejecución de CK3 en esos idiomas.

Comandos de validación:

```powershell
python -B -m unittest discover -s tests -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
```

La prueba física del filtro con teclado y lector queda pendiente. La confirmación
humana de 0.1.35 conserva su alcance; no se atribuye a esta versión.
