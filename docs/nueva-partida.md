# Investigación de Nueva partida

**Selección de personajes confirmada el 3 de octubre en 0.1.24:** el jugador
confirmó poder seleccionar personajes en CK3 1.20.0.3. La sesión `64fe4fdb`
registra dos activaciones nativas y selección observada de Roberto «Frangópulo»
y Hasan Sabbah en `bm_1066_laamps` («Los exiliados errantes», 1066).
Las 54 salidas Tolk fueron aceptadas y los logs de errores estaban vacíos.
La corrección `GetLandedTitleTemplate` de 0.1.20 queda validada en este recorrido;
la ficha completa y Empezar siguen pendientes. Véase la confirmación posterior
en `docs/personajes-0.1.20.md` y `docs/evidencia/validacion-personajes-0.1.24.json`.


**Estado actual: lectura del estado DLC confirmada en 0.1.23; 0.1.24 corrige
un aviso espurio de primera apertura.** Reglas en 0.1.21, confirmada por el jugador el 3 de octubre,
ya se carga y reabre correctamente en CK3 1.20.0.3. Véase
[reapertura, preparación y confirmación](reglas-reapertura-0.1.21.md).

**Antecedente de implementación: 0.1.17.** El recorrido propuesto de
reglas se implementó y el jugador confirmó edición, Aplicar y persistencia. Véanse
[alcance, uso y resultados técnicos](reglas-0.1.17.md). Las secciones siguientes
conservan la base 0.1.16 y el diseño que precedió a la implementación.

## Confirmación del jugador y aviso de primera apertura 0.1.24

El jugador confirmó «Funciona bien» tras probar la voz corregida de 0.1.23.
Revisada su sesión `be89ec54-78aa-42e7-b8ee-7698789af086`: 33 instantáneas y
33 salidas Tolk aceptadas, 22 lecturas de fila de 17 DLC distintos, ambos estados
de habilitación y validación correcta del inventario de 30 identidades. Cero
errores del receptor, salida o motor; `reader.stderr.txt` y `error.log` vacíos.
Se conserva esta confirmación de lectura y navegación dentro de lo observado;
no acredita conmutación física de Ironman, reapertura DLC o tecla mantenida.
[Registro compacto y hashes](evidencia/validacion-dlc-0.1.23.json).

Se detectó un aviso incorrecto al leer la primera fila: «El DLC anterior ya no
está en la lista». La navegación guardaba la primera identidad antes de publicar,
pero `aac_dlc_restored` aún estaba vacío porque no había un foco previo que
restaurar. 0.1.24 marca como resuelta esa situación al completar el mapa sin
identidad anterior. Se conserva el aviso cuando una identidad anterior realmente
desaparece, con una prueba para cada caso. Pasan las 145 pruebas Python.
La confirmación del jugador corresponde a 0.1.23; el aviso corregido tiene
comprobación técnica y su validación humana sigue pendiente.

0.1.24 está instalada en el perfil habitual de OneDrive. Pasan 145 pruebas
Python y 21 de instalación aislada; se verificaron los hashes de los 17 archivos
instalados. El registro de confirmación conserva también estos datos del ajuste.

## Corrección del anuncio DLC 0.1.23

El jugador informó que podía consultar los DLC pero no saber si estaban activos.
Su sesión `762490e3-172a-4655-9108-3c8dd02a239c` contiene el estado correcto en
`control_state` y `snapshot`, incluido `value = "No habilitado"` para
`aac_dlc_dlc_012`. La conversión de ControlSnapshot a Item conservaba el valor,
pero `Item.speech` lo leía solo para casillas, ajustes, elecciones y edición.
Las filas DLC tienen el rol `text`; por eso nombre y descripción se oían sin estado.

La corrección en `companion/protocol.py` incluye el valor observado también
cuando lo tiene un control de texto. Se anuncia antes de la descripción:
«Roads to Power. Habilitado…» o «North African Attire. No habilitado…».
No confundir `state.enabled` (consulta disponible) con `Dlc.IsEnabled`
(habilitación del contenido). Esta lista no distingue por sí sola archivos
instalados, posesión o licencia; no anunciar «no instalado» por un valor falso.

Las pruebas cubren ambos valores y conservan la lectura de textos sin valor.
La evidencia reproduce muestras de la sesión real con la voz preparada tras
corregir; no acredita que el jugador haya oído todavía 0.1.23.
[Evidencia del diagnóstico](evidencia/dlc-estado-0.1.23.json).

0.1.23 está instalada en el perfil habitual de OneDrive. Pasan 145 pruebas
Python y 21 de instalación aislada; verificados los 17 archivos instalados.
No se reinició el juego ni se emitió voz durante la reproducción de registros.
La siguiente apertura con la compañera cargará la corrección.

## Implementación conjunta 0.1.22 — Ironman y consulta DLC

`tools/semantic_gui.py` añade la acción `toggle` a la casilla Ironman de
Opciones y un solo receptor de Intro. Ejecuta el setter nativo con el booleano
contrario al estado observado; bloquea otra solicitud mientras está pendiente
de publicación. La lectura AAC5 posterior anuncia el estado real. La conmutación
no aplica reglas. `tools/setup_windows.py` cede Intro con `enabled` cuando ese
receptor está disponible. Antes de empezar se conserva la condición original;
un modal, modificadores o una ventana distinta deshabilitan el receptor.

`tools/dlc_accessibility.py` adapta la lista original ya abierta desde Opciones:
colección `DlcCollection.GetDlcs`, claves de `GetDlc` comparadas con el objeto
vivo, mapa por generación, preparación independiente del diagnóstico AACI1 y
publicación AAC5 de la fila enfocada. Se leen nombre, habilitado/no habilitado,
posición y descripción completa. La habilitación del contenido no deshabilita
el control de consulta. Las filas no ejecutan acciones de tienda al pulsar Intro.

Arriba/Abajo recorre cabecera, filas y Cerrar. Inicio/Fin va al primer/último DLC;
Re/Av Pág salta veinte y se detiene en los extremos. Cerrar conserva su callback
original e Intro/Escape solo actúan con ese control enfocado. Al reabrir se
reconstruye el mapa y se restaura el mismo DLC por clave; si desapareció se
anuncia la recuperación del primero. El motor invalida cambios de tamaño,
identidades desconocidas/ambiguas/duplicadas y reordenaciones durante la consulta.
Una lista incompleta nunca habilita navegación rápida ni publica una fila antigua.

