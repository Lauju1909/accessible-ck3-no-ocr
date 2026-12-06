# Accessible CK3 (No OCR): qué se puede hacer hoy y qué falta

Versión del mod: **0.10.0 experimental**. Versión del juego: **Crusader Kings III 1.21.1.1**. Estado revisado el 6 de diciembre de 2026.

Este documento quiere ser sincero: dice lo que el mod ya permite hacer con lector de pantalla, lo que todavía no se puede hacer y los fallos que se conocen. Las teclas de cada ventana están en [ATAJOS.md](ATAJOS.md). Versión en inglés: `STATUS.md`.

## Qué es

Accessible CK3 (No OCR) hace jugable Crusader Kings III con lector de pantalla y solo con el teclado. Lo desarrolla una persona ciega, que es también quien lo prueba.

Tiene dos partes:

- **El mod**: adapta las ventanas del juego para que se puedan recorrer con el teclado. Lee los textos, los tooltips y los botones reales del juego, y pulsa los mismos botones que pulsaría el ratón. No simplifica el juego ni decide por ti: conserva requisitos, costes, confirmaciones y probabilidades.
- **El programa acompañante**: se ejecuta junto al juego y envía a NVDA lo que el mod le indica.

No usa OCR, ni reconocimiento de imágenes, ni inteligencia artificial durante la partida, ni conexión a internet. Tampoco usa el ratón, con una sola excepción, explicada más abajo.

Hasta ahora hay más de 70 ventanas y paneles de la partida con lectura propia, además del menú principal, Nueva partida y el menú de pausa. El proyecto empezó el 23 de septiembre de 2026 y lleva más de cien entregas.

## Antes de empezar: requisitos y límites

- **Windows** y **NVDA**. NVDA es el único lector probado. El acompañante habla a través de la biblioteca Tolk, que en teoría admite otros lectores, pero nadie lo ha comprobado.
- **CK3 1.21.1.1 de Steam, exactamente esa versión.** El instalador se niega a instalar el mod con otra versión. Tras cada parche del juego hay que esperar a que el mod se adapte.
- **Arranca siempre con `start.bat`**, con NVDA ya abierto, y no desde Steam ni desde el lanzador de Paradox. Si no, el acompañante no se pone en marcha y no oirás nada.
- **Solo partidas de un jugador.** En multijugador el mod no hace nada.
- **Idioma**: el mod habla en el idioma del juego si tiene traducción para él: por ahora, inglés y español. Con el juego en cualquier otro idioma usa el inglés. La traducción empezó en 0.9.2 y ya cubre casi todo el mod:
  - el resumen de campaña (Alt+Z) y el reloj (Mayús+Z, Espacio, Z y X);
  - los números con decimales y las edades en todas las ventanas;
  - la voz propia del acompañante: los nombres de los iconos, los avisos de error, la carga, el mapa, el acantonamiento y el eco al escribir;
  - desde 0.9.3: la ventana del personaje (F1), el panel superior (Tab, alertas, diplomacia, domicilio), los eventos, el menú de pausa, guardar y cargar, los ajustes, el menú principal y Nueva partida;
  - desde 0.9.4: todas las demás ventanas salvo la vista de condado: el reino, el título, la fe, la cultura, la casa, el domicilio, la diarquía, el ejército, las guerras, el consejo, la corte, las actividades, el matrimonio, las interacciones, la barra lateral, las conjuras, las facciones, las pestes, las decisiones, la exploración geográfica y las reglas de Nueva partida;
  - desde 0.9.5: la vista de condado, con sus hojas de condado, construcción y tipo de posesión;
  - las palabras comunes de todas las ventanas, como «Sin información adicional», «Ninguno» o «1 de 4».

  Con el juego en inglés ya no queda nada del mod en español. Versiones anteriores de esta página daban como pendientes los nombres de los atajos, pero nada los lee en voz; el instalador está en inglés desde 0.10.0. El jugador probó en inglés casi todo lo traducido en 0.9.4; la vista de condado (0.9.5) también se probó en inglés: condado, baronías, distritos y construcción. Los textos que vienen del juego se leen en el idioma del juego. El jugador probó en inglés el resumen, el reloj, la voz del acompañante, F1, Tab, el menú de pausa, guardar, los ajustes y el menú principal; los eventos y Nueva partida aún no se han probado en inglés. Con el juego en español, el único cambio audible es que el resumen dice «Nivel de esplendor» en vez de «Nivel de renombre», como el propio juego. Casi todas las pruebas se han hecho con el juego en español.
