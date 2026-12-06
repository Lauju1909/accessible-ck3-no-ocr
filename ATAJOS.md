# Atajos de teclado de Accessible CK3 (No OCR)

Versión del mod: **0.10.0 experimental**. Versión del juego: **Crusader Kings III 1.21.1.1**. Revisado el 6 de diciembre de 2026.

Esta guía explica cómo se maneja CK3 con el mod, ventana por ventana. Lo que ya funciona y lo que falta está en [ESTADO.md](ESTADO.md). Versión en inglés: `KEYS.md`.

Las teclas marcadas como **(juego)** son las originales de CK3: el mod no las cambia, pero lee la ventana que abren o anuncia lo que hacen. Las demás las añade el mod.

## Cómo funciona

El mod lleva un cursor propio por la ventana que tiene el foco y NVDA lee cada elemento. No hace falta ratón ni foco de Windows: las teclas actúan sobre la ventana que el mod acaba de anunciar.

Hay dos reglas que valen en casi todas partes:

- **Intro elige, abre o despliega.** Abre la ficha de una persona, despliega un grupo, elige una opción de una lista. No hace nada que no se pueda deshacer.
- **Ctrl+Intro hace la acción definitiva**: enviar una interacción, nombrar a alguien, declarar una guerra, tomar una decisión, construir, guardar o cargar. Si la acción no está disponible, Ctrl+Intro te dice por qué.

Si se abre una ventana del juego que el mod aún no lee, oirás «Ventana del juego sin lectura todavía». Escape la cierra.

## Teclas comunes de las ventanas

- **Arriba y Abajo**: elemento anterior y siguiente.
- **Re Pág y Av Pág**: categoría o sección anterior y siguiente. Al cambiar se dice su nombre.
- **Ctrl+Inicio y Ctrl+Fin**: primer y último elemento de la categoría (en la ficha F1, fe, cultura, divergir cultura, crear rito y creencias personales).
- **Intro**: elegir, abrir o desplegar. Sobre una persona, abre su ficha.
- **Ctrl+Intro**: acción definitiva.
- **Mayús+V**: lee el tooltip del juego del elemento: desgloses, requisitos y el motivo de un «no disponible».
- **Alt+V**: repite el elemento actual. Excepción: en Nueva partida, en Elegir otro personaje y entre los candidatos de matrimonio, Alt+V abre la ficha del personaje enfocado.
- **Mayús+Intro**: abre el menú de interacciones de la persona enfocada.
- **Ctrl+1, Ctrl+2, Ctrl+3 (juego)**: cambian de pestaña en la ventana abierta; el mod anuncia la pestaña.
- **Escape (juego)**: cierra la ventana y vuelve a la anterior o a la campaña.
- **X**: en las listas de personajes con filtros (matrimonio, cortesanos, elección de heredero, elecciones), restablece los filtros.

## Menú principal

- **Arriba y Abajo**: recorren la sección.
- **Re Pág y Av Pág**: cambian de sección: Menú, Personaje de la semana, Redes sociales, DLC y Versión.
- **Intro**: activa Continuar, Nueva partida, Cargar y Configuración. Las demás opciones solo se leen.
- **Mayús+V**: tooltip del elemento. En Continuar dice la partida guardada y sus avisos (Ironman, DLC que faltan, logros).

Desde CK3 1.21 las teclas 1, 2, 3, 4 y 0 del menú principal ya no hacen nada: usa las flechas e Intro.

**Cargar**: Arriba y Abajo recorren las partidas y los botones, Intro elige una partida, Mayús+V lee sus datos, Ctrl+Intro la carga y Escape vuelve al menú.

**Configuración**: las mismas teclas que desde el menú de pausa (ver «Configuración» más abajo).

## Nueva partida

**Bienvenida del tutorial**: Arriba y Abajo recorren el texto; Intro sobre Cerrar la cierra.

**Pantalla de elección**:

