# Elegir otro personaje: primera navegación geográfica

Implementada e instalada el 5 de octubre de 2026 para CK3 1.20.0.3. La entrada nativa,
el navegador y su protocolo tienen pruebas automatizadas. La carga de esta
superficie en CK3 y el recorrido físico con teclado y lector están pendientes.
La confirmación de 0.1.31 conserva su alcance anterior.

## Recorrido para el jugador

1. Arrancar con `dev_start.bat`. Entrar en Nueva partida y elegir fecha y escenario.
2. Con Derecha, después de Personajes, llegar a «Elegir otro personaje».
   Intro ejecuta la transición original al mapa de selección.
3. Esperar el anuncio de esa pantalla y pulsar G: abre todas las regiones.
4. Arriba/Abajo recorre la lista; Inicio/Fin llega a sus extremos.
   Re Pág/Av Pág salta veinte elementos. Se anuncia nombre y posición.
5. Intro entra en la región o subregión, después en el reino y el ducado,
   hasta llegar al condado. Los títulos anuncian también el titular vivo,
   cuando existe. Los títulos sin titular se identifican como tales.
6. Retroceso vuelve exactamente al elemento desde el que se entró. Desde
   la lista inicial cierra el navegador. G vuelve a la lista de todas las regiones.
7. Dentro del navegador, Escape también retrocede un nivel. Con el navegador
   cerrado, Escape conserva el retorno original del lobby al menú principal.

Este primer incremento termina en los condados. Intro sobre un condado
anuncia «Último nivel» y repite su información. No selecciona todavía al
gobernante, no abre su ficha y no inicia la campaña. Empezar sigue protegido.

## Qué se reutiliza y qué significa la jerarquía

`GameSetup.OnCustomStart` se alcanza mediante las tres animaciones originales,
en su orden original, del botón `pick_any_character_button`. Se conserva
`GameSetup.IsCurrentBookmarkPlayable`. El lobby utiliza personajes `Character`;
los datos mostrados aquí se consultan mediante `GetTitleByKey`,
`Title.GetNameNoTooltip`, `Title.HasHolder` y `Title.GetHolder.GetUINameNoTooltip`.
Las regiones utilizan `GetGeographicalRegion` y `GeographicalRegion.GetNameNoTooltip`.
Estos contratos constan en el volcado local de tipos 1.20.0.3; la evaluación
viva del nuevo contexto queda pendiente de la prueba del jugador.

El inventario contiene las **700 definiciones de región** de esta instalación.
Incluye regiones gráficas, marítimas y de eventos, además de las geográficas
habituales: no son 700 divisiones mutuamente excluyentes. Se conservan los
solapamientos y el orden de los archivos. Algunas pueden carecer de un nombre
traducido útil en el propio juego; no se inventa una traducción.

Las relaciones proceden de `map_data/geographical_regions` y `common/landed_titles`.
Como indica `_geographical_regions.info`, la pertenencia se basa en los títulos
**de iure originales**, no en las fronteras políticas ni en su deriva durante
una partida. Las regiones pueden tener varios niveles de subregiones o ninguno.
Se siguen esos niveles reales: si no hay subregiones, aparecen directamente
los reinos, o los títulos inferiores que carezcan de un superior de ese rango.

Cuando una región incluye solo parte de un reino, bajar por ese reino conserva
el filtro regional; no aparecen sus condados exteriores. Las provincias se
relacionan con su condado a través de las baronías originales. Hay 261 IDs de
provincia sin condado en estas definiciones; no se les asigna uno ficticio.
Las regiones sin títulos terrestres muestran un estado vacío y permiten volver.

El generador obtiene 3.417 menús y 11.389 entradas contextuales. Carga las tablas
del menú solicitado en el motor y publica únicamente la fila enfocada mediante
AAC5. No transporta toda la colección de 700 filas ni reduce su tamaño a los
límites de los antiguos escáneres AAC4. La navegación conserva identidades de
menú, región/título y ruta de retorno, nunca índices como identidad persistente.

## Protección y diagnóstico

- Los archivos originales permanecen en solo lectura. El generador verifica
  hashes de las GUI y de todas las definiciones geográficas y de títulos.
- G se habilita en el lobby de un jugador alcanzado por la entrada adaptada.
  Intro y los callbacks diferidos revalidan el contexto y la generación.
- La ventana geográfica es modal. El receptor nativo de Escape se deshabilita
  con `enabled` mientras está abierta; los dos botones originales de inicio
  del lobby permanecen deshabilitados en este recorrido.
- AACW1 publica `lobby` y `lobby>geography` antes de sus anuncios. Se reutilizan
  AAC5, el foco del motor y la salida Tolk. El hook de diagnóstico solo observa
  las teclas y nunca las consume ni llama al motor.
- Un tamaño vivo de regiones distinto del contrato deshabilita el descenso,
  anuncia incompatibilidad y conserva Retroceso. La carga y la lista vacía
  tienen anuncios diferentes. Volver durante una carga invalida su destino.
- El instalador incorpora dos GUI al inventario gestionado: 19 archivos en
  total. Admite recibos anteriores y rechaza archivos nuevos ajenos.

## Verificación y pendientes

Las pruebas específicas cubren la pertenencia y accesibilidad de los condados
de las 700 regiones reales, regiones parciales/solapadas/vacías, todos los
niveles, retorno por identidad, carga interrumpida, sesión/generación caducadas,
incompatibilidad, mensajes AAC5, transiciones AACW1 y protección de Empezar.
Los callbacks evaluados por estas pruebas no demuestran el despacho físico.

Resultado: 195 pruebas de la suite general aprobadas; tras los ajustes finales
de contexto y ciclo de vida, 19 pruebas geográficas enfocadas aprobadas.
Las 25 pruebas de instalación/reversión también pasaron. Se comprobaron los
hashes de los 19 archivos instalados en el perfil habitual de OneDrive, sesión
de generación `0ec33c39-04f8-4f74-a17c-b0144c225978`. No se arrancó CK3.
[Evidencia y hashes](evidencia/geografia-0.1.32.json).

Comandos ejecutados:

```powershell
python -B -m unittest discover -s tests -q
python -B -m unittest discover -s tests -p test_geography.py -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
```

Comprobar en la sesión del jugador: entrada y carga sin errores GUI, nombres
localizados, una transición por pulsación, dos aperturas completas, vuelta por
todos los niveles, G desde un nivel interior y ninguna activación de Empezar.
Revisar primero `aac-dev-logs/current/reader.jsonl` y `session.json`.

Pendientes posteriores: selección nativa de un gobernante desde los títulos,
personajes sin tierras, ficha completa en el lobby, búsqueda/filtros y navegación
por provincias adyacentes. Esta entrega no acredita esos recorridos.
