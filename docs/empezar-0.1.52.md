# Empezar con Ctrl+Intro — 0.1.52

Petición del jugador: activar el botón original Empezar con Ctrl+Intro y
anunciar cuando no haya personaje seleccionado. Alcance: elección inicial
de un jugador, en destacados, ficha de destacado, mapa, geografía y ficha
del gobernante. La accesibilidad dentro de la campaña queda pendiente.

## Implementación

- `tools/campaign_start.py` reutiliza `_ctrl_return`, definido como
  `ctrl+return` en el catálogo de CK3 1.20.0.3. La búsqueda estática de los
  receptores GUI de la instalación no encontró otro uso de este alias.
- Destacados conserva `GameSetup.CanStart`, `GameSetup.HasSelectedCharacter`
  y la secuencia nativa de `start_button`: `GameSetup.StartGame`, animaciones
  originales y posterior `GameSetup.OnStart` del propio juego.
- El mapa conserva `LobbyView.HasSelectedPlayable`, `CanControl` e `IsRuler`;
  ejecuta `CloseGameView('find_title')`, `LobbyView.Control` y `LobbyView.Ready`
  en su orden original. Se comprueban las acciones y condiciones del código
  local antes de generar. El inicio de preparación multijugador no cambia.
- El atajo usa el personaje ya seleccionado en el motor, no selecciona al
  titular de la fila geográfica que solo tenga el foco.
- Los receptores de geografía y ficha del gobernante están dentro de la
  ventana geográfica modal. Intro normal conserva su función de navegación;
  los receptores competidores ceden Ctrl mediante `enabled`.
- Sin selección, AAC5 anuncia «No hay ningún personaje seleccionado.
  Selecciona uno antes de empezar». Si hay selección pero el botón no está
  disponible, anuncia «No se puede empezar» y el tooltip original.
- El aviso tiene prioridad sobre otros productores AAC5 y sobre el resumen
  AAC2; el siguiente atajo de navegación lo retira. No se consulta Character
  para construir el mensaje de ausencia de selección.
- Se revalida superficie, sesión, modificadores, transición pendiente y
  selección en el callback. No opera dentro de Reglas, diseñadores, buscador,
  menú de pausa, multijugador ni cambio de personaje con campaña empezada.
- Una solicitud válida bloquea nuevas activaciones durante el arranque. Una
  solicitud rechazada se puede repetir tras soltar Ctrl y volver a pulsar
  Ctrl+Intro. La reapertura reinicializa los indicadores.
- `AAC_START1` en debug.log registra superficie, tipo de solicitud y aceptación
  o rechazo. Se correlaciona con `key_input` y sus modificadores en reader.jsonl.
  Aceptación del callback no equivale a campaña cargada ni a voz oída.

## Comprobaciones

Las 12 pruebas específicas finales pasan, contrastadas con los botones de
la instalación local: ausencia de selección sin contexto Character, motivo
nativo, secuencia y repetición, pérdida de selección, modales y solicitudes
caducadas, ambas rutas, prioridad de avisos y ubicación dentro del modal.
Estas pruebas evalúan callbacks; no simulan el despacho físico de CK3.

La batería general aprobó 272 pruebas; después de los ajustes finales se
aprobaron las 12 específicas. También pasaron las 25 pruebas de instalación
con perfiles aislados en `runtime/dev-install-tests/428a7038-8e3c-4e9d-bf72-f8f0d3886e23`.

Instalada en el perfil habitual de OneDrive, generación
`47b16475-e444-4e08-8dd2-2ab9cda1c278`. Se verificaron los hashes de los
19 archivos del recibo. `dlc_load.json`, debug.log, error.log, reader.jsonl
y session.json conservan sus hashes anteriores. CK3 permanece cerrado:
no se ha iniciado una partida ni se afirma validación física con lector.
[Evidencia técnica](evidencia/empezar-0.1.52.json).

## Prueba con teclado y lector pendiente

1. Arrancar con `dev_start.bat`. En una elección sin personaje seleccionado,
   pulsar Ctrl+Intro y comprobar el aviso; seguir navegando normalmente.
2. Seleccionar un personaje con el recorrido existente. En geografía,
   Alt+V o Shift+V seleccionan al titular y verifican esa selección.
3. Soltar el atajo y pulsar Ctrl+Intro: debe ejecutar el inicio original una
   sola vez. Revisar después `AAC_START1`, errores del motor y la transición.
4. Repetir en destacados y comprobar que Reglas y otros modales impiden
   iniciar desde el fondo. No atribuir esta validación a acceso a la campaña.

La pantalla de partida aún no está adaptada: esta entrega añade su entrada.


## Confirmación posterior con 0.1.53

El 6 de octubre el jugador inició campaña con Ctrl+Intro desde la ficha
geográfica. Una activación aceptada, 68 anuncios Tolk aceptados y cero
errores observados del mod. El recorrido no valida las otras superficies
ni el aviso sin selección. La interfaz de campaña sigue pendiente.
[Revisión de la sesión](validacion-empezar-0.1.53.md).
