# Organización de regiones — 0.1.40

Se ocultan `board_game_fidchell_region`, `sea_mediterranean_sea`,
`sea_atlantic_ocean` y `sea_north_atlantic`, por petición del jugador.
Se conserva `sea_black_sea`. Los filtros anteriores siguen vigentes.

De las 700 definiciones originales quedan 73 regiones navegables: 21 en la
lista principal y 52 dentro de sus agrupaciones. Solo se retiran de la raíz
las regiones que tienen un padre visible en la jerarquía nativa, expandiendo
las agrupaciones excluidas. No se deduce parentesco por compartir condados.
Britania, Germania y Francia siguen accesibles dentro de Europa occidental.
Cada región conserva exactamente sus condados; los territorios directos de
una agrupación oculta se mantienen en su antecesor visible.

Las regiones se ordenan por número de subregiones geográficas inmediatas
visibles, de mayor a menor, tanto en la raíz como dentro de cada agrupación.
Los empates conservan el orden original. Los reinos, ducados y condados no
cuentan como subregiones y mantienen su orden anterior tras ellas.

Las dos «Asia Oriental» son definiciones distintas con la misma traducción:
`world_asia` incluye `world_asia_east`, el noreste y el sudeste asiáticos.
Solo `world_asia` aparece ahora en la raíz; `world_asia_east` permanece dentro.
No se modifican sus nombres. También se conservan las agrupaciones temáticas
nativas, como India o sudeste de Asia y Oriente Medio, Persia o norte de África.

Los filtros usan claves técnicas y la jerarquía original, independientemente
del idioma. Los nombres se siguen consultando en el motor. La comprobación
de compatibilidad conserva las 700 definiciones originales.

El manifiesto distingue `visible_regions` (73 regiones navegables en total),
`root_regions` (21) y `nested_regions` (52 fuera de la raíz).

## Comprobaciones

Las pruebas verifican conservación exacta de condados en cada región,
accesibilidad de todos los menús desde la raíz, exclusiones, ordenación,
empates, expansión de grupos ocultos y retorno por la ruta utilizada.
La prueba de nombres técnicos contrasta los nueve idiomas de la instalación.

Pasan 31 pruebas geográficas y 210 de la suite general. Instalada con CK3
cerrado en el perfil habitual de OneDrive; verificados los 19 archivos contra
el recibo y las fuentes. Sesión `d611e7c6-26e7-496b-8aa2-f477318d515d`.
El manifiesto contiene 1.290 menús y 4.985 entradas.

Pendiente de confirmación física con teclado y lector. Los resultados de
pruebas e instalación se recogen en
[la evidencia](evidencia/organizacion-regiones-0.1.40.json).

## Revisión posterior

El recorrido de 0.1.41 fue revisado antes del commit: apertura de Nueva partida,
navegación por regiones y títulos, con 264 anuncios aceptados y sin errores
del adaptador observados. [Alcance y evidencia](validacion-regiones-0.1.41.md).