- **Izquierda y Derecha**: pasan entre el resumen, las fechas, los escenarios, los personajes, Opciones y Atrás.
- **Arriba y Abajo**: recorren los elementos de cada sección.
- **Intro**: elige la fecha, el escenario o el personaje. Sobre Atrás, vuelve al menú principal.
- **Mayús+V**: tooltip del personaje enfocado, sin necesidad de elegirlo.
- **Alt+V**: selecciona el personaje enfocado y abre su ficha completa. Dentro, Arriba y Abajo recorren los datos, Re Pág y Av Pág cambian de categoría (también «Personajes relacionados») y Escape vuelve.
- **Ctrl+Intro**: empieza la partida con el personaje elegido. Intro nunca empieza la partida, para que no ocurra sin querer.

**Opciones** (sección de la pantalla de elección):

- **Intro sobre Reglas**: abre las reglas. Arriba y Abajo las recorren, Izquierda y Derecha cambian la regla, Inicio y Fin van al principio y al final, Re Pág y Av Pág saltan de 20 en 20. Tras la última regla están Aplicar y Cerrar (Intro).
- **Intro sobre Ironman**: lo activa o lo desactiva.
- **Intro sobre DLC**: abre la lista. Arriba y Abajo la recorren, Inicio y Fin, Re Pág y Av Pág de 20 en 20; Intro o Escape sobre Cerrar la cierra.

**Elegir otro personaje** (Derecha desde Personajes hasta el botón e Intro):

- **G**: abre la lista de todas las regiones.
- **Arriba y Abajo**: recorren. **Intro**: entra en una región, reino, ducado o condado. **Retroceso**: vuelve al nivel anterior.
- **Alt+V**: ficha del gobernante. **Mayús+V**: su tooltip.
- **X y Z**: suben y bajan la dificultad.
- **Alt+R**: abre las Reglas.
- **Ctrl+Intro**: empieza con el personaje seleccionado.
- **Escape**: sale al menú principal.

## En la partida: teclas generales

Funcionan en la campaña, cuando ninguna ventana del mod tiene el foco; las del mapa funcionan también con la vista de un condado abierta. Al volver a la campaña se oye «Campaña».

**Tiempo**

- **Mayús+Z**: dice la fecha, la velocidad y si está en pausa.
- **Espacio (juego)**: pausa o reanuda; el mod dice el resultado.
- **Z y X (juego)**: bajan y suben la velocidad; el mod dice la nueva velocidad.

**Recursos**

- **Alt+Z**: dice el oro y su balance y abre el resumen: prestigio, piedad, renombre, soldados, límite de dominio, fecha, velocidad y otros recursos según tu gobierno. Arriba y Abajo lo recorren, Mayús+V da el desglose y Alt+Z o Escape lo cierran.

**Mapa**

- **Alt+X**: dice el condado actual (el de la vista abierta o, si no hay, el de tu capital) con su cultura, rito y gobernante. **Alt+X dos veces sin soltar Alt** abre su vista.
- **Ctrl+Mayús+1 a Ctrl+Mayús+0**: dicen los diez condados vecinos del condado actual, en el sentido de las agujas del reloj desde el norte, con su gobernante. **El mismo número otra vez sin soltar Ctrl+Mayús** abre la vista de ese condado y centra la cámara; desde entonces Alt+X y los vecinos parten de él.
- **Inicio (juego)**: lleva la cámara a tu capital; el mod lo anuncia y Alt+X vuelve a partir de la capital.

**Paneles y listas**

- **Tab (juego)**: Pistas y alertas.
- **M (juego)**: configuración de mensajes; **Ctrl+2** pasa al Registro de mensajes.
- **Ctrl+Mayús+Q**: barra lateral (la muestra si estaba oculta).
- **Ctrl+Mayús+W**: lista de tus guerras.
- **Alt+W (juego)**: Ver guerra.
- **Ctrl+Mayús+T**: lee la lección del tutorial que esté abierta.
- **Escape (juego)**: menú de pausa.
- **Alt+F4**: abre la confirmación de salir, que se lee.

## Teclas que abren ventanas

Todas son del juego salvo Mayús+F9. El mod lee la ventana al abrirse.

