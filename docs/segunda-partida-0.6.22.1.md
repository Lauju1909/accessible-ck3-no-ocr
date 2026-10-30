# Segunda partida en el mismo proceso: 0.6.22.1

## Fallo observado

Sesión `cb691950-d65d-452a-b034-2bb114195c15` (run `1c283797-ee2c-4f2e-a7b6-c188187a44b4`, 30/10/2026, sin `-debug_mode`):

- 12:22:22 `AAC_START1` de la primera partida; la campaña habló con normalidad (AACF1, AACZ1, AACE1, menú de pausa AACPA1 y salida AACPX1).
- 12:50:42 «Salir al menú principal»: `Setting idler 'Frontend'`.
- 12:52:10 `AAC_START1` de la partida nueva con Causantín II de Alba. Desde ahí, **ningún** `Running console command: help help AAC…` en `debug.log`. A las 12:53:13 F1 abrió la ficha nativa (`character_window.cpp:1040`) y la compañera dijo «La ficha de personaje no respondió».
- Sin `console.cpp:1245` ni errores de GUI. Los errores de `court_scene` de las 12:51:26 son del vestíbulo sin personaje elegido y no guardan relación.

## Causa

`hud.gui` se instancia una vez por proceso; volver al menú lo oculta pero no lo destruye. Los ciclos periódicos de la partida (pares `wait`/`step`) estaban en widgets cuyo `visible` propio es `And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))` y solo arrancaban con `trigger_on_create`. Al ocultarse en el menú la cadena se detiene y, al volver a ser visibles en la partida siguiente, nada la reanudaba: el reloj del emisor (`aac_console_clock_*`) no volvía a marcar `aac_console_ready`, así que el emisor único no emitía nada. El latido de la línea temporal (`aac_timeline_*`) también quedaba parado y con él `aac_campaign_owner`, del que dependen el foco y las hojas.

Las ventanas de evento no se ven afectadas: sus ciclos no tienen `visible` propio. Ocultar solo el padre (`meta_info` al abrir Ver guerra) tampoco detiene los hijos. El fallo es anterior a 0.5.15 (el pulso fijo tampoco tenía `_show`); nunca se había probado salir al menú y empezar otra partida sin reiniciar CK3.

## Corrección

Un estado `_show` que salta directamente al paso del ciclo, el mismo patrón que `gui_expr.tick` desde 0.3.4:

- `event_accessibility.campaign_emitter`: `_show → aac_console_clock_step`.
- `event_accessibility.tick(..., resume=True)` para `aac_campaign_focus_state` (las ventanas de evento siguen sin `_show`).
- `campaign_clock`: `_show → aac_timeline_step`.
- `campaign_summary`: `_show` en `aac_campaign_summary` y `aac_campaign_summary_watch`.
- `province_navigation.tick`: `_show` en `aac_province_navigation` y `aac_province_view`.

## Segunda causa (primera prueba de la corrección)

Sesión `ca4c2365-36d7-45d4-99fc-ed9003ddc434` (30/10/2026): «Continuar» a las 13:18:34 habló con normalidad (AACE1, AACF1, AACZ1, AACPA1, AACPX1); salida al menú a las 13:18:53; partida nueva con Alba (`AAC_START1` a las 13:20:45) muda otra vez, aun con el `_show` del reloj instalado.

El emisor `aac_campaign_emitter` solo dispara en la transición de su visibilidad (`_show`), y ese mismo `_show` es lo único que vacía el buzón y pone `aac_console_ready` en blanco. Al pulsar «Salir al menú principal» siempre queda un mensaje pendiente (la activación del botón): si la partida se oculta durante ese `_show` de 0,01 s, sus sentencias no llegan a ejecutarse. En la partida siguiente `aac_console_ready` sigue en «yes» y el buzón lleno, el emisor es visible desde el primer instante sin transición y no vuelve a dispararse; el reloj solo vuelve a escribir «yes». Corrección:

- El `_show` del transporte reinicia el enfriamiento (`aac_console_age`, `aac_console_ready`, `aac_console_quiet` en blanco): el emisor se oculta y, cinco pasos después, su `_show` vuelve a correr.
- El `_show` del menú principal borra además `aac_console_ready`, `aac_console_age`, `aac_console_quiet`, `aac_console_kind`, `aac_console_wire` y todos los buzones de `OUTBOXES`, para no arrastrar mensajes de la partida anterior.

## Verificación

- Prueba nueva `test_events.CampaignCycleResumeTests.test_campaign_cycles_resume_on_show`: recorre todos los `.gui` generados y exige que cada widget `aac_*` con `visible` de partida y ciclo `trigger_on_create` tenga un `_show` (los siete corregidos, hacia su paso; `aac_nt_warm` de los avisos ya lo tenía, hacia `aac_nt_warm_reset`). `GuiEvaluator` no modela que ocultar detenga una cadena: la prueba es estructural.
- Pruebas nuevas `CampaignTransportTests.test_interrupted_emitter_recovers_when_the_next_campaign_shows_the_transport` (simula el emisor atascado con un buzón lleno) y `test_main_menu_clears_the_campaign_emitter_state`. Módulos afectados por la segunda causa (254 pruebas) aprobados.
- Módulos afectados: `test_events`, `test_campaign_clock`, `test_campaign_summary`, `test_province_navigation`, `test_notifications` (123 pruebas) aprobados.
- Jugador, sesión `343349d8-e873-41dc-a967-339ffcca7e59`: Continuar (13:33:41), salir al menú (13:33:57) y partida nueva con Causantín II de Alba (`AAC_START1` a las 13:37:58). La segunda partida emite AACE1, AACT1, AACA1, AACPA1, AACF1 y AACZ1; se oyen «Campaña», el reloj, «Nueva pista», el menú de pausa y F1. Sin `console.cpp:1245` ni errores de GUI; los `*_stale_rejected` son reenvíos del emisor con el mismo sello. Suite completa y `test-dev-install.ps1` no ejecutados en esta entrega.