- **Ironman, logros y otros mods**: no se han comprobado y no se promete nada. El mod sustituye muchas ventanas del juego, así que es probable que choque con otros mods de interfaz.
- **Memoria**: en las mediciones del desarrollador, CK3 ocupa en partida unos 9 GB con el mod, frente a unos 8 GB sin él.
- **La excepción del ratón**: el juego solo permite acantonar hombres de armas con un clic en el mapa. En ese caso, a petición tuya con el teclado, el acompañante hace ese clic en el punto que fija el propio juego, comprueba el resultado y te lo dice, también si falla. Después devuelve el puntero a su sitio.
- **Es experimental**: puede haber fallos y algún cierre del juego. Más abajo se explica qué registros ayudan a encontrarlos.

## Instalar, jugar y desinstalar

Lo normal es usar el paquete de una release: un zip con `install.bat`, `start.bat` y `uninstall.bat`. Lleva todo lo que necesita, así que no hay que instalar nada más. Su archivo `LEEME.txt` repite estos pasos.

1. Descomprime el zip en una carpeta tuya, por ejemplo en Documentos, y no dentro de la carpeta del juego. Conserva esa carpeta mientras uses el mod: `start.bat` y `uninstall.bat` la necesitan.
2. Cierra CK3 y ejecuta `install.bat`. Busca el juego en tus bibliotecas de Steam, comprueba que es la versión 1.21.1.1, copia el mod en la carpeta de mods del juego (dentro de Documentos) y lo activa. Tarda unos 20 segundos. Al terminar dice el resultado y espera a que pulses una tecla.
3. Para jugar, abre NVDA y ejecuta `start.bat`. Arranca CK3 y el acompañante.
4. Para desinstalar, cierra CK3 y ejecuta `uninstall.bat`. Retira el mod y lo desactiva. Tus partidas y tus otros mods se conservan.

Los mensajes del instalador están en inglés (desde 0.10.0), sea cual sea el idioma del juego o de Windows. Si algo falla, el instalador lo dice en una línea que empieza por «Error:». Los casos más probables:

- **CK3 está abierto** («Close CK3 before…»): hay que cerrarlo; el instalador no lo cierra.
- **Otra versión del juego** («This version of the mod is for CK3…»): dice para qué versión es el mod y cuál tienes, y no instala nada. Hay que esperar a una versión del mod para tu versión del juego.
- **Un archivo del juego distinto del que espera el mod** («A file of your copy of CK3 is not the one the mod expects…»): lo nombra. Verifica la integridad de los archivos del juego en Steam y vuelve a probar.
- **El juego no está en una biblioteca de Steam** («CK3 was not found…»): indícale la carpeta. En el Explorador, con la carpeta del paquete abierta, pulsa Alt+D, escribe `cmd` y pulsa Intro; en la consola, escribe `install.bat -GameRoot "D:\Juegos\Crusader Kings III"` con tu ruta. `start.bat` admite la misma opción.

**Actualizar el mod**: descomprime el paquete nuevo en otra carpeta y ejecuta su `install.bat`, que sustituye a la versión anterior. Después puedes borrar la carpeta vieja.

**Después de un parche de CK3**, `start.bat` se niega a arrancar con el mod. Mientras no haya una versión adaptada, desinstálalo con `uninstall.bat` para jugar sin él desde Steam.

**Desde el código fuente**, como el desarrollador, hace falta Python 3 (probado con 3.12) con numpy y Pillow. `dev_install.bat` genera el mod a partir de tu copia de CK3, porque el repositorio no lleva archivos del juego, y tarda unos dos minutos. Después se usan `start.bat` (o `dev_start.bat`, que arranca el juego en modo depuración) y `dev_uninstall.bat`.

## Cómo se indica el estado de cada función

- **Probado**: el desarrollador lo ha usado en una partida con lector de pantalla y funcionó.
- **Probado en parte**: se probó lo principal; alguna acción concreta no se ha podido probar todavía (se indica cuál).
- **Sin confirmar**: está hecho y pasa las pruebas automáticas del proyecto, pero aún no se ha usado en una partida real. Puede funcionar bien; simplemente nadie lo ha comprobado todavía.