Las pruebas nuevas contrastan los callbacks de la instalación protegida por
hash y ejercitan el generador/evaluador y el receptor real del protocolo:
preparación con diagnóstico pendiente, orden inverso, reapertura y reordenación,
lista parcial/vacía/desconocida/duplicada, cambio de tamaño, publicación de DLC
no habilitado, navegación, modal y modificadores, conmutación de Ironman y
cesión de Intro. Son pruebas técnicas; no acreditan pulsaciones físicas ni voz oída.

La sonda `tools/probe_dlc_ironman.py` prepara un perfil aislado, abre Nueva
partida, cierra la bienvenida mediante callback, alterna Ironman dos veces y
abre/cierra DLC dos veces. Solo usa acciones de esta preparación; no inicia
campaña. Sus callbacks no sustituyen la validación física de Intro, repetición
de teclas, foco de Windows y lector del jugador.

**Comprobaciones del 3 de octubre:** pasan 143 pruebas Python y 21 de instalación
aislada. La sesión final `f7be2c61-080b-42c9-9cce-f81362ba6552` observó Ironman
desactivado → activado → desactivado por AAC5. En ambas aperturas DLC se preparó
un mapa válido de 30 filas y se leyó `dlc_012`, última fila del orden vivo, con
nombre, estado «No habilitado» y descripción evaluada en generaciones 4 y 6.
No hay errores GUI en esa sesión; constan 12 avisos de catálogo de tienda al
arrancar, anteriores a las acciones de la sonda.

La primera sonda de lectura encontró que el `item` nativo solo admite un hijo.
Se corrigió insertando los productores dentro de `vbox_dlc_list_entry`, y una
prueba protege esa estructura. La sonda final verifica la corrección; no se
instaló la variante con el error. Los marcadores diagnósticos pueden agruparse:
la restauración de Ironman se acredita por sus tres estados AAC5, y la lectura
DLC por instantáneas de dos generaciones, además de los mapas válidos.
[Evidencia técnica y de instalación](evidencia/dlc-ironman-0.1.22.json).

0.1.22 está instalada en el perfil habitual de OneDrive; se releyeron y
verificaron los hashes de los 17 archivos del recibo. No se arrancó ese perfil
durante la sonda aislada. Arranque para la prueba del jugador:

```powershell
.\dev_start.bat -UserDir "C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III"
```

Para comprobar con lector: desde Opciones, enfocar Ironman, pulsar Intro y oír
el nuevo estado; repetir para restaurarlo. Enfocar DLC, abrir, recorrer las filas,
usar los saltos, llegar a Cerrar y volver; reabrir y comprobar el foco recuperado.
Mantener Intro y probar Alt+Tab y modificadores. Debe haber una única acción por
pulsación y ninguna activación de Empezar. La ficha DLC y sus enlaces, gestión
del launcher, Ironman dentro de Reglas e inicio de campaña siguen fuera de esta entrega.

## Continuación investigada: DLC e Ironman — 3 de octubre de 2026

Revisión del commit `8fe4486`, versión 0.1.21. Reglas ya permite lectura,
navegación, edición, Aplicar y reapertura confirmadas por el jugador dentro
del alcance documentado; categorías y preajustes siguen pendientes. Esta
investigación no implementa ni instala funciones nuevas.

### Evidencia y decisión

Se verificaron de nuevo versión y todos los hashes mediante
`build_mod.verify_game_contract`: coinciden con CK3 1.20.0.3. El contrato local
contiene 86 reglas y **30 candidatos DLC**. Los 29 DLC de las validaciones
anteriores son un resultado histórico, no el tamaño obligatorio de la lista
actual ni una prueba viva de los 30 candidatos.

Comprobación de esta revisión: `python -B -m unittest discover -s tests -q`,
133 pruebas aprobadas. No se repitieron las pruebas de instalación ni se abrió
una sesión del juego para esta investigación.

La mejor continuidad es ampliar el adaptador GUI existente: AAC5 ya representa
casillas, texto, valores y acciones; AACW1 conserva la pila de ventanas; AACI1
diagnostica las identidades. No hace falta otra arquitectura de extracción.
La preparación local por generación de `tools/rules_fast_inventory.py` evita
esperar al envío completo del diagnóstico y debe servir de patrón para DLC.
No copiar el antiguo temporizador GUI ni convertir el inventario pasivo actual
en autorización de acciones sin revalidación.

Fuentes originales contrastadas, relativas a la instalación de CK3:

| Fuente | Contrato observado |
|---|---|
| `game/gui/frontend_bookmarks.gui:919` | Dos variantes de la casilla Ironman; llaman a `SetIronmanEnabledStatus` con sí/no. El padre exige `Not(HasGameStartedForTheFirstTime)`. |
| `game/gui/game_rules.gui:355` | Ironman en Reglas llama primero a `SetIronmanEnabledStatus` y después a `JominiGameRules.SetIronman`, con el mismo booleano. La instancia de la cabecera se oculta en multijugador (línea 84). |
| `game/gui/frontend_bookmarks.gui:4382` | Lista completa `DlcCollection.GetDlcs`; el resumen de diez iconos no sustituye esta colección. |
| `game/gui/frontend_bookmarks.gui:4439` | Cada fila conserva `DlcItem`, añade `DlcItem.GetDlc`, lee nombre, descripción y `Dlc.IsEnabled`. Su botón es «Visitar la tienda», con `DlcItem.ShowInStore`. No contiene un interruptor DLC. |
| `game/gui/window_dlc_info.gui:149` | Ficha con descripción; características en 190, posesión según `Dlc.IsVerified` en 217, tienda mediante `DlcInfoGui.OpenStore` en 225 y cierre mediante `DlcInfoGui.Hide`. |
| `game/gui/game_rules.gui:306` | Estado y explicación de logros proceden de `CanGetAchievements` y su localización evaluada. No inferirlos del estado de Ironman. |

El volcado local `runtime/api-1.20.0.3-research/logs/data_types/data_types_uncategorized.txt`
declara `DlcItem.OpenDlcInfo` (58142), `DlcItem.ShowInStore` (58154),
`DlcInfoGui.GetDlc/Hide/OpenStore` y los lectores de `Dlc`. No se encontró uso de
`OpenDlcInfo` en las GUI revisadas: su existencia está investigada, su apertura
desde la fila está **pendiente de comprobación en el motor**. No equiparar
ShowInStore con apertura de ficha ni ejecutar tienda para averiguarlo.

### DLC: recorrido y trabajo necesario

1. Conservar la apertura de Lista de DLC desde Opciones. Preparar identidades
   desde la colección viva, comparando `DlcItem.GetDlc.Self` con `GetDlc(clave).Self`.
   El índice sirve para recorrer; la clave técnica identifica el DLC. Validar
   completitud, duplicados, desconocidos y generación antes de ofrecer acciones.
