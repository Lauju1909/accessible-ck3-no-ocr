# Pistas y alertas (Tab) — sonda 0.3.1

Estado: **implementado y comprobado técnicamente; pendiente de instalar y de
prueba física con lector.** Plan y decisiones del jugador en
[plan-pistas.md](plan-pistas.md).

## Prueba del jugador: run 8fbe4763

Funcionó: Intro sobre «Énna puede casarse» y sobre «nombrar un tutor» abrió
la ventana nativa y se oyó el aviso de ventana sin lectura; Escape la cerró y
el panel volvió con la misma pista. Sin `console.cpp:1245` ni errores del mod.

Corregido:
- **«Campaña» tapaba el aviso**: al ceder, el foco iba a Campaña y su anuncio
  interrumpía al instante el de la ventana. Ahora va al foco `native`, que no
  se anuncia; el panel (o F1/F2) lo toma como de Campaña (`FREE_FOCUS`) y, si al
  cerrar la ventana no queda nada abierto, se vuelve a Campaña y se anuncia
  (`aac_sg_native_return`).
- **«Nombrar médico personal» con la Corte no se detectó** (Intro sobre «No
  empleas a un Médico personal»): no son ventanas centrales. El bloqueo
  incluye ahora las ventanas derechas (`IsRightWindowOpen`,
  `IsRightSubwindowOpen`, `IsRightWindowNoSidebarOpen`), a pantalla completa y
  las izquierdas salvo F1 y F2. Consecuencia: Tab con otra ventana izquierda
  abierta (Fe…) avisa y deja el panel en espera.

## Prueba del jugador: run 2b0c6604

Funcionó: sin avisos falsos al cargar; Intro dice «Activada»; **Alt+R marca
todo como leído** («Todo leído», desaparecen los «Nueva») sin abrir la Fe;
F1 abierta desde una pista toma el foco y el panel lo recupera al cerrarla;
Escape cierra el panel y vuelve a Campaña. Sin `console.cpp:1245` ni errores
del mod.

Fallos y correcciones:
- **Intro llegó a una ventana nativa.** Intro sobre «Puedes negociar una
  alianza» abrió F1 y «Negociar alianza». Al cerrar F1 el panel recuperó el
  foco, pero la ventana de interacción seguía abierta y el Intro siguiente
  (sobre «intercambiar cautivos») lo recibió su botón primario (todos los
  `button_primary` tienen `shortcut = confirm`): no se oyó «Activada» y la
  pista de la alianza desapareció, probablemente porque se envió la
  propuesta. Ahora, con una ventana central o de confirmación de interacción
  abierta (`IsCenterWindowOpen`, `IsInteractionConfirmationWindowOpen`,
  `IsMapInteractionConfirmationWindowOpen`, funciones globales), el panel
  avisa «Ventana del juego sin lectura todavía. El panel queda en espera;
  Escape la cierra» y cede el foco y sus teclas; al cerrarse la ventana lo
  recupera. Pendiente de prueba: que esas funciones cubran «Concertar
  matrimonio» y «Negociar alianza».
- **Al volver de F1 el panel empezaba de nuevo** y el vigilante saltó a la
  última pista. La identidad es ahora la apertura (`aac_sg_session`, alternada
  por el puente al abrir): volver conserva la pista y la relee; solo Tab
  reabre desde la primera. El vigilante solo actúa tras Supr o al volver.

Observado: Ctrl+Inicio seguido de flechas en Campaña no tuvo efecto; no es
una tecla del mod.

## Prueba del jugador: run 143a6d8b

Funcionó: Tab tomó el foco y leyó «Pistas, 6 sin leer» y la primera pista;
Arriba/Abajo recorrieron las seis en ambos sentidos con repetición en los
bordes; Supr descartó; Intro sobre «Tu hijo Énna… puede casarse» abrió la
ventana nativa «Concertar matrimonio» (todavía sin accesibilidad) y el panel
se cerró; F1 se abrió después con su foco. Sin `console.cpp:1245` ni errores
del mod en `error.log`.

Corregido tras la prueba:
- **Alt+R abría la Fe** (`hud_faith` gana a `mark_actions_read`) y no marcaba
  nada: con el foco del panel los dos receptores `hud_faith` del HUD se ceden
  con `enabled` y un receptor propio llama a `MarkAllItemsAsRead` y anuncia
  «Todo leído». El observador sigue de respaldo si responde el botón nativo.
- **«Descartada» leía la pista descartada** y después la siguiente: el pulso
  siguiente aún la veía visible. Ahora la marca espera cuatro pulsos
  (`tip/wait`, `aac_sg_hold`) antes de buscar. Un vigilante (~1 s) devuelve el
  cursor al final visible si ninguna fila lo publica (p. ej. la última pista
  sale del modelo).
- **«Nueva alerta» y «Nueva pista» al cargar** la partida: los contadores suben
  desde cero; los primeros 4 s solo fijan la base.
- **Intro no decía nada**: ahora «Activada.»; la ventana que abra puede no ser
  accesible (matrimonio, interacciones), así que al menos se sabe que actuó.
- **«de 11.. Nueva»**: la compañera une el punto doble.

Observado sin causa del mod: de 23:53:51 a 23:54:25 (hora local) ninguna
pulsación tuvo efecto y `debug.log` no escribió nada, como las pausas de 0.2.7
y 0.3.0. Iconos sin significado registrados (decorativos al inicio de la
etiqueta): `court_physician_icon`, `stationed_regiment_icon`,
`cs_arrange_marriage_icon`, `hostage`, `child_icon`, `alliance_icon`,
`county_icon`.

## Uso