### Aviso sobre la versión 1.21 del juego

Casi todo lo marcado como «Probado» se probó con CK3 1.20. El 5 de diciembre de 2026 el mod se adaptó a la 1.21.1. Esa adaptación se comprobó con las pruebas automáticas y en el juego se han vuelto a probar la ficha de personaje (F1), Pistas, concertar matrimonio, los distritos y la construcción de la vista de condado, y Actividades. El resto debería funcionar igual, pero no se ha vuelto a probar en 1.21. Las ventanas que el parche cambió mucho (residencia, caballeros, inventario y libro de cuentas) no se han revisado a fondo.

### Qué oyes ante una ventana que el mod no lee

Si se abre una ventana del juego que el mod todavía no adapta, oirás «Ventana del juego sin lectura todavía». La ventana del mod que tenías abierta queda en espera y Escape cierra la ventana sin lectura.

## Lo que ya se puede hacer

### Menú principal y partidas guardadas

- **Probado**: recorrer el menú principal por secciones: el menú, el Personaje de la semana, redes sociales, DLC y versión, con los tooltips del juego.
- **Probado**: Continuar la última partida.
- **Sin confirmar**: el aviso de que la partida no ha empezado a cargar 15 segundos después de pulsar Continuar.
- **Probado**: Cargar partida y Configuración desde el menú principal.
- Las demás opciones del menú (multijugador, logros, enciclopedia, créditos, cuenta) y los botones Empezar y Reglas de juego del Personaje de la semana **solo se leen**: el mod no deja activarlos todavía.

### Empezar una partida nueva

- **Probado**: leer y cerrar la bienvenida del tutorial.
- **Probado**: elegir fecha, escenario y personaje destacado, con su ficha completa (rasgos, habilidades, linaje, historia, acompañantes) y los tooltips.
- **Probado**: elegir cualquier gobernante del mapa recorriendo regiones, reinos, ducados y condados, sin ratón.
- **Probado**: leer, cambiar y aplicar las Reglas de juego. Las categorías y los preajustes de reglas no están adaptados.
- **Probado**: consultar la lista de DLC (solo lectura, como en el juego).
- **Sin confirmar**: cambiar la dificultad y activar o desactivar Ironman.
- **Probado**: empezar la partida.

### En la partida: tiempo, mapa y avisos

- **Probado**: consultar la fecha, la velocidad y la pausa; los cambios de velocidad y de pausa se anuncian.
- **Probado**: el resumen de recursos: oro con su balance, prestigio y nivel de fama, piedad y nivel de devoción, renombre, soldados, límite de dominio y demás.
- **Probado**: moverse por el mapa sin ratón, de condado en condado: el condado actual con su cultura, rito y gobernante; los diez condados vecinos en el sentido de las agujas del reloj, con su gobernante; abrir la vista de cualquiera de ellos; volver a la capital. **No es un cursor libre por el mapa**: se avanza de vecino en vecino.
- **Probado**: Pistas y alertas, con una tercera categoría para las ofertas diplomáticas y los resultados de batallas. Se anuncian «Nueva pista» y «Nueva alerta». El aviso «Nuevo aviso diplomático» está **sin confirmar**.
- **Probado**: los avisos del juego que aparecen y desaparecen solos (los del centro de la pantalla y los del registro de mensajes) se leen al aparecer, y el Registro de mensajes guarda los últimos 75 para releerlos.
- **Probado**: la barra lateral: personajes fijados, ejércitos, posesiones, residencia y títulos.
- **Probado**: el menú de interacciones de cualquier persona, con sus categorías, su dificultad y el motivo de las no disponibles.
- **Probado en parte**: las lecciones del tutorial y los consejos. Se leen, pero los botones Siguiente, Omitir, Atrás y Repetir están sin probar.

### Eventos, propuestas y confirmaciones

- **Probado**: los eventos se leen enteros: título, descripción, opciones (también las no disponibles) y sus consecuencias. Puedes consultar a los protagonistas, con su opinión, y abrir su ficha. Funciona también con las cadenas de eventos y con el evento de celebrar corte.
- **Probado**: poner nombre a un hijo recién nacido, con las sugerencias del juego.
- **Probado**: las propuestas que te hace otro personaje (alianza, matrimonio, llamada a la guerra, unirte a una guerra…), con su carta, sus efectos y sus respuestas. **Escape ya no rechaza una propuesta por accidente.**
- **Probado**: las confirmaciones del juego («¿Seguro que quieres…?»).