2. Arriba/Abajo recorre filas; Inicio/Fin y Re/Av Pág reutilizan las intenciones
   ya auditadas en Reglas. Anunciar nombre, posición, estado habilitado/no
   habilitado y descripción evaluada. Un DLC no habilitado sigue siendo legible:
   su estado de contenido no equivale a deshabilitar el control de navegación.
3. Separar nombre/estado, descripción y acciones cuando la longitud lo requiera,
   conservando todo el texto y su lectura por partes. El desplazamiento visual
   o la virtualización no puede omitir filas silenciosamente. No escanear toda
   la colección tras cada flecha ni esperar al End diagnóstico para leer.
4. Comprobar `DlcItem.OpenDlcInfo` en una sonda acotada: desde una fila conocida,
   observar `_show` de la ficha y comparar `DlcInfoGui.GetDlc.Self` con el DLC
   solicitado. Solo tras esa prueba ofrecer Intro como «Abrir detalles».
   Si falla, mantener lectura de la descripción original en la lista y registrar
   el bloqueo concreto; no sustituir esa acción por tienda.
5. Completar la ficha existente: hoy solo publica nombre/descripción y Cerrar;
   faltan características y estado de posesión. Mantener posesión y habilitación
   como datos distintos. La navegación debe alcanzar también «Visitar la tienda»
   como acción explícita y separada, preservando el callback original. Su salida
   a otra superficie y el retorno necesitan comprobación propia con teclado.
6. Al cerrar detalles, reconstruir la generación y recuperar el mismo DLC por
   clave; al cerrar la lista, recuperar Opciones/DLC. Una pulsación cierra un
   único nivel. Repetir apertura/cierre y comprobar fila desaparecida o reordenada.

Propuesta de módulos: `tools/dlc_accessibility.py` y un inventario local DLC
con variables propias, integrado en `build_mod.py`; ampliar contratos AAC5,
`semantic_gui.py` y pruebas de ventanas. Extraer un núcleo común del inventario
solo donde pueda conservarse la regresión de Reglas. El observador actual DLC
de `identity_gui.py` sirve como diagnóstico, pero sigue serializando preparación
y envío; no trasladar esa demora al recorrido accesible.

**Activar/desactivar DLC es otro alcance:** no hay esa acción en las filas
originales examinadas ni se ha demostrado un setter en los tipos DLC revisados.
No modificar `dlc_load.json` para simular un control del juego. Si se requiere
gestionar la carga de DLC, investigar por separado el launcher y sus requisitos
de reinicio, conservando la configuración del jugador.

### Ironman: recorrido y trabajo necesario

Primero completar la casilla ya anunciada en Opciones: Intro solicita el cambio
nativo, vuelve a leer `IsIronmanEnabled` y anuncia el resultado observado. Usar
el contrato AAC5 `checkbox` con acción `toggle`; no anunciar éxito al invocar el
callback ni aplicar reglas incidentalmente. Conservar el valor anterior y la
correlación de la solicitud para diagnosticar cambio o ausencia de cambio.

Hay que modificar también `tools/setup_windows.py`: su cesión actual de Intro
solo reconoce Reglas y DLC. Añadir Ironman únicamente cuando su receptor pueda
actuar; gobernar al bloqueador y al destinatario con `enabled` y atajos fijos.
Capturar un único valor objetivo antes de ejecutar callbacks y bloquear nuevas
solicitudes hasta observar el resultado. Probar pulsación mantenida y variantes
opuestas: cambiar de sí a no no debe habilitar una segunda acción en la misma
pulsación. Si el motor repite, resolver el rearme con evidencia de liberación,
sin inventar un temporizador GUI de seguridad.

En una segunda parte, exponer también los controles originales de Ironman de
Reglas. Conservar **ambos callbacks y su orden**, además de las condiciones de
la instancia y sus padres. No reutilizar sin más la conmutación de Nueva partida:
esa pantalla solo llama al setter global. No añadir `ApplySettings` a Ironman
por analogía con la dificultad; verificar la semántica de Aplicar y Cerrar en
la pantalla real. Leer la explicación localizada original de Ironman y presentar
logros por separado mediante el estado observado y su tooltip evaluado.

Comprobar consistencia al cambiar Ironman en Opciones, abrir Reglas, cerrar y
volver a leer; repetir cambiándolo en Reglas y usando Aplicar. La misma sesión
no acredita persistencia al reiniciar ni el recorrido de guardado Ironman.
Empezar sigue protegido. El transporte experimental usa depuración y comandos
de consola: esta revisión no certifica logros ni una campaña Ironman jugable.

### Orden y aceptación

Alcance conjunto indicado por el jugador: conmutación de Ironman en Opciones y
lista de consulta DLC en la misma entrega. La ficha interna DLC y los controles
de Ironman dentro de Reglas son ampliaciones independientes; no son requisitos
para consultar la lista original. Cada recorrido conserva su evidencia propia.

### Concreción de escritura del alcance conjunto

**Ironman:** `SemanticControl('bookmarks', 'ironman', ...)` ya publica la casilla
y sus cambios sin mover el foco; `test_generated_publisher_observes_state_change_without_navigation`
cubre ese comportamiento. Añadir `actions=('toggle',)` y un receptor de Intro
que elija el booleano contrario al estado vivo y llame una vez a
`SetIronmanEnabledStatus`. Es una propuesta de receptor, todavía sin ejecutar.
El setter global es el callback de las dos variantes originales de Nueva partida;
no necesita `JominiGameRules.SetIronman` en esta superficie. Un solo receptor
evita que las variantes sí/no compitan por Intro después del cambio.

Su condición debe reunir Opciones/Ironman enfocado, Nueva partida efectiva,
ausencia de modificadores, disponibilidad nativa y ausencia de solicitud pendiente.
`setup_windows.adapt_bookmarks` debe ceder Intro con esa misma condición;
no basta añadir el callback a `semantic_gui.py`. Publicar el estado posterior
mediante el productor existente, sin invertir el estado en la compañera.
Añadir pruebas del callback, cesión del bloqueador y modal, además de la prueba
existente de lectura. La repetición física sigue necesitando comprobación viva.

**Apertura de consulta DLC:** ya está escrita y confirmada en el alcance anterior.
El botón original `button_show_dlc_list` (línea 4411 de `frontend_bookmarks.gui`)
ejecuta `GetVariableSystem.Toggle('show_dlc_list')`, exactamente como el control
semántico Opciones/DLC. La instancia del overlay (línea 2502) recibe
`GameSetup.GetDlcCollection`; su visibilidad depende de la existencia de esa
variable (línea 4327). No hay que crear otra ventana ni usar `OpenDlcInfo` para
abrir esta lista. El recorrido disponible es Opciones → DLC → Intro.