| Tecla | Acción |
|---|---|
| Tab (nativo) | Abre el panel «Pistas» y lee «Pistas, N sin leer» y la primera pista. Tab o Escape lo cierran. |
| Arriba / Abajo | Pista anterior o siguiente; las descartadas se saltan; las acciones de un grupo desplegado van tras él. En el borde repite. |
| Re Pág / Av Pág | Categoría: Pistas, Alertas («Alertas, N»). |
| Intro | Pista o alerta: su acción nativa (el clic). Grupo: desplegar o plegar; solo se dice «Desplegado» o «Plegado». |
| Supr | Descartar (el clic secundario): «Descartada» y la siguiente; sin siguiente, la anterior; sin ninguna, «Ninguna disponible». |
| Mayús+Supr | Restablecer las descartadas (botón nativo sin atajo): «Restablecidas» y la primera. |
| Alt+R (nativo) | Marca todo como leído: «Todo leído». Las pistas **no** se marcan leídas al recorrerlas. |
| Alt+V / Mayús+V | Repetir / tooltip nativo, con «Intro» en lugar de «Haz clic» y «Supr» en lugar de «Clic secundario». |

En Campaña se anuncian **«Nueva pista»** (sube el número de pistas sin leer)
y **«Nueva alerta»** (aparece un icono de alerta). Si llegan con otra ventana
con foco (F1, F2, evento) esperan a volver a Campaña; con el panel abierto no
se avisan, porque ya están en la lista.

Cada pista dice su etiqueta nativa y, solo si procede, «Peligro» (fondo rojo
del juego) y «Nueva» (sin leer). Un grupo dice «Etiqueta, N, plegado».

## Diseño

- **Raíces**: el panel es la raíz `notifications_suggestions` (contexto
  `ActionItemHandler`, un tipo); ahí van observador, atajos y productores de
  las pistas. Las alertas viven en `ingame_topbar` (`InGameTopbar.GetAlertItems`);
  sus productores leen el cursor global. No se reescribe
  `hud_notification_templates.gui`: el generador solo comprueba sus marcas.
- **Foco `suggestions`** con el motor de hojas (`tools/suggestions_panel.py`),
  protocolo **AACA1** (analizador de AACF1), buzones `aac_suggestions_outbox`
  y `aac_suggestions_notify` en el emisor único, ventana `suggestions` hija de
  `campaign`. `IsListVisible` se copia a `aac_sg_open` para el HUD.
- **Orden con F1/F2**: `aac_sg_top` (flancos en `meta_info`) dice si el panel
  es lo último abierto. Tab sobre F2 toma el foco desde «realm»; Intro sobre
  una pista que abre F1 se lo da a F1; al cerrar F1 vuelve al panel y al cerrar
  el panel vuelve a F2, sin «Campaña» intermedia. `CHARACTER_OPENED`,
  `REALM_OPENED` y los `peers` de F1/F2 incluyen el panel.
- **Ocultas**: las pistas descartadas siguen en el modelo con `IsVisible`
  falso; las alertas animan su salida (`IsRemoving`). Arriba/Abajo dejan una
  marca (`tip/i/f`, `tip/i/b`, `alert/i/f`…) que resuelve el widget del
  elemento en el siguiente pulso. `aac_sg_from` guarda el origen para quedarse
  en el borde; vacío (tras Supr) el borde retrocede o acaba en la lista vacía.
- **Grupos**: solo el grupo `aac_sg_g` muestra sus acciones;
  `aac_sg_gnext` es el elemento que lo sigue.
- **«Todo leído»**: las no leídas bajan a cero sin un Supr en el mismo pulso
  (`aac_sg_dismissed`).
- **Avisos de Campaña**: la GUI no convierte texto en número; la subida se
  reconoce comparando la base guardada con el contador menos 1…9, cada 0,5 s y
  solo tras un pulso entero en Campaña (para no pisar «Campaña»). La compañera
  los habla sin tocar la pila ni el foco (`suggestions_notice` en `reader.jsonl`).

## Incógnitas que la sonda debe resolver

1. Que `aac_sg_open` llegue al HUD y el foco se tome al pulsar Tab sin retraso.
2. Quién recibe **Alt+R** con el panel abierto: el botón del panel o la Fe
   (`hud_faith`). Buscar en `debug.log` una apertura de la ventana de fe.
3. Qué abre `OnClick` en cada pista y alerta, y si el panel sigue abierto.
   Registrar las ventanas nativas en `debug.log` tras cada Intro.
4. Si `GuiActionItem.OnClick` en un grupo solo despliega.
5. Si el panel sigue visible con F1 o F2 abiertas (`IsDefaultGUIMode`).
6. Si una pista descartada queda en el modelo con `IsVisible` falso o sale de
   él (ambos casos están cubiertos).
7. Si `Nueva pista` llega con la frecuencia adecuada o resulta ruidoso.

## Verificación

`tests/test_suggestions_panel.py` (11 pruebas): toma del foco y primera pista,
recorrido lineal saltando ocultas y con grupos desplegados en ambos sentidos,
tooltip con teclas, Supr hasta vaciar y Mayús+Supr, alertas como segunda
categoría, Alt+R, avisos de Campaña (espera fuera de Campaña, buzón ocupado,
silencio con el panel abierto), cierre, traspasos F2 → panel → F1 → panel → F2,
AACA1 y contrato, adaptación del `hud.gui` real y marcas de
`hud_notification_templates.gui`. F1 y F2 conservan sus pruebas.

Tras la prueba del jugador: `reader.jsonl` (eventos `suggestions` y
`suggestions_notice`), `debug.log`/`error.log` con errores de expresiones de
`hud.gui` y `console.cpp:1245`.