### Personajes (F1)

- **Probado**: la ficha de cualquier personaje: identidad, opinión hacia ti con su desglose, rasgos, habilidades, fe y cultura, familia y personas clave con los iconos de su retrato (rehén, con ganchos, heredero…), señorío y recursos, títulos, derechos, diplomacia, modificadores y muertes, y ubicación (rumbo y número de condados desde tu capital).
- **Sin confirmar**: las memorias del personaje (sus recuerdos, con la opción de copiarlos al portapapeles).
- **Probado**: ir de una ficha a otra y volver a la anterior.
- **Probado**: las casillas libres de la familia: buscar cónyuge, buscar concubina, educar a un vástago, ofrecer un pupilo o una tutela.
- **Probado en parte**: el menú de vecinos del señorío: los gobernantes que rodean tu señorío, con su rumbo. Está **sin confirmar** la versión actual, que los separa por tierra y por mar y dice sus soldados y si están en guerra.
- **Sin confirmar**: la vista detallada de Diplomacia.
- **Probado en parte**: el estilo de vida y el enfoque de educación de un niño. Lo no probado: desbloquear y reiniciar dones, y elegir el enfoque de un niño.
- **Probado**: las guerras de un personaje, incluidas las ajenas, y la vista Ver guerra.
- **No se leen todavía**: las filas nuevas de la ficha en 1.21 (mercaderes, puestos comerciales, compañía).

### Casa y dinastía

- **Probado**: la casa y la dinastía, con sus miembros, legados (también desbloquearlos) e historia de las relaciones entre casas.
- **Sin confirmar**: la aspiración de casa, la unidad de la casa y las casas ajenas.
- **Probado** en 1.20: la residencia (mansión japonesa): edificios, mejoras y construcción. En 1.21 la ventana cambió y no se ha revisado.

### Tu señorío (F2) y el territorio

- **Probado** en 1.20: el resumen, el dominio y los ingresos de Mi señorío. En 1.21 el desarrollo pasó a ser prosperidad y el dominio se agrupa por mercados; esa adaptación está **sin confirmar**.
- **Probado**: las leyes: leer cada grupo y promulgar una ley nueva, con su confirmación.
- **Probado en parte**: la sucesión y los súbditos (vasallos con sus contratos y su opinión). Lo no probado: las acciones sobre cada súbdito (dar directiva, liberar tributario, modificar contrato) y el kurultái.
- **Probado en parte**: la diarquía. Lo no probado: mover la balanza y terminar o afianzar la regencia.
- **Probado**: la vista de condado: datos, baronías, modificadores, posesión seleccionada y, en 1.21, distritos y construcción (elegir edificio, construir, mejorar, cancelar y poner en cola).
- **Probado**: la vista de un título (ducado, reino, imperio): titular, vasallos, sucesión y pretendientes.
- **Sin confirmar**: las acciones de la vista de título (crear, usurpar, destruir, hacer primario).
- **Probado**: las tareas de consejo que el juego pide elegir en el mapa, como Inventar derechos o Integrar título: se aplican al condado en el que estás.
- **Probado en parte**: transferir un vasallo, las elecciones de un título y el pacto de vasallaje, abiertos desde Pistas. Se leen, pero no se ha probado cada envío.

### Ejército y guerra

- **Probado**: el ejército (F3): soldados, levas, hombres de armas, regimientos, caballeros, mercenarios y órdenes militares; reclutar ejércitos; contratar mercenarios.
- **Probado**: acantonar hombres de armas en una baronía de tu dominio, sabiendo lo que gana el regimiento en cada una (con el clic de mapa explicado arriba).
- **Sin confirmar**: los ejércitos automáticos: activarlos y sus ajustes.
- **Probado**: la ventana de un ejército seleccionado y la de un combate en curso, **solo lectura**: estado, desgaste, suministros, comandante, tropas, fase, ventaja, terreno… Las teclas del juego para unir, dividir o detener ejércitos siguen funcionando; que el mod las anuncie está **sin confirmar**.
- **Probado**: declarar guerra (casus belli, objetivos, costes) y la lista de tus guerras.
- **Sin confirmar**: ofrecer o exigir la paz con condiciones, elegir cautivos, los aliados del atacante y los avisos de declarar guerra.
- **Sin confirmar**: llamar a la guerra a un aliado e intervenir en una guerra ajena.
- **Probado en parte**: el resumen de una batalla terminada.