El trabajo nuevo va **dentro de esa ventana**: sustituir el aviso de cobertura
pendiente por cabecera, filas consultables y Cerrar. Publicar desde cada fila
`DlcItem.GetDlc.GetName`, `DlcItem.GetDlc.IsEnabled` y `DlcItem.GetDlc.GetDesc`,
con clave validada, posición y tamaño vivo. Mantener la habilitación del contenido
en el valor leído, no en el `enabled` del control. Reutilizar Arriba/Abajo,
Inicio/Fin y saltos de página; conservar Cerrar y retorno a Opciones/DLC.
La lectura de la descripción original no depende de abrir una ficha separada.
Intro sobre una fila de consulta no debe ejecutar `ShowInStore` implícitamente.

Pruebas de implementación: contratos extraídos de la GUI real, callbacks y
condiciones conservados, una acción por pulsación, fondo bloqueado, estados
dinámicos, inventario vacío/parcial/desconocido, filas reordenadas, generación y
sesión nuevas, callbacks tardíos, pérdida de primer plano y mensajes atrasados.
La preparación debe funcionar mientras el diagnóstico aún ocupa el buzón.

Aceptación con teclado y lector: alternar Ironman y oír el estado nuevo; recorrer
la lista DLC más allá de diez filas, oír habilitación y descripción, abrir/cerrar
detalles si la sonda los valida y recuperar el mismo DLC; repetir ambas aperturas
sin estado antiguo. Correlacionar tecla, receptor, transición, objeto y salida.
La inspección de fuentes y las pruebas aisladas no sustituyen estos recorridos.

## Base histórica 0.1.16 — 3 de octubre de 2026

Base revisada: commit `cc64223`, 0.1.16 experimental. La navegación, selección
nativa y descripciones de fechas, escenarios y personajes destacados ya están
implementadas, con recorridos confirmados en 0.1.8, 0.1.10 y 0.1.13. La base de
controles y ventanas añadió Opciones, lectura de Ironman y apertura/cierre de
Reglas y DLC con recuperación del foco. Los inventarios vivos validaron 81 reglas
y 29 DLC. No entregan todavía navegación ni edición de esas filas.

La [matriz del README](../README.md) es el resumen vigente. Los apartados
históricos de este documento conservan contratos y diagnósticos de su fecha;
no reiniciar la investigación de selección, cierre por Intro o pila de ventanas.

## Continuación propuesta: Reglas, editar, aplicar y reabrir

Estado de esta sección: **diseño histórico, implementado desde 0.1.17**;
véanse arriba la confirmación del jugador y la corrección 0.1.21.
Responde a la petición del 3 de octubre: editar una regla, guardar el cambio y
reabrir para comprobarlo. En la GUI nativa esta operación se llama **Aplicar**.
Guardar un preajuste con nombre o una partida son recorridos distintos.
La primera comprobación cubre reapertura en la misma sesión de Nueva partida;
no demuestra persistencia al reiniciar CK3 ni en una campaña guardada.

### Recorrido de teclado y lector

1. Desde Opciones, enfocar Reglas y pulsar Intro. Observar la apertura real y
   publicar la ventana antes de su contenido. Anunciar carga, disponibilidad y
   límites de cobertura; un inventario incompleto nunca equivale a lista vacía.
2. Recorrer las reglas visibles por identidad técnica. Cada anuncio incluye
   nombre, valor actual, descripción evaluada y aviso de bloqueo de logros cuando
   lo muestra el juego. El foco no cambia el ajuste.
3. Propuesta de teclado local al modal: Arriba/Abajo recorre reglas y acciones
   finales; Izquierda/Derecha solicita el ajuste anterior/siguiente solo cuando
   la regla enfocada permite esa acción. Intro sobre Aplicar guarda los ajustes
   según la acción nativa. Auditar antes los atajos y plantillas de esta ventana;
   este reparto aún no está entregado. No reutilizar Tab sin resolver su uso nativo.
4. Después de cada ajuste, esperar un estado nuevo del motor y anunciarlo. Si no
   cambia, indicarlo sin predecir el siguiente valor. No interpretar una llamada
   al callback como confirmación de un cambio.
5. Al activar Aplicar, ejecutar la secuencia nativa `ApplySettings` y `Hide`, con
   las condiciones originales. Observar cierre y recuperación de Opciones. Decir
   que se cerró tras solicitar aplicar; reservar la confirmación del valor para
   su observación posterior. Mantener Cerrar (`Hide`) como acción distinta y no
   llamarlo Cancelar ni prometer que revierte hasta comprobar su semántica.
6. El jugador reabre Reglas con Intro. Construir una generación nueva, resolver
   otra vez la regla y leer su ajuste actual desde CK3. Restaurar el foco por
   identidad cuando siga visible; si desapareció o está filtrada, anunciarlo.
   Comparar con el valor observado después de editar. Anunciar coincidencia o
   discrepancia sin reintentar ni volver a aplicar automáticamente.

### Escritura del adaptador

- Añadir un módulo de adaptación de reglas, por ejemplo `tools/rules_accessibility.py`,
  integrado desde `tools/build_mod.py`. Reutilizar `setup_identities.py`, el emisor
  serializado, la navegación de colecciones y la pila existentes. No habilitar
  acciones simplemente porque AACI1 haya validado un inventario.
- Publicar cada fila desde `JominiGameRules.GetVisibleSettings`, conservando su
  contexto `GuiGameRule`. Las fuentes locales son `GameRule.GetName`,
  `GuiGameRule.GetSetting`, `GameRuleSetting.GetName/GetDescription` y el indicador
  `HasFlag('blocks_achievements')`. Leer solo los datos que la GUI original muestra.
- Reutilizar el contrato de control ajustable AAC5 para el elemento enfocado;
  mantener por separado inventario, cursor y estados dinámicos. Ampliar los
  contratos del manifiesto y del receptor donde falten capacidades, sin utilizar
  texto traducido o posición de fila como identidad. La identidad del ajuste
  seleccionado necesita verificarse en las definiciones y contratos exportados:
  la validación de 81 reglas no acredita por sí sola identidades de sus ajustes.
- Generar receptores en el contexto original que ejecuten `GuiGameRule.Prev/Next`
  y conserven todos los callbacks y condiciones de cada control. Antes de actuar,
  revalidar sesión, generación, regla enfocada, ventana efectiva y disponibilidad.
  Tras el callback, invalidar referencias que puedan haber cambiado y volver a
  observar. Conservar visibilidad de edición `IsHost` y
  `Not(HasGameStartedForTheFirstTime)` donde la GUI las exige.
