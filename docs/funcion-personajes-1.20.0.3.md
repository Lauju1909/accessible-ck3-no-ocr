# Función de títulos de personajes en CK3 1.20.0.3

Actualización posterior: sustitución implementada en **0.1.20**. Véase
[la entrega y sus comprobaciones](personajes-0.1.20.md). Lo siguiente conserva
el resultado de la investigación anterior.

Investigación del 3 de octubre de 2026: el volcado nuevo de `dump_data_types`,
ejecutado por CK3 en un perfil aislado, confirma **`GetLandedTitleTemplate(Arg0)`**.
El nombre anterior `GetLandedTitpleTemplate` ya no figura en el contrato actual.

El registro anterior no contenía un error tipográfico del adaptador: el volcado
de 1.19.0.6 sí declaraba el nombre con «Titple». En 1.20.0.3 cambian tanto el
nombre global como el tipo a «Title».

Declaraciones observadas:

- `GetLandedTitleTemplate(Arg0)`: Global promote → `LandedTitleTemplate`.
- También existe como Global function, con retorno declarado `_null_type_`.
- `BookmarkCharacter.GetLandedTitleTemplate`: Promote → `LandedTitleTemplate`.
- `LandedTitleTemplate.Self`: Function → `[unregistered]`.

La sustitución propuesta en `tools/bookmark_inventory.py` es usar
`GetLandedTitleTemplate` como getter de identidad. Se conserva el acceso
`BookmarkCharacter.GetLandedTitleTemplate.Self` del personaje vivo. La presencia
y los tipos están verificados; la evaluación de la comparación de objetos y el
recorrido de lectura/selección deben comprobarse después de adaptar el código.

No se modificó ni instaló el adaptador en esta investigación. Se cerró el proceso
de sonda al terminar y se conservó el perfil y el registro habitual del jugador.
[Evidencia con declaraciones, líneas y hashes](evidencia/funcion-personajes-1.20.0.3.json).
