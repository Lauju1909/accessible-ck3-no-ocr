# Transporte de campaña 0.2.4: emisor único de consola

Estado: **implementado y comprobado técnicamente; pendiente de instalación y
prueba física con lector.** CK3 estaba abierto durante la implementación; no
se cerró, no se instaló el mod y no se reiniciaron registros.

## Evidencia del fallo (0.2.3)

Sesión instalada `80a21200-d96b-4f43-9031-065c44aa7501`, run
`4d71a575-a0bf-412a-a092-475207f9fde0`, partida de 1066 iniciada con
Ctrl+Intro a las 23:00:19 (hora local) sin evento inicial.

- El gancho de teclado registra 17 pulsaciones físicas de Espacio, Z, X y
  Shift+Z. `debug.log` contiene un marcador `AAC_CLOCK_INPUT1` por cada
  callback: las teclas y los receptores nativos funcionaban.
- `error.log` registra 16 veces `You can't add new commands while the console
  is still running commands.`, una por pulsación (23:00:27–23:02:17).
- Solo se publicó un `AACT1` (revisión 4, «En pausa», 23:00:33): la única
  pulsación sin error. La revisión 4 acredita que las otras publicaciones se
  intentaron y la consola las rechazó.
- Ningún `AACE1` de foco «Campaña» se publicó; tampoco en las sesiones
  `7a115947` (0.2.1) ni `e21a0b10` (0.2.3). El foco de campaña nunca se ha
  observado, lo que concuerda con que Shift+Z siguiera bloqueado tras un evento.
- En `7a115947`, cada `AACE1` enviado coincide con un error de consola en el
  mismo segundo (17 de 17); el emisor llamaba a consola en `on_start`.

Causa observada: varias llamadas a `ExecuteConsoleCommand` próximas entre sí
(marcador en `onclick` y `AACT1` en `on_finish`; emisor de eventos en
`on_start`). No se ha aislado el mecanismo interno exacto del motor.

Hipótesis no confirmada para el foco: el ciclo de foco y el emisor compartían
el widget `aac_campaign_focus_state`, y el emisor llamaba a
`PdxGuiWidget.TriggerAnimation` cada 0,06 s. Si esa llamada cancela las demás
animaciones del widget, el ciclo de foco (0,15 s) no termina nunca. La
simulación de la lógica sí produce «Campaña» en una partida nueva.

## Cambios

- `tools/campaign_clock.py`: el reloj ya no llama a consola. Se retiran los
  marcadores `AAC_CLOCK_INPUT1`; `AACT1` (que ya incluye el tipo de pulsación)
  queda en el buzón `aac_clock_outbox`. Las pulsaciones físicas siguen en el
  registro `key_input` de la compañera.
- `tools/event_accessibility.py`: `campaign_emitter()` es el único emisor de
  la partida, en un widget propio (`aac_campaign_transport`) hijo de
  `meta_info`, separado del ciclo de foco. Reproduce el patrón validado del
  menú: pulso alterno de 0,1 s y un hijo cuyo `_show` emite en `on_finish` un
  solo comando; al menos 0,2 s entre comandos.
- Prioridad: transición (`AACW1`), reloj (`AACT1`), evento (`AACE1`).
- Como el juego no notifica rechazos, el último mensaje se reenvía una vez
  cuando no hay otro pendiente. La compañera ya descarta duplicados por
  generación/revisión (`clock_stale_rejected`, `event_stale_rejected`,
  transiciones con sello no mayor): esos rechazos en `reader.jsonl` son
  esperables y no indican un fallo.
- El menú principal limpia también los buzones del reloj y del emisor.
- `tools/build_mod.py`: versión 0.2.4-experimental y reparación de 15 líneas
  con acentos corruptos (doble codificación) introducidas en `db4b3c9`.

## Pruebas

- Nuevas pruebas en `tests/test_events.py` (`CampaignTransportTests`):
  publicación de «Campaña» en partida nueva a través del emisor, prioridad y
  un comando por pulso con un único reenvío, reloj solo mediante el emisor y
  ausencia de cualquier otra llamada a consola añadida por el mod en los 149
  archivos de eventos/HUD (salvo el emisor; las nativas se conservan).
- `tests/test_campaign_clock.py`: el reloj no llama a consola ni contiene
  `AAC_CLOCK_INPUT1`.
- Suite completa: 314 pruebas Python aprobadas; 25 pruebas de instalación
  aislada aprobadas (`runtime/dev-install-tests/a7731662-dbc7-4087-922e-fe4f005cbbaf`).
- Generación verificada en `out/dev-builds/transport-0.2.4`: `hud.gui` tiene
  una sola llamada a consola (el emisor).

## Prueba física pendiente

Cerrar CK3, instalar con `tools/dev-install.ps1` y arrancar con `dev_start.bat`.
Criterio de aceptación:

1. Al empezar una partida sin evento se oye «Campaña».
2. Cada Espacio anuncia Corriendo/En pausa; Z y X anuncian Velocidad N;
   Shift+Z lee fecha, velocidad y estado.
3. `error.log` no contiene `console.cpp:1245`.
4. Si aparece un evento, tras elegir una opción vuelve «Campaña» y Shift+Z
   responde de nuevo (cierre/activación siguen sin validar).

## Resultado de la prueba (run 021e45a9)

Cero errores `console.cpp:1245`; los anuncios del reloj llegan. La hipótesis
del widget compartido **no** explicaba el foco: «Campaña» siguió sin
publicarse porque `TimelineWidget` no existe en `meta_info`. Véase
[correccion-campana-0.2.5.md](correccion-campana-0.2.5.md).