### Consejo, corte, intriga, facciones y decisiones

- **Probado**: el consejo (F4): cada puesto con su consejero, opinión y habilidad; nombrar y cambiar consejeros; elegir sus tareas.
- **Probado**: la corte (F6): cortesanos, presos y puestos de la corte (nombrar y sus tareas). Los botones para invitar campeones o pretendientes se leen.
- **Sin confirmar**: la lectura actual de cada cortesano en tres líneas (identidad, habilidades, casa y rasgos) y ordenar y filtrar cortesanos.
- **Probado**: la intriga (F7): conjuras, anzuelos y secretos.
- **Probado**: las facciones (F8): unirse, abandonar, presentar exigencias y crear una facción.
- **Probado en parte**: las decisiones (F9) y su detalle, también las que tienen opciones, como Aislar capital. Falta probar elegir una opción y tomar la decisión.
- **Probado**: la corte real: encabezado, pestañas, Salón del Trono y celebrar corte.
- **Probado**: casi todas las interacciones con otros personajes (pedir alianza, invitar a la corte, acusar, conjuras…) con su respuesta prevista, su coste y sus efectos.
- **Probado**: concertar matrimonio: los candidatos, ordenar y filtrar, y enviar la propuesta.
- **Sin confirmar**: el detalle completo de la propuesta de matrimonio (alianzas con su fuerza militar, descendencia y rasgos congénitos).

### Religión y cultura

- **Probado**: la vista de la fe y la de la cultura: doctrinas, preceptos, virtudes y pecados, lugares sagrados, tradiciones, eras e innovaciones.
- **Probado en parte**: crear o reformar un rito. Falta crear uno de verdad, porque hace falta mucha piedad.
- **Sin confirmar**: divergir de la cultura.
- **Probado en parte**: las creencias personales: adoptar y cambiar un dogma. Lo no probado: rechazar un dogma y la pestaña Doctrinas.

### Actividades, situaciones y pestes

- **Probado**: la lista de actividades, el detalle de cada una y el planificador: tipo, lugar (sin ratón) y opciones, hasta empezarla.
- **Sin confirmar**: responder a una invitación a una actividad.
- **Probado**: las situaciones en curso y la ventana de cada situación.
- **Probado**: las pestes del señorío, cercanas y mundiales, con el detalle de cada brote y su nivel de infección.

### Menú de pausa

- **Probado**: el menú de pausa, guardar partida (escribiendo el nombre), cargar partida y salir al menú o al escritorio.
- **Probado**: Configuración. Las listas de idioma, modo de pantalla, resolución, monitor y tarjeta gráfica solo se leen; la escala de la interfaz y de renderizado, también. Los deslizadores (volúmenes y retardos) se cambian de paso en paso.

## Lo que todavía no se puede hacer

Esto aún no está disponible, pero llegará en futuras versiones. Va ordenado de más a menos importante para jugar.