- **F1**: ficha de tu personaje.
- **F2**: Mi señorío.
- **F3**: ejército.
- **F4**: consejo.
- **F6**: corte.
- **F7**: intriga.
- **F8**: facciones.
- **F9**: decisiones.
- **Mayús+F9 (mod)**: actividades. Pulsarla otra vez cierra la ventana.
- **Mayús+F2**: corte real.
- **Ctrl+Alt+R**: creencias personales.
- **P**: pestes.
- **0**: situaciones.
- **Alt+R**: fe. **Alt+T**: cultura. **Alt+S**: vista de tu capital. **Alt+D**: residencia. Estas cuatro ventanas se han probado abriéndolas desde dentro del mod (la fe y la cultura desde F1, la vista de condado desde Mi señorío o los vecinos, la residencia desde Casa). Con la tecla del juego deberían leerse igual, pero está **sin confirmar**. La residencia, además, cambió en 1.21 y no se ha revisado. Ojo: dentro de la ficha F1, Alt+D hace otra cosa (ver F1).

Teclas del juego cuyas ventanas **todavía no se leen**: F5 (comercio), F10 (enciclopedia), Mayús+F1 (libro de cuentas), Alt+F1 (administración), Alt+G (colegio cardenalicio), Alt+A (actividad en curso), C (buscar personaje), V (buscar título), L (leyendas) y coma (cola de construcción).

## Eventos

Al aparecer un evento toma el foco y dice su título. Mientras está abierto, las teclas de la campaña quedan bloqueadas para que no actúen por detrás.

- **Arriba y Abajo**: recorren el título, la descripción, los protagonistas, las opciones y sus consecuencias.
- **Inicio y Fin**: título y último elemento.
- **Intro sobre una opción** (también el Intro del teclado numérico): la elige. Sobre el texto no hace nada.
- **Intro sobre un protagonista**: abre su ficha; Escape vuelve al evento en el mismo sitio.
- **Alt+E (juego)**: despliega o pliega las consecuencias de todas las opciones. **Escape**, con ellas desplegadas, las pliega.
- **Alt+V**: repite.
- **Nombrar a un hijo**: Intro sobre el nombre empieza a editarlo (se anuncia cada letra), Intro de nuevo lo aplica y Escape lo cancela. También se leen las sugerencias de nombre del juego.

## Propuestas y confirmaciones

**Propuestas que te hace otro personaje** (alianza, matrimonio, llamada a la guerra…):

- **Ctrl+Intro sobre Aceptar, Rechazar, Enterado o Bloquear**: responde.
- **Ctrl+1, Ctrl+2, Ctrl+3 (juego)**: cambian los efectos mostrados.
- **Mayús+V sobre la firma**: la relación del remitente contigo.
- **Escape no cierra una propuesta sin responder**, porque cerrarla la rechazaría. Las que solo piden «Enterado» sí se cierran con Escape.

**Confirmaciones del juego** («¿Seguro que…?»): **Ctrl+Intro** acepta y **Escape** cancela.

## Pistas y alertas (Tab)

- **Arriba y Abajo**: recorren las pistas.
- **Re Pág y Av Pág**: pasan entre Pistas, Alertas y Diplomacia (ofertas, compromisos y resultados de batallas).
- **Intro**: ejecuta la pista o alerta, o despliega un grupo. Sobre una oferta o una batalla, la abre.
- **Supr**: descarta la pista. **Mayús+Supr**: restablece las descartadas. **En Diplomacia, Supr no hace nada**, porque en el juego eso rechaza la oferta.
- **Alt+R (juego)**: marca todo como leído.
- **Mayús+V**: tooltip, con las teclas en lugar del clic.

## Barra lateral (Ctrl+Mayús+Q)

- **Arriba y Abajo**: personajes fijados, ejércitos, posesiones, residencia y títulos fijados.
- **Intro**: despliega o pliega un grupo, o abre la fila como el clic (la ficha de un personaje, la ventana de un ejército, la vista de una posesión).
- **Mayús+Intro**: interacciones con el personaje.
- **Escape**: vuelve a la campaña.

## Menú de interacciones (Mayús+Intro)

- **Arriba y Abajo**: categorías e interacciones, con su dificultad o «no aceptará».
- **Intro**: abre la interacción o dice por qué no se puede. Sobre «N más…» despliega el resto.
- **Mayús+V**: requisitos y aceptación.

**Ventana de una interacción** (pedir alianza, invitar, acusar…):

- **Intro**: elige el personaje necesario o alterna una opción.
- **Ctrl+1, Ctrl+2, Ctrl+3 (juego)**: efectos si acepta o si rechaza.
- **Mayús+V sobre la respuesta**: por qué aceptará o no.
- **Ctrl+Intro**: envía.

