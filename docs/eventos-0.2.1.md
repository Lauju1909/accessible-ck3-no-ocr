# Eventos: 0.2.1 experimental

Implementación para CK3 1.20.0.3. La navegación física y la lectura de estos
eventos con NVDA aún requieren prueba del jugador; las pruebas automáticas
del adaptador y la compañera no sustituyen esa comprobación.

## Recorrido

Al aparecer un evento, su ventana accesible toma el foco y anuncia el título
y si las opciones están expandidas. La lista contiene el título, la descripción
completa y las opciones nativas, incluidas las no disponibles.

| Tecla | Acción |
| --- | --- |
| Arriba / Abajo | Elemento anterior / siguiente, sin dar vueltas |
| Inicio | Título |
| Fin | Último elemento que realmente existe en la lista |
| Intro, también en teclado numérico | Activa exclusivamente la opción enfocada y disponible |
| Alt+E | Expansión nativa de CK3, observada después del callback |
| Alt+V | Repite el elemento enfocado |
| Escape, con las consecuencias expandidas | Pliega la vista nativa |

Al expandir, las consecuencias se insertan como un elemento después de cada
opción. Al plegar mientras se leen consecuencias, el foco vuelve a su opción.
Inicio y Fin incluyen los elementos narrativos y los tooltips. Intro sobre
texto o consecuencias no elige ninguna respuesta. Mantener Intro pulsado
no puede activar otra respuesta ni responder al evento siguiente.

Se conserva la vista previa nativa de Alt+número: si solo está expandida
una opción, solo su tooltip entra en la lista. Alt+E primero quita esa
selección y mantiene la expansión; la siguiente pulsación pliega. La
restricción original de CK3 para desplegar todas las opciones cuando hay
diez o más se conserva; el lector no inventa un estado expandido.

## Foco y bloqueo

Los estados son campaña y campaña → evento. La ventana nativa y su ciclo
de vida gobiernan el cambio, independientemente de que el evento fuerce la
pausa. Las ventanas de pantalla completa tienen prioridad sobre los eventos
normales, y estos sobre los insertados en actividades o corte. Al cerrar el
último evento se recupera campaña mediante la observación de su desaparición;
no se reanuda el tiempo ni se altera la causa de pausa. El foco de evento se
mantiene durante las transiciones y el traspaso a otra ventana de evento.

Durante el foco de evento, los receptores del fondo mantienen sus atajos
fijos y ceden mediante enabled. Esto incluye Inicio / ir a la capital y las
teclas del reloj. La compañera bloquea también las teclas de movimiento del
mapa sin receptor GUI. Solo lo hace con CK3 en primer plano y una ventana de
evento observada. Cede los modificadores y combinaciones del lector; no
retiene entrada de otras aplicaciones. Escape plegado queda absorbido.

## Fuente, identidad y límites

El título, texto, opciones, disponibilidad, consecuencias y selección
proceden de EventWindowData / EventOption y de la GUI instalada. Intro llama
EventOption.Select, con el sonido nativo, después de validar superficie,
foco, generación, texto, tooltip y disponibilidad. No aplica efectos de
script ni omite costes, requisitos o confirmaciones.

Cada instancia genera una identidad de sesión, superficie y generación.
El ordinal de la fila se usa únicamente dentro del modelo nativo vigente;
no se conserva como identidad de otra instancia. Un cambio de contenido,
transición o reapertura invalida las referencias anteriores. La expansión
no sustituye el modelo ni reinicia el foco.

Se adaptan eventos de personaje, duelo, cartas, preparaciones de conjura,
la base de ventanas grandes y sus variantes heredadas, pantalla completa,
actividad, localidad y corte. La descripción de cartas conserva la apertura
y, cuando son visibles, la firma y despedida; la corte conserva su advertencia
de tiempo. El componente de Contienda incluye su texto adicional, fase y
los efectos nativos de guerra, cultura, fe y otros.

Los widgets especiales con edición, destinatarios u otros controles adicionales
no quedan convertidos en respuestas ordinarias por este adaptador. Requieren
su adaptación específica. Los iconos o expresiones no reconocidos producen
un error registrado y un aviso; Intro queda bloqueado hasta recibir un elemento
válido. Nunca se borran para fingir una lectura completa.

La compañera recibe AACE1 con sesión, generación, revisión, superficie,
rol, ordinal, tamaño y estados. Rechaza mensajes antiguos, roles inválidos,
filas fuera del modelo y tooltips plegados. Mantiene los párrafos y cantidades,
y distingue el texto de una opción del elemento de sus consecuencias. El
receptor admite hasta 128 KiB por trama de evento; esa cota de recepción no
acredita por sí sola el transporte vivo de un texto de ese tamaño.

El contrato congela hashes de la GUI y el ejecutable. La generación y el
arranque rechazan cambios en la instalación base. Las copias modificadas
se instalan únicamente en el mod y figuran en el recibo para actualización,
reversión y desinstalación. Los originales de CK3 permanecen intactos.

## Comprobaciones realizadas

La versión 0.2.1-experimental está instalada en el perfil de CK3 de
OneDrive/Documentos, con sesión 77644836-2a7b-48b1-820f-e24ab40688fb y
140 archivos gestionados. Se verificaron los hashes del recibo instalado.

Pasaron las 51 pruebas finales de los módulos afectados, incluidas las
23 pruebas de eventos. La compilación verificó el contrato de la GUI nativa
y las expresiones generadas. En un perfil aislado se comprobaron instalación,
migración desde el recibo anterior de 20 archivos, reinstalación y
desinstalación, conservando archivos ajenos y la configuración original.
No se ha iniciado el juego ni validado físicamente esta versión con NVDA.

## Validación pendiente del jugador

Iniciar una partida con dev_start.bat. Comprobar que el primer anuncio de
evento es su título; recorrer descripción y opciones; expandir, recorrer
consecuencias y plegar desde una de ellas. Inicio debe anunciar el título
sin llevar el mapa a la capital; Fin debe llegar al último elemento.
Sobre una opción, pulsar y soltar Intro. Comprobar también que sostenerlo
no responde a un evento posterior.

Repetir con un evento no forzado, una opción no disponible y eventos
consecutivos. Al terminar, contrastar event_focus, instantáneas, teclas
bloqueadas, transiciones y salidas Tolk del registro de la sesión.
