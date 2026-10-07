# Sonda de provincias 0.2.6: condado enfocado, vecina y apertura nativa

Estado: **implementado y comprobado técnicamente; pendiente de instalación y
prueba física.** CK3 seguía abierto (run `c0c3fed3`); no se cerró, no se
instaló y no se reiniciaron registros.

## Decisiones del jugador (7 de octubre de 2026)

- «Provincia» significa **condado**.
- Las vecinas se ordenan **en sentido horario desde el norte** y se asignan a
  Alt+1…Alt+0 seguidos. Se anuncia **solo nombre y rumbo** («Maguncia, norte»),
  sin el número.
- Se incluyen los **mares**: se anuncian, pero **no se pueden seleccionar**.
  Los condados al otro lado de un estrecho sí se seleccionan («…, por mar»).
- Sin vista de provincia abierta, se parte de la **capital** del jugador.
- La vista de provincia **forma parte del foco Campaña**.
- Las vecinas, Alt+X y Alt+V funcionan **solo en el foco Campaña**.
- Doble pulsación de la misma cifra **sin soltar los modificadores** selecciona.
- Tras la primera prueba: las vecinas pasan de Alt+números a
  **Ctrl+Mayús+números**; se conserva «Gobernante: tú» en condados propios y el
  nombre con «Condado de».

## Investigación

- **Provincia enfocada:** la vista nativa `holding_view`
  (`gui/window_county_view.gui`) tiene el contexto `HoldingView`:
  `HoldingView.GetProvince` → `Province.GetCounty` → `County.GetCulture`,
  `County.GetFaith` y `County.GetTitle.GetHolder`. Su `_show` crea la variable
  nativa `county_view_open` y `_hide` la borra. Sin vista, `GetPlayer.GetCapitalLocation`
  (lo usa el propio HUD). CK3 abre la vista con
  `OpenGameViewData('holding_view', Province)` (libro de cuentas, epidemias).
- **Vecinas:** el tipo GUI `Province` no expone vecindad
  (`runtime/probe/logs/data_types`). El script sí (`every_neighboring_county`),
  pero solo mediante `scripted_gui` con efectos, que cambian el estado de la
  partida: descartado. El generador calcula la vecindad desde los archivos del
  juego: `provinces.png` (píxeles contiguos), `definition.csv`, `default.map`
  (`sea_zones`), `adjacencies.csv` (estrechos `sea` y cruces `river_large`) y
  todos los `landed_titles` con baronías. El rumbo sale del centroide de
  píxeles; `positions.txt` solo cubre 1.465 provincias y no sirve.
- **Datos reales:** 3.476 condados; 28 sin vecina seleccionable (islas). Con
  mares y estrechos, solo un condado supera 10 entradas. Los condados
  comentados en `00_landed_titles.txt` (por ejemplo `c_weissenburg`, `c_rhein`)
  no existen en la partida y quedan fuera.
- **Atajos:** el juego no usa Alt+1…0 en campaña (solo `alt+1` en la barbería);
  `alt+x` solo en lugares sagrados; `alt+v` no lo usa. Los eventos usan
  Shift+1…0 para opciones.

## Qué implementa la sonda

Solo la casilla 1, para validar las piezas antes de generar las diez:

- **Alt+X:** lee el condado de la vista abierta o, si no hay, el de la capital:
  «Kaiserslautern. Cultura: franconia. Rito: …. Gobernante: ….».
- **Alt+1:** anuncia la primera vecina seleccionable desde el norte.
  **Alt+1 otra vez sin soltar Alt** abre su vista nativa de provincia. Soltar
  Alt desarma. Mar o ausencia: «Sin condado vecino seleccionable.».
- **Vista de provincia:** cada vez que muestra otro condado (por Alt+1 o por
  cualquier otra vía) se anuncia como con Alt+X.

### Cómo

- `tools/province_navigation.py` genera
  `common/customizable_localization/aac_province_probe.txt` con tres textos de
  provincia (`AAC_PROVINCE_PROBE_COUNTY`, `_BARONY`, `_DIRECTION`), una entrada
  por condado con disparador `county = { this = title:c_… }`, y la localización
  `aac_province_l_<idioma>.yml` con valores técnicos (claves y rumbo); la
  compañera traduce el rumbo. Solo lectura: sin efectos de script.
- `hud.gui` (`meta_info`): receptores `_alt_x` y `_alt_1` con
  `enabled` = partida de un jugador, foco `campaign`, sin menú de pausa, solo
  Alt. Productor de capital, ciclo que desarma al soltar Alt y ejecutor de
  `OpenGameViewData('holding_view', GetTitleByKey(clave).GetProvince.Self)`.
