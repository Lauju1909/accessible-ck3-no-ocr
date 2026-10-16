# Foco de provincia: cámara, Alt+X persistente e Inicio — 0.5.2

Estado: **implementado y comprobado técnicamente (`tests/test_province_navigation.py` y módulos vecinos); pendiente de instalar y probar con lector.**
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

## Por comprobar en el juego

- Que la cámara se mueva a la baronía capital del condado seleccionado y que el puntero (borde de pantalla) no la desplace después.
- Que Alt+X tras Escape diga el condado seleccionado y que Alt+X doble abra su vista; que el id de provincia del registro
  (`reader.jsonl`, evento `province`) coincida con el condado esperado. Si `Province.GetTitle` devolviera el título de condado en vez
  del de baronía, el foco seguiría funcionando solo si `Title.GetProvince` resuelve el condado; el id lo dirá.
- Que Inicio funcione con el menú de botones extra cerrado y que no mueva dos veces la cámara (receptor nativo cedido).
- Que Inicio con la vista abierta deje la vista como está y Alt+X lea la capital.
- `console.cpp:1245` y la cola de `error.log`.