## Ficha de personaje (F1)

- **Arriba y Abajo**, **Re Pág y Av Pág**, **Ctrl+Inicio y Ctrl+Fin**: datos y categorías.
- **Ctrl+1 a Ctrl+4 (juego)**: pestañas de la ficha.
- **Intro sobre una persona**: abre su ficha. **Retroceso (juego)**: vuelve a la ficha anterior.
- **Intro sobre Casa o Dinastía**: casa y dinastía. **Sobre Fe o Cultura**: sus vistas. **Sobre Memorias**: los recuerdos. **Sobre el estilo de vida**: su ventana. **Sobre una casilla libre** («Encontrar cónyuge»…): la interacción.
- **Ubicación**: **Intro** centra la cámara y abre la vista de ese lugar; **Ctrl+Intro** centra la cámara, cierra la ficha y dice «Cámara en».
- **Una guerra (categoría Diplomacia)**: **Intro** abre la ficha del otro bando; **Ctrl+Intro** abre Ver guerra.
- **Ctrl+Mayús+G**: vecinos del señorío.
- **Ctrl+Mayús+L**: estilo de vida (o enfoque de educación, si es un niño).
- **Alt+D**: abre y cierra la vista detallada de Diplomacia.
- **Mayús+Intro**: interacciones con el personaje de la ficha o con la persona enfocada.
- **Escape**: cierra la ficha.

**Cortesanos** (Ctrl+3 en la ficha): cada cortesano son tres líneas (identidad, habilidades, casa y rasgos). Av Pág desde la lista lleva a «Ordenar y filtrar»; X restablece los filtros.

**Vecinos del señorío** (Ctrl+Mayús+G): Arriba y Abajo recorren; Derecha despliega los vasallos de un gobernante e Izquierda los pliega; Re Pág y Av Pág pasan entre vecinos por tierra y por mar; Intro abre la ficha.

**Estilo de vida** (Ctrl+Mayús+L): Intro abre un estilo; Mayús+V dice la experiencia y los requisitos; Ctrl+Intro elige un enfoque, desbloquea un don o reinicia los dones. En la educación de un niño, Intro selecciona un enfoque y Ctrl+Intro lo elige. Ctrl+L sigue siendo el modo de mapa de leyendas del juego.

**Memorias**: cada recuerdo con su fecha (Mayús+V, su tipo). Intro sobre las acciones invierte el orden, copia todos los recuerdos al portapapeles o fija la ventana.

## Mi señorío (F2)

- **Ctrl+1 a Ctrl+4 (juego)**: pestañas. Ctrl+1 resumen, dominio e ingresos; Ctrl+2 súbditos; Ctrl+3 leyes; Ctrl+4 sucesión.
- **Intro sobre el título, un ducado o un condado**: abre su vista. **Sobre un mercado**: lo pliega o despliega. **Sobre un ingreso**: despliega su desglose. **Sobre tu señor**: su ficha. **Sobre la diarquía**: su ventana.
- **Mayús+V**: tooltip del juego; en un condado, el detalle de su prosperidad, su control y su opinión popular.

**Leyes** (Ctrl+3): Intro despliega los niveles de un grupo; **Ctrl+Intro promulga** la ley enfocada, con la confirmación del juego.

**Súbditos** (Ctrl+2): tres líneas por súbdito. Intro abre su ficha, Mayús+Intro sus interacciones y **Ctrl+Intro** hace la acción de la línea: dar una directiva (línea 1), liberar al tributario (línea 2) o modificar el contrato (línea 3).

**Sucesión** (Ctrl+4): Intro sobre un título abre su vista.

**Diarquía**: Intro elige un mandato o despliega un desglose; Ctrl+Intro nombra regente al candidato.

## Vista de condado

Se abre con Intro sobre una posesión en Mi señorío, desde una pista, con un vecino (Ctrl+Mayús+número dos veces), con Alt+X dos veces o con Alt+S (juego).