- `window_county_view.gui`: productor desde `HoldingView` y observador del
  cambio de provincia. Los productores son excluyentes por `county_view_open`.
- Transporte: buzón `aac_province_outbox` en el emisor único de la partida
  (prioridad transición > reloj > provincia > evento). Protocolo `AACP1`:
  sesión, generación, revisión, solicitud, origen, ID de provincia, condado,
  vecina, baronía, rumbo y textos. `companion/province_model.py` lo valida y
  la compañera descarta duplicados por sello.
- `keyboard_trace` registra `alt_1` y `alt_x`.
- Fuera de la sonda: corrección de `epidemic_icon` («Resistencia a la peste»),
  que en la sesión `c0c3fed3` silenció la descripción del rasgo Tímido.

## Qué debe confirmar la prueba física

1. En campaña, sin vista abierta, **Alt+X** lee el condado de la capital con
   cultura, rito y gobernante.
2. **Alt+1** dice nombre y rumbo de una vecina real (incógnita principal:
   `Province.Custom` y `GetTitleByKey` con cadena dinámica).
3. **Alt+1 otra vez sin soltar Alt** abre la vista de esa vecina y se anuncia
   el nuevo condado. Repetir Alt+1 desde ella avanza otra vez.
4. Soltar Alt entre las dos pulsaciones solo vuelve a anunciar.
5. Con un evento abierto, Alt+X y Alt+1 no hacen nada del mod.
6. Revisar en `error.log` errores de `customizable_localization`,
   `GetTitleByKey` o `UIntToString`, y `console.cpp:1245`. Anotar si la
   carga o el uso se nota más lento (2.800 entradas por texto).

## Pruebas

`tests/test_province_navigation.py` (12): Alt+X con capital, foco y
modificadores, doble Alt+1 con apertura nativa, desarme al soltar Alt y
pulsación anticipada, mar o ausencia sin apertura, propiedad de la vista y
reanuncio al reabrir, emisor único, protocolo (estrecho y errores), vecinas
reales de Kaiserslautern y Kent, localización generada sin efectos y registro
de teclado.

Resultado con el código final: 333 pruebas Python aprobadas y 25 de
instalación aislada (`runtime/dev-install-tests/4d60b7c2-fec3-4fae-bd25-c5a1c5830a8d`).
La instalación migra desde 0.2.5 y al desinstalar retira también `common/`.
Paquete generado en `out/dev-builds/provinces-0.2.6`: `hud.gui` conserva una
sola llamada a consola. Pendiente de prueba física con lector.

## Prueba del jugador con Alt+1 (run 6accfbbe, sesión af52eb7d)

Partida de Navarra, 1066, tras la Contienda ibérica («Campaña» correcto).

- **Confirmado:** Alt+X con la capital («Condado de Navarra. Cultura: vasca.
  Rito: Catolicismo. Gobernante: tú.»); Alt+1 resuelve la vecina con
  `Province.Custom` y `GetTitleByKey` dinámico («Condado de Alto Aragón,
  este.»); la doble pulsación abre la vista nativa dos veces y la vista se
  anuncia sola; Alt+X lee la vista abierta y, tras Escape, de nuevo la capital.
- **Fallo:** dentro de la vista de condado Alt+1…0 son `sub_tab_1…10`, los
  atajos de las casillas de edificio (`GUIBuildingItem.OnClick`); ganan al
  receptor del HUD. Siete Alt+1 en la vista no produjeron nada del mod. Queda
  por saber qué abrieron en el juego.
- **Fallo:** `pdx_localize.cpp:267` colisiones de hash: `aac_pp_county_c_dakkar`
  con `aac_pp_direction_c_mora`, y `aac_pp_county_c_taghaza` con la clave del
  juego `study_faith_outcome.1500.toast`. Se identificó MurmurHash3 x86 32 bits
  (semilla 0) con esos valores.
- **Observado:** la primera apertura de la vista (03:04:10 UTC) congeló unos
  10 s el juego y el trazador de teclado de la compañera (teclas registradas en
  bloque a las 03:04:20); la segunda, unos 2 s. Coincide con la carga de
  retratos; CK3 ocupaba ~16 GB. Sin causa demostrada.
- Sin errores de protocolo; un `console.cpp:1245` en Nueva partida (menú).

## Cambios tras la prueba

- Casilla 1 en **Ctrl+Mayús+1** (`_ctrl_shift_1`, sin receptores en CK3);
  soltar Ctrl o Mayús desarma. Alt+X no cambia.
- `assign_keys`: hash de las 332.206 claves de `game/localization` y sufijo
  `_N` mínimo cuando una clave chocaría; solo `c_taghaza` y `c_mora` lo necesitan.
- `keyboard_trace` registra `ctrl_shift_1`.