- Mantener atajos fijos y resolver competencia mediante `enabled`, incluyendo
  fondo, bloqueadores y receptores de destino. Una pulsación debe producir una
  única acción; la vuelta al padre no puede activar otro control por la misma tecla.
- Guardar para la comprobación únicamente identidad y valores observados antes y
  después, más sesión y correlación del intento. Al reabrir, no reutilizar la
  instantánea antigua como resultado; exigir nueva generación y observación viva.
  Invalidar la comprobación al cambiar de sesión o contexto incompatible.
- No hacer un escaneo completo por cada flecha o ajuste. El inventario de 0.1.16
  tardó unos 12 segundos: medir carga y actualización, conservar navegación durante
  carga con orden definido y evitar anunciar datos caducados como actuales.
- Categorías, restablecer valores y preajustes deben tener sus propios controles,
  estados y acciones originales. La primera entrega acotada debe declarar lo que
  falta, sin presentarse como accesibilidad completa de Reglas. El índice de
  categoría `CVector2i` solo invalida contexto actualmente; no es su identidad.

### Comprobación y aceptación

Pruebas técnicas: contratos reales de las filas y acciones; texto/valor dinámico;
regla deshabilitada; colección vacía, parcial y desconocida; foco tras reordenar;
mensajes atrasados; cambio de categoría y de sesión; aplicación y reapertura sin
reutilizar caché. Verificar tanto coincidencia como discrepancia del valor nuevo.
Una prueba que solo invoque callbacks no demuestra despacho físico del teclado.

Prueba viva con teclado y lector, en un perfil de prueba: registrar versión,
hashes y sesión; abrir Reglas, elegir una regla visible y editable y anotar su
valor A; ajustarla y observar B; enfocar Aplicar y activarlo una sola vez; observar
cierre y retorno a Opciones; reabrir y localizar la misma identidad en una nueva
generación; leer B desde el motor. Repetir el recorrido y comprobar pérdida de
primer plano, modificadores, tecla mantenida y ausencia de activación del fondo.
Cuando el ajuste permita volver a A, restaurarlo por la misma vía y verificarlo.
El jugador elige los cambios; el adaptador no decide ni automatiza la prueba.

La evidencia debe correlacionar pulsación, receptor ejecutado, valor observado,
Aplicar, transición de cierre, reapertura y valor nuevo. Una emisión Tolk aceptada
no sustituye la confirmación del jugador de que oyó nombre, valor y resultado.
Si solo se demuestra B después de reabrir, informar ese hecho; no extrapolar a
persistencia en disco, preajustes, otras versiones, mods, Ironman o multijugador.

## Investigación histórica y contratos de referencia

**Actualización posterior: 0.1.8 instalada.** Lectura de grupos, escenarios y personajes con navegación sin recarga por flecha y aceptación durante la carga. [Corrección y evidencia](navegacion-colecciones-0.1.8.md). La selección y apertura de fichas siguen pendientes; los estados anteriores se conservan como historial.

**Estado actualizado el 2026-09-29: 0.1.4 experimental instalada.** La entrada nativa de 0.1.2 está implementada y la llegada a Nueva partida se observó. La bienvenida recibió lectura básica, cierre y retorno en 0.1.3, pero el cierre físico por Intro/Escape falló; 0.1.4 añadió diagnóstico y ya registró esos intentos. Véanse [incidencia actual](tutorial-bienvenida.md) y [estado y herramientas](estado-y-herramientas-2026-09-29.md). La selección completa de escenarios/personajes sigue pendiente. El análisis inicial y la sonda siguientes se conservan como antecedentes.

Investigación inicial del 2026-09-23. Base de aquella revisión: commit `8024c9811c414d3c230a94686e3869acba0eefae`, CK3 **1.19.0.6 (Scribe)**. Su alcance fue investigar la ampliación y preparar una sonda aislada; las implementaciones e instalaciones posteriores se distinguen al final y en el documento del tutorial.

## Decisión

Continuar con el adaptador de GUI y la compañera existentes. El siguiente paso es conectar **Nueva partida → ventana efectiva → dato evaluado → volver a Nueva partida**, antes de implementar todas sus listas. No hay evidencia nueva que justifique sustituir esta vía por una DLL nativa.

La pantalla principal es `game/gui/frontend_bookmarks.gui`. No es otro menú de once botones: contiene grupos de fechas, escenarios, personajes, información narrativa y ventanas superpuestas. «Cualquier gobernante» conduce a otro recorrido que incluye mapa, lobby y diseñador; no debe presentarse como resuelto por adaptar los personajes destacados.

## Qué ya funciona y no debe investigarse otra vez

La evidencia más reciente prevalece sobre las propuestas iniciales de `evaluacion-accesibilidad-sin-ocr.md` y `primera-version-menu.md`:

- El jugador confirmó las once opciones, sus estados y el anuncio inicial por Tolk/NVDA. Véanse [corrección del recorrido](correccion-recorrido-menu.md) y [validación](evidencia/validacion-jugador-menu-2026-09-23.json).
- `tools/build_mod.py` inserta productores dentro de los controles originales; el motor evalúa sus expresiones de etiqueta, disponibilidad y tooltip. No hace falta reconstruir esa fuente mediante UIA, imágenes o traducciones externas.
- Las mutaciones de navegación y emisión usan **`on_finish` con duración explícita**. La variante anterior con `on_start` saltaba opciones y producía colisiones de consola. Conservar la revalidación del foco al terminar la animación y el emisor exclusivo.
- El transporte probado es un mensaje propio mediante `help help`, marcador de fin y relleno de 8 KiB. `effect debug_log` falló sin estado de partida; `AccessLogViewer.FlushLog` no está validado; `version` altera el portapapeles. No repetir esas rutas.
- Conservar `aac-manifest.json`: `manifest.json` colisionó con otro formato del motor. Los atajos nuevos no se registraron en la prueba anterior; reutilizar nombres nativos por contexto.
- Conservar la precarga de `nvdaControllerClient64.dll` y el ciclo de Tolk en un solo hilo. La compañera únicamente recibe datos; las acciones deben seguir dentro del juego.
- **En el commit base 9d46332, Intro/Alt+C estaban bloqueados.** El árbol de trabajo posterior añade Intro para Nueva partida y alcanza su destino, aunque el despacho físico es irregular. El cierre de la bienvenida continúa fallando. No confundir esa base histórica con la versión instalada.

## Contratos encontrados en la instalación