- **Re Pág y Av Pág**: Resumen, Estadísticas, Modificadores, Baronías, Posesión seleccionada y Distritos.
- **Izquierda y Derecha**: baronía anterior y siguiente.
- **Intro sobre «De iure…»**: abre la vista del título.
- **Intro sobre los botones del Resumen**: ir a la capital del condado, volver, siguiente posesión, personalizar título.
- **Distritos**: Intro abre un distrito o elige uno nuevo en una casilla vacía; Ctrl+Intro cancela una obra.
- **Dentro de la construcción**: Re Pág y Av Pág pasan entre el distrito, el edificio elegido y las listas de lo que se puede construir; Intro elige; **Ctrl+Intro construye, mejora o pone la obra en cola**; Intro sobre «Cerrar la construcción» vuelve a la vista.

## Vista de título

- **Re Pág y Av Pág**: Resumen, Vasallos, Sucesión y Acciones.
- **Intro sobre una persona**: su ficha. **Sobre un título**: lo abre.
- **Intro sobre «N pretendientes»**: la lista de pretendientes (Mayús+V compara las fuerzas; Escape vuelve al título).
- **Ctrl+Intro sobre una acción**: crear, usurpar, destruir, hacer primario…, con la confirmación del juego.

## Ejército (F3)

- **Intro sobre un regimiento**: abre su vista.
- **Ctrl+Intro sobre «Reclutar ejércitos»**: recluta.
- **Intro sobre «Ejércitos automáticos»**: los activa o desactiva. **Intro sobre «Ajustes»**: abre los ajustes; Ctrl+Intro cambia cada opción y «Aplicar» los guarda.
- **Intro sobre una compañía de mercenarios**: su detalle; Ctrl+Intro contrata, recluta o prorroga.

**Acantonar** (en la vista de un regimiento de hombres de armas):

- **Ctrl+Mayús+S**: entra en el modo de acantonar.
- **Arriba y Abajo**: baronías de tu dominio con lo que ganaría el regimiento en cada una.
- **Intro**: acantona allí. El acompañante hace el clic de mapa y dice si funcionó.
- **Escape**: cancela.

**Ejército seleccionado y combate** (desde la barra lateral; solo lectura):

- **B y N (juego)**: ejército anterior y siguiente.
- **G, F, Alt+F, Alt+R y H (juego)**: unir, dividir a la mitad, crear ejército nuevo, dividir para asediar y detener.
- **J (disolver) no funciona** mientras el mod lee el ejército, para que no lo disuelvas sin querer.

## Guerra

**Declarar guerra** (desde el menú de interacciones):

- **Intro**: elige el casus belli y el objetivo; sobre los aliados, abre su lista.
- **Ctrl+1, Ctrl+2, Ctrl+3 (juego)**: efectos de rendición, paz blanca e imponer exigencias.
- **Ctrl+Intro**: declara la guerra.

**Ver guerra** (Alt+W, la lista de guerras o la ficha F1): Intro sobre «Aliados» despliega cada bando; Mayús+V da el tooltip de cada dato; Ctrl+Intro envía las condiciones de paz.

**Lista de guerras** (Ctrl+Mayús+W): Intro abre la guerra elegida.

**Llamar a la guerra e intervenir en una guerra**: Intro elige la guerra (Mayús+V dice por qué no está disponible); Ctrl+1 a Ctrl+3 (juego), efectos; Ctrl+Intro envía.

**Resumen de batalla** (Intro sobre una batalla en Diplomacia, dentro de Tab): Intro sobre un comandante abre su ficha; en Detalles, Ctrl+1 y Ctrl+2 cambian de pestaña; Escape la oculta.

## Consejo, corte, intriga, facciones y decisiones

**Consejo (F4)**: Intro sobre un puesto lo despliega (ficha, nombrar o cambiar consejero y sus tareas); Intro elige una tarea. En la lista de candidatos, Intro abre la ficha y **Ctrl+Intro asigna**. Las tareas que el juego pide elegir en el mapa se aplican al condado de Alt+X. Ctrl+2 (juego) es el consejo de tu señor.

**Corte (F6)**: Intro sobre un puesto lo despliega (nombrar o sustituir, automatización y tareas). Al nombrar, Intro elige al candidato y **Ctrl+Intro nombra**. En «Tus cortesanos», las primeras filas son Invitar a Campeones e Invitar a pretendientes (Intro abre su detalle); Av Pág lleva a ordenar y filtrar, y X restablece los filtros.

