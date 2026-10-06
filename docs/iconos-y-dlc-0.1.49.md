# Iconos y recomendación de DLC en 0.1.49

La sesión `77e73d08-e701-4798-a28d-88e2649b3843` entregó todos sus anuncios,
pero cinco lecturas de descripciones repetían o pegaban el significado de
iconos a etiquetas ya presentes: «Administración: Administración. +2» y
«vasallo refinadoRefinado. : -10».

El decodificador compara la etiqueta contigua después de retirar los enlaces
y formatos conocidos. Si el texto original ya expresa el significado del
icono, conserva esa etiqueta una sola vez. En los demás casos sigue
verbalizando el icono con separación. No cruza líneas ni elimina coincidencias
parciales; conserva signos, cantidades y párrafos. Los iconos y metadatos
desconocidos continúan produciendo un error diagnosticable.

La captura de Wáng Li Jingwén de Fujian muestra una recomendación sobre
All Under Heaven bajo los controles de personalización. Su fuente es el
control `better_played_with_tgp_info` de `game/gui/multiplayer_types.gui:2071`:
`IsBetterPlayedWithTGP(Character)` decide su visibilidad y
`pdi_better_with_tgp` proporciona el texto localizado. La función está
documentada como `IsBetterPlayedWithTGP(ScopeCharacter)` en el volcado de
CK3 1.20.0.3. Es independiente de `Character.HasDifficultyInfo`.

Alt+V añade «DLC recomendado» al final de Identidad, después de
«Dificultades del personaje». Consulta el Character seleccionado y verificado
de la ficha. Cuando la condición nativa se cumple, anuncia el mismo texto de
la pantalla: «Este gobernante tiene más experiencia con la expansión All
Under Heaven». Si no se cumple, anuncia «Sin DLC recomendado en esta ficha».
Se admiten los formatos `indent_newline` numérico y `alert_trial` usados por
esa localización; no se deduce la asociación por región, cultura o retrato,
ni se transforma el aviso en un requisito de compra.

Validación automatizada: los 116 mensajes reales de la sesión se decodifican
sin errores, incluidas las cinco lecturas corregidas. Las pruebas contrastan
la condición y clave de localización con la GUI original y recorren con el
evaluador las flechas hasta el nuevo campo, su estado sin aviso y el salto
a Rasgos. Esto comprueba el código y sus contratos; la nueva lectura física
de DLC e iconos queda pendiente.

Para la prueba: abrir la ficha de Fujian mediante Alt+V, recorrer Identidad
con Abajo hasta «DLC recomendado» y comprobar el aviso de All Under Heaven.
Comparar con un gobernante para el que el juego no muestre el aviso. En
Rasgos, Shift+V debe conservar los efectos sin duplicar las etiquetas.

Véase [la evidencia JSON](evidencia/iconos-y-dlc-0.1.49.json).

Pasan las 249 pruebas Python (243,527 s) y las 25 de instalación/reversión.
Instalada con CK3 cerrado, sesión de generación
`e2309ccf-68ce-4a78-b7c4-c4653d40b134`; verificados los 19 archivos por hash.
Los registros revisados permanecen idénticos. No se arrancó CK3.

Pasan las 249 pruebas Python (243,527 s) y las 25 de instalación/reversión.
Instalada con CK3 cerrado, sesión de generación
`e2309ccf-68ce-4a78-b7c4-c4653d40b134`; verificados los 19 archivos por hash.
Los registros revisados permanecen idénticos. No se arrancó CK3.