Referencias a la versión examinada; son contratos declarados en los archivos, no cobertura funcional confirmada. Las líneas de esta tabla pertenecen a `game/gui/frontend_bookmarks.gui`, salvo indicación contraria.

| Parte | Fuente de datos/estado | Acción y condiciones que se deben conservar |
|---|---|---|
| Entrada | `frontend_main.gui:778`, `new_game_button` | `FrontEndMainView.OnNewGame` en línea 782. El cursor actual debe suspenderse al cambiar de superficie. |
| Fechas/grupos | `GameSetup.AccessBookmarkGroups`, línea 582; `BookmarkGroup.GetName` en la plantilla | `SelectBookmarkGroup(BookmarkGroup.Self)`, línea 2865; conservar todos los callbacks de animación y limpieza del panel. `IsBookmarkGroupSelected` proporciona selección. |
| Escenarios de un grupo | `GetBookmarksInGroup(GetSelectedBookmarkGroup)`, línea 708 | Las filas originales aplican `Bookmark.HasRequiredDLC`, línea 712. `bookmark_button`, línea 3208, llama a `SetSelectedBookmark(Bookmark.Self)` después de varias animaciones. No incluir como opciones disponibles entradas que la GUI excluye. |
| Escenarios sin grupo | `HasUngroupedBookmarks` / `GetUngroupedBookmarks`, líneas 595–597 | Ruta distinta: `widget_ungrouped_bookmark_button`, línea 2486; selecciona y limpia el grupo. No omitir esta rama por no aparecer en un perfil concreto. |
| Personajes destacados | `GetSelectedBookmarkCharacters`, línea 193; `BookmarkCharacter.ShouldDisplay`, línea 216 | `bookmark_character_selection_button`, líneas 238–241: animación, `SetSelectedCharacter(BookmarkCharacter.Self)` y apertura de información, en ese orden. Foco accesible y personaje seleccionado son estados distintos. |
| Escenario actual | `GetBookmarkName`, `GetSelectedDate.GetStringLong`, `GetBookmarkDescription`, líneas 1519, 1529 y 1558; segunda rama en 2367–2428 | Leer también recomendación y descripción. Seleccionar otro grupo o escenario invalida las filas anteriores. |
| Ficha del personaje | Contexto `GetSelectedCharacter`, línea 1589; nombre/edad, gobierno, dinastía/casa, cultura, fe, dificultad, biografía y relacionados, líneas 1679–2012 | Usar las expresiones/localizaciones ya evaluadas en sus contextos. `StartAsExistingRuler` distingue las fichas de creación. Los personajes relacionados son otra colección; no suponer que son siempre opciones de inicio. |
| Empezar | `start_button`, líneas 2023–2032; `CanStart` y `PlayTooltip` | `StartGame` y cuatro animaciones; una de ellas llama después a `OnStart`, líneas 70–73. No sustituir la secuencia por una llamada aislada a `OnStart`. Intro y Alt+C están asignados aquí y deben dejar de activar este botón cuando el foco anuncie otra opción. |
| Cualquier gobernante | `pick_any_character_button`, líneas 1008–1020; `IsCurrentBookmarkPlayable` y `CustomPlayTooltip` | Tres animaciones; la correspondiente llama a `OnCustomStart`, líneas 76–79. **Tab ya tiene esta función** (`any_ruler`), no asignarlo a secciones sin resolver el conflicto. |
| Volver | `back_button`, líneas 871–874 | `GameSetup.OnBack`, Escape; solo disponible antes de `HasGameStarted`. Conservar un solo cierre por pulsación. |
| Tutorial | `ShouldShowTutorialPrompt`, línea 2444; contenido desde 4040 | El overlay captura entrada. `OnSkipTutorial` pertenece a su fondo/cierre; `GetTutorialCharacters`, `HasRequiredDLC` y `OnPlayTutorial(BookmarkCharacter.Self)` definen las opciones. No operar el fondo mientras está abierto. |
| Reglas/dificultad/Ironman/logros | `OpenGameRules`, línea 897; componentes de `game_rules.gui` | La dificultad abreviada aplica `GuiGameRule.Prev/Next` y `ApplySettings`; Ironman conserva sus callbacks propios. Leer el estado real de logros sin prometer compatibilidad. |
| DLC | Resumen `DataModelFirst(...,10)`, línea 989; overlay desde 4279 | El resumen no es la colección completa. El overlay usa `DlcCollection.GetDlcs`; distingue activado/desactivado y permite consultar descripción. Los enlaces a tienda no se activan durante una investigación de lectura. |

Los grupos definidos en `game/common/bookmarks/groups/00_bookmark_groups.txt` son 867, 1066 y 1178. Eso no acredita cuáles están disponibles en cada sesión. Orden y disponibilidad deben proceder de las colecciones vivas, incluidas sus condiciones de DLC.

### Pantallas conectadas

- `game_rules.gui`: `JominiGameRules.GetCategories`, `GetVisibleSettings`, `GuiGameRule.GetRule/GetSetting`, `Prev/Next` y descripciones. Cerrar (`Hide`) y aplicar (`ApplySettings` seguido de `Hide`) son rutas distintas. El archivo asigna Escape a varios controles: medir la precedencia antes de añadir un manejador global.
- `multiplayer_lobby.gui` deriva de `JominiMultiplayerLobby`; su nombre no permite descartarlo de la investigación del inicio individual. La plantilla base está en `jomini/gui/multiplayer_types.gui`; contiene `LobbyView.GoBack`, `Start`, `CanStart` y `StartToolTip`. La transición individual debe observarse antes de declarar esta ruta cubierta.
- El lobby contiene selección de personaje, pestaña de personajes sin tierras condicionada por DLC, filtros/listas y mapa. `CharacterSelectionList.IsBuildingList` distingue carga de lista vacía. `window_lobby_helper.gui` es una ventana oculta auxiliar, no la lista visible por sí sola.
- `window_ruler_designer.gui` y sus ventanas de guardar/cargar son trabajo adicional. No confundir `BookmarkCharacter` con un personaje de campaña (`Character`): el primero también representa entradas para crear un gobernante.

## Cambios necesarios en el adaptador

### 1. Activación y ventana efectiva

Primero habilitar únicamente la acción del control anunciado, con revalidación de foco, generación, visibilidad, disponibilidad y modal. El volcado existente de `PdxGuiWidget` permite padres/hijos, índice de colección y animaciones, pero **no expone un método genérico de click ni GetText/IsEnabled**. No inventar `Invoke` o `TriggerClick`.