**Intriga (F7)**: conjuras, anzuelos y secretos; Intro sobre una persona abre su ficha.

**Facciones (F8)**: Intro despliega una facción; Intro sobre Unirse o Abandonar; **Ctrl+Intro** presenta exigencias o crea una facción.

**Decisiones (F9)**: Intro pliega un grupo o abre el detalle de una decisión. En el detalle, **Ctrl+Intro toma la decisión** desde cualquier fila. En las decisiones con opciones, Intro elige la opción, Ctrl+Intro pasa a «Elegir una acción» y otro Ctrl+Intro la toma; Atrás (Intro) vuelve a las opciones. Intro marca o desmarca «Notificar cuando esté disponible».

**Concertar matrimonio**:

- Cada candidato son tres líneas. **Intro** lo elige y **Alt+V** abre su ficha desde cualquier línea (Escape vuelve).
- **Av Pág** desde los candidatos: «Ordenar y filtrar». Intro despliega un filtro y elige una opción; Inicio y Fin; **X** restablece los filtros.
- **Ctrl+Intro**: envía la propuesta.

**Elecciones de un título**: Ctrl+1 y Ctrl+2 (juego) muestran candidatos y electores; Ctrl+Intro nomina.

**Pacto de vasallaje**: Intro elige un nivel o alterna un derecho; Ctrl+Intro modifica el pacto.

## Corte real (Mayús+F2)

- **Intro sobre una pestaña**: la activa. **Ctrl+1 a Ctrl+3 (juego)** y **Ctrl+4 (mod, Elementos visuales)** también. Solo el Salón del Trono tiene lectura; Grandeza, Artefactos y Elementos visuales dicen «Lectura pendiente».
- **Intro sobre «Celebrar corte» o «Pedir audiencia»**: abre el detalle de la decisión.

## Fe, cultura y creencias

**Fe** (Alt+R o Intro sobre Fe en F1) y **cultura** (Alt+T o Intro sobre Cultura): Re Pág y Av Pág cambian de categoría; Intro sobre una persona abre su ficha; en la cultura, Intro selecciona una era y Ctrl+Intro elige una innovación como fascinación (si eres el cabeza de la cultura).

- **Intro sobre «Modificar rito», «Reformar rito» o «Crear rito»** (categoría Acciones de la fe): abre la creación de un rito.
- **Intro sobre «Divergir cultura»**: abre esa ventana.
- **Intro sobre «Realización espiritual»**: abre las creencias personales.

**Crear o reformar un rito**: Re Pág y Av Pág pasan entre Preceptos centrales, Pecados y virtudes, Doctrinas y Resumen; Intro sobre un hueco o una doctrina abre su lista; en el Resumen, **Ctrl+Intro crea, modifica o reforma el rito**.

**Divergir cultura**: Intro elige un pilar o la tradición que se sustituye; en el Resumen, **Ctrl+Intro diverge**.

**Creencias personales** (Ctrl+Alt+R):

- Re Pág y Av Pág cambian de categoría.
- Intro sobre «Adoptar» o «Cambiar dogma personal» abre la lista de dogmas; **Ctrl+Intro** elige uno. Intro sobre «Dejar de seleccionar», o Escape al cambiar, cancela.
- **Ctrl+Intro sobre «Rechazar dogma personal»**: lo rechaza.
- **Ctrl+1 y Ctrl+2 (juego)**: pestañas Dogmas y Doctrinas. Intro pliega los grupos.

## Casa, dinastía y residencia

Se abre con Intro sobre Casa o Dinastía en la ficha F1.

- Re Pág y Av Pág cambian de categoría; Intro sobre una persona abre su ficha; Intro sobre «miembros vivos» abre su lista; Intro sobre otra casa de la dinastía cambia a ella.
- **Legados**: Intro sobre uno desbloqueable lo desbloquea, tras la confirmación del juego.
- **Aspiración de casa**: Intro elige la aspiración y el nivel; Ctrl+Intro la cambia o la mejora.
- **Residencia**: Intro abre la mansión. Intro sobre un edificio abre su panel; **Ctrl+Intro construye o mejora**; Escape o Retroceso vuelven un nivel.

