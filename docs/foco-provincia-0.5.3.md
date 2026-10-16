# Foco de provincia: cámara, Alt+X persistente e Inicio — 0.5.3

Estado: **implementado, comprobado técnicamente y confirmado en el registro de una sesión del jugador (16 de octubre de 2026, sesión 405ccaad).**
Pedido del jugador (16 de octubre de 2026): al seleccionar un condado adyacente la cámara debe ir a él sin anunciarlo; Alt+X debe
quedarse en el condado seleccionado aunque se cierre la vista con Escape; Inicio lleva la cámara a la capital, lo anuncia y cambia el
objetivo de Alt+X.

## Diseño

- **Variable `aac_province_focus`**: clave del título de la baronía enfocada (vacía = capital del jugador). La provincia sale de
  `GetTitleByKey(clave).GetProvince`, el mismo camino que ya usaba el abridor; `Select_CString` no cortocircuita, así que el
  respaldo es siempre la clave de la capital (`GetPlayer.GetCapitalLocation.GetTitle.GetKey`).
- **Quién la escribe**:
  - El abridor de la selección (Ctrl+Mayús+1…0 dos veces) copia la baronía elegida y, además, ejecuta `Province.PanCameraTo`
    (segunda `on_finish`; sin anuncio).
  - Un latido en la raíz de `holding_view` (`aac_province_view`) copia `HoldingView.GetProvince.GetTitle.GetKey` **solo cuando la
    provincia de la vista cambia** (`aac_province_latched` guarda el id ya copiado y se vacía con la vista cerrada). Así siguen al
    foco la vista abierta desde F2 o una pista y las teclas nativas B/N, y a la vez Inicio puede vaciar el foco sin que la vista
    abierta lo recupere.
  - Inicio lo vacía.
- **Un solo productor de lectura** (`aac_province_focus`, antes «capital»), siempre visible: responde a `query` (Alt+X) y `home`.
  Las diez casillas de vecinas también parten del foco, con la vista abierta o cerrada. El productor de la vista solo anuncia la
  vista nueva (`view`). Alt+X doble con la vista cerrada abre la vista del foco, no la de la capital.
- **Inicio** (`aac_province_home`, `shortcut = _home`, solo con foco Campaña o `county` y sin modificadores): `PanCameraTo` de la
  capital, foco vacío y solicitud `home`. Se anuncia «Cámara en tu capital. Condado de X. Cultura… Rito… Gobernante…». No cierra
  la vista de condado. El receptor nativo `go_to_capital` (botón del menú de botones extra de `hud.gui`) se cede con
  `enabled = Not(And(ACTIVE, READING))`.
- **Protocolo AACP1**: solicitud nueva `home` y origen nuevo `focus` (se conservan `capital` y `view`). El mensaje de Inicio no lleva casilla.
- Las variables nuevas se limpian al salir de la campaña (`event_accessibility`).

## Comprobado en el juego (16 de octubre de 2026)

- La cámara se centra al seleccionar una vecina, tanto desde la campaña (Úlster → Innri Suðreyjar) como con la vista abierta (→ Argyll),
  y el puntero no la desplaza después.
- Alt+X tras Escape dice el foco (Innri Suðreyjar) y, con la hoja abierta, repite la lectura; los `province_id` del evento `province`
  coinciden con el condado esperado (15 Úlster, 18 Oriel, 1689 Innri Suðreyjar, 1700 Argyll), así que `GetTitle` de la provincia sirve.
- Inicio centra la cámara en la capital, la anuncia, deja la hoja de condado abierta en el condado anterior y Alt+X lee después la capital.
- Sin `console.cpp:1245`; `error.log` solo contiene `FRONTEND_CONTINUE_TT`, ajeno al mod.

## Comportamientos a tener en cuenta

- Seleccionar exige pulsar la misma casilla dos veces **sin soltar Ctrl+Mayús**; con pausa larga y teclas soltadas, la casilla se desarma
  y la segunda pulsación solo vuelve a anunciar (caso Breifne, 10:21:42–45). No se anuncia el desarme.
- Una tercera pulsación inmediata tras seleccionar lee la casilla 1 del foco nuevo antes de la hoja (10:28:52).

## Pendiente

- Decidir un aviso al armar una casilla («pulsa de nuevo para seleccionar») o al desarmarla.
- Si `OnGoToPlayerCapital` (el receptor nativo cedido) hace algo más que mover la cámara, no se reproduce.
