# Concertar matrimonio: candidatos en tres filas (0.5.12)

La tarjeta de cada candidato de la lista de matrimonio tiene tres líneas en la ventana (nombre y edad con el corazón de salud y los
rasgos y datos; ver la captura del 20 de octubre de 2026). La hoja leía una sola fila por candidato y en Mayús+V la fuerza militar
del propio candidato (casi siempre 0): la cifra de la ventana (1116, 1653…) es la del **aliado** que daría el matrimonio. El
jugador propuso reorganizar la lista: tres filas por personaje, siempre desplegadas, y las alianzas en Mayús+V.

## Filas por candidato

| Fila | Texto | Mayús+V |
| --- | --- | --- |
| 1 | «Nombre, N años, relación, salud, opinión +N» | relación completa contigo |
| 2 | las seis habilidades y «Rasgos: …» (nombres) | cada rasgo con su descripción completa |
| 3 | «Fe: …. Cultura: …. Casa: …. Alianza posible» (sin «Casa» si no tiene) | «Aliados posibles: nombre, fuerza militar N, relación, opinión +N. …» |

Flecha abajo recorre las tres líneas de un candidato y pasa al siguiente. **Intro** elige al candidato desde cualquiera de las tres
líneas y **Alt+V** abre su ficha completa sin elegirlo (Escape vuelve a la misma fila). El contador «N de M personajes» sigue siendo
una fila propia; las filas ya no se numeran («fila 3 de 329» no tendría sentido con hijos).

## Cómo está hecho

- `sheet_engine.NestedRows` gana dos parámetros: `inspect` (Alt+V sobre el padre y sobre cada hijo, con el ayudante común
  `Sheet.inspect_widgets`, que también usa `Rows`) y `unfolded` (widgets extra dentro del padre desplegado).
- Los hijos son un `GetNullCharacterDataModel('(int32)2')` (el modelo vacío del juego da hasta cinco elementos) y tres variantes
  (fila 2, fila 3 con casa y fila 3 sin casa), cada una con su condición: `Select_CString` no cortocircuita y `Character.GetHouse`
  de un personaje sin casa daría errores de script. `child_context` devuelve `Character` al candidato real dentro de los hijos.
- **`tools/list_text.py`** generaliza el recorrido de `lobby_traits.py` (comprobado en el juego): un widget por elemento que
  concatena su texto en variables, con propietario (candidato y tamaño de la lista), estado `loading/ready/error` y tiempo máximo
  de 3 s. Rasgos (`aac_mg_t_*`): corre cuando la fila 2 está enfocada y la fila espera a terminar. Aliados (`aac_mg_a_*`): solo
  con la fila 3 enfocada y Mayús+V. Los lectores cuelgan del padre enfocado, así que no hay uno por candidato.
- El propietario del lector de aliados usa `CharacterListItem.GetCharacter`: dentro de cada aliado `Character` es el aliado.

## Primera prueba del jugador (sesión 7aabd3ea, 20 de octubre de 2026)

Confirmado por el registro: las tres filas se publican en orden; los rasgos salen en la fila 2 (primer uso 2,1 s, después 0,0–0,5 s) y
sus descripciones en Mayús+V; los aliados salen en Mayús+V de la fila 3 con la cifra de la pantalla («Conde Richard de Evreux, fuerza
militar 1653, Mariscal de Duque William II, opinión -38»); no hay `console.cpp:1245` ni errores de script. Dos fallos, corregidos
sin repetir la prueba:

- **Salud**: `Character.GetHealthInfo` es el tooltip completo («Salud: Normal», «X se encuentra bien», fuentes de salud…), demasiado
  largo para la fila. Ahora la fila dice «salud normal» con los umbrales del juego (`HEALTH_STATE_LEVELS_VALUES` 0, 1, 3, 5, 7:
  agonizando, a punto de morir, mala, normal, buena, excelente) sobre `Character.GetHealth`; Mayús+V da el valor y el tooltip.
  Los límites exactos (¿≤ o <?) se comprueban comparando el valor con «Salud: …» en el siguiente registro.
- **Relación entre casas**: `Localize('MARRIAGE_IMPACT_ON_HOUSE_RELATION')` fallaba («La relación de casa - mejorará un ().» y error de
  localización). Se monta con `GetSecondaryActorHouse`, `GetSecondaryRecipientHouse`, `GetNewHouseRelationLevel` y
  `GetHouseRelationChange` (acepta 0,10 y 10; pendiente de ver cuál da el juego).

## Pendiente de confirmar en el juego

1. Que el lector de rasgos termine sin errores de script y sin retraso apreciable al bajar de la fila 1 a la 2 (si falla, la fila
   dice «no se pudieron leer» tras 3 s).
2. Que `Character.GetHealthInfo` dé un texto corto y útil en la fila 1.
3. Que los elementos de `CharacterListItem.GetOtherCharacterItems` sean `Character` (así los usa la ventana) y que la suma
   «fuerza militar» de cada aliado coincida con la cifra que se ve (1116, 1653…).
4. Rendimiento: con 329 candidatos, el modelo de hijos se instancia por candidato aunque su contenedor esté oculto.

Revisar `reader.jsonl` (textos publicados), `error.log` (errores de script) y `debug.log` (`console.cpp:1245`).