## Actividades (Mayús+F9)

- **Intro**: pliega un grupo o abre el detalle de una actividad.
- **Mayús+V**: qué te falta para celebrarla y qué ganas.
- **Ctrl+Intro sobre «Planificar»**: abre el planificador.
- **Invitaciones**: Ctrl+Intro sobre «Unirse» o «Rechazar invitación».
- **Mayús+F9 otra vez**: cierra la ventana.

**Planificador**: la primera fila es siempre «Dejar de planificar la actividad» (Intro sale). Intro elige el tipo, el lugar (sin ratón) y cada opción; Mayús+V lee su descripción; **Ctrl+Intro pulsa Confirmar o Empezar**.

## Pestes y situaciones

**Pestes** (P, o Ctrl+3 en Situaciones): Intro sobre una sección la pliega o la despliega; Intro sobre una peste abre su detalle y mueve la cámara; Retroceso o B vuelven a Pestes; Intro sobre una baronía abre su vista; Mayús+V lee los niveles de infección.

**Situaciones** (0): Intro sobre una situación abre su ventana, con su fase, regiones y participantes.

## Lecciones del tutorial y mensajes

- Al abrirse una lección se avisa. **Ctrl+Mayús+T** la lee. Intro pulsa sus botones; **Ctrl+Intro omite la lección**; Escape devuelve el foco a la partida. Puedes seguir jugando con la lección abierta.
- **M (juego)** abre la configuración de mensajes y **Ctrl+2 (juego)** el Registro de mensajes, con los últimos 75 avisos. Mayús+V lee el tooltip de cada uno.

## Menú de pausa (Escape)

- **Arriba y Abajo**: recorren el menú; lo bloqueado dice «no disponible» y Mayús+V dice por qué.
- **Intro**: abre Guardar partida, Cargar partida, Salir de la partida o Configuración.
- **1, 2, 3 y 0 (juego)**: Guardar, Cargar, Cambiar personaje y Configuración; el mod dice lo que hacen.
- **Escape**: vuelve a la partida.

**Guardar**: Intro sobre el nombre empieza a escribirlo (se anuncia cada letra; Intro o Escape terminan). Mayús+V sobre una partida existente da sus datos. **Ctrl+Intro guarda.**

**Cargar**: Intro elige una partida o alterna «Mostrar partidas no válidas»; Mayús+V lee los datos de la partida; **Ctrl+Intro carga**.

**Salir de la partida** (también con Alt+F4): Intro marca o desmarca guardar antes de salir; **Ctrl+Intro** sobre «Salir al menú principal» o «Salir a escritorio»; Intro o Escape cancelan.

**Configuración**:

- **Arriba y Abajo**: recorren los ajustes. **Re Pág y Av Pág**: saltan de categoría. **Inicio y Fin**: primer y último ajuste.
- **Izquierda y Derecha**: cambian una lista de opciones o mueven un deslizador un paso (pulsa una vez por paso).
- **Ctrl+Espacio**: marca una casilla o pulsa «Reiniciar consejos reactivos».
- **1, 2 y 3 (juego)**: páginas Partida, Gráficos y Audio.
- **Alt+V** repite y **Mayús+V** lee la ayuda del ajuste.
- **Ctrl+Intro o Escape**: guardan y cierran; se oye «Configuración guardada».

## Teclas que el mod protege o cede

Para evitar acciones sin querer, el mod cambia algunas teclas del juego:

- **Escape** no cierra una propuesta sin responder (la rechazaría).
- **Supr** no hace nada en la categoría Diplomacia de Pistas (rechazaría la oferta).
- **J** no disuelve un ejército mientras el mod lo lee.
- **Intro** no empieza una partida nueva; se empieza con Ctrl+Intro. **Alt+C** tampoco.
- En el menú principal, **Intro** actúa sobre la opción que el mod te ha anunciado, no siempre sobre Continuar como en el juego.
- **Ctrl+Mayús+S** y **Ctrl+Mayús+T**, que en 1.21 son modos de mapa del juego, ceden ante acantonar y ante la lección del tutorial cuando estas están abiertas.
- Durante un evento, las teclas de la campaña quedan bloqueadas. **Imprimir pantalla** sigue funcionando.