La vía a probar es generar un manejador de teclado en el contexto del control original que reutilice su secuencia completa de callbacks y sus condiciones. Restringir ese manejador al foco accesible sin deshabilitar los otros controles originales para el ratón. No llamar al motor desde Python. Una sonda que ejecuta el callback mediante una animación no acredita todavía el despacho físico de Intro ni sus reglas de repetición.

Gestionar una pila de ventanas: `main` → `bookmarks` → tutorial/reglas/DLC. Al volver, reconstruir y revalidar el destino y restaurar `new` en el menú inicial. El `aac_active` global actual no basta para arbitrar varias ventanas. El transporte debe tener un único propietario efectivo; copiar el emisor actual en cada ventana sin arbitraje volvería a permitir colisiones.

### 2. Identidades y colecciones

El orden fijo `ORDER` de once opciones no representa estas listas. Recorrer las instancias de los datamodels originales, conservar las condiciones heredadas y comprobar desplazamiento, desaparición y reconstrucción. No asumir que `GetDataModelSize` es el número de filas visibles después de los filtros.

El volcado existente no ofrece `GetKey/GetID` en `Bookmark`, `BookmarkGroup` o `BookmarkCharacter`. Sí declara `GetBookmark(key)`, `GetBookmarkGroup(key)` y `ObjectsEqual`: una **hipótesis verificable** para grupos y escenarios es generar las claves desde las definiciones y cotejarlas con el objeto vivo en la fila. Estas claves solo identificarían; el contenido y el orden seguirían saliendo de la GUI. La evaluación de esa comparación en el contexto real sigue pendiente.

No hay un getter equivalente de `BookmarkCharacter` identificado. `history_id` está en las definiciones, pero no se ha demostrado cómo recuperarlo de la instancia y no representa todos los tipos de creación. `GetBookmarkPortrait` devuelve `BookmarkPortrait`, otro tipo. `DatabaseObject.GetKey` tampoco prueba una conversión desde `BookmarkCharacter`.

Una revisión estática posterior encontró una identidad candidata para las fichas base: clave del escenario más clave de título, cotejando `BookmarkCharacter.GetLandedTitleTemplate` con el getter global `GetLandedTitpleTemplate(key)`. Las 97 fichas visibles de la instalación tienen un título único dentro de su escenario; las únicas colisiones pertenecen a trece entradas de prueba con `display = no`. Falta comprobar la expresión en filas vivas y el cambio de generación al seleccionar otro escenario. Véase [identidad y navegación de colecciones](investigacion-identidad-colecciones-2026-09-29.md).

**El bloqueo queda acotado, no cerrado.** No resolverlo usando nombre traducido, coordenadas o posición de lista como identidad. Si la comparación propuesta falla o es ambigua en una fila visible, delimitar esa capacidad antes de investigar un adaptador nativo.

### 3. Mensajes y lectura extensa

En el protocolo AAC1 del commit base, `companion/protocol.py` rechazaba toda ventana distinta de `main`, validaba identidades del manifiesto y fijaba `role='button'` y valor vacío. Desde 0.1.3, AAC2 admite los elementos registrados de `tutorial` y `bookmarks`, roles de texto/botón, nombre y descripción separados y párrafos. AAC1 sigue sirviendo al menú. Esa ampliación no resuelve todavía colecciones, enlaces ni iconos generales.

Para ampliar las colecciones, partir de AAC2 y añadir generación de colección, selección, valor, completitud y procedencia según el contrato. La fragmentación UTF-8, párrafos y barras verticales ya tienen pruebas; seguir validando el encuadre y lo no representable. No borrar expresiones pendientes ni símbolos significativos para que pase el parser.

`Focus.accept` comprueba generación/revisión, rechaza cambios de ventana caducados y conserva un historial independiente. `main.py` sigue hablando solo el último elemento de cada bloque recibido: sirve para reemplazar anuncios de navegación, **no para almacenar una colección ni recomponer una biografía**. Separar actualizaciones del modelo, evento de foco y partes de lectura; ampliar selección/valor y colecciones sin perder ese historial.

### 4. Teclado propuesto

Mantener Arriba/Abajo para recorrer elementos. Probar Izquierda/Derecha para secciones cuando no haya edición o ajuste activo; enfocar no debe elegir automáticamente un escenario o gobernante. Intro confirma el elemento anunciado; Escape vuelve un nivel. La asignación definitiva requiere prueba con NVDA, controles de ajuste, modificadores y pulsación mantenida.

Además de Tab e Intro, las plantillas `TabShortcut` y `SubTabShortcut` (`shared/buttons.gui:1515,1520`) ya usan Ctrl+número y Alt+número para fechas y escenarios. Respetar esos atajos y la liberación de entrada al perder primer plano.

## Primer experimento y criterios de avance

La sonda `tools/probe_new_game.py` genera un perfil y payload nuevos dentro del proyecto, verifica los hashes y usa las correcciones del generador del menú. Añade una animación bajo `new_game_button` que ejecuta sus callbacks, y otra bajo `frontend_bookmarks` que emite una única lectura de escenario, fecha, tamaños de colecciones y estados. No llama a `StartGame`, `OnStart`, `OnCustomStart` ni `OnPlayTutorial`. No instala en el perfil habitual ni inicia la compañera de voz.

**Resultado de esta ejecución: transición no comprobada.** La sesión `f72d3928-f216-401d-af6e-619a028ec672` produjo la instantánea inicial de Continuar, pero ningún marcador `AAC_RESEARCH1`. Se inició con `WindowStyle Hidden`; no se observó visualmente su ventana. No se aisló el punto de fallo entre visibilidad/temporización del callback, apertura y publicación. `error.log` estaba vacío, lo que no demuestra éxito ni excluye datos pendientes en el búfer. Se detuvo únicamente el proceso de prueba tras verificar su `-userdir` y se conservaron los archivos.

No repetir el arranque sin instrumentación adicional: la siguiente sonda debe distinguir **callback alcanzado**, **ventana mostrada** y **dato publicado**, serializando los marcadores para no reintroducir colisiones. El resultado actual no refuta que `GameSetup` funcione en su ventana; tampoco lo acredita en el nuevo puente.

Estado de aquella entrega de investigación: **investigado** el contrato estático; **implementada** solo la sonda; **comprobadas técnicamente** 15 pruebas y la recepción inicial del menú. Los avances posteriores de 0.1.2–0.1.4 figuran al inicio; no repetir esta sonda como si siguiera pendiente demostrar toda lectura de Nueva partida.

El recorrido siguiente para la implementación debe demostrar:

1. Intro sobre Nueva partida abre la ventana correcta y produce un solo cambio. Los demás destinos de Intro siguen protegidos.
2. Si aparece el tutorial, el foco y la lectura pertenecen al modal. Cerrarlo devuelve el foco al contexto apropiado.
3. Leer escenario/fecha; recorrer grupos y escenarios reales; cambiar una selección y observar nuevos datos sin anuncios antiguos.
4. Volver al menú y recuperar Nueva partida. Repetir al menos tres veces, incluido Alt+Tab y Escape mantenido.
5. Resolver identidad de personajes, leer una ficha y su biografía; conservar `CanStart` y el tooltip antes de habilitar Empezar. Verificar también entradas de creación y filtros de DLC.

Reglas, DLC, mapa y diseñador deben constar como coberturas separadas. Una lista de personajes destacados no equivale a Nueva partida completa.

## Reproducción de la sonda

Con CK3 cerrado, generar sin instalar:

```powershell
python -B tools/probe_new_game.py
```

El resultado proporciona `session`, `profile` y `payload`. Arrancar el ejecutable local con `-debug_mode`, `-gdpr-compliant` y `-userdir` apuntando **exactamente** a ese perfil. No usar `dev_start.bat`: ese lanzador corresponde al perfil habitual y no a esta sonda.

Buscar en `logs/debug.log` el mensaje propio `AAC_RESEARCH1|<session>|bookmarks|...|AAC_RESEARCH_END|`, sin esperar al salto de línea posterior al relleno. Leer el archivo con acceso compartido mientras el juego está abierto. Guardar PID y línea de comando; cerrar únicamente ese proceso tras la prueba y conservar los logs. No reutilizar una sesión ni recargar el payload en caliente.

Comprobación de código ejecutada: `python -B -m unittest discover -s tests -v` — **15 pruebas aprobadas**. Incluye dos comprobaciones de la sonda contra la instalación: conservación de callbacks y alcance de las acciones automáticas; rechazo de un archivo de otra versión antes de generar contenido.

El resultado vivo y sus límites se registran en [la evidencia de esta investigación](evidencia/nueva-partida-2026-09-23.json). Las comprobaciones de código no acreditan lectura por NVDA, teclado físico, retorno ni inicio de campaña.

## Diagnóstico posterior: Intro no abre Nueva partida

El jugador confirmó que pulsa Intro después de escuchar Nueva partida. En la sesión real `ec2639ed-eeac-45ee-853a-cfd41edb8953` hubo 18 instantáneas, cinco de Nueva partida habilitada, 17 salidas Tolk aceptadas, ningún rechazo y ningún error de protocolo. El mod instalado seguía siendo `0.1.1-experimental`; `aac_block_confirm` asigna `confirm` y `confirm_2` a `[NOP]`. Eso explica que Intro no envíe `FrontEndMainView.OnNewGame`. No es evidencia de que la carga de Nueva partida se haya atascado. La activación continúa pendiente y este diagnóstico no la implementa.

`debug.log` comenzaba a las 07:42:35 del propio arranque y ocupaba 479175 bytes; `reader.jsonl` tenía 12242 bytes. El registro del motor incluye relleno de 8 KiB por anuncio para vaciar el búfer: conservarlo hasta validar otro transporte y usar el registro compacto para las revisiones. `error.log` también contiene referencias a reglas guardadas de otros mods; no se ha demostrado que causen el comportamiento de Intro ni se modificaron esas preferencias.

Se añadió reinicio explícito de los logs en el lanzador y una carpeta fija `aac-dev-logs/current/`, con seis pruebas de archivos aprobadas. Se aplica al próximo arranque con `dev_start.bat`; los logs usados para este diagnóstico no se vaciaron durante su revisión. Véanse [gestión de registros](instalacion-desarrollo.md#registros-por-arranque) y [evidencia](evidencia/diagnostico-intro-2026-09-23.json).
## Implementación 0.1.2: Intro desde Nueva partida

Petición posterior del jugador: implementar el avance con Intro desde la opción Nueva partida. Se añadió un atajo condicional **al botón original** `new_game_button`, sin duplicar ni sustituir `FrontEndMainView.OnNewGame`. Con `aac_active` y foco `new`, el atajo resuelve a `confirm`; en otro caso resuelve a `tab_14`, que está definido sin tecla en la versión verificada. El atajo original `menu_1`, visibilidad y disponibilidad del botón permanecen. El bloqueador de Intro cubre las demás opciones y Alt+C continúa bloqueado.

El payload incluye ahora `frontend_bookmarks.gui`: se retiran únicamente `confirm` y `confirm_2` de `start_button` y se consumen con un control inerte en esa pantalla. Se conservan las acciones de ratón y Escape. Esto evita encadenar Intro con Empezar en el alcance entregado; el comportamiento físico con una tecla mantenida sigue pendiente de comprobación. No se añade navegación de personajes, selección automática ni inicio de campaña.

`tools/new_game.py` separa este contrato del generador. El hash de la GUI destino se verifica junto con los contratos anteriores. El instalador acepta exclusivamente el inventario conocido anterior o el nuevo, verifica los hashes de los archivos que pertenecen a cada uno y se niega a ocupar un archivo nuevo ajeno. La desinstalación usa el inventario efectivamente instalado.

**Estado:** implementado y desplegado en el perfil habitual, versión `0.1.2-experimental`. Comprobadas 19 pruebas de código y 10 de instalación, incluidas migración, conservación de acciones y ausencia de atajos de inicio en el destino. Computer Use no logró inicializarse (`js execution timed out; kernel reset`); no se atribuye al cambio una prueba física de Intro, apertura real, retorno o audición en Nueva partida.

Prueba del jugador desde `dev_start.bat`: oír Continuar, pulsar Abajo hasta Nueva partida y pulsar Intro una vez. Se espera la pantalla nativa de selección o su diálogo de tutorial, sin iniciar una campaña. Probar Intro en otra opción del menú debe seguir sin activarla. En el destino, Intro no debe ejecutar Empezar. La lectura accesible de esa pantalla continúa pendiente, por lo que la ausencia de un anuncio nuevo no acredita por sí sola fallo de apertura. Conservar la captura o una observación del resultado para completar la validación; no usarla como fuente de datos del mod.

Evidencia de versión, instalación y límites: [intro-nueva-partida-0.1.2.json](evidencia/intro-nueva-partida-0.1.2.json).
## Evidencia posterior del jugador: bienvenida al tutorial

La captura posterior aportada por el jugador muestra Nueva partida con el modal de bienvenida al tutorial. Corrobora visualmente la llegada al destino tras la entrega de 0.1.2; no acredita lectura del modal, retorno ni repetición de teclas. La investigación siguiente se centra en [hacer accesible ese diálogo](tutorial-bienvenida.md), antes de navegar por los controles del fondo.
