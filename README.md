# Accessible CK3 (No OCR)

Crusader Kings III accessibility for blind players with a screen reader, using the keyboard only.

- **[What works today and what is missing](STATUS.md)**: requirements, tested features, what cannot be done yet and known bugs.
- **[Install, play and uninstall](STATUS.md#install-play-and-uninstall)**: with a release package (`install.bat`, `start.bat`, `uninstall.bat`) or from source code.
- **[Keyboard guide](KEYS.md)**: how to play the game with the mod, window by window.
- **[Third-party components and their licenses](THIRD-PARTY-NOTICES.md)**.

**The mod speaks the game's language in every window** (English or Spanish; English for any other language). The installer speaks English. Texts that come from the game are read in the game's language. The translation of the mod's own words started in 0.9.2 with the campaign summary, the clock, numbers and the companion's speech; 0.9.3 added the character window (F1), the top panel, events and the menus, 0.9.4 the rest of the windows except the county view, and 0.9.5 the county view.

Copyright © 2026 Alfred. The code of this project is free software: you can redistribute it and/or modify it under the terms of the [GNU General Public License, version 3](LICENSE). It comes with no warranty. Third-party libraries keep their own licenses. Crusader Kings III files are not part of the project: a release package includes adapted copies of some of them, which remain the property of Paradox Interactive and are not under the GPL.

## En español

Accesibilidad de Crusader Kings III para jugadores ciegos con lector de pantalla, solo con el teclado.

- **[Qué se puede hacer hoy y qué falta](ESTADO.md)**: requisitos, funciones probadas, lo que aún no se puede hacer y fallos conocidos.
- **[Instalar, jugar y desinstalar](ESTADO.md#instalar-jugar-y-desinstalar)**: con el paquete de una release (`install.bat`, `start.bat`, `uninstall.bat`) o desde el código fuente.
- **[Atajos de teclado](ATAJOS.md)**: cómo se maneja el juego con el mod, ventana por ventana.
- **[Componentes de terceros y sus licencias](COMPONENTES-DE-TERCEROS.md)**.

Copyright © 2026 Alfred. El código de este proyecto es software libre: puedes redistribuirlo y modificarlo bajo los términos de la [GNU General Public License, versión 3](LICENSE). Se distribuye sin ninguna garantía. Las bibliotecas de terceros conservan su propia licencia. Los archivos de Crusader Kings III no forman parte del proyecto: el paquete de una release incluye copias adaptadas de algunos de ellos, que siguen siendo de Paradox Interactive y no están bajo la GPL.

Lo que sigue es el historial de entregas, de la más reciente a la más antigua.

## 0.10.0: el instalador en inglés

`install.bat`, `start.bat` y `uninstall.bat` (y `dev_install.bat`, `dev_start.bat` y `dev_uninstall.bat`) dicen sus mensajes en inglés, sea cual sea el idioma del juego o de Windows: «CK3 folder: …», «Checking the CK3 version.», «Installation finished: …», «Close CK3 before installing or updating…». La pausa final ya no usa el aviso de Windows en el idioma del sistema: dice «Press any key to close this window.». Si los archivos de instalación son de otra versión que el mod instalado, el error explica ahora que hay que usar los de la versión instalada. `ESTADO.md` y `LEEME.txt` dan el comienzo en inglés de cada error para reconocerlo. Los errores que vienen del propio Windows siguen en su idioma. Con esto, con el juego en inglés no queda nada del mod en español. Detalle en [docs/instalador-ingles-0.10.0.md](docs/instalador-ingles-0.10.0.md). El jugador probó el paquete: instalar, arrancar y desinstalar. Antes de publicarlo, el paquete deja de llevar los `.pyc` del Python incluido, que guardaban la ruta del perfil del desarrollador, y el generador revisa todo el paquete en busca de esa ruta; `STATUS.md` da en inglés los avisos que citaba en español, y la documentación dice dónde informar de fallos: las issues de GitHub. El mod pasa a llamarse **Accessible CK3 (No OCR)**, para distinguirlo de otros proyectos que usan OCR; con el nombre cambian la carpeta del mod en el perfil, el paquete y el repositorio. Los textos para jugadores ya no hablan de Python. `STATUS.md` y `ESTADO.md` dicen que lo que aún no se puede hacer llegará en futuras versiones.

## 0.9.5: la vista de condado en el idioma del juego

Con el juego en inglés, la vista de condado pasa al inglés con sus tres hojas: el condado (resumen, estadísticas y modificadores, baronías, posesión seleccionada y distritos), la construcción y el tipo de una posesión nueva. Los términos son los del juego en inglés (Holding District, Trade Post, Duchy District, Lessee, De Jure, Winter Severity…). Con esto todas las ventanas del mod hablan en el idioma del juego; sigue en español el instalador. Los «nombres de los atajos» que 0.9.4 daba como pendientes no se dicen en ningún sitio: son una descripción interna del paquete generado. Con el juego en español no cambia nada. La vista de condado esperaba porque dos expresiones de su cursor son demasiado grandes; se comprobó que no llevan texto y que traducir no las agranda, así que reducirlas queda como tarea aparte. Probada por el jugador con el juego en inglés: el condado, las baronías, los distritos y la construcción sonaron en inglés. Detalle en [docs/traduccion-condado-0.9.5.md](docs/traduccion-condado-0.9.5.md).

## 0.9.4: el resto de las ventanas en el idioma del juego

Con el juego en inglés, pasan al inglés todas las ventanas del mod que faltaban salvo la vista de condado: el reino (F2), el título, la fe, las creencias personales, la cultura, la casa y la dinastía, el domicilio, la diarquía, el ejército, el combate, las guerras, el consejo, la corte, las actividades, el estilo de vida, el matrimonio, las interacciones, la barra lateral, las conjuras, las facciones, las pestes, las decisiones y los diálogos del juego, además de la exploración geográfica y las reglas de Nueva partida. Los términos son los del juego en inglés (Rite, Tenet, Barter Goods, Scales of Power…). Siguen en español la vista de condado y las hojas que viven en ella (condado, edificios, tipo de posesión), los nombres de los atajos que dice la compañera y el instalador. Con el juego en español no cambia nada. Sin probar en el juego. Detalle en [docs/traduccion-hojas-0.9.4.md](docs/traduccion-hojas-0.9.4.md).

## 0.9.3: F1, el panel superior, los eventos y los menús en el idioma del juego

Con el juego en inglés, las frases que escriben las ventanas del mod pasan al inglés en la ventana del personaje (F1), el panel superior (Tab, alertas, diplomacia, domicilio), los eventos, el menú de pausa, guardar, cargar y salir, los ajustes, el menú principal, Nueva partida y las lecciones del tutorial. Las palabras comunes de todas las hojas («Sin información adicional», «Ninguno», «1 de 4», «. Intro para abrir») también cambian, así que las demás ventanas quedan mezcladas hasta su turno. La vista de condado sigue entera en español: espera a que se arreglen dos expresiones demasiado grandes. Con el juego en español no cambia nada.

Por dentro, las 407 frases traducidas están en `tools/gui_phrases_english.py` y el generador las cambia por la localización del mod al final, sin tocar el código de cada ventana. `tools/translate_gui.py` lista las que faltan (unas 1800). La compañera reconocía en español la fila donde se escribe el nombre de la partida; ahora la reconoce en los dos idiomas. Probado por el jugador con el juego en inglés: F1, Tab, el menú de pausa, guardar, los ajustes y el menú principal. En esa prueba salieron dos fallos, corregidos y probados después: salir de la partida seguía en español, y el eco de las letras al escribir el nombre de la partida no funcionaba desde 0.6.3, porque la compañera buscaba el texto de la fila en el campo equivocado. Detalle en [docs/traduccion-gui-0.9.3.md](docs/traduccion-gui-0.9.3.md).

## 0.9.2: empieza la traducción al idioma del juego

El mod empieza a hablar en el idioma del juego: en español con el juego en español y en inglés con el juego en inglés o en cualquier otro idioma. Por ahora solo una parte:

- el resumen de campaña (Alt+Z), con los nombres de los recursos tal como los dice el juego;
- el reloj (Mayús+Z, Espacio, Z y X);
- los decimales y las edades en todas las ventanas (con el juego en inglés, «+1.7» y «41 years»);
- los estados de las opciones (activado, seleccionado, no disponible, cargando) y las secciones del menú principal.

El resto sigue en español. Con el juego en español, lo único que cambia es que el resumen dice «Nivel de esplendor», como el propio juego, en vez de «Nivel de renombre». Por debajo queda la base para traducir lo demás: los textos del mod van en catálogos de inglés y español, el mod instala su localización en los nueve idiomas de CK3 y la compañera sabe en qué idioma está el juego. Una prueba cuenta los textos que quedan en español (1910) y falla si aparece uno nuevo. Probado por el jugador con el juego en inglés: Alt+Z, el reloj, los decimales y las edades. Después se tradujo toda la voz propia de la compañera: los nombres de los iconos (con las palabras del juego), los avisos de error, la carga de partida, los eventos, las vecinas y la ubicación en el mapa, el acantonamiento, los avisos de las hojas y el eco al escribir; probado después por el jugador, salvo los edificios, las vecinas, los eventos y el acantonamiento. Las frases que escriben las ventanas del mod (F1, vista de condado, menú de pausa) siguen en español. Detalle en [docs/traduccion-infraestructura-0.9.2.md](docs/traduccion-infraestructura-0.9.2.md).

## 0.9.1: documentación en inglés

La comunidad de jugadores es sobre todo anglófona, así que la documentación para jugadores está ahora también en inglés, como idioma principal: `STATUS.md` (estado), `KEYS.md` (atajos) y `THIRD-PARTY-NOTICES.md` (componentes de terceros), con sus versiones en español `ESTADO.md`, `ATAJOS.md` y `COMPONENTES-DE-TERCEROS.md`. Este README empieza en inglés. El paquete de la release trae `README.txt` en inglés junto al `LEEME.txt`, y la documentación en `documents/english` y `documents/spanish`; `build_release.py` se niega a armarlo si falta un documento en algún idioma o si alguno no dice la versión actual. La documentación avisa de que el mod todavía habla en español: con el juego en inglés, los textos del juego se leen en inglés y los del mod en español. Detalle en [docs/documentacion-ingles-0.9.1.md](docs/documentacion-ingles-0.9.1.md).

## 0.9.1: release local con Python propio

Ya se puede armar un paquete como el de una release: una carpeta y un zip con `install.bat`, `start.bat` y `uninstall.bat`, que llevan su propio Python y el mod ya generado. Quien lo use no necesita instalar Python: descomprime, cierra CK3, ejecuta `install.bat`, y para jugar abre NVDA y ejecuta `start.bat`. `install.bat` comprueba que tu CK3 es exactamente la versión 1.21.1.1 y copia el mod en unos 20 segundos; con otra versión lo dice y no instala nada. El instalador busca ahora el juego en todas tus bibliotecas de Steam, también con `dev_install.bat`. `dev_install.bat` sigue generando el mod, y ahora tarda unos dos minutos, porque el generador ya no vuelve a leer lo que acaba de leer. Si algo falla, el error se dice en una sola línea. El paquete trae un `LEEME.txt` con los pasos. Comprobado en una carpeta y un perfil de prueba; falta que lo pruebe el jugador en su perfil. Detalle en [docs/release-local-0.9.1.md](docs/release-local-0.9.1.md).

## 0.9.1: Mayús+F9 abre Actividades

Con la versión 1.21 del juego, F9 abre Decisiones y Actividades se había quedado sin tecla. Ahora Mayús+F9 abre Actividades y se lee como antes con F9: el estado, los grupos, cada actividad y las casillas de notificación; Intro abre el detalle y desde ahí se llega al planificador. Pulsar Mayús+F9 otra vez cierra la ventana, como el botón del juego. Probado en el juego. Detalle en [docs/tecla-actividades-0.9.1.md](docs/tecla-actividades-0.9.1.md).

## 0.9.0: el mod funciona con CK3 1.21.1

El mod vuelve a instalarse con la versión 1.21.1 del juego. Cambios que notarás, porque los hizo el juego: F5 abre ahora Comercio, que el mod aún no lee; la Corte pasa a F6, Intriga a F7, Facciones a F8 y Decisiones a F9; Actividades ya no tiene tecla. En el menú principal ya no funcionan las teclas 1, 2, 3, 4 y 0: usa las flechas e Intro. En Mi señorío (F2) el desarrollo pasa a ser prosperidad y los condados se agrupan por mercados: Intro pliega o despliega un mercado, y cada condado dice su prosperidad, su control y su opinión popular, con el detalle en Mayús+V. La vista de condado lee la opinión, el control y la prosperidad en ese orden, como la ventana, y tras el nombre de la posesión el invierno, el terreno y el regimiento acantonado; todavía no lee los caminos. En la Corte, los puestos ya no dicen «1 de N» hasta que el mod lea el puesto de consejo del cónyuge, que el juego pone en la misma lista. Los vecinos de F1 se ordenan por prosperidad en lugar de por desarrollo. En la vista de condado vuelve la construcción: tras «Posesión seleccionada», Av Pág lleva a «Distritos», con el distrito de la posesión y cada casilla de distrito; Intro abre un distrito o elige uno nuevo en una casilla vacía, y Ctrl+Intro cancela una obra. Dentro de la construcción, Av Pág y Re Pág pasan entre el distrito, el edificio elegido y las listas de distritos o edificios posibles; Ctrl+Intro construye, mejora o pone la obra en cola, y «Cerrar la construcción» vuelve a la vista. Pasar a una baronía sin titular ya se anuncia. Tras la primera partida de prueba: la construcción ya no ofrece «Cancelar la construcción» si no hay obra, ni repite que el edificio actual ya está construido; Escape en una interacción abierta desde una pista (con la ficha del personaje debajo) cierra la interacción y no la ficha; y si tras «Continuando partida» la partida no empieza a cargar en 15 segundos, la compañera te lo dice. Detalle en [docs/port-ck3-1.21-0.9.0.md](docs/port-ck3-1.21-0.9.0.md).

## 0.8.2: iconos de estado y casillas libres en la ficha (F1)

En la ficha de un personaje, las filas de Familia, Relación, Súbditos y Personas clave dicen ahora los iconos que el juego pone sobre cada retrato: rehén, con ganchos, viajando, heredero jugable, encarcelado, pariente de tu dinastía y los demás. Van entre la edad y la opinión, y Mayús+V lee el tooltip de cada uno. Los retratos vacíos con un «+» son filas nuevas al final de su sección: «Casilla libre: Encontrar cónyuge. Huecos libres: 3». Intro abre la interacción (buscar cónyuge secundario o concubina, educar a un vástago, ofrecer pupilo o tutela) y Mayús+V lee su tooltip con los bloqueos.

## 0.8.1: Cargar y Configuración desde el menú principal

Intro sobre «Cargar» y «Configuración» del menú principal ya abre sus ventanas, y se leen igual que desde el menú de pausa. En Cargar: Arriba y Abajo recorren las partidas y los botones, Intro elige una partida, Mayús+V lee sus datos, Control Intro la carga y Escape vuelve al menú. En Configuración: las mismas teclas que en la partida (Arriba y Abajo, Re Pág y Av Pág, Izquierda y Derecha, Control Espacio, 1, 2 y 3) y Escape guarda y cierra; el menú dice «Configuración guardada». Probado en el juego. Detalle en [docs/cargar-configuracion-menu-principal-0.8.1.md](docs/cargar-configuracion-menu-principal-0.8.1.md).

## 0.8.0: ejército y combate

Al seleccionar un ejército desde la barra lateral (Ctrl+Mayús+Q) ahora se lee su ventana: nombre, soldados, estado, desgaste, suministros, comandante, tropas y a quién sigue; con Mayús+V, el tooltip de cada dato. Si el ejército está luchando se lee la ventana del combate: resultado, fase, cada bando con su comandante y sus soldados, ventaja y tiradas, terreno, hombres de armas y campeones. B y N cambian de ejército. J (disolver) queda desactivada mientras la hoja tiene el foco; G, F, Alt+F, Alt+R y H siguen funcionando y se anuncian. Sin probar todavía; no anuncia por su cuenta los cambios de fase del combate.

## 0.7.16: planificador de actividades

«Planificar» ya no te deja sin voz: el planificador se lee por etapas. La primera fila es siempre «Dejar de planificar la actividad» (Intro sale). En la elección del tipo (Cacería, Cetrería, Legendaria) cada tarjeta dice si está seleccionada o no disponible; Intro la elige y Mayús+V lee su descripción. En la elección del lugar se leen los lugares que el juego marca en el mapa e Intro elige uno, sin ratón. En las opciones se leen el destino, la intención, los invitados, cada opción (Intro abre sus tarjetas) y el coste. Control Intro pulsa Confirmar o Empezar. También se corrige la invitación a una actividad, que no se habría leído. Probado en el juego; falta un lugar (donde está tu personaje) y las ventanas de invitados e intención y el panel Viaje aún no se leen. Detalle en [docs/planificador-0.7.16.md](docs/planificador-0.7.16.md).

## 0.7.15: Actividades (F9)

F9 abre Actividades y ahora se lee en el orden de la ventana: si estás en una actividad (a cuál, fase, estado y viaje) o «No tienes actividades en curso», los grupos con su número de actividades (Intro los pliega), cada actividad con su coste medio y «no disponible» o «no se puede planificar» (la que lleva la X roja), y las casillas de notificación. Mayús+V lee el tooltip: qué te falta para celebrarla y qué ganas. Intro abre su detalle, que se lee entero; Control Intro pulsa «Planificar» (el planificador aún no se lee). Las invitaciones se leen con su carta, el anfitrión y su opinión, las fases, el lugar y el plazo; «Unirse» y «Rechazar invitación» se pulsan con Control Intro sobre su fila. La lista y el detalle de celebrar están probados en el juego; la invitación, no. Detalle en [docs/actividades-0.7.15.md](docs/actividades-0.7.15.md).

## 0.7.14: CK3 arranca con unos 20 GB menos de memoria

Al arrancar, CK3 con el mod llegaba a reservar unos 28 GB de memoria durante unos segundos, aunque luego bajaba. En un equipo con menos memoria podía cerrarse al arrancar. La causa eran dos instrucciones gigantes del mod, de más de un millón de caracteres cada una, que decidían cuándo devolver el foco a Campaña. Ahora miden unos 20.000 caracteres cada una y hacen lo mismo. Medido en el menú principal: el pico baja a menos de 9 GB. Detalle en [docs/pico-memoria-arranque-0.7.14.md](docs/pico-memoria-arranque-0.7.14.md).

## 0.7.13: resumen de batalla activado

El resumen de batalla vuelve al mod. Intro sobre una batalla en la categoría Diplomacia del panel Tab abre el resumen y se lee en el orden de la ventana, con Detalles, Soldados y Campeones. Se corrigieron las cifras (el juego redondea hacia abajo), el nombre corto de los campeones, su opinión y si han muerto. La hoja casi no usa memoria: el pico de unos 27 GB al arrancar CK3 con el mod existe con o sin ella y sigue sin explicarse (CK3 sin mod llega a 10,5 GB). El mod ocupa 129 MB, 16 MB menos que en 0.7.11.

## 0.7.12: CK3 ocupa unos 4 GB menos de memoria

El mod hacía que CK3 ocupara 13,2 GB de memoria en partida, frente a 7,8 GB sin él. Casi toda la diferencia venía del navegador geográfico de Nueva partida (G en «Elegir otro personaje»): sus datos estaban escritos como cerca de 147.000 instrucciones de interfaz que el juego conservaba durante toda la sesión, también en campaña. Ahora esos datos están en archivos de texto del juego y un solo cargador los lee al abrir cada lista. Con la misma partida, CK3 ocupa ahora 9,1 GB. Lo has probado en 867: regiones, posiciones, Retroceso, Germania y Alt+V funcionan igual que antes. También el Reino de Inglaterra y uno de sus ducados. Detalle en [docs/memoria-vestibulo-0.7.12.md](docs/memoria-vestibulo-0.7.12.md).

## 0.7.11: resumen de batalla (todavía desactivado)

**Aún no está en el mod**: con esta lectura activada CK3 se quedaba sin memoria al arrancar y se cerraba. El código queda guardado hasta resolverlo; lo que sigue describe cómo funcionará.

Intro sobre una batalla en la categoría Diplomacia del panel Tab abre el resumen de la batalla, que ahora se lee en el orden en que se ve: primero «Victoria. Batalla en Ailech» y la fecha; después tu comandante y tu estandarte, lo que ganaste (fama, puntuación bélica, contribución…), el comandante enemigo, la barra de fuerzas, tus soldados (iniciales, bajas, supervivientes), el terreno y los soldados enemigos. **Mayús+V** lee el tooltip de cada parte (el de un comandante, los efectos del terreno) e **Intro** sobre un comandante abre su ficha. Al final están **Detalles** (regimientos y caballeros de cada lado, con Ctrl+1 y Ctrl+2 para cambiar de pestaña), **Descartar** (quita la batalla de Diplomacia), **Ir allí** y **Ocultar** (también con Escape). Detalle en [docs/resumen-batalla-0.7.11.md](docs/resumen-batalla-0.7.11.md).

## 0.7.10: ofertas diplomáticas de la barra superior (Tab)

El juego pone en la barra superior, con un sonido, las ofertas que esperan tu respuesta (por ejemplo una llamada a las armas), los compromisos que ya pueden casarse y los resultados de guerras y batallas. No son mensajes: no salían en el Registro de mensajes y el mod no las leía. Ahora el panel de Pistas (**Tab**) tiene una tercera categoría, **Diplomacia** (Av Pág desde Alertas), con cada oferta, su remitente y los días que quedan si son menos de 30. **Mayús+V** dice la fecha y qué pasará si no respondes, e **Intro** la abre. **Supr no hace nada** aquí, porque en el juego el clic secundario rechaza la oferta o rompe el compromiso. Con el juego corriendo, al llegar una oferta nueva se oye «Nuevo aviso diplomático». Detalle en [docs/ofertas-diplomaticas-0.7.10.md](docs/ofertas-diplomaticas-0.7.10.md).

## 0.7.9: nivel de fama y devoción, legitimidad completa y soldados (F1)

En la ficha F1, **Prestigio** dice ahora tu nivel de fama («Prestigio: 905. Nivel de fama: Consolidado») y **Piedad** tu nivel de devoción, que la ventana solo muestra con el dibujo del icono. En tu propia ficha, **Mayús+V** sobre Prestigio o Piedad dice cuánto te falta para el siguiente nivel («Progreso: X/Y para el siguiente nivel de fama»); en el resumen **Alt+Z** también. **Legitimidad** lee con Mayús+V el tooltip completo: el valor sobre el máximo, el cambio mensual, cuánta legitimidad necesita el nivel siguiente y cuánta falta, los efectos del nivel actual y del siguiente, y lo que esperan tus vasallos. **Fuerza militar** añade los soldados actuales sobre el máximo. Detalle en [docs/fama-legitimidad-soldados-0.7.9.md](docs/fama-legitimidad-soldados-0.7.9.md).

## 0.7.8.1: opción de evento con fervor y divergencia

En la carta que anuncia que un rito adopta un dogma, la opción «Que así sea» no se leía («No se pudo leer este elemento del evento») por los iconos de fervor y divergencia y por los enlaces al rito romano y a la fe calcedonia. Ahora se lee con sus consecuencias. También se reconocen de una vez los demás iconos de conceptos del juego (aliado, desarrollo, estrés, tesoro, opinión…), para que no bloqueen otros eventos. Detalle en [docs/iconos-dogma-evento-0.7.8.1.md](docs/iconos-dogma-evento-0.7.8.1.md).

## 0.7.8: invitar a la corte y descripción de invitado (F5)

En la Corte, pestaña «Tus cortesanos», las primeras filas son ahora los botones de la ventana **Invitar a Campeones** e **Invitar a pretendientes** (cuando el juego los muestra). Dicen «no disponible» si no se pueden usar, **Mayús+V** lee la descripción de la decisión e **Intro** abre su detalle. Además, un invitado dice su descripción de invitado junto a la relación, como en la ventana. Detalle en [docs/invitar-cortesanos-0.7.8.md](docs/invitar-cortesanos-0.7.8.md).

## 0.7.7: ficha de los protagonistas de un evento

En un evento, Intro sobre un protagonista (por ejemplo, los candidatos a médico de la corte) abre su ficha F1 para ver sus rasgos, habilidades y demás. Escape la cierra y el evento vuelve al mismo protagonista. Detalle en [docs/ficha-protagonistas-evento-0.7.7.md](docs/ficha-protagonistas-evento-0.7.7.md).

## 0.7.6.1: descripción de evento con enlace a una epidemia y estrés crítico

En «Malos augurios de Oriel» la descripción del evento no se leía («No se pudo leer este elemento del evento») porque nombraba un brote de epidemia («la gripe del humor frío») con un enlace que el mod no conocía. Ahora se lee entera. Lo mismo vale para cualquier evento u opción que nombre una epidemia. La opción «Se las tendrán que arreglar» tampoco se leía, por el icono del estrés crítico; ahora dice «Ganas 20 de Estrés (crítico) porque eres Generoso», y la otra opción ya no repite el estrés («Pierdes 8 de estrés porque eres Generoso»). Detalle en [docs/enlace-epidemia-evento-0.7.6.1.md](docs/enlace-epidemia-evento-0.7.6.1.md).

## 0.7.6: opciones de las decisiones (Aislar capital, Entrar en aislamiento)

En el detalle de una decisión con opciones, como **Aislar capital** o **Entrar en aislamiento**, ya se leen la descripción, el rótulo («Seleccionar una opción válida») y cada opción, con «seleccionada» o «no disponible»; **Mayús+V** dice por qué una opción no está disponible. **Intro** elige la opción enfocada. **Ctrl+Intro** pulsa el botón de la ventana desde cualquier fila: «Elegir una acción» lleva a los efectos de la opción elegida, que se leen solos, y otro Ctrl+Intro toma la decisión. **Atrás** (Intro) vuelve a las opciones. **Cambio**: en todas las decisiones, tomar la decisión es ahora **Ctrl+Intro** (antes Intro). También se lee la casilla «Notificar cuando esta decisión esté disponible», que Intro marca o desmarca. Sirve para 67 decisiones del juego; las que eligen un personaje, un condado, un rito o un título siguen pendientes. Probado en parte en el juego: la lectura de las opciones y sus motivos funciona; falta elegir una opción y tomar la decisión, porque el personaje estaba fuera de su capital y ninguna opción estaba disponible. Que F8 diga disponible una decisión no significa que lo esté alguna de sus opciones: eso solo lo dice el detalle, como en el juego. Detalle en [docs/decisiones-opciones-0.7.6.md](docs/decisiones-opciones-0.7.6.md).
## 0.7.5: dónde está un personaje (F1)

En la ficha de personaje (F1), la fila **Ubicación** dice ahora hacia dónde y a cuántos condados de tu capital está el personaje (de tu ubicación si no tienes capital): «Ubicación: Halifax. Este, a 5 condados de tu capital». Se cuenta por tierra y por los estrechos del juego; si solo se llega por mar, se dice «por mar» con una distancia aproximada (cerca, a media distancia, lejos, muy lejos). Un personaje encarcelado dice también dónde está. **Intro** mueve la cámara y abre la vista de esa propiedad; **Ctrl+Intro** mueve la cámara, cierra la ficha y dice «Cámara en» con el condado. Después de cualquiera de las dos, Alt+X y las vecinas (Ctrl+Mayús+números) parten de ese lugar. **Mayús+V** lee el tooltip del lugar. Si el personaje está en el mar, las dos teclas solo mueven la cámara. Probado en el juego con tu personaje al frente de su ejército y con Jarl Ivar. Detalle en [docs/ubicacion-personaje-0.7.5.md](docs/ubicacion-personaje-0.7.5.md).

## 0.7.4: Pestes

La vista de **Pestes** (tecla **P**, o **Ctrl+3** en Situaciones) se lee en el orden de la pantalla y con sus textos. Sus tres secciones son «Pestes del señorío», «Pestes cercanas» y «Pestes mundiales»: **Intro** sobre una sección la pliega o la despliega, y si está vacía se oye el texto del juego («No hay pestes en tu señorío»). Cada peste es una fila con su cabecera («Gripe del humor frío, Tuberculosis, Menor») y debajo una fila por línea de su ficha: dónde y cuándo empezó el brote, los fallecidos, «Modificadores afectados:» y un icono por fila (la enfermedad, los modificadores del señorío y los de baronía y condado). **Mayús+V** lee el tooltip de cada icono, con los efectos de cada nivel de infección («Por encima del 10%: …»). **Intro** sobre la peste es la lupa del juego: mueve la cámara y abre su detalle, que empieza en el encabezado y tiene «Ir a la enfermedad», «Volver a Pestes» (también Retroceso o B), la misma ficha y las infecciones del dominio, de tu señorío y del mundo; cada baronía dice su índice de infección (Mayús+V: mañana, máximo y resistencia) e Intro abre su vista. Al abrir el detalle se oye «Ver peste» con el nombre de la peste, y al volver, «Volver a Pestes». Probado en el juego: la lista, los tooltips con los niveles de infección y el detalle con las infecciones mundiales. **Fallo conocido**: tras cerrar con Escape, la ventana vuelve a abrirse sola unos dos segundos después (parece que el juego la reabre mientras el mapa sigue en el modo Pestes); por corregir. El tooltip del modo de mapa de pestes queda para más adelante. Detalle en [docs/pestes-0.7.4.md](docs/pestes-0.7.4.md).

## 0.7.3.1: opciones de evento con enlace a una conjura

En «Una conjura en la corte» la opción no se leía («No se pudo leer este elemento del evento») y por eso Intro no la elegía: el mod no deja elegir una opción que no ha podido leerte. Ahora se lee («¡Debemos detener a quien esté maquinando esto!», con su consecuencia «Se destapa la existencia de la conjura Asesinato…») y se elige con Intro. Lo mismo vale para opciones que nombren un artefacto, una actividad o una guerra. Probado en el juego. Detalle en [docs/enlaces-conjura-evento-0.7.3.1.md](docs/enlaces-conjura-evento-0.7.3.1.md).

## 0.7.3: Opinión hacia ti en la ficha de personaje

En la ficha de otro personaje (F1), el primer elemento de Identidad dice ahora su **opinión hacia ti**, el número que el juego muestra bajo su retrato: «Jarl Ivar «el/la Deshuesado» de las Suðreyjar. 23 años. Opinión hacia ti: -29». **Mayús+V** en ese elemento añade, tras la fecha de nacimiento, por qué tiene esa opinión (el desglose del juego) y el efecto del temor si lo hay. Tu propia ficha y la de un personaje muerto no cambian. Probado con las fichas de Ivar, Halfdan y la tuya. En el desglose, la relación de casa se oye sin su nivel («… es (relación de casa): 0»): es un fallo de la traducción española del juego, que también tiene su ventana. Detalle en [docs/opinion-ficha-0.7.3.md](docs/opinion-ficha-0.7.3.md).

## 0.7.2: Creencias personales (Ctrl+Alt+R)

**Ctrl+Alt+R**, o **Intro** sobre «Realización espiritual» en la vista de fe, abre las creencias personales, que ahora se leen en el orden de la pantalla. Con **Re Pág y Av Pág** se pasa por: Creencias personales («Sigues el Insularismo», «Parte de la fe calcedonia»), Tus dogmas personales (cada dogma con su realización espiritual, su popularidad y sus efectos; debajo, «Rechazar dogma personal», con **Ctrl+Intro**, y «Cambiar dogma personal», con Intro; las casillas libres son «Adoptar Dogma personal», con Intro), Realización espiritual (valor, nivel y las marcas de la barra) y la pestaña Dogmas o Doctrinas. **Mayús+V** lee el tooltip del juego de cada fila. Al adoptar o cambiar, la lista de dogmas se abre en su cabecera («Elige un dogma personal que adoptar») y cada dogma se elige con **Ctrl+Intro**; si no se puede, Ctrl+Intro dice por qué. «Dejar de seleccionar» (Intro) cancela, y al cambiar un dogma también Escape, que dice «Selección cancelada». **Ctrl+1 y Ctrl+2**, o Intro en la primera fila de cada pestaña, cambian entre Dogmas y Doctrinas; los grupos se pliegan con Intro. **Límites**: «Ordenar por» solo dice el criterio; de cada grupo de doctrinas se lee la del rito. En la vista de fe se dice ahora «Realización espiritual», como en el juego. Además, Pistas ya no se queda con el foco al aceptar o cancelar una confirmación del juego abierta desde una ventana a la que llegaste por una alerta. Probado: abrir con Ctrl+Alt+R, adoptar y cambiar un dogma con su confirmación; sin probar: rechazar, Doctrinas y la apertura desde la vista de fe. Detalle en [docs/creencias-personales-0.7.2.md](docs/creencias-personales-0.7.2.md).

## 0.7.1: Escape ya no rechaza una propuesta

En una llamada a la guerra, una propuesta de matrimonio, de alianza o cualquier otra que te haga el juego, **Escape ya no cierra la ventana** mientras esté sin responder, porque cerrarla la rechazaba: ahora dice «Escape no cierra esta propuesta, para no rechazarla sin querer. Responde con Control Intro sobre Aceptar o Rechazar». Para responder, **Ctrl+Intro** sobre Aceptar o Rechazar, como siempre. Las propuestas que solo piden «Enterado» se siguen cerrando con Escape. La carta ya no se oye «Lodbrok!. Firmado». Probado con una llamada a la guerra. En la vista de título, al crear un título ya no se oye «L;» delante de los condados de iure ni un requisito vacío «, cumplido», y la sucesión de un título sin crear dice «Sin sucesión que mostrar». Detalle en [docs/escape-propuestas-0.7.1.md](docs/escape-propuestas-0.7.1.md).

## 0.7: Configuración desde el menú de pausa

**Escape**, Abajo hasta «Configuración, tecla 0» e **Intro** abren Configuración, que ahora se lee y se maneja con el teclado: **Arriba y Abajo** recorren los ajustes (al cruzar de categoría se dice su nombre), **Re Pág y Av Pág** saltan de categoría, **Inicio y Fin** al primero y último, **Izquierda y Derecha** cambian una lista de opciones, **Ctrl+Espacio** marca una casilla o pulsa el botón «Reiniciar consejos reactivos», **Alt+V** repite, **Mayús+V** lee la ayuda emergente del ajuste, **1, 2 y 3** cambian de página (Partida, Gráficos, Audio) y **Ctrl+Intro** o Escape guardan y cierran. Cada cambio se anuncia y al volver al menú se dice «Configuración guardada». **Límites**: las listas de Idioma, modo de pantalla, resolución, monitor, tarjeta gráfica y otras sin tabla de claves solo se leen; Intro no hace nada dentro de la ventana. Los **deslizadores** de Audio, el desplazamiento y los retardos de ayuda emergente se cambian con Izquierda/Derecha en pasos de 5% (0,05 s): pulsa una vez por paso, porque mantener la tecla suena muchas veces pero solo avanza un paso cada pocos segundos. Escala de GUI y de renderizado solo se leen. Desde el menú principal Configuración sigue sin lectura. Sin probar en el juego. Detalle en [docs/configuracion-0.6.24.md](docs/configuracion-0.6.24.md).

## 0.6.23: corte real (Mayús+F2), primera entrega

La corte real ya tiene lectura: el encabezado («Corte real de Alba, nivel 3 de grandeza…»), las cuatro pestañas (Salón del Trono, Artefactos, Grandeza y Elementos visuales; Intro las activa y Ctrl+1…3 siguen igual) y el Salón del Trono con las situaciones de corte y «Celebrar corte» o «Pedir audiencia». Grandeza, Artefactos y Visuales dicen «Lectura pendiente». Sin probar en el juego. Detalle en [docs/corte-real-0.6.23.md](docs/corte-real-0.6.23.md).

## 0.6.22.1: la compañera ya no enmudece en la segunda partida

Al salir al menú principal y empezar o cargar otra partida sin cerrar CK3, el mod dejaba de hablar en la partida nueva (ni reloj, ni F1, ni eventos). Ahora el mod se reinicia al volver a una partida. Probado por el jugador. Detalle en [docs/segunda-partida-0.6.22.1.md](docs/segunda-partida-0.6.22.1.md).

## 0.6.22: menú principal por secciones

La pantalla de inicio ya se lee entera, en secciones que se alternan con **Re Pág y Av Pág**: **Menú** (las once opciones y, al final, la suscripción), **Personaje de la semana** (nombre y edad, fecha, escudo, cultura, rito, gobierno, señorío, dificultad, logros, historia, Empezar y Reglas de juego), **Redes sociales**, **DLC** y **Versión**. Arriba y Abajo recorren la sección sin salir de ella; al cambiar de sección se dice su nombre (también «Un jugador» y «Multijugador»). **Mayús+V** lee el tooltip del elemento con el texto del juego: en Continuar, la partida guardada y los iconos del botón (Ironman, DLC que faltan, logros desactivados); en Reglas de juego, el estado de los logros. Intro solo actúa en Continuar y Nueva partida: **Empezar, Reglas de juego, suscripción, redes, DLC y versión solo se leen** por ahora. Probado por el jugador (lectura, secciones, Re Pág/Av Pág y Mayús+V); sin ver aún los tooltips de logros, DLC, escudo y Reglas de juego. Detalle en [docs/menu-principal-0.6.22.md](docs/menu-principal-0.6.22.md).

## 0.6.19: crear rito y Ctrl+Inicio / Ctrl+Fin

**Ctrl+Inicio** y **Ctrl+Fin** saltan al primer y al último elemento de la categoría actual en F1, la vista de cultura, la de fe, divergir cultura y crear rito. La vista de fe tiene una categoría nueva **Acciones** («Modificar rito» o «Reformar rito», «Crear rito separado de la fe X»); Intro abre la ventana de creación, que ahora se lee en seis categorías: **Preceptos centrales** (Intro sobre un hueco abre la lista de preceptos), **Pecados y virtudes**, **Doctrinas** (Intro abre la lista de la doctrina), **Resumen** (motivos de bloqueo, tolerancia de fe, adopción del señorío, divergencia, coste en piedad y el botón; **Ctrl+Intro** modifica, crea o reforma el rito) y las listas **Elegir precepto** y **Elegir doctrina**, que aparecen al abrirlas. Aún sin lectura: el nombre, el icono, el color y los convertidos. Un gobernante solo puede crear o modificar un rito una vez en su vida. Probado por el jugador salvo crear de verdad un rito (hace falta piedad). Detalle en [docs/crear-rito-0.6.19.md](docs/crear-rito-0.6.19.md).

## 0.6.18: divergir de la cultura

Intro sobre «Divergir cultura» en la vista de cultura abre la ventana, que ahora se lee en cuatro categorías (Re Pág/Av Pág): **Pilares** (el nombre propuesto y la ética, el idioma, la herencia, la tradición marcial y la estética; Intro elige y lo bloqueado dice por qué), **Tradiciones** (las de tu cultura con su coste; Intro elige la que se sustituye), **Resumen** (por qué no se puede crear, la nueva cultura, la aceptación, la adopción del señorío, el coste y «Divergir cultura»; **Ctrl+Intro diverge** y cierra la ventana) y **Sustituir tradición** (aparece al elegir una: las cinco categorías, la lista y Cancelar). Aún sin lectura: editar el nombre, el color y la lista de vasallos. Comprobado técnicamente; **pendiente de probar en el juego**. Detalle en [docs/divergir-cultura-0.6.18.md](docs/divergir-cultura-0.6.18.md).

## 0.6.17: vistas de fe y cultura

En F1, **Intro** sobre «Fe» y sobre «Cultura» (categoría «Habilidades, fe y cultura») abre la vista del rito o de la cultura, que ahora tienen lectura propia (Re Pág/Av Pág cambian de categoría, Mayús+V lee el tooltip del juego, Escape cierra). **Cultura**: nombre, relación con la tuya, aceptación cultural y cabeza de cultura (Intro abre su ficha); etos, herencia, marcialidad, idioma, estética y tradiciones con su efecto; fascinación y difusión cultural actuales y la próxima prevista; la lista de eras (Intro selecciona una) y las innovaciones de la era seleccionada por grupos, con **Ctrl+Intro** para elegir una como fascinación si eres el cabeza de la cultura. **Fe**: el rito mostrado (principal o separado, herético, el tuyo) con su divergencia, la fe y su familia, el fervor, tu cumplimiento espiritual y cómo se ven los ritos; la cabeza de la fe, la del rito y los aspirantes (Intro abre su ficha); preceptos centrales, doctrinas por categoría, virtudes y pecados, lugares sagrados y órdenes sagradas. Aún sin lectura: comparar fes (Alt+D), santos, crear o reformar un rito, convertirse, y reformar, hibridar o divergir la cultura. Comprobado técnicamente; **pendiente de probar en el juego**. Detalle en [docs/fe-cultura-0.6.17.md](docs/fe-cultura-0.6.17.md).

## 0.6.16: reparto de poder (diarquía)

La ventana de la diarquía, que se abre con Intro sobre la fila de diarquía del Resumen de Mi señorío, tiene lectura propia en tres categorías (Re Pág/Av Pág): **Diarquía** (el estado, las pestañas «Tu diarquía» y «Reparto de poder del señor», los mandatos que Intro elige, la balanza de poder con sus niveles, «Mover la balanza», «Nombrar regente», el diarca con su retrato, puntuación de sucesión, aptitud, lealtad y beneficios, y «Fin de regencia» y «Afianzar la regencia»), **Sucesión de regencia** y **Candidatos a regente** (con **Ctrl+Intro** se nombra al candidato). Mayús+V lee los tooltips del juego y Intro despliega los desgloses de puntuación, aptitud y lealtad. Arregla además que «Preferida por …» dijera un punto antes de la «y». Probado por el jugador con un personaje sin diarquía activa (mandatos, balanza, candidatos y nombrar con confirmación); pendientes las pestañas, mover la balanza y fin o afianzar la regencia. Ver [diarquia-0.6.16.md](docs/diarquia-0.6.16.md).

## 0.6.15: Sucesión y Súbditos de Mi señorío

En Mi señorío (F2), Ctrl+4 lee la pestaña **Sucesión** y Ctrl+2 la pestaña **Súbditos**; con ellas las cuatro pestañas tienen lectura. **Sucesión** (Re Pág/Av Pág cambian de categoría): Heredero (tu heredero jugable con su retrato, quién lo prefiere, el aviso de que no es el heredero principal y «Nombrar heredero», que solo se anuncia), Títulos de la sucesión (los que heredas, los que pierdes con su heredero y sus títulos, los que se pierden por el tipo de posesión y las excepciones con su ley y heredero; Intro abre la vista del título), Línea de sucesión (cada persona con su retrato) y, con un gobernante nómada, el kurultái (estable o caótico, votos y electores). **Súbditos**: opinión de vasallos, temor, límite de vasallos y vasallos por postura, y tres listas (vasallos poderosos, tributarios y vasallos) con **tres líneas por súbdito**: identidad (relación, postura, obediencia, opinión, directiva), señorío (título, tamaño y lo que te paga) y contrato (grupo, obligaciones, posición, lealtad del título). Intro abre la ficha, Mayús+Intro su menú, Mayús+V lee los tooltips del juego y **Ctrl+Intro** hace la acción de la línea: dar directiva (línea 1), liberar tributario (línea 2) o modificar el contrato (línea 3). Los filtros de gobierno y de postura no se pueden cambiar desde la hoja (el juego no ofrece función para ello); solo avisa del filtro de gobierno activo. Probado por el jugador (Sucesión, cabecera y vasallo poderoso de Súbditos, Intro y Escape); pendientes las acciones con Ctrl+Intro, tributarios, repartos y kurultái. Ver [sucesion-subditos-mi-senorio-0.6.15.md](docs/sucesion-subditos-mi-senorio-0.6.15.md).

## 0.6.14: Leyes de Mi señorío

En Mi señorío (F2), Ctrl+3 ya lee la pestaña Leyes en cuatro categorías (Re Pág/Av Pág). Cada grupo de leyes va en una línea con su ley vigente («Autoridad de la corona: Limitada, nivel 2»); Mayús+V lee el tooltip de la ley e Intro despliega los niveles del grupo. Cada nivel dice si es el vigente, si se puede promulgar (con su coste) o por qué no, y Mayús+V lee lo que muestra el juego (requisitos, efectos y coste). **Ctrl+Intro promulga**; el juego probablemente pida una confirmación (sin comprobar aún), que se acepta con Ctrl+Intro y se cancela con Escape. Además: aprobación de los vasallos poderosos o del kurultai, leyes de sucesión (Intro abre su ventana de cambio, que avisa de que aún no tiene lectura), Ver elección y elecciones por título (abren la hoja de elección), leyes provinciales y presupuesto del tesoro (su ventana de gestión no se abre mientras no tenga lectura). Pendiente de prueba en el juego; Súbditos y Sucesión siguen en «Lectura pendiente». Detalle en [docs/leyes-mi-senorio-0.6.14.md](docs/leyes-mi-senorio-0.6.14.md).

## 0.6.13: vista del título completa

La vista de un título dice su rango («Ducado título»), «Tu título» o «No tienes derechos sobre este título» como el juego, y la política de guerras fronterizas. El titular y cada persona de la línea de sucesión dicen su opinión hacia ti y los iconos de su retrato (heredero, ganchos…); Mayús+V da la opinión desglosada y los tooltips. Los títulos de iure se leen con el nombre primero. En Acciones hay «Tu personaje» (tu ficha) y las interacciones con el titular que muestra el juego (como Comprar derechos), con el motivo si no están disponibles. Pendiente de probar en el juego. Ver [vista-titulo-retratos-0.6.13.md](docs/vista-titulo-retratos-0.6.13.md).

## 0.6.12: pretendientes completos y correcciones de F2

Cada pretendiente dice lo que muestra su tarjeta: edad, parentesco, opinión, iconos del retrato (heredero, ganchos…), tipo de derecho y casa; Mayús+V da sus tooltips, qué significa su derecho y la comparación de fuerzas. Escape en los pretendientes vuelve a la vista del título, donde estabas. Corregido: al pasar de Resumen a Dominio en Mi señorío no se decía nada (y el ducado callaba), y en la vista del título un grupo de vasallos decía «Sin texto». Pendiente de probar en el juego. Ver [pretendientes-foco-0.6.12.md](docs/pretendientes-foco-0.6.12.md).

## 0.6.11: Mi señorío (F2) como en la ventana

En Mi señorío, Intro sobre el título, un ducado o un condado abre su vista, como el clic de su escudo, y Mayús+V lee su tooltip. El ducado que no es tuyo lo dice («de iure, no es tuyo»). Bajo cada condado, Desarrollo y Control son filas propias: Mayús+V lee su tooltip del juego e Intro despliega el desglose del cambio. Mayús+V sobre una posesión lee los tooltips del oro, las levas, la capital y la obra en curso. Resumen añade la ley del señorío y, en Mayús+V, el gobierno; Intro sobre la diarquía abre su ventana (aún sin lectura). En Ingresos, Intro despliega el desglose del oro, las levas y el pago al señor; hay una fila de límite de dominio y, con señor, la de modificar tu contrato. Leyes, Sucesión y Súbditos llegarán en las próximas fases. Pendiente de probar en el juego. Ver [mi-senorio-0.6.11.md](docs/mi-senorio-0.6.11.md).

## 0.6.10: ordenar y filtrar de matrimonio

En Concertar matrimonio, Av Pág abre «Ordenar y filtrar» con la ordenación por habilidades y los 15 filtros del juego. Cada filtro se lee en una línea con su valor («Cultura: francesa»); Intro despliega sus opciones y elegir una vuelve al filtro y lo anuncia. Inicio y Fin saltan al primer y último elemento (o opción) y X restablece los filtros y lo anuncia, sin subir la velocidad del juego. Lo mismo en la elección de heredero y en los cortesanos de F1 y la Corte.

## 0.6.9: lecciones del tutorial y consejos reactivos

Las alertas «?» de la barra superior (consejos reactivos) se leían como claves sin resolver; ahora en Pistas, Alertas, dicen «Consejo: Títeres». La **lección** que abren (ventana «Ritos, fes y religiones (1/5)») tiene hoja: al aparecer o cambiar de paso se avisa («Lección: título (1/5). Control Mayús T para leerla»), **Ctrl+Mayús+T** la lee en el orden de la ventana (título, Leer más tarde, texto, instrucción, Atrás, Repetir, Omitir, Siguiente) y Escape devuelve el foco. Intro actúa sobre los botones; **Omitir lección con Ctrl+Intro**; Mayús+V da el tooltip de la X. No toma el foco: puedes seguir jugando con ella abierta. Intro sobre un consejo en Alertas enfoca la lección. Probado: alertas, lectura de la lección y Escape; pendiente: Siguiente, Omitir, Atrás, Repetir y Ctrl+Mayús+T. Ver [lecciones-0.6.9.md](docs/lecciones-0.6.9.md).

## 0.6.8: pretendientes a un título

Intro sobre «N pretendientes» en las acciones de la vista del título abre la lista de pretendientes: cada uno con su tipo de derecho y si es aliado; Mayús+V compara las fuerzas e Intro abre su ficha. Además, desde la vista del título Intro sobre una persona abre su ficha con el foco correcto, y los comandos no disponibles (usurpar, destruir…) dicen el motivo solo con Mayús+V. Pendiente de probar en el juego. Ver [pretendientes-0.6.8.md](docs/pretendientes-0.6.8.md).

## 0.6.7: vista de un título

En la vista de condado, Intro sobre «De iure: …» abre la vista del título (ducado, reino, imperio). Esa vista tiene ahora lectura: Resumen (titular, reclamación, de quién es parte de iure, capital), Vasallos, Sucesión y Acciones (crear, destruir, usurpar, hacer primario y quitar leyes con Ctrl+Intro y la confirmación del juego). Intro sobre un título la abre y la hoja relee. Sin lectura: títulos eclesiásticos, órdenes sagradas y mercenarios. Pendiente de probar en el juego. Ver [vista-titulo-0.6.7.md](docs/vista-titulo-0.6.7.md).

## 0.6.6: vista de condado, terreno y botones

Las filas de **Baronías** dicen el terreno («Tralee, Castillo, terreno Pantano…») y el estado de la posesión (terreno, invierno…) abre «Posesión seleccionada». Control lee los efectos de su nivel y la fertilidad se despliega con Intro. En **Resumen** hay botones con Intro: ir a la capital del condado, volver, siguiente posesión y personalizar título; con Ctrl+Intro, abandonar las tierras (pastor); y mover el domicilio (aventureros) y buscar vasallo cuando existen. Pendiente de probar en el juego. Ver [condado-terreno-0.6.6.md](docs/condado-terreno-0.6.6.md).

## 0.6.5: cortesanos en tres líneas

La lista de cortesanos de F1 (**Ctrl+3**) y «Tus cortesanos» de la Corte (F5) se lee como la tarjeta de la ventana, con tres líneas por personaje: (1) nombre, edad, relación, opinión e iconos de estado; (2) las cinco habilidades;
(3) casa, rasgos, reclamaciones, fe y cultura. **Mayús+V** de cada línea da los tooltips del juego de sus elementos; Intro abre la ficha desde cualquier línea. Con **Av Pág** desde la lista, «Ordenar y filtrar cortesanos»: invertir orden, ordenar por cada habilidad y los filtros de la ventana. Pendiente de confirmar en el juego. Ver [cortesanos-0.6.5.md](docs/cortesanos-0.6.5.md).

## 0.6.4: Alt+F4 en la partida

Alt+F4 abre la misma confirmación de salir y ahora también se lee. Pendiente de confirmar. Ver [salir-partida-0.6.3.md](docs/salir-partida-0.6.3.md).

## 0.6.3: salir de la partida desde el menú de pausa

**Intro** sobre «Salir de la partida» abre la confirmación y la lee: la pregunta, la casilla de guardar antes de salir (Intro alterna), Salir al menú principal y Salir a escritorio (cada uno con **Ctrl+Intro**) y
Cancelar (Intro o Escape). Al cancelar, el menú vuelve a leer su fila. Pendiente de confirmar en el juego. Detalles en [salir-partida-0.6.3.md](docs/salir-partida-0.6.3.md).

## 0.6.2: guardar y cargar partida desde el menú de pausa

En el menú de pausa (Escape), **Intro** sobre «Guardar partida» o «Cargar partida» abre esa ventana y la lee. **Guardar**: nombre propuesto, avisos de nombre no válido o de sobrescritura, las partidas existentes
(Mayús+V da casa, título, fechas y versión), Cancelar y Guardar; **Intro sobre el nombre** empieza a escribir (dice cada letra; Intro o Escape terminan) y **Ctrl+Intro guarda**; al empezar a guardar dice «Guardando
partida». **Cargar**: las partidas (Intro elige), «Mostrar partidas no válidas» (Intro alterna), la partida elegida con sus datos y **Ctrl+Intro carga**; Borrar y Borrar todas solo se leen. Al cerrar la ventana con Escape el
menú vuelve a leer su fila. Pendiente de confirmar en el juego. Detalles en [guardar-cargar-0.6.2.md](docs/guardar-cargar-0.6.2.md).

## 0.6.1: el menú de pausa se lee

Con **Escape** en la partida el menú de pausa ya dice «Menú de pausa. Continuar, tecla Escape.» y **Arriba/Abajo** lo recorren entero: Continuar, Guardar partida (tecla 1), Cargar partida
(tecla 2), Abrir para multijugador, Cambiar personaje (tecla 3), Salir, Cuenta, Configuración (tecla 0), Logros, Reglas de juego, el estado de Ironman y de los logros, y la versión. Lo bloqueado
se anuncia «no disponible» y **Mayús+V** da el motivo. Las teclas 1, 2, 3, 0 y Escape siguen funcionando y ahora dicen lo que hacen. Por ahora solo se anuncia: Intro no activa nada.
Pendiente de confirmar en el juego. Detalles en [menu-pausa-0.6.1.md](docs/menu-pausa-0.6.1.md).

## 0.6: las guerras de un personaje

En la categoría Diplomacia de F1, sobre un elemento de guerra (el escudo con la puntuación bélica), **Ctrl+Intro** abre la vista de esa guerra, como el clic del juego («Clic para ver»); **Intro** sigue abriendo
la ficha del otro bando. Así se puede ver una guerra ajena, como la de otro gobernante, que el menú de interacciones no ofrece.

La vista **Ver guerra** sigue el orden de la ventana (cabecera, puntuación bélica y bajas; en cada bando líder, postura, soldados y aliados; en la paz, los cautivos antes del texto) y cada elemento da en **Mayús+V** el
tooltip del juego, con las bajas y los soldados de cada batalla. Intro sobre «Aliados» despliega la lista del bando. Se corrigió un cierre del juego al ver una guerra en la que no participas. Confirmado en el juego salvo lo
indicado en [guerras-diplomacia-0.6.md](docs/guerras-diplomacia-0.6.md).

## 0.5.17: nombrar a los hijos y leer a los protagonistas en los eventos

En un evento de nacimiento ahora puedes recorrer con Arriba/Abajo a los protagonistas («Síthmaith Dál Fiatach, Tu Cortesano, opinión -13»), el nombre de cada hijo y sus sugerencias. **Intro** sobre un
nombre lo edita (se anuncia cada letra), **Intro** de nuevo lo aplica y **Escape** lo cancela. Las sugerencias dan el nombre de un familiar, de un antepasado o uno al azar de la fe o la cultura. El mismo
código sirve para el nombre del papa (sin probar). Imprimir pantalla ya no se absorbe durante los eventos. Confirmado por el jugador salvo lo indicado en [nombrar-eventos-0.5.17.md](docs/nombrar-eventos-0.5.17.md).

## 0.5.16: vecinos por tierra y por mar, con soldados y guerra

En el menú de vecinos (**Ctrl+Mayús+G** en F1) los gobernantes con vasallos y sin ellos van ahora en la misma lista, primero los que tienen vasallos. **Re Pág/Av Pág** alterna entre
«Vecinos por tierra» y «Vecinos por mar» (solo los que no tocan por tierra). Cada gobernante dice tras el nombre y el rumbo cuántos soldados tiene y si está en guerra: «Earl Diarmait mac
Donnchad de Leinster, este. soldados 661, en guerra.». Pendiente de confirmar en el juego. Detalles en [vecinos-tierra-mar-0.5.16.md](docs/vecinos-tierra-mar-0.5.16.md).

## 0.5.15: respuestas más rápidas en la partida

Los mensajes de la partida salen hacia el lector en cuanto están listos, sin esperar a un pulso fijo de 0,2 s, y el juego trabaja menos en
cada fotograma porque el relleno de 8 KB que obliga a escribir el registro se añade solo al enviar. El reenvío de seguridad ya no retrasa
la tecla siguiente. La compañera mide además cuánto tarda cada pulsación en hablar (`tools/latency_report.py`). Pendiente de confirmar en
el juego. Detalles en [rendimiento-transporte-0.5.15.md](docs/rendimiento-transporte-0.5.15.md).

## 0.5.14: vista detallada de Diplomacia en F1

En F1, **Alt+D** abre y cierra la vista detallada de Diplomacia del juego: cada aliado, guerra o confederación con su texto y la puntuación de guerra a la vista, sin pasar
el ratón, y el mapa en modo de relaciones diplomáticas. Es la misma pantalla que ve quien sigue la partida. El lector anuncia si se abre o se cierra y cuántos elementos hay.
Pendiente de confirmar en el juego. Detalles en [diplomacia-detallada-0.5.14.md](docs/diplomacia-detallada-0.5.14.md).

## 0.5.13: la ficha F1 completa su información

F1 lee ahora estrés, idiomas, «Encontrar cónyuge» y el tipo de heredero. Mayús+V da el detalle de aliados, legitimidad, cultura, fe, gobierno,
título del señorío y títulos, y explica por qué cada persona tiene esa opinión. Intro abre la ficha de un aliado y, con aviso, la ventana de un título.

## 0.5.12: candidatos de matrimonio en tres filas

En **concertar matrimonio**, cada candidato se lee en tres filas, como en la ventana: nombre, edad, salud y opinión; habilidades y
rasgos; fe, cultura, casa y si hay alianza posible. **Mayús+V** en la tercera da los aliados con su fuerza militar (antes se decía
«Fuerza militar: 0», que era la del candidato). **Intro** elige y **Alt+V** abre la ficha desde cualquier línea. Pendiente de
confirmar en el juego. Detalles en [matrimonio-candidatos-0.5.12.md](docs/matrimonio-candidatos-0.5.12.md).

## 0.5.11: concertar matrimonio, lectura completa

Con la pareja elegida, la ventana de **concertar matrimonio** ahora se lee entera y en el orden de la pantalla: remitente y receptor,
los dos cónyuges con su opinión, el prestigio que gana cada lado, la casa de los hijos, la descendencia, los rasgos congénitos,
las alianzas con su fuerza militar (**Intro** abre la ficha del aliado) y el cambio de relación entre casas. **Mayús+V** da el
desglose del prestigio, de la descendencia y de cada rasgo. Pendiente de confirmar en el juego.
Detalles en [matrimonio-0.5.11.md](docs/matrimonio-0.5.11.md).

## 0.5.10.1: mansión (domicilio) accesible

**Residencia** en la hoja de Casa (F-casa) abre la mansión con **Intro**. Se lee por zonas: cabecera con el nombre, pestaña lateral
(resumen de edificios y recursos), controles superiores y edificios de la escena. **Intro** sobre un edificio abre su panel
(casillas internas, árbol de mejoras, efectos y costes); **Ctrl+Intro** construye o mejora con las condiciones del juego,
**Mayús+V** lee los tooltips, **Escape** o **Retroceso** vuelven un nivel y, desde la escena, cierran. Demoler y cancelar abren la
confirmación original. Esta versión corrige el cierre inesperado del juego al abrir la mansión y dos anuncios repetidos al abrir y
cerrar el resumen. Abrir y recorrer la mansión está confirmado con registro; los avisos de volver a la escena aún no.
Detalles en [mansion-0.5.10.md](docs/mansion-0.5.10.md) y [correccion-mansion-0.5.10.1.md](docs/correccion-mansion-0.5.10.1.md).

## 0.5.9: transferir vasallo, elecciones y pacto de vasallaje

**Matrimonio:** la barra anterior a los candidatos permite invertir el orden y ordenar por Diplomacia, Marcial, Administración,
Intriga y Aprendizaje. **Página abajo** abre Fe, Cultura y Alianza militar; **Intro** selecciona una opción y anuncia cuál está
marcada. «Predeterminados» restablece los filtros. **Alt+V** abre la ficha completa del candidato y **Escape** vuelve a la
misma fila. Ordenación, filtros, restablecimiento y regreso desde la ficha probados con lector;
detalles en [matrimonio-filtros-0.5.9.md](docs/matrimonio-filtros-0.5.9.md).

Las tres ventanas abiertas desde **Pistas** tienen hoja propia. **Arriba/Abajo** recorre, **Re Pág/Av Pág** cambia de sección y
**Mayús+V** lee los tooltips. Transferir reutiliza la selección y los efectos de las interacciones; **Ctrl+Intro** envía mediante
la ventana de transferencia. En elecciones, **Ctrl+1/Ctrl+2** muestra Candidatos/Electores; **Ctrl+Intro** sobre una candidatura
la nomina. El pacto conserva obligaciones y derechos a la izquierda y resultados a la derecha: **Intro** elige un nivel o alterna
un derecho, y **Ctrl+Intro** modifica el pacto. Las condiciones originales siguen vigentes.
Elecciones tiene evidencia de nombres, puntos y Mayús+V; transferencia y pacto conservan pruebas específicas y el comentario
favorable del jugador, sin acreditar cada acción de envío. Alcance y límites en [vistas-pistas-0.5.9.md](docs/vistas-pistas-0.5.9.md).

El registro también detectó una descripción de carta con enlace de glosario que el lector aún rechaza y avisos de la vista
de corte. Son incidencias pendientes, documentadas junto a la evidencia de matrimonio.
Suite completa: **718 pruebas Python y 61 PowerShell aprobadas** (instalación, arranque, registros y rutas de Steam).

## 0.5.8: casa y dinastía, legados, aspiración e historia de relaciones

Desde la hoja de casa y dinastía, **Intro** abre tres ventanas más: los **legados** de la dinastía (cada legado con sus perks; Intro sobre uno desbloqueable lo
desbloquea tras la confirmación del juego), la **aspiración de casa** (Intro elige aspiración y nivel; **Ctrl+Intro** cambia o mejora, y dice el motivo si no se puede)
y la **historia de una relación** entre casas. Legados e historia de relaciones, probados con lector; la aspiración (solo gobiernos que la tienen) queda por probar. Detalles en docs/casa-dinastia-0.5.8.md.

## 0.5.7: casa y dinastía

Con **Intro** sobre «Casa» o «Dinastía» en la categoría Identidad de F1 se abre la ventana de casa y dinastía, ahora con lectura completa: la casa (jefe,
heredero, fuerza militar, miembros, modificadores), la dinastía (dinasta, esplendor, renombre, legados), las casas de la dinastía (Intro cambia a otra), la
unidad de la casa (gobiernos de clan, con sus decisiones) y las relaciones entre casas. **Re Pág/Av Pág** cambian de categoría, **Arriba/Abajo** recorren
los elementos y **Mayús+V** lee el tooltip del juego; Intro sobre una persona abre su ficha y sobre «miembros vivos» abre su lista. La fila de casa de F1 dice
también «cabeza de la dinastía» y «no es miembro legítimo». Probado con lector (casa propia); quedan por probar casas ajenas y la unidad de la casa. Detalles en docs/casa-dinastia-0.5.7.md.

## 0.5.6: pestañas del Consejo y puesto vacío

Al abrir F4 se avisa de que el consejo del señor es otra pestaña (**Ctrl+2**; **Ctrl+3** el del señor principal). Un puesto sin consejero ni
tarea, como el cónyuge, dice el nombre del puesto en vez de «: sin nombrar». Detalles en docs/consejo-pestanas-0.5.6.md.

## 0.5.5: información de los consejeros en F4

La fila de cada puesto del consejo dice ahora la **opinión** del consejero («, opinión +51»), su **parentesco** con tu familia o dinastía,
si tu obispo **aprueba o desaprueba** a su señor y si el consejero **tiene tierras**. Al desplegar un puesto con Intro hay elementos de
lectura para la opinión, el parentesco, la aprobación del obispo y la habilidad; **Mayús+V** da el desglose del juego. Detalles en docs/consejo-informacion-0.5.5.md.

## 0.5.4: tareas de condado del consejo sin mapa

En **F4** (tu consejo), las tareas que el juego pide elegir en el mapa (Integrar título, Inventar derechos, Desarrollo…) se empiezan con
**Intro** sobre el condado del foco de **Alt+X** (cámbialo con Alt+X, Ctrl+Mayús+1…0 o Inicio). La fila dice «…, en Condado de X» y, si
no es posible, «no disponible aquí»; Mayús+V da el motivo del juego. Detalles en docs/tareas-condado-0.5.4.md.

## 0.5.3: cámara e Inicio en la navegación de condados

Al seleccionar un condado adyacente (**Ctrl+Mayús+1…0** dos veces) la cámara se centra en él. **Alt+X** y las vecinas siguen en ese
condado aunque cierres la vista con Escape. **Inicio** lleva la cámara a tu capital, lo anuncia y devuelve Alt+X a la capital. Comprobado con el registro de una sesión del jugador (cámara, Alt+X tras Escape e Inicio con la vista abierta).
Detalles en docs/foco-provincia-0.5.3.md.

**0.5.2: vista de condado (solo lectura).** Cuando se abre la vista de un condado (Intro sobre una posesión de F2, una pista,
**Ctrl+Mayús+1…0** dos veces o **Alt+X** dos veces para el de tu capital), una hoja lee sus datos: **Re Pág/Av Pág** cambian de
categoría (Resumen, Estadísticas, Modificadores, Baronías, Posesión seleccionada y Edificios), **Arriba/Abajo** recorren los
elementos, **Izquierda/Derecha** pasan a la baronía anterior o siguiente y **Mayús+V** lee el tooltip del juego. Los edificios de
otros personajes se leen igual. **Fase 2**: **Intro** sobre una casilla de edificio abre su construcción (lista de edificios con coste y
tiempo, o los niveles del edificio con sus desgloses); **Ctrl+Intro** construye, mejora, cancela o reemplaza; también elegir el tipo de una
posesión nueva, trasladar la capital, fijar la posesión, revocar el arriendo y arrasar.
[Detalle](docs/vista-condado-0.5.2.md). Pendiente de instalar y probar.

**0.5.1: F1 con «Modificadores y muertes», lista de muertes y CK3 1.20.1.1.** Nueva categoría de la ficha (segunda; Rasgos pasa a tercera)
con los modificadores temporales y la cuenta de muertes; Intro abre su lista, que ahora se lee.
[Detalle](docs/f1-modificadores-muertes-0.5.1.md) y [compatibilidad con 1.20.1.1](docs/compatibilidad-1.20.1.1.md). Probado con lector (run 76855c86).

**0.5: ejércitos automáticos.** En **F3**, «Ejércitos automáticos» (Intro activa o desactiva) y
«Ajustes» (Intro, Ctrl+Intro cambia cada opción y «Aplicar» guarda). Así el jugador puede hacer
guerras mientras llega el control manual del ejército. [Detalle](docs/ejercitos-automaticos-0.5.md).
Pendiente de instalar y probar.

**0.4.4: vista de ejército (F3) terminada y acantonamiento por teclado; probado con lector.**
F3 lee y maneja tropas, regimientos, caballeros, levas y mercenarios.
[Resumen de F3](docs/ejercito-f3-0.4.4.md).
El juego solo deja acantonar hombres de armas con un clic en el mapa. Esta versión prueba
cómo hacerlo con el teclado. En **F3**, **Intro** sobre un regimiento abre su vista y
«Reclutar ejércitos» pasa a **Ctrl+Intro**. En la vista, **Ctrl+Mayús+S** entra en el modo
de acantonar: **Arriba/Abajo** recorren las baronías del dominio con lo que
ganaría el regimiento en cada una (las posesiones cedidas, como los templos de una fe
teocrática, dicen que no están en tu dominio) e **Intro** centra la cámara en la
baronía, la compañera hace el clic en el centro y se anuncia si acantonó (excepción a la regla
del ratón autorizada; mientras dura el modo el puntero se aparca en el centro de la pantalla).
Escape cancela. [Diseño y recorrido](docs/sonda-acantonamiento-0.4.4.md).
Las compañías mercenarias y las órdenes militares de F3 dicen su coste (o el tiempo que queda
del contrato). **Intro** sobre una compañía abre su detalle: cultura y capital, capitán, coste
del contrato, regimientos y, con **Ctrl+Intro**, Contratar, Reclutar o Prorrogar.

**0.4.3: estilo de vida y enfoque de educación; probado en parte con lector.**
En la ficha (F1), **Ctrl+Mayús+L** abre el estilo de vida del personaje (o, si es un niño, su
enfoque de educación); Identidad dice además «Estilo de vida: Asuntos exteriores, 1 don por
desbloquear» y lo abre con Intro. En la ventana se leen los estilos de vida (Intro abre uno),
la experiencia y el tiempo hasta el siguiente don (Mayús+V), los enfoques y los tres árboles
de dones de cada estilo, don a don («disponible», «bloqueado», con el motivo del juego en
Mayús+V). **Ctrl+Intro** elige un enfoque, desbloquea un don o reinicia los dones, y la
confirmación del juego se lee. En la educación de un niño, Intro selecciona uno de los cinco
enfoques y Ctrl+Intro lo elige. Ctrl+L sigue siendo el modo de mapa de leyendas del juego.
[Diseño](docs/estilo-de-vida-0.4.3.md).

**0.4.2: llamar a la guerra e intervenir en una guerra; pendiente de prueba con lector.**
«Llamar a la guerra» (y llamar a la dinastía, a la casa, pedir asistencia militar…) y
«Ofrecer unirse a la guerra» (y proteger vasallo, detener una guerra de vasallos, imponer
tregua…) ya se leen, desde el menú de interacciones (Mayús+Intro) o desde las alertas de
Pistas: la interacción y a quién, la descripción, **las guerras** (Intro elige; Mayús+V
dice el motivo del juego; las no disponibles lo dicen), los efectos (Ctrl+1…3), las
opciones, la respuesta y «Llamar a la guerra: **Ctrl+Intro**». Corrige además dos fallos de
todas las hojas: Mayús+V sobre un elemento con un tooltip roto del juego llenaba error.log
mientras el cursor no se movía, y un fotograma lento podía hacer decir «Ventana del juego sin
lectura todavía» con una ventana que sí se lee.
[Diseño](docs/llamar-intervenir-guerra-0.4.2.md).

**0.4.1: declarar guerra, Ver guerra / Ofrecer paz y la lista de guerras; pendiente de
prueba con lector.**
«Declarar guerra» (desde Mayús+Intro) ya se lee: las fuerzas y el oro de los dos lados,
sus aliados (Intro abre la lista), el soberano que puede intervenir, el casus belli y los
objetivos (Intro elige), los efectos (**Ctrl+1** rendición, **Ctrl+2** paz blanca,
**Ctrl+3** imponer exigencias), usar anzuelo, los avisos, los defensores que se unirán, el
coste y «Declarar guerra: **Ctrl+Intro**». **Ver guerra** (Alt+W, o «Ver guerra» y «Ofrecer
paz» del menú) lee la puntuación bélica y su desglose, las bajas, cada bando con sus
participantes y, si se muestran, las condiciones de la paz con los cautivos y el envío
(Ctrl+Intro). **Ctrl+Mayús+W** abre la lista de tus guerras: Intro abre la que elijas.
[Diseño](docs/guerra-0.4.1.md).

**0.4: el gobernante de las vecinas y el menú de vecinos del señorío; pendiente de
prueba con lector.**
Ctrl+Mayús+1…0 dicen ahora también quién gobierna el condado vecino («Condado de
Maguncia, norte. Gobernante: Arzobispo Siegfried de Maguncia»). En la ficha (F1),
**Ctrl+Mayús+G** abre los vecinos del señorío: un árbol de los gobernantes que lo rodean
y no están bajo su dominio, con el rumbo desde su capital y «por mar». Derecha despliega
los vasallos de un soberano que tocan la frontera (y los de estos), Izquierda pliega,
Intro abre la ficha del gobernante y Re Pág/Av Pág separa a los sueltos.
[Menú](docs/vecinos-0.4.md), [sonda previa](docs/sonda-vecinos-0.4.md).

**0.3.10: avisos del juego y Registro de mensajes (tecla M); pendiente de prueba con
lector.**
Los avisos que el juego muestra y retira solos se leen al aparecer, con su título y su
descripción, sin cortar lo que se esté leyendo: los *toasts* del centro de la pantalla
(«Grandeza de la corte aumentada») y las entradas nuevas del feed de mensajes («Orden
militar católica fundada»). Para releerlos, la tecla **M** abre Configuración de mensajes:
**Ctrl+2** es el Registro de mensajes, con los últimos 75 («Título, fecha. Descripción»;
Mayús+V, su tooltip). [Diseño](docs/notificaciones-0.3.10.md),
[evaluación](docs/evaluacion-notificaciones-2026-10-12.md).

**0.3.9: propuestas que te hace el juego y memorias; pendiente de prueba con
lector.**
Cuando otro personaje te propone algo (alianza, regalo, matrimonio, llamada a la
guerra, unirte a una guerra), la ventana se lee: al aparecer, su título; después
la carta del remitente con la firma (Mayús+V: su relación contigo), la pareja y el
prestigio en un matrimonio, los aliados y enemigos en una llamada a la guerra, los
efectos (Ctrl+1…3) y las respuestas. **Ctrl+Intro sobre «Aceptar», «Rechazar»,
«Enterado» o «Bloquear»** responde («Respuesta enviada: …»); Intro ya no acepta por
accidente. En F1, **«Memorias: Intro para abrir»** (Identidad) abre los recuerdos
del personaje: cada uno con su fecha (Mayús+V: el tipo), invertir el orden con
Intro, copiar todos al portapapeles para leerlos en un editor y fijar la ventana.
Al volver del menú de interacciones a la barra lateral, o de una ventana del juego
sin lectura a F1, se sigue en el mismo elemento.
[Diseño](docs/propuestas-memorias-0.3.9.md),
[inventario](docs/ventanas-sin-accesibilidad-2026-10-12.md),
[investigación de memorias](docs/investigacion-memorias-2026-10-12.md).

**0.3.8: menú de interacciones (Mayús+Intro) y barra lateral (Ctrl+Mayús+Q);
probada con lector.**
**Mayús+Intro** abre el menú de interacciones: en F1, del personaje mostrado o de
la persona enfocada; en cualquier otra hoja, de la persona enfocada. El menú lee
sus categorías e interacciones («Influencia (conjura), dificultad: Fácil»,
«Asesinato (conjura), no disponible», «Pedir alianza, no aceptará»); Intro la abre
como el clic (o dice el motivo), Mayús+V lee requisitos y aceptación, Intro sobre
«N más…» despliega el resto; también fijar en la barra lateral y actuar como un
títere. **Ctrl+Mayús+Q** enfoca la barra lateral (la muestra si Q la ocultó):
personajes fijados, ejércitos, posesiones, residencia y títulos fijados; Intro
amplía o contrae un grupo y abre cada fila como el clic; Escape vuelve a Campaña.
F1 ahora avisa y cede ante ventanas del juego aún sin lectura (declarar guerra…).
[Diseño](docs/interacciones-barra-lateral-0.3.8.md),
[evaluación](docs/evaluacion-interacciones-2026-10-12.md),
[sonda](docs/sonda-interacciones-0.3.8.md).

**0.3.7: interacciones, matrimonio, Facciones (F7) y Situaciones (tecla 0);
pendiente de prueba con lector.**
La ventana de una interacción (pedir alianza, invitar, acusar… casi todas las del
juego y la mayoría de las pistas) se lee: qué interacción y a quién, el personaje
que hay que elegir (Intro elige), los efectos (Ctrl+1…3 cambian entre aceptar y
rechazar), las opciones (Intro las alterna), la respuesta («Aceptará»; Mayús+V,
el motivo), el coste y **«Enviar: Ctrl+Intro»** («Enviando: …»). Concertar
matrimonio igual, con Matrilineal, Gran boda y los candidatos con su posible
alianza. F7 lee las facciones contra ti y contra tu señor; Intro despliega cada
una con su líder, Unirse y Abandonar (Intro), Presentar exigencias (Ctrl+Intro) y
sus miembros; crear una facción es Ctrl+Intro. La tecla 0 lee las situaciones,
luchas e historias en curso, y la ventana de cada situación (fase, regiones y
participantes). En F5: despedir de un puesto, salarios mensuales y «Reclutar un
puesto en la corte». [Diseño](docs/interacciones-situaciones-0.3.7.md).

**0.3.6: nombrar consejeros y elegir sus tareas (F4), puestos de la corte y
sus tareas (F5); pendiente de prueba con lector.**
En F4, Intro sobre un puesto de tu consejo lo despliega: «Ficha de …»,
«Nombrar consejero» o «Cambiar consejero» y sus tareas (Intro elige una; las que
se eligen en el mapa se anuncian y llegarán más adelante). La lista de
candidatos lee nombre, edad, relación, opinión y la habilidad del puesto
(Mayús+V, el resto); Intro abre la ficha y **Ctrl+Intro asigna**, reasigna,
intercambia o despide. En F5, la pestaña Puestos lee cada puesto con su titular,
aptitud y salario; desplegado ofrece Nombrar o Sustituir, la automatización y
sus tareas (Intro las activa). Al nombrar un puesto, Intro elige al candidato y
**Ctrl+Intro nombra**; el botón del juego ya no responde a Intro mientras se
lee la hoja. Las confirmaciones del juego (p. ej. «Despedir consejero») se leen
y se aceptan con Ctrl+Intro (Escape cancela). Al cerrar un diálogo se vuelve al
mismo elemento de la hoja de debajo. También desde las pistas «No empleas a un Médico personal» y
«Vasallos poderosos esperan un cargo». [Diseño](docs/acciones-consejo-corte-0.3.6.md).

**0.3.5: Ejército (F3), Consejo (F4), Corte (F5), Intriga (F6) y Decisiones
(F8), solo lectura; pendiente de prueba con lector.**
Cada ventana se recorre como F2: Arriba/Abajo, Re Pág/Av Pág, Alt+V, Mayús+V
y Ctrl+1…3 (nativo). F3 abre en su Resumen (soldados, levas, caballeros,
hombres de armas, mantenimiento, refuerzo y si «Reclutar ejércitos» está
disponible); las demás anuncian la pestaña. F4 lee cada puesto con su
consejero y su tarea; F5, cortesanos y presos; F6, conjuras, anzuelos y
secretos; F8, grupos (Intro los pliega) y decisiones. Intro sobre una persona
abre su ficha y sobre una decisión, su detalle, donde Intro la toma. Las
teclas peligrosas del juego se anuncian: Intro «Reclutar ejércitos» en F3,
Alt+1…3 de la Prisión y tomar la decisión; con otra ventana accesible encima,
no actúan. Puestos de la corte, ejércitos provinciales, títeres y grandes
proyectos llegarán más adelante. También dice «1 año» y «Eres tú.».
[Diseño](docs/hojas-principales-0.3.5.md).

**0.3.4: motor preparado para F3, F4, F5, F6 y F8.**
No añade nada que se oiga: F1, F2, Pistas y Alt+Z funcionan igual que en
0.3.1 (prueba de regresión del jugador sin fallos). Por dentro, cada hoja nueva se registra con una línea, el motor admite
listas de dos niveles, Intro sobre datos sueltos y anuncios de las teclas
peligrosas del juego, y la generación se niega si una tecla del mod choca con
una del juego sin decidir qué hacer. [Diseño](docs/motor-hojas-0.3.4.md).

**0.3.1: Pistas y alertas (Tab); pendiente de prueba con lector.**
Tab abre las Pistas y lee cuántas hay sin leer y la primera. Arriba/Abajo
recorren las pistas (las descartadas se saltan) y Re Pág/Av Pág pasan a las
Alertas. Intro ejecuta la pista o alerta, o despliega un grupo; Supr la
descarta y Mayús+Supr restablece las descartadas; Alt+R (nativo) marca todo
como leído; Mayús+V lee el tooltip con las teclas en lugar del clic. En
Campaña se anuncian «Nueva pista» y «Nueva alerta». Las pestañas de F2
pendientes pasan a una entrega posterior. [Diseño](docs/pistas-0.3.1.md).

**0.3.0: Mi señorío (F2), primera versión; pendiente de prueba con lector.**
F2 lee el título; Arriba/Abajo recorren y Re Pág/Av Pág cambian de categoría:
Resumen (rango, tamaño, señor, diarquía), Dominio (ducados, condados con
desarrollo y control, posesiones con oro y levas, posesiones vacías) e
Ingresos por recurso. Intro sobre una posesión abre su vista, sobre
«Posesiones vacías» las despliega y sobre tu señor abre su ficha. Ctrl+1…4
cambian de pestaña; Súbditos, Leyes y Sucesión llegarán en 0.3.1.
[Diseño](docs/mi-senorio-0.3.0.md).

**0.2.10: resumen de campaña con Alt+Z.**
Solo en Campaña. Alt+Z lee el oro con su balance mensual y abre el resumen;
Arriba/Abajo recorren prestigio, piedad, renombre (con sus niveles), soldados
y calidad del ejército, límite de dominio, fecha, velocidad y pausa, más
tesoro, provisiones, influencia o grey cuando el juego los muestra. Mayús+V
lee el tooltip del valor (desglose de ingresos, progreso de nivel…) y Alt+V lo
repite. Alt+Z o Escape cierran. Confirmado por el jugador. [Diseño](docs/resumen-campana-0.2.10.md).

**0.2.9: ficha de personaje (F1) navegable; pendiente de prueba con lector.**
Con la ficha abierta, Arriba/Abajo recorren los datos y Re Pág/Av Pág las
categorías: primero las fijas (Identidad, Rasgos, Habilidades, fe y cultura,
Personas clave, Señorío y recursos, Títulos, Derechos, Diplomacia) y después
los grupos de la pestaña activa. Ctrl+1…4 cambian de pestaña (nativo) y se
anuncian; Intro sobre una persona abre su ficha; Retroceso vuelve a la anterior;
Alt+V repite y Mayús+V lee el detalle. Escape cierra y vuelve a Campaña.
[Diseño](docs/ficha-campana-0.2.9.md).

**0.2.8: Intro sobre «Continuar» carga la última partida; pendiente de prueba con lector.**
La primera prueba falló (Intro iniciaba Nueva partida) y se rediseñó con receptores fijos. Con el foco en Continuar, Intro activa el botón nativo (respeta partidas con DLC
ausente) y la compañera anuncia «Continuando partida» al ver la marca de carga del motor en `debug.log` (~1 s tras Intro).
Evita crear una partida nueva en cada prueba. [Diseño](docs/continuar-0.2.8.md).

**0.2.7: diez vecinas con Ctrl+Mayús+1…0; pendiente de prueba con lector.**
Solo en Campaña. Cada cifra anuncia una vecina del condado enfocado, en sentido
horario desde el norte («Condado de Uzen, norte»); la misma cifra otra vez sin
soltar Ctrl+Mayús abre su vista de provincia nativa, que se anuncia. Los
estrechos se seleccionan («…, por mar»); los mares se anuncian y no se
seleccionan; una cifra sin vecina lo dice. [Diseño y prueba](docs/vecinas-0.2.7.md).

**0.2.6: sonda de provincias; pendiente de prueba con lector.** Solo en el
foco Campaña: Alt+X lee el condado de la vista de provincia o, sin ella, el de
la capital, con cultura, rito y gobernante. Ctrl+Mayús+1 anuncia la primera
vecina desde el norte («Condado de Alto Aragón, este»); pulsarlo otra vez sin
soltar Ctrl+Mayús abre su vista de provincia nativa, que se anuncia. Alt+X,
la vecina y la apertura se confirmaron con Alt+1 en la run 6accfbbe; Alt+1…0
se sustituyó porque en la vista de condado son atajos de edificios. Corrige la descripción de rasgos con
resistencia a la peste. [Investigación, diseño y prueba](docs/sonda-provincias-0.2.6.md).

**0.2.5: foco de campaña, reloj sincronizado y liberación del teclado
(confirmada por el jugador).** «Campaña» nunca se publicaba porque
`TimelineWidget` no existe fuera de la línea de tiempo; ahora se observa con un
latido del reloj. Los anuncios de velocidad y pausa esperan el cambio real. Si
tras elegir una opción no llega confirmación, la compañera libera el teclado.
[Diagnóstico y cambios](docs/correccion-campana-0.2.5.md).

**0.2.4: emisor único de consola en campaña (probado: sin errores de consola).**
En 0.2.3 Espacio, Z, X y Shift+Z llegaban al juego, pero la consola rechazaba
sus anuncios por colisión de comandos, y el foco «Campaña» nunca se publicaba.
El reloj y los eventos pasan por un solo emisor con prioridades y un reenvío.
[Diagnóstico y cambios](docs/correccion-transporte-0.2.4.md).

**0.2.3: lectura de eventos recuperada en la prueba del jugador.** El emisor
persistente vive dentro de la raíz nativa `meta_info`, conservando las raíces
del HUD. El registro confirma descripción completa, título, opción y tooltip
expandido, sin errores del decodificador. Quedan pendientes el título como
primera lectura y el retorno a campaña tras Intro; aparecen 20 errores de
reentrada de la consola. [Diagnóstico y validación](docs/correccion-eventos-0.2.3.md).
**0.2.2: correcciones tras la prueba de eventos.** Se reconoce el formato de
los encabezados de efectos, se conserva el contexto al localizar la contienda
y se separa el envío de mensajes del ciclo de visibilidad del evento y del reloj.
La reproducción del registro ya lee las dos descripciones antes rechazadas.
Título inicial, texto completo y regreso a campaña pendientes de nueva prueba
con NVDA. [Diagnóstico y comprobaciones](docs/correccion-eventos-0.2.2.md).

**0.2.1: lista accesible de eventos implementada; pendiente de prueba viva.**
Flechas recorren título, descripción, opciones y consecuencias expandidas;
Inicio/Fin saltan a los extremos; Alt+E conserva la expansión nativa; Intro
activa la opción enfocada; Alt+V repite. Hay focos de campaña y evento,
bloqueo de las teclas del fondo y protección contra Intro sostenido.
[Funcionamiento, cobertura y validación](docs/eventos-0.2.1.md).

**0.2: reloj y anuncios dentro de la partida.** Confirmados con lector:
Shift+Z consulta fecha, velocidad y pausa; Espacio anuncia el resultado de pausa;
Z/X anuncian la velocidad resultante. Los registros de 0.1.55 confirman cinco
anuncios de velocidad y pausa efectiva por evento, sin errores funcionales del mod.
0.2 corrige además el punto duplicado tras la fecha localizada.
[Validación y alcance](docs/validacion-velocidad-0.1.55.md).

**0.1.54: reloj de campaña.** Shift+Z lee fecha, velocidad y pausa efectiva;
Espacio anuncia el resultado de la acción nativa de pausa. Solo un jugador.
Confirmado por el jugador: cuatro consultas y dos cambios de pausa; seis
anuncios del reloj aceptados y cero errores funcionales observados. Velocidades
3 y 5 comprobadas; otras velocidades y pausas por eventos siguen pendientes.
[Validación](docs/validacion-reloj-0.1.54.md).

**0.1.53 probada: Ctrl+Intro inicia la campaña desde la ficha geográfica.**
El jugador confirma el inicio; el log registra una activación aceptada,
68 anuncios Tolk aceptados y cero errores de protocolo/GUI del mod.
Los errores nativos se detallan en la
[validación física](docs/validacion-empezar-0.1.53.md).
La interfaz de campaña sigue pendiente de adaptación.

**0.1.53 instalada: corrección del cierre al abrir Nueva partida.** La versión 0.1.52
consultaba `IsGameViewOpen` desde el frontend antes de existir el contexto
de partida. El volcado registra un acceso nulo por esa ruta. Se separan los
requisitos del frontend y del mapa; Ctrl+Intro y sus avisos se conservan.
La regresión falla antes y pasa después. [Diagnóstico y validación](docs/correccion-inicio-0.1.53.md).

**0.1.52 anterior, con fallo al abrir Nueva partida: Ctrl+Intro activa Empezar con el personaje seleccionado.** Disponible
en destacados, su ficha, el mapa, la navegación geográfica y la ficha del
gobernante. Sin selección anuncia «No hay ningún personaje seleccionado»;
si el juego no permite empezar, lee el motivo del botón original. Conserva
los requisitos y la secuencia nativa; Intro solo sigue navegando. La entrada desde la ficha geográfica fue confirmada con 0.1.53; los otros
recorridos y la interfaz de partida siguen pendientes de validación/adaptación. [Detalles y validación](docs/empezar-0.1.52.md).

**0.1.51 instalada: descripción de rasgos corregida.** Se admite `advantage_icon`,
conservando los efectos de ventaja sin repetir etiquetas. Los 77 mensajes
AAC5 de la sesión `44a94cd5` se decodifican completos. Pendiente de nueva
prueba física de otros recorridos. Dos lecturas de la descripción corregida
aceptadas por Tolk en `11bb04ed`, sin errores del mod observados.
[Detalle](docs/ventaja-rasgos-0.1.51.md) y
[validación](docs/validacion-ventaja-0.1.51.md).

**0.1.50 instalada: Reglas y dificultad en Elegir otro personaje.**
Alt+R abre la ventana de Reglas existente desde el mapa, la geografía o su
ficha, con retorno al mismo punto. X aumenta y Z reduce la dificultad un nivel,
anunciando el resultado y respetando los extremos. Solo en la elección inicial
de un jugador. Pendiente de prueba física con lector.
[Detalle y validación](docs/reglas-y-dificultad-lobby-0.1.50.md).

**0.1.49 instalada: etiquetas de iconos y DLC recomendado.** Corregidas las etiquetas
repetidas o pegadas en las descripciones. Alt+V añade «DLC recomendado» al
final de Identidad, con el texto y la condición originales del aviso de
All Under Heaven. Pendiente de prueba física con lector.
[Detalle y validación](docs/iconos-y-dlc-0.1.49.md).

**0.1.48 instalada: ficha y descripción general.** Corregidos los 19 rechazos
de `f77994eb`; los 147 mensajes reales pasan en reproducción. Alt+V añade
género, orientación sexual y nombre de nacimiento en Identidad; Situación
permite consultar ubicación/encarcelamiento e información adicional.
[Detalle y validación](docs/ficha-y-tooltip-0.1.48.md).

**0.1.47 instalada: Shift+V y rasgos de otras religiones.** La sesión
`53594273` registra veinte rechazos por enlaces de dogmas e iconos Oro/Virtuoso.
Corregidos; los 129 mensajes reales pasan en reproducción. Shift+V sobre
Cónyuge o Heredero consulta al gobernante principal: sus fichas propias
siguen pendientes. [Diagnóstico](docs/tooltip-rasgos-0.1.47.md).


**0.1.46 instalada: descripciones de rasgos.** La prueba `6c1fedfd`
confirma la carga de nombres y Dificultad de 0.1.45, pero cinco errores
silencian descripciones. El decodificador admite sus iconos y formatos
nativos; los 60 mensajes reales pasan sin errores en reproducción.
Commit pendiente por los fallos encontrados. [Detalle](docs/descripciones-rasgos-0.1.46.md).

**0.1.45 instalada: corrección de rasgos que no terminaban de cargar.** Inicialización
sin depender de `_show`, relojes con callback válido y revalidación del
personaje. Shift+V admite el enlace nativo de provincia; Dificultad parte
de `AccessGameRules`. El log confirma el fallo anterior, no la nueva lectura.
[Diagnóstico y validación](docs/rasgos-0.1.45.md).

**0.1.44 instalada: ficha del gobernante y textos rechazados.** Cultura, cónyuge,
herencia y Shift+V se corrigen a partir de los mensajes reales de `06b84385`.
La ficha añade dificultad, dificultades del personaje, rasgos de personalidad
y sus descripciones completas. Cultura, rito y casa usan las etiquetas del
panel original. Shift+V en Rasgos lee sus descripciones. Pendiente de prueba
física con lector. [Detalle y evidencia](docs/ficha-completa-0.1.44.md).

**0.1.43 instalada: fichas según la pantalla y corrección de consulta.** La sesión
`58c8d863` seleccionó destacados pero no abrió su ficha: la comprobación
esperaba vaciar la memoria del último anuncio. Corregido con reproducción
del emisor real. Destacados utiliza su historia y acompañantes; el mapa,
el gobernante seleccionado, incluido su señor. Los receptores se excluyen
entre pantallas mediante `enabled`; una consulta cancelada no caduca la
siguiente. Shift+V también lee al destacado desde su ficha abierta y conserva
la consulta individual de acompañantes. Pasan 228 pruebas Python y 25 de
instalación; verificados los 19 archivos instalados. Pendiente de validación
física. Arrancar con `dev_start.bat`.
[Diagnóstico, controles y pruebas](docs/fichas-por-contexto-0.1.43.md).

**0.1.42 instalada: titulares y selección antes de consultar.** Los ducados
sin titular dejan sus condados al final del menú, con su ducado de origen.
Cada condado anuncia a su titular real, aunque sea rey. Alt+V y Shift+V
seleccionan primero al personaje enfocado y comprueban la selección antes
de abrir su ficha o leer su información, en destacados y en geografía.
Escape desde la ficha geográfica recupera el territorio. Pendiente de prueba
viva. Pasan 222 pruebas Python y 25 de instalación; verificados los 19 archivos
del perfil habitual. Empezar sigue protegido. Arrancar con `dev_start.bat`.
[Detalle y comprobaciones](docs/titulares-y-seleccion-0.1.42.md).

**0.1.41 instalada: corrección de Nueva partida sin foco.** La sesión del
fallo abrió la pantalla, pero dejó vacíos la ventana y el foco del adaptador.
La apertura ahora solicita explícitamente su inicialización, con protección
frente a duplicados y callbacks tardíos. Se conserva la organización de regiones.
El recorrido posterior recuperó el foco y la voz: 264 anuncios aceptados,
sin errores de protocolo, GUI o lector. [Validación y alcance](docs/validacion-regiones-0.1.41.md).
[Diagnóstico y comprobaciones](docs/correccion-nueva-partida-0.1.41.md).

**0.1.40 instalada: regiones organizadas por jerarquía.** La lista principal
muestra 21 regiones; otras 52 siguen accesibles dentro de sus agrupaciones.
Se ocultan Fidchell, Mediterráneo, océano Atlántico y Atlántico norte.
Las regiones se ordenan por cantidad de subregiones inmediatas, de mayor a menor.
Los filtros funcionan por clave técnica, independientemente del idioma.
Pendiente de prueba con teclado y lector.
[Detalle y comprobaciones](docs/organizacion-regiones-0.1.40.md).

**0.1.39 instalada: filtro de nombres técnicos corregido.** Quedan 77 regiones.
Se conservan Britania, Germania, Europa occidental y las demás regiones con
nombre traducido. Solo se excluyen las diez claves `world_*` sin localización
verificadas en los nueve idiomas, además de terremotos, `*_jure_region`,
`paddy_fields_region` y regiones sin territorios navegables.
[Detalle y comprobaciones](docs/filtrado-nombres-tecnicos-0.1.39.md).

**0.1.38 instalada: revertida la ampliación del filtro.** Se recuperan las
130 regiones de 0.1.36 y se conservan sus 570 exclusiones iniciales. Vuelven
terremotos, `world_*`, `*_jure_region`, `paddy_fields_region` y regiones vacías.
La ampliación de 0.1.37 se retiró a petición del jugador por filtrar demasiado.
[Reversión y comprobaciones](docs/reversion-filtros-0.1.38.md).

**0.1.37 histórica (revertida en 0.1.38): ampliación del filtro de regiones.** Quedan 13 regiones. Se excluyen
también los terremotos, `world_*`, `*_jure_region`, `paddy_fields_region` y
las regiones sin territorios navegables, incluidas sus cadenas vacías.
Se conservan las que permiten entrar directamente en reinos o condados.
[Detalle y comprobaciones](docs/filtrado-regiones-0.1.37.md).

**0.1.36 instalada: filtro de regiones por identificador interno.** El navegador muestra
130 de las 700 definiciones de CK3; se ocultan las 570 agrupaciones solicitadas,
incluidos los 32 ríos, en cualquier idioma. Los territorios de agrupaciones
ocultas siguen accesibles desde las regiones conservadas que los contienen.
Pendiente de prueba física del filtro con teclado y lector.
[Alcance y comprobaciones](docs/filtrado-regiones-0.1.36.md).

**0.1.35: recorrido confirmado y log revisado.** Sesión `c0f9d43d`:
452 anuncios aceptados y ningún fallo funcional del adaptador o lector.
El contador auxiliar de Abajo llegó a su límite de 256; la navegación y
la voz continuaron. [Validación y alcance](docs/validacion-geografia-0.1.35.md).

**0.1.35 instalada: corregidos los silencios de titulares con apodos.**
El jugador confirmó el recorrido de 0.1.34. Cuatro mensajes de Noruega,
Uppland y Skara se rechazaban por el formato de sus apodos. La reproducción
del log recupera los cuatro sin errores; pasan 54 pruebas enfocadas. Falta
confirmar esos anuncios con lector. [Detalle](docs/apodos-geografia-0.1.35.md).

**0.1.34: corregido el arranque del adaptador del mapa.** La sesión `a6ceeec0`
demuestra que 0.1.33 creaba el widget, pero no ejecutaba `_show`; por eso G
seguía inactivo. Se utiliza un estado explícito al crear el widget, con
protección frente a doble inicialización y callbacks posteriores al cierre.
Instalada y verificados sus 19 archivos. Pasan 199 pruebas; una sonda del
motor comprobó apertura, descenso, retorno y reapertura, con nombres y
titular vivos. La confirmación con teclado y lector sigue pendiente.
[Diagnóstico y comprobaciones](docs/correccion-arranque-lobby-0.1.34.md).

**0.1.33: corrección de activación del lobby.** El adaptador se inicializa
al aparecer su widget en el mapa de un jugador y utiliza un bloque explícito
de la plantilla. Ya no requiere la marca enviada desde Nueva partida. Se
corrige el anuncio de Elegir otro personaje para leer la fecha directamente.
Falló de nuevo en la sesión `a6ceeec0`; la corrección posterior está descrita
arriba. 0.1.32 también falló al pulsar G en `f86c7b85`.
[Corrección y prueba de 0.1.33](docs/correccion-lobby-0.1.33.md).

**0.1.32: primera navegación para Elegir otro personaje.** Derecha desde
Personajes llega al botón; Intro abre el mapa nativo. G abre las regiones,
Intro desciende por subregiones y títulos hasta condados, y Retroceso vuelve
al elemento anterior. Los títulos consultan nombre y titular en el juego.
Pendiente de prueba física con lector. Todavía no selecciona al gobernante
desde un condado; Empezar sigue protegido. Usar `dev_start.bat`.
[Recorrido y alcance](docs/eleccion-geografica-0.1.32.md).

**0.1.31 confirmada por el jugador:** 74 anuncios aceptados, sin errores en
la sesión `c3b018d3`. Usa `dev_start.bat` para el recorrido confirmado. La ficha
y los tooltips se incluyen en el arranque principal con el perfil habitual.
Los acompañantes se anuncian por parentesco, nombre y edad, sin «Relacionado».
[Integración y prueba](docs/arranque-y-parentescos-0.1.31.md).

**0.1.30: Shift+V lee el tooltip del personaje destacado enfocado**, antes
de seleccionarlo con Intro. Conserva Shift+V sobre los relacionados dentro
de la ficha y Alt+V para abrirla. Pendiente de prueba física.
[Pasos y alcance](docs/tooltip-destacados-0.1.30.md).

**0.1.29: ficha con Alt+V y tooltips con Shift+V.** Arriba/Abajo recorre
individualmente los acompañantes en Personajes relacionados. Shift+V lee
el tooltip del enfocado; ya no existe una fila de detalles. Alt+V repite
el nombre y parentesco. Pendiente de prueba física de estos atajos.
[Pasos y alcance](docs/ficha-teclado-0.1.29.md).

**0.1.27: relacionados y lemas en la ficha de destacados.** En Alt+I,
Re/Av Pág llega a Personajes relacionados: nombres y parentescos; Abajo lee
sus tooltips completos. Linaje incluye lemas de dinastía y casa. Se recorre
la colección viva del seleccionado, sin simular clics ni añadir acciones
que los retratos originales no tienen. Pendiente de prueba viva con lector.
[Alcance y pasos de prueba](docs/personajes-relacionados-0.1.27.md).

**0.1.26: corregida la desincronización al seleccionar tras cerrar la ficha.**
Las flechas durante la carga conservan la posición por identidad y la voz usa
el foco que emite el motor. La ficha anuncia etiqueta y valor; la categoría
solo al cambiar de sección. Se corrigen los formatos de dificultad y gobierno
y se retiran los estados técnicos de la voz. Pendiente de nueva prueba viva.
[Diagnóstico, evidencia e instrucciones](docs/correccion-ficha-0.1.26.md).

**0.1.25: lectura del personaje seleccionado implementada.** Alt+I abre la
ficha de destacados en Nueva partida: nombre, edad, cultura, rito, gobierno,
linaje, títulos e historia. Arriba/Abajo recorre campos, Re/Av Pág cambia de
categoría, Alt+I repite y Escape recupera la navegación anterior. Pendiente de
validación viva y confirmación con lector; no amplía la cobertura a campaña,
rasgos o habilidades. Para probar: `dev_start_character_details.bat`.
[Instrucciones, evidencia técnica y pendientes](docs/ficha-personaje-0.1.25.md).

**Carga y Alt+D comprobados en vivo el 5 de octubre:** sesión `1c6a0f84`,
variante `0.1.24-character-callback-probe.1`. Marca emitida por CK3, contadores
0/1/2 y dos pulsaciones físicas con un callback cada una. Los tres avisos fueron
aceptados por Tolk, sin errores registrados. El jugador confirmó oír los tres.
El siguiente paso es leer los datos del personaje; la ficha aún no está implementada.
La carga demostrada es desde arranque, no recarga en caliente.
[Resultado y alcance](docs/sonda-carga-personaje-2026-10-03.md).

**Ficha de personaje investigada el 3 de octubre:** destacados utiliza
`BookmarkCharacter`; la selección de cualquier gobernante y la ficha de campaña
acceden a `Character`. Se documentan los campos, rasgos, tooltips y conflictos de
Alt+D/Re/Av Pág para un panel reutilizable. No está implementado: la sonda
temporal no publicó detalles válidos y el archivo instalado quedó restaurado
con hash idéntico. [Hallazgos, evidencia y continuación](docs/ficha-personaje-investigacion-2026-10-03.md).

**Selección de personajes confirmada por el jugador el 3 de octubre:** la sesión
`64fe4fdb` en CK3 1.20.0.3 registra dos activaciones nativas y el estado seleccionado
de Roberto «Frangópulo» y Hasan Sabbah en «Los exiliados errantes» (1066).
Las 54 salidas Tolk fueron aceptadas, sin errores registrados del motor ni del lector.
La corrección de identidad de 0.1.20 queda validada en este recorrido con la versión
instalada 0.1.24. La ficha completa y Empezar siguen pendientes.
[Confirmación y límites](docs/personajes-0.1.20.md#confirmación-del-jugador--3-de-octubre-de-2026).

**0.1.24 corrige un aviso de primera apertura DLC:** solo se informa que el
DLC anterior desapareció cuando realmente existía una identidad previa.
El jugador confirmó la lectura del estado en 0.1.23; su sesión validó 30
identidades, recorrió 17 DLC distintos y produjo 33 salidas Tolk aceptadas,
sin errores de protocolo ni del motor. Ironman, reapertura DLC y repetición de
teclas conservan sus límites de validación humana. 0.1.24 está instalada en el
perfil habitual; pasan 145 pruebas Python y 21 de instalación, y se verificaron
los 17 archivos instalados. El aviso ajustado tiene comprobación técnica.
[Confirmación y ajuste](docs/nueva-partida.md#confirmación-del-jugador-y-aviso-de-primera-apertura-0124).

**0.1.23 instalada, corrige el anuncio del estado DLC:** en la sesión del jugador
`762490e3`, el valor habilitado/no habilitado llegaba correctamente desde CK3,
pero la voz lo omitía por el rol de texto de las filas. Se conserva el valor
observado y se anuncia entre nombre y descripción. Instalación y posesión son
datos distintos de la habilitación. Pasan 145 pruebas Python y 21 de instalación;
verificados los 17 archivos instalados. La voz del estado quedó confirmada por
el jugador en la sesión `be89ec54`. [Diagnóstico y comprobaciones](docs/nueva-partida.md#corrección-del-anuncio-dlc-0123).

**0.1.22 implementada e instalada:** Intro cambia Ironman desde Opciones y anuncia su
estado observado. La lista DLC permite consultar nombre, estado y descripción
con Arriba/Abajo, Inicio/Fin y Re/Av Pág de veinte filas, y conserva Cerrar y
recuperación del foco. La preparación local no espera al envío del inventario
diagnóstico. Pasan 143 pruebas Python y 21 de instalación; la sonda del motor
comprobó conmutación y dos aperturas DLC con 30 identidades válidas. Verificados
los 17 archivos instalados en el perfil habitual de OneDrive.
Pendiente de confirmación del jugador con teclado y lector.
Véase [implementación y comprobaciones](docs/nueva-partida.md#implementación-conjunta-0122--ironman-y-consulta-dlc).

**0.1.21 confirmada por el jugador el 3 de octubre:** corregido el temporizador GUI que invalidaba
la segunda apertura de Reglas. La sonda del motor confirmó ambas aperturas con
preparación local en menos de dos segundos. Pasan 133 pruebas Python y 21 de
instalación. El jugador confirmó que la reapertura y la carga ya funcionan; no
se atribuyen tiempos exactos a su confirmación.
Véase [reapertura y carga](docs/reglas-reapertura-0.1.21.md).

**0.1.20 implementada e instalada:** el adaptador de personajes utiliza ahora
`GetLandedTitleTemplate`, verificada en el volcado de CK3 1.20.0.3. Pasan
129 pruebas Python y 21 de instalación. La selección quedó confirmada después
en el recorrido 0.1.24 descrito arriba. Véase [corrección y validación](docs/personajes-0.1.20.md).

**Corrección 0.1.19:** la sesión `a72608d7` mostró 86 reglas vivas; el contrato
de 0.1.18 omitía un segundo archivo y bloqueaba toda la lista. Se incorporan
la regla y sus ajustes. Falta validación viva de la corrección. La función
`GetLandedTitpleTemplate` también falla en 1.20.0.3; personajes sigue pendiente.
Véase [diagnóstico y corrección](docs/correccion-reglas-0.1.19.md).

## Estado actual — Reglas y lectura DLC confirmadas; Ironman implementado

Reglas tiene lectura, navegación, edición, Aplicar y reapertura confirmadas
dentro de los recorridos documentados. Categorías y preajustes siguen pendientes;
la confirmación no certifica cada regla o atajo por separado.

La revisión de `8fe4486` verificó otra vez el contrato de CK3 1.20.0.3 y pasó
las 133 pruebas Python. Ese commit es la base de la ampliación 0.1.22 de DLC
e Ironman, descrita arriba.
La [investigación de DLC e Ironman](docs/nueva-partida.md#continuación-investigada-dlc-e-ironman--3-de-octubre-de-2026)
propone reutilizar el adaptador actual. La lista original DLC permite consultar
contenido y visitar la tienda, pero no contiene un interruptor de activación.
La investigación conserva los contratos y el diseño anteriores a 0.1.22.

### Antecedente de navegación rápida — 0.1.18

El jugador confirmó el recorrido de edición, Aplicar y reapertura en **0.1.17**.
El registro confirma ocho reglas comprobadas; quedan 41 errores de descripción.
**0.1.18** añade Inicio/Fin y Re/Av Pág de 20 reglas, con posición anunciada.
Pasan siete pruebas de navegación y cuatro de teclado. Pendiente de prueba viva.

El generador ya admite **CK3 1.20.0.3** mediante versión y hashes verificados.
0.1.18 está generado e instalado en el perfil existente de OneDrive; pasan
**127 pruebas Python y 21 de instalación**. Pendiente de prueba viva de los
nuevos atajos. [Compatibilidad, evidencia y arranque](docs/compatibilidad-1.20.0.3.md).

## Entrega anterior — 0.1.17 experimental

**Reglas ya tiene lectura, navegación, edición, Aplicar y comparación al reabrir
implementadas y recorrido confirmado por el jugador, con límites de lectura documentados.** Arriba/Abajo
recorre reglas y acciones; Izquierda/Derecha ajusta la regla; Intro sobre Aplicar
solicita guardar los ajustes y cierra. Al reabrir, se reconstruyen los datos y se
compara la clave del ajuste con la esperada. Categorías y preajustes siguen pendientes.

[Entrega, teclado, pruebas y límites](docs/reglas-0.1.17.md).
La matriz 0.1.16 siguiente conserva la cobertura confirmada anterior a esta entrega.

## Revisión histórica de la base 0.1.16 — 3 de octubre de 2026

Base revisada: commit `cc64223`. Las **103 pruebas Python** pasaron de nuevo
el 3 de octubre; no se repitieron las 21 pruebas de instalación ni una sesión
viva ese día.

| Superficie | Cobertura actual |
|---|---|
| Menú principal | Lectura y navegación de once opciones; activación accesible de Nueva partida. Los demás destinos siguen pendientes. |
| Bienvenida | Lectura básica y cierre por Intro confirmados en 0.1.6. El reparto de teclas cambió en 0.1.14; Escape del tutorial necesita evidencia específica. |
| Fechas, escenarios y personajes destacados | Navegación, selección nativa y descripciones implementadas; recorridos confirmados en 0.1.8, 0.1.10 y 0.1.13. No equivale a la ficha completa. |
| Opciones | Abrir/cerrar Reglas y DLC y recuperar el foco confirmados; Ironman tiene lectura, sin conmutación. |
| Reglas y DLC | Identidades vivas comprobadas: 81 reglas y 29 DLC en las sesiones documentadas. Sin navegación individual ni modificación accesibles. |
| Preajustes y ficha DLC | Lectura/cierre preparados; faltan los recorridos completos de acceso y gestión. |
| Elegir otro personaje | Recorrido geográfico confirmado en 0.1.35. Organización de 0.1.40 con 21 regiones principales y 73 navegables en total; recorrido revisado en 0.1.41 (ocho regiones raíz y navegación hasta condados). Selección del gobernante desde un título pendiente. |
| Inicio de campaña | Empezar permanece protegido. Tutorial completo, selección de cualquier gobernante y diseñador pendientes. |

Implementación propuesta en esa revisión, ya realizada en 0.1.17: **recorrer reglas → editar un ajuste →
Aplicar → reabrir y comprobar el valor leído de nuevo desde CK3**.
Véase el [diseño y aceptación](docs/nueva-partida.md#continuación-propuesta-reglas-editar-aplicar-y-reabrir).
Aplicar reglas no significa guardar un preajuste ni una partida.

## Historial de entregas

Los párrafos siguientes describen cada versión en su momento. Los pendientes
históricos resueltos por una versión posterior no son tareas actuales.

**0.1.16 corrige un tipo incorrecto en el observador de reglas.** El índice de
categoría es `CVector2i` y ahora se convierte con `GetString_CVector2i`, conservando
ambos componentes. Una prueba reproduce el error anterior y completa las 81
identidades en el evaluador. Al cerrar un inventario incompleto queda registrado
el número de filas recibidas. La sesión viva `761e4904` completó las 81 filas en
unos 12 segundos y terminó con validación correcta. Esto no añade aún lectura ni
edición individual de reglas.
[Diagnóstico y comprobaciones](docs/correccion-reglas-0.1.16.md).

La prueba viva de 0.1.15 (`01d0c4a9`) **no completó el inventario de reglas**:
la explicación previa basada en el tamaño de la expresión no quedó demostrada.
El diagnóstico AACD1 y las 29 identidades de DLC sí funcionaron.

**Antecedente 0.1.15, corrección parcial de la prueba viva de 0.1.14:** el
diagnóstico AACD1 reconoce las ventanas Reglas, preajustes, DLC e información de
DLC; y la identidad de las 81 reglas se resuelve en bloques acotados para que
Jomini no tenga que evaluar una única expresión monolítica. Pasan 101 pruebas
Python y 21 de instalación aislada. La corrección de identidades necesita una
nueva comprobación viva. [Detalle](docs/correccion-diagnostico-identidades-0.1.15.md).

**0.1.14 implementó la base de controles y ventanas y recibió una primera prueba viva:**
contrato de casillas/valores/acciones, pila modal y restauración del foco por
identidad, más diagnóstico pasivo de identidades de reglas y DLC. La nueva sección
Opciones permite preparar el recorrido de apertura/cierre de Reglas y DLC y leer
Ironman. El jugador confirmó apertura, cierre, lectura básica y recuperación del
foco; el registro descubrió los dos fallos corregidos en 0.1.15. La navegación y
modificación de esas listas todavía no están entregadas.
[Alcance, teclado y límites](docs/base-controles-ventanas-0.1.14.md).

**0.1.13 amplía y confirma la lectura de descripciones e iconos:** cobertura de los 19 escenarios de 867/1066/1178 y sus personajes, contrastada con localización española e inglesa. La sesión viva `2fef4628` recorrió y anunció las cinco descripciones de escenarios y los cinco personajes de 1066; Matilda se seleccionó una sola vez y apareció seleccionada después. Cero errores, 42 salidas Tolk aceptadas y Empezar permaneció protegido. Pasan 81 pruebas Python y 19 de instalación aislada. [Cobertura](docs/iconos-descripciones-0.1.13.md); [evidencia viva](docs/evidencia/validacion-jugador-0.1.13.json).

**0.1.12 corrige el silencio de 0.1.11:** los límites y movimientos de colección recuperan el separador AAC4 que faltaba; el receptor interpreta el formato vivo U+0015 y los enlaces e icono de contenido especial observados. Pasan 79 pruebas Python y 19 de instalación aislada. La reproducción en memoria de los 47 mensajes de la sesión fallida acepta todos tras reparar su separador histórico; no sustituye una nueva prueba viva con lector. [Corrección](docs/correccion-descripciones-0.1.12.md).

**0.1.11 amplía la lectura de las colecciones:** al recorrer escenarios y personajes, el anuncio incluye ahora la descripción localizada y evaluada que muestra CK3. Las fechas, que no exponen descripción propia, conservan su anuncio anterior. El transporte AAC4 encuadra nombres y textos con barras y párrafos sin cambiar la selección nativa ni la protección de Empezar. La implementación tiene 76 pruebas Python y 19 de instalación aislada aprobadas; falta confirmación viva con teclado y lector. [Implementación y límites](docs/lectura-descripciones-0.1.11.md).

**0.1.10 corrige y confirma la selección de las colecciones.** La prueba del jugador de 0.1.9 (`b1ed1e3e`) reveló que el contador de filas no avanzaba antes de llenar el buzón. Tras invertir ese orden, la sesión `f02d457e` confirmó con teclado y lector la selección nativa de dos fechas, dos escenarios y un personaje; cada Intro llegó una sola vez a su receptor, el estado posterior quedó seleccionado y Empezar permaneció protegido. [Diagnóstico y corrección](docs/correccion-escaneo-0.1.10.md); [evidencia viva](docs/evidencia/validacion-jugador-0.1.10.json).

**0.1.9 añadió la primera implementación de selección mediante Intro para grupos, escenarios y personajes.** La prueba viva encontró el fallo de escaneo corregido en 0.1.10; se conserva su documentación como antecedente. [Implementación y fallo observado](docs/activacion-colecciones-0.1.9.md).

**0.1.8 corrige las pulsaciones perdidas durante la carga y elimina la recarga completa por cada flecha.** Izquierda/Derecha cambia entre resumen, grupos, escenarios, personajes y Atrás; Arriba/Abajo recorre los elementos, también durante la carga inicial. Anuncia nombre, posición, selección y disponibilidad, conservando Empezar protegido. El jugador confirmó con teclado y NVDA las tres fechas, los cinco escenarios y los cinco personajes, sin pérdidas en 17 movimientos verticales. [Corrección y verificación](docs/navegacion-colecciones-0.1.8.md); [evidencia viva](docs/evidencia/validacion-jugador-0.1.8.json).

**0.1.6 instalada y confirmada por el jugador con lector:** Intro sobre Cerrar alcanza el botón original, desaparece la bienvenida, se anuncia el escenario/fecha y Atrás recupera Nueva partida. Intro sobre el resumen permanece bloqueado, protegiendo Empezar. Alt+C conserva su protección independiente. [Implementación, regla de cesión y resultado](docs/cesion-atajos-0.1.6.md).

La sesión confirmada es `14910ed8-30e6-4597-9ea3-609231eafa6b`. Contiene el recorrido completo por Intro y dos retornos, sin errores de protocolo. No contiene Escape; esa variante de cierre sigue pendiente. [Evidencia](docs/evidencia/validacion-jugador-0.1.6.json).

Navegación y lectura de las once opciones del panel principal de CK3, vinculadas a los controles originales y sus estados. No usa OCR, coordenadas ni servicios de IA.

Estado revisado el 2026-09-29: la salida por Tolk/NVDA, el anuncio automático, las once opciones del menú y el recorrido por Intro hasta cerrar la bienvenida y volver están confirmados por el jugador. Escape, fichas de personajes e inicio del tutorial siguen pendientes. Véase el [estado actual y las herramientas verificadas](docs/estado-y-herramientas-2026-09-29.md).

Para continuar, usar el [diseño de DLC e Ironman](docs/nueva-partida.md#continuación-investigada-dlc-e-ironman--3-de-octubre-de-2026). El diseño anterior de Reglas y el [relevo de la sonda](docs/continuacion-colecciones-2026-09-29.md) conservan antecedentes ya superados.

**Problema resuelto para Intro:** en 0.1.5 el bloqueador seguía capturando la tecla aunque su `shortcut` dinámico intentara liberarla. 0.1.6 mantiene el atajo fijo y deshabilita el receptor competidor mediante `enabled`. Esta regla queda registrada en `AGENTS.md` y cubierta por una prueba con los estados reales del fallo.

## Usar la instalación de desarrollo

Requiere Python 3 (probado con 3.12) con numpy y Pillow. Para jugar sin instalar Python está el paquete de una release; sus pasos, en [ESTADO.md](ESTADO.md#instalar-jugar-y-desinstalar).

Con CK3 cerrado y NVDA abierto:

- `dev_install.bat` genera el mod a partir de tu copia de CK3 (unos dos minutos) y lo instala o actualiza.
- La instalación y el arranque buscan CK3 en las bibliotecas de Steam (registro y `libraryfolders.vdf`) y después en `C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III` y `D:\SteamLibrary\steamapps\common\Crusader Kings III`. Muestran la carpeta elegida; para otra ubicación, usa `-GameRoot "ruta completa de Crusader Kings III"`.
- `dev_start.bat` verifica el mod ya instalado y arranca CK3 en modo depuración con la compañera del lector, usando el perfil habitual. `start.bat` hace lo mismo sin el modo depuración.
- `dev_start_collection_probe.bat` arranca la sonda de identidades previamente instalada con `dev_install.bat -CollectionProbe`. Equivale a `dev_start.bat -CollectionProbe`. Al entrar en Nueva partida publica grupos, escenarios y personajes, cambia una vez de escenario y no inicia campaña.
- `check_collection_probe.bat` valida después las dos generaciones publicadas y rechaza identidades desconocidas, ambiguas o arrastradas.
- `dev_uninstall.bat` retira los archivos gestionados y revierte su cambio de activación, conservando partidas y otros mods.

Windows resuelve Documentos, incluida su redirección a OneDrive. El juego base queda sin modificar. Arrancar mediante Steam por sí solo no inicia la compañera actual. Véase [instalación de desarrollo](docs/instalacion-desarrollo.md).

Al aparecer el menú se anuncia automáticamente Continuar. Usa Abajo/Arriba para recorrer:

Continuar → Nueva partida → Cargar → Organizar partida → Unirse a partida → Salir a escritorio → Logros → Enciclopedia → Créditos → Cuenta → Configuración.

Se incluyen las opciones deshabilitadas y su motivo. El cursor se detiene en los extremos. **Intro está vinculado al botón original de Nueva partida cuando esa sea la opción seleccionada**. Una sesión anterior necesitó dos intentos; la última abrió al primero. Falta comprobar fiabilidad repetida. Para el resto del menú, Intro sigue bloqueado; Alt+C permanece bloqueado. En la pantalla siguiente se han retirado de Empezar los atajos Intro/Alt+C.

En la bienvenida, Arriba/Abajo recorren título, introducción, recomendación y Cerrar. Para repetir, vuelve a enfocar el texto o pulsa la flecha hacia el extremo cuando ya estés en él. **Intro sobre Cerrar está confirmado.** Escape sigue pendiente de una prueba separada.

Tras cerrar se anuncia escenario/fecha. Izquierda/Derecha recorre resumen, fechas, escenarios, personajes, Opciones y Atrás; Arriba/Abajo recorre los elementos de cada sección. Intro selecciona fechas, escenarios y personajes mediante sus acciones nativas. En Atrás, Intro regresa al menú y recupera Nueva partida. La ficha completa y el inicio del tutorial siguen pendientes.

En Opciones, Arriba/Abajo recorre Reglas, Ironman y DLC. Intro abre Reglas o DLC y, sobre Ironman, solicita cambiar su estado. En Reglas, Arriba/Abajo recorre, Izquierda/Derecha ajusta, y después de la última regla aparecen Aplicar y Cerrar. Inicio/Fin y Re/Av Pág permiten navegación rápida. Intro sobre Aplicar ejecuta la acción original; reabrir permite comprobar el valor. DLC tiene cabecera, filas de consulta y Cerrar; Arriba/Abajo recorre, Inicio/Fin salta a los extremos y Re/Av Pág salta veinte DLC. Cada fila anuncia nombre, habilitación y descripción. Intro o Escape sobre Cerrar cierra; Escape fuera de Cerrar no lo hace. Reglas y la lectura del estado DLC tienen confirmación del jugador en sus recorridos documentados; la conmutación física de Ironman sigue pendiente.

El registro incluye `key_input` para las cuatro flechas, Intro y Escape cuando CK3 está en primer plano: pulsación/liberación, repetición, modificadores, hora y última instantánea conocida. No registra texto escrito ni teclas de otras aplicaciones.

Los registros se reinician antes de cada arranque con `dev_start.bat`. El diagnóstico compacto de la ejecución actual está en `aac-dev-logs/current/reader.jsonl`, dentro del perfil del juego.

## Prueba aislada

`Probar-menu.cmd` crea un perfil independiente, en español y sin tus partidas. En ese perfil Continuar y Cargar deben indicar que no hay partidas. Mantiene separadas las preferencias y configuración del perfil habitual.

## Estado y comprobaciones

- Sonda de colecciones `.4`: comprobada en ejecución del jugador, sesión `51a70912`. Identidades, índices y visibilidad de las filas observadas; cambio de escenario y reconstrucción de cinco personajes sin arrastre, con 27 filas y cero errores GUI/consola. No entrega todavía navegación accesible de las fichas ni habilita Empezar. [Resultado y límites](docs/resultado-sonda-colecciones-2026-09-29.md).

- 0.1.6: 45 pruebas Python y 15 de instalación en perfiles desechables aprobadas; después instalada por el usuario y confirmada con lector. La sesión registra 27 pulsaciones completas, 27 instantáneas, 27 salidas Tolk aceptadas y cobertura de los 14 destinos diagnósticos. [Evidencia viva](docs/evidencia/validacion-jugador-0.1.6.json).

- Preparación 0.1.5: 39 pruebas Python, 15 de instalación en perfiles desechables y seis de registros aprobadas. Payload local en `out/diagnostico-0.1.5`; [evidencia de preparación](docs/evidencia/diagnostico-despacho-0.1.5.json). La revisión posterior de `e4398166` acredita los primeros marcadores vivos en el menú; [evidencia parcial de ejecución](docs/evidencia/revision-viva-e4398166-0.1.5.json).

- Treinta pruebas de código aprobadas de nuevo el 2026-09-29. Doce pruebas del instalador y seis de reinicio de logs constan aprobadas en la entrega anterior; no se repitieron en esa revisión.
- Sonda final del tutorial: ocho instantáneas en el orden esperado, desde Continuar hasta recuperar Nueva partida tras el cierre y regreso; cero errores y duplicados. La prueba física posterior falló al cerrar: el éxito de esta sonda no acredita los atajos.
- Recorrido real del motor: una intención Arriba, once Abajo y once Arriba. Se recibieron las 21 posiciones esperadas de ida y vuelta, con repeticiones acotadas en los extremos; cero errores de protocolo y cero colisiones de consola.
- La sesión real del jugador produjo 37 instantáneas con revisiones crecientes y 32 salidas Tolk aceptadas, sin rechazos ni errores. El jugador confirmó la audición de las once opciones y del anuncio automático inicial.
- La sesión `e4398166` registra 32 eventos de teclado, 15 instantáneas, 14 salidas Tolk aceptadas y 64 diagnósticos. Intro/Escape ejecutaron los bloqueadores, sin callback de cierre ni salida del tutorial. [Evidencia](docs/evidencia/cierre-e4398166-0.1.5.json). La última instantánea recibida puede estar atrasada; esta instrumentación añade el contexto capturado dentro del callback.
- Pendientes: validar Escape por separado, tecla mantenida, modificadores, pérdida de primer plano y nueva sesión; fichas e inicio del tutorial, Cargar/Configuración y demás modales.

La cobertura vigente se resume al principio. La selección de personajes destacados y la apertura/cierre de DLC ya tienen evidencia posterior a los primeros recorridos del menú. La ficha completa, el inicio del tutorial y las filas de DLC siguen pendientes. No se promete compatibilidad con otras versiones, mods, lectores, logros, Ironman o multijugador.

## Desarrollo y evidencia

```powershell
python -m unittest discover -s tests -v
powershell -NoProfile -File tests/test-dev-install.ps1
python -X utf8 tools/check_probe.py runtime/probe/reader-arrows.jsonl --error-log runtime/probe/logs/error.log
```

`--test-navigation` en el generador añade las intenciones automáticas de diagnóstico; los lanzadores del jugador no lo utilizan. El comprobador exige el orden completo y ausencia de colisiones cuando se pasa `--error-log`. Para consultar un resultado conservado, usa el informe de evidencia: el perfil de prueba y sus logs se reutilizan durante el desarrollo.

El transporte sigue siendo experimental: mensajes semánticos propios en el rastro de `help help`, con relleno acotado para atravesar el búfer de escritura, en `-debug_mode`. Solo se publican cambios. No interpreta logs ordinarios como si fueran datos de la GUI.

- [Corrección del recorrido](docs/correccion-recorrido-menu.md)
- [Diagnóstico y corrección de Tolk](docs/diagnostico-tolk.md)
- [Validación del jugador](docs/evidencia/validacion-jugador-menu-2026-09-23.json)
- [Investigación y resultados anteriores](docs/primera-version-menu.md)
- [Investigación de Nueva partida y contratos pendientes](docs/nueva-partida.md) — incluye una sonda aislada y el cambio 0.1.2 de Intro; el jugador aportó una captura del destino con el diálogo del tutorial.

- [Investigación del diálogo de bienvenida al tutorial](docs/tutorial-bienvenida.md) — fuentes nativas de lectura, cierre, personajes y plan de validación.

Se reutilizan las DLL locales existentes. No redistribuirlas sin resolver su procedencia y obligaciones de licencia. Desde 0.9.1 la release incluye el mod generado desde CK3, por decisión del jugador; el repositorio sigue sin archivos del juego.
