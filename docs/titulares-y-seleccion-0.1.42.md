# Titulares y selección antes de consultar — 0.1.42

Implementado e instalado el 5 de octubre de 2026 para CK3 1.20.0.3. Esta entrega responde
a la petición de ordenar los territorios por ducados con titular, conservar
los condados de los ducados vacantes y seleccionar a la persona enfocada
antes de consultar su ficha. Pendiente de prueba viva con teclado y lector.

## Orden territorial

Al preparar cada menú, la GUI consulta `Title.IsValid` y `Title.HasHolder`.
Los ducados con titular conservan su entrada y sus condados se abren con
Intro. Los ducados válidos sin titular dejan paso a sus condados, al final
del menú, agrupados por ducado de origen. La lista se reconstruye al reabrir;
no se extraen titulares de los archivos de historia ni se fijan por fecha.

Un título no disponible no se confunde con un ducado vacante: conserva la
entrada de navegación y sus subdivisiones. Los condados sin titular tampoco
se eliminan. Se conservan los filtros regionales y todas las relaciones de
iure originales. Esto organiza el navegador; no redefine vasallajes políticos.

El anuncio consulta el título del condado y su propio titular. Si el condado
pertenece a Harold, anuncia al rey Harold: no inventa un conde ni utiliza
el titular del ducado como sustituto. Las promociones añaden el nombre vivo
del ducado entre paréntesis. Posiciones, extremos y saltos de veinte se
calculan después de aplicar la proyección.

Inglaterra, con los ducados observados en la sesión `0cbb6ad9`, tiene 17
entradas: Seaxe Este, Kent, Mercia, Lancaster, Anglia Oriental, Northumbria,
Deira; después Cornualles, Devon; Berkshire, Gloucestershire, Oxfordshire,
Wiltshire; Dorset, Hampshire, Wight y Somerset. Los diez condados finales
proceden de Cornualles, Hwicce y Wessex. Siguen alcanzables los 40 condados
de iure del reino, 30 dentro de ducados y diez directamente. El log acredita
los diez ducados y los titulares de Cornualles y Devon; la pertenencia de
los demás condados se contrasta con las definiciones originales.

## Destacados: foco y selección

Alt+V y Shift+V resuelven la fila enfocada por identidad. Ejecutan los mismos
tres callbacks del botón original, incluido `GameSetup.SetSelectedCharacter`.
Se vuelve a escanear la lista y se comprueban identidad, selección observada,
sesión, generación, escenario, foco y modalidad antes de abrir la ficha
(Alt+V) o publicar `BookmarkCharacter.GetTooltip` (Shift+V).

Soltar la tecla no cancela la petición. Mover el foco o cambiar de ventana
la invalida. Una selección no confirmada no abre la ficha del seleccionado
anterior; se comunica el fallo tras un plazo acotado, sin reintentar la acción.
La ficha conserva sus controles y Shift+V sobre acompañantes conserva su
consulta individual; esa lista no cambia al gobernante por un familiar.

La implementación histórica 0.1.30 de Shift+V ya leía la fila enfocada sin
seleccionarla. Aquí también pasa a seleccionarla, por petición del jugador.
El fallo de Alt+V sí procedía de abrir directamente al seleccionado anterior.

## Titulares desde geografía

Los dos atajos resuelven `Title.GetHolder` para el título enfocado y solicitan
la selección mediante `DefaultOnCharacterClick(Character.GetID)`, la acción
nativa del retrato. No se usa `LobbyView.Control`, no se toma control de un
gobernante y no se inicia campaña.

La lectura espera a que `LobbyView.GetSelectedPlayable.GetCharacter` coincida
con el ID capturado. Revalida asimismo título, titular, ruta, foco, generación
y sesión. Regiones y títulos sin titular no despachan selección. Empezar
conserva su protección.

Alt+V abre una ficha semántica del `Character` vivo, con nombre, edad,
personalidad, cultura, rito, gobierno, dinastía, casa, lema, título principal,
cónyuge, heredero y descripción de herencia. Arriba/Abajo recorre campos;
Re/Av Pág cambia categoría; Alt+V repite; Escape vuelve al mismo territorio.
No se atribuyen a este contexto los campos de historia/recomendación de
`BookmarkCharacter`. Rasgos, habilidades y lista familiar ampliada no forman
parte de esta entrega.

Shift+V lee los bloques de texto del tooltip nativo de `Character`: identidad,
edad, personalidad, orientación y género, cónyuge, ubicación o encarcelamiento,
nombre de nacimiento cuando procede, cultura, rito, casa, título/gobierno,
herencia y texto de ocultación del motor. `Character` no ofrece el mismo
`GetTooltip` que `BookmarkCharacter`; se utilizan los getters y localizaciones
del `cooltip` original, sin utilidades de depuración ni datos de ADN.
La fila geográfica no vuelve a publicar mientras se consulta ese texto;
una nueva navegación recupera sus anuncios normales.

Las identidades de ficha incorporan título, campo e ID vivo del personaje.
AAC5 solo admite el sufijo numérico cuando el contrato específico lo permite;
rechaza ID ausente, cero, fuera de rango, metadatos desconocidos y títulos
ajenos al contrato. La ficha invalida su lectura si cambia la selección o
el titular. Su ventana se incorpora a la pila `lobby > geography > lobby_character`.

## Comprobación y entrega

Las pruebas nuevas ejercitan el desfase seleccionado A/foco B, selección
rechazada, reconstrucción de la colección, liberación de modificadores,
callbacks caducados, modalidad, cambio de titular, retorno, protocolo y
supresión de anuncios que interrumpirían Shift+V. La prueba de orden usa las
relaciones de la instalación verificada y el estado de ducados de Inglaterra
observado en el registro, incluyendo dos reconstrucciones con otros titulares.

Pasan 222 pruebas Python de la suite general y 25 de instalación/reversión.
Después de los últimos ajustes de contrato, temporizador y hashes se
repitieron las comprobaciones enfocadas pertinentes: cinco de ficha del
lobby, tres de selección enfocada y 16 de ficha de destacados, aprobadas.
La versión final se generó e instaló con sesión
`76619e8d-df73-4681-8bc1-17ba34b835a2`, verificando los 19 archivos del perfil
habitual de OneDrive. CK3 ya estaba cerrado al instalar; no se arrancó.

Los resultados finales, hashes y estado de instalación se registran en
[la evidencia JSON](evidencia/titulares-y-seleccion-0.1.42.json).
Las pruebas de callbacks no certifican despacho físico, selección viva en el
lobby ni audición. La instalación no altera los registros de la sesión anterior.

Para probar después de cerrar CK3: ejecutar `dev_start.bat`, recorrer a un
destacado distinto del seleccionado y usar ambos atajos sin Intro previo;
después entrar en geografía, comprobar las 17 entradas de Inglaterra, abrir
un titular de condado y regresar. Revisar el nuevo `reader.jsonl`, la selección
observada y los errores de GUI antes de atribuir validación viva a esta entrega.