1. **Mover ejércitos.** Todavía no se pueden dar órdenes de marcha con el teclado: el juego no ofrece en su interfaz ninguna forma de hacerlo sin el ratón. Hoy la única manera de hacer la guerra es con los **ejércitos automáticos**. Tampoco se puede, desde la ventana del ejército, fusionar varios ejércitos, reorganizarlos ni elegir comandante, porque para eso hay que seleccionar varios ejércitos con el ratón. La ventana de un **asedio** no se lee.
2. **Comercio (F5)** y la **cola de construcción** (tecla coma), nuevas en 1.21. Los **caminos** de la vista de condado tampoco se leen.
3. **Buscar en el mapa.** No hay buscador de personajes (C) ni de títulos (V), y los modos de mapa no se leen. Para llegar a un lugar hay que avanzar de vecino en vecino o abrirlo desde una ficha, una pista o tu señorío.
4. **Ventanas grandes sin lectura**: libro de cuentas (Mayús+F1), administración del gobierno (Alt+F1), enciclopedia (F10), leyendas (L), árbol dinástico, inventario y artefactos, colegio cardenalicio (Alt+G), gran guerra santa, grandes proyectos, viajes, la ventana propia de una lucha, confederaciones, Ruta de la Seda, recaudadores de impuestos, puntos de reunión, la actividad en curso (Alt+A) y los resultados de una guerra.
5. **Interacciones con ventana propia**: revocar un título, conceder títulos o nombramientos, chantajear o exponer un secreto, convertir en concubina, pedir o conceder un puesto en el consejo o en la corte, comenzar una facción de pretendiente y migrar. Al abrirlas oirás «Ventana del juego sin lectura».
6. **Decisiones que piden elegir** un personaje, un condado, un rito o un título.
7. **Sucesión y tesoro**: cambiar la ley de sucesión, nombrar heredero (solo se anuncia), las leyes provinciales y el presupuesto del tesoro.
8. **Fe y cultura**: hibridar o reformar una cultura, convertirse a otra fe, comparar fes, los santos, y elegir el nombre, el icono o el color de un rito o una cultura nuevos.
9. **Corte real**: las pestañas Grandeza, Artefactos y Elementos visuales dicen «Lectura pendiente».
10. **Corte**: el puesto de consejo del cónyuge, que en 1.21 aparece en la lista de puestos, no se lee; por eso los puestos ya no dicen «1 de N».
11. **Actividades**: la ventana de invitados, la de intención y el panel de viaje del planificador. Además, el lugar donde está tu personaje no aparece en la lista de lugares.
12. **Ejército**: los cambios de fase y el final de un combate no se anuncian solos; hay que recorrer la ventana.
13. **Otros**: el diseñador de gobernantes, personalizar el retrato, multijugador, las categorías y preajustes de reglas, Empezar y Reglas de juego desde el Personaje de la semana, y los títulos eclesiásticos, órdenes sagradas y compañías de mercenarios en la vista de título.

## Fallos conocidos

Fallos registrados en el diario de desarrollo que siguen sin corregir:

- **Pestes**: tras cerrarla con Escape, la ventana vuelve a abrirse sola unos dos segundos después.
- **Pistas**: al cerrar con Escape una vista de título abierta desde Pistas, a veces se oye «Ventana del juego sin lectura» sin que haya ninguna, y el Escape siguiente cierra Pistas.
- **Salir de la partida**: con un evento abierto debajo, la confirmación no responde a las flechas.
- **Eventos**: cuando un texto lleva un icono que el mod aún no conoce, el elemento dice «No se pudo leer este elemento del evento». Si es una opción, Intro no la elige, porque el mod no te deja elegir algo que no ha podido leerte. Se corrigen caso a caso; quedan unos 450 iconos del juego por reconocer.
- **Construcción**: «Obra en cola» puede anunciarse aunque la obra no se haya puesto en cola, y el mod aún no lee la cola de obras. La primera vez que se abre la construcción a veces falta una lectura, y la primera pasada por los distritos posibles puede no decir «no puedes pagarlo».
- **Vista de condado**: Intro sobre «Posesión seleccionada» no hace nada y no lo dice.
- **Concertar matrimonio**: la fila de fe y alianza posible tarda unos 3 segundos en leerse (el retraso viene del juego).
- **Configuración**: si mantienes pulsada Izquierda o Derecha en un deslizador, suena muchas veces, pero el valor solo avanza un paso cada pocos segundos. Pulsa una vez por paso.
- **Traducción del juego**: en el desglose de la opinión, la relación de casa se oye sin su nivel. Es un fallo de la traducción española de CK3, que también se ve en pantalla.

## Si algo falla

Los registros se vacían cada vez que arrancas con `start.bat`, así que guárdalos antes de volver a jugar. Están en la carpeta de CK3 dentro de Documentos (`Documentos\Paradox Interactive\Crusader Kings III`):

- `aac-dev-logs\current\reader.jsonl`: lo que el acompañante recibió y lo que dijo.
- `logs\debug.log` y `logs\error.log`: los registros del juego.
- `crashes\`: si el juego se cerró de golpe, la carpeta del cierre.

Los fallos se informan en las issues del proyecto en GitHub: https://github.com/aefren/accessible-ck3-no-ocr/issues (hace falta una cuenta gratuita de GitHub). Se puede escribir en español. Ayuda mucho decir qué ventana tenías abierta, qué tecla pulsaste y qué oíste, y adjuntar los registros. Los registros pueden mostrar tu nombre de usuario de Windows dentro de las rutas de carpetas.
