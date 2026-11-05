# Configuración por teclado: evaluación previa (6 de noviembre de 2026)

Estado: **investigado, sin código.** Documento de arranque para la sesión que haga accesible
la ventana de Configuración (`jomini_settings_window`). Reúne lo que ya se sabe por las sondas
0.3.2 y la rama retirada `trabajo/menu-pausa-0.3.3`, el estado de la 0.6.23 y las decisiones
del jugador. Leer antes `AGENTS.md` (reglas) y este documento; los detalles de las sondas están
en la rama:

```
git show trabajo/menu-pausa-0.3.3:docs/sonda-menu-pausa-0.3.2.md
git show trabajo/menu-pausa-0.3.3:docs/menu-pausa-configuracion-0.3.3.md
git show trabajo/menu-pausa-0.3.3:tools/pause_settings.py
```

y en `main`: [sonda-intro-menu-principal.md](sonda-intro-menu-principal.md).

## Pedido del jugador

- La ventana se navega solo con teclado; el ratón queda fuera de todo uso.
- **Arriba/Abajo**: ajuste anterior/siguiente.
- **Re Pág/Av Pág**: sección (categoría) anterior/siguiente.
- **Izquierda/Derecha**: deslizadores (y, por extensión, listas de opciones).
- **Ctrl+Espacio y Ctrl+Intro** para activar y desactivar (decisión del 6 de noviembre de 2026,
  en lugar de Intro; ver «Teclas» por qué Intro no sirve en controles nativos).
- Modelo: la ficha F1 (motor de hojas), que el jugador considera resuelta con éxito.

## Estado actual en 0.6.23

- `frontend_ingame_menu.gui:280`: el botón Configuración del menú de pausa (también tecla 0,
  `menu_settings`) anuncia «Configuración. Esta ventana aún no tiene lectura; Escape vuelve al
  menú de pausa». No hay ventana `settings` en `aac-manifest.json` ni controles.
- `gui/settings/setting_types.gui` del mod es el original salvo una línea (145): «Vale» se
  deshabilita con `aac_campaign_focus = event`.
- **Posible trampa de teclado (sin comprobar):** el botón Configuración del menú de pausa se
  habilita durante un evento si el menú de pausa está abierto (`Or(IsPauseMenuShown, …)`,
  línea 282). Dentro, «Vale» (que lleva Escape, `close_window`) está deshabilitado; la X de la
  cabecera recibe dos `enabled` (el del mod en `buttons.gui:1320`, bloque
  `button_close_tooltip`, y el de la ventana en su `blockoverride "button_close"`) y no se sabe
  cuál gana. Si gana el del mod, Escape no cierra. Revisar al empezar.
- Escape, la X, «Vale» y el clic en el fondo ejecutan `SaveAndClose`: no hay cancelar. «Descartar
  cambios» (`JominiSettingsWindow.Restore`) solo aparece con `HasChanged`.

## Lo que el motor permite (sondas 0.3.2, CK3 1.20.0.x)

| Capacidad | Resultado | Cómo |
|---|---|---|
| Leer todo | **Funciona** | Lista nativa: categorías, títulos, «(reinicio)», casillas, valor formateado de deslizadores, listas con posición y opción, botón de acción. 25 ajustes en Partida, 42 en Gráficos, 5 en Audio. |
| Textos | **Obligatorio convertir** | `PdxSetting.GetTitle`, `SettingCategory.GetName`, `SettingsPage.GetName`, `EnumSettingEntry.GetGUIName` son `CUTF8String`: sin `GetString_CUTF8String`, `Concatenate`/`Set` descartan la expresión en silencio. |
| Casilla | **Funciona** | Atajo en la casilla nativa (`setting_bool_cb`): Ctrl+Espacio, cinco pulsaciones, cinco cambios; `enabled` con Ctrl la cede. No hay función de script para cambiar un booleano. |
| Listas | **Parcial** | `SelectEnumWithString(clave, EnumSettingEntry.AccessSetting)` desde el **elemento activo** del desplegable (las opciones no existen cerrado) con la clave literal de la opción vecina. Posición: `GetY_CVector2i(GetEnumIndex(PdxSetting.GetSetting))` (es `CVector2i` y el índice va en Y). `PdxSetting.GetSetting` como segundo argumento no actúa. Las listas segmentadas exponen todas sus opciones. |
| Abrir un desplegable | **No** | Ctrl+Intro llega al elemento activo pero la apertura es del `dropDown` (`button_trigger = none`). |
| Deslizador | **Solo lectura** | El atajo llega a la flecha hija (contador `d`/`i`) pero la barra solo avanza con la pulsación del ratón. `PdxValueSetting` solo tiene `GetValue`/`GetFormatedValue`. La ranura `dec_button`/`inc_button` no admite propiedades («Malformed item desc»). |
| Intro en la ventana | Es «Vale» | `button_primary` (`confirm`) y `close_window`: guarda y cierra. |
| Ciclos en la ventana | **No corren** | La ventana se crea oculta en el menú principal; sus `wait`/`step` nunca funcionaron. Todo desde `meta_info`, que sigue vivo con el menú de pausa y Configuración. |
| Creación de widgets | Al cargar la partida y en cada cambio de página | La lista nativa sale en orden de creación: **cada categoría después de sus ajustes**. |
| `AccessSettingsOrder` | Cuenta bien, no lee | Sirve como `datamodel` y `GetDataModelSize`, pero sus elementos no son `PdxSetting`. **Por investigar: su tipo** (si fueran las claves del ajuste, resolvería la identidad). |

Funciones disponibles (volcado `runtime/probe/logs/data_types/`): `JominiSettingsWindow` tiene
`Save`, `SaveAndClose`, `Close`, `Restore`, `HasChanged`, `RequireRestart`, `AppliedOnRestart`,
`AccessPages`, `AccessActivePage`; `SettingsPage.OnClick/IsSelected/GetName/AccessCategories`;
`SettingCategory.GetName/AccessSettingsOrder`; `PdxSetting.GetTitle/GetTooltip/GetSetting/
ChangesNotSaved/GetSettingPromoted` (`PdxCoreSetting.RequireRestart/RequireApply`);
`JominiGUISetting.ShouldShow/HasChanged/GetDesc`; `EnumSettingEntry.GetEnumString/GetGUIName/
GetTooltip/IsSelected/AccessSetting`; globales `GetIsChecked`, `GetEnumIndex`,
`SelectEnumWithString`, `GetStringSettingText`. **No existe ninguna para fijar un booleano ni un
valor de deslizador.**

## Teclas: la regla que manda

**Un atajo puesto en un control nativo creado por el código de Configuración** (casilla
`setting_bool_cb`, botón `setting_callback_button`, desplegable, flechas del deslizador) **se
queda la tecla en todo contexto donde la ventana exista oculta (menú principal, y probablemente la
partida) aunque su `enabled` sea falso.** Con Intro rompió Continuar y Nueva partida (sonda C).
Los receptores propios del mod en la raíz de la ventana sí ceden con `enabled` (sondas B y C1).

Consecuencias para la asignación elegida:

- **Ctrl+Espacio en la casilla nativa**: probado, sin uso nativo ni del mod en otros contextos
  (`_ctrl_space`). Es la tecla para marcar/desmarcar.
- **Ctrl+Intro (`_ctrl_return`) ya lo usa el mod en el menú principal**: `tools/campaign_start.py`
  (Empezar por Ctrl+Intro) y las acciones irreversibles del motor de hojas
  (`sheet_engine.py:1051` y `1441`). Ponerlo en un control **nativo** de Configuración puede
  robarlo en el menú principal y romper Empezar. Propuesta:
  - Ctrl+Intro solo en **receptores propios** de la raíz de la ventana, para lo que tiene función
    llamable: «Guardar y cerrar» (`SaveAndClose`), «Descartar cambios» (`Restore`) y, si se
    quiere, cambiar de página (`SettingsPage.OnClick`).
  - El botón nativo «Reiniciar consejos reactivos» no tiene función llamable: o lleva
    **Ctrl+Espacio** como la casilla (misma tecla para «activar» un control nativo), o
    Ctrl+Intro tras una sonda que demuestre que no lo roba en el menú principal ni en la
    selección de personaje. Decidir con el jugador.
- Antes de entregar cualquier atajo en esta ventana: comprobar Intro en Continuar y Nueva partida,
  y Ctrl+Intro en Empezar.
- Ceder el Intro de «Vale» con `enabled` mientras el teclado accesible esté activo, para que un
  Intro no guarde y cierre (como planteó 0.3.3).
- Espacio solo **no**: en la partida pausa el juego y la ventana oculta podría quedárselo.
- Re Pág/Av Pág son `zoom_out`/`zoom_in`, como en F1 y en el menú de pausa.

## Diseño propuesto (para decidir y probar)

- **Hoja de la capa `pause`** junto a `pause_save` y `pause_load` (`campaign_sheets.SHEETS`),
  apertura con `And(IsPauseMenuShown, pause_submenu = 'settings')`, que el juego ya fija.
  Reutilizar del motor de hojas: cursor en variable, productor visible solo en la fila enfocada,
  categorías con Re Pág/Av Pág, `section_edges` (Ctrl+Inicio/Fin), Mayús+V con
  `PdxSetting.GetTooltip`, Alt+V, emisor único, contrato en el manifiesto y compañera genérica.
- **Diferencia con F1:** las filas no salen de un modelo de datos (`Rows(...)`) sino de widgets que
  el código crea en el `dynamicgridbox` `settings`. Hace falta un segmento `Custom` que cuelgue
  productores de cada tipo `jomini_setting_*` (con `trigger_when`, sin ciclos propios) y una
  **ronda de recogida** desde `meta_info` que numere los ajustes (ordinales unarios de 0.3.3:
  `aac_cfg_t<n>`, `aac_cfg_k<n>`, `aac_cfg_count`), repetida al abrir y al cambiar de página.
- **Identidad (contrato):** 0.3.3 reconocía el ajuste por su título traducido, lo que incumple el
  contrato. Alternativas:
  1. Tipo de los elementos de `AccessSettingsOrder` (investigar primero).
  2. `game/settings_layout.txt`: claves en orden por página y categoría (Partida 29, Gráficos 42).
     La sonda vio 25 en Partida: averiguar si los ocultos (`ShouldShow` falso) se crean igual,
     para que el ordinal de creación case con la clave. Audio (5 volúmenes) no está en el archivo:
     lo crea el código.
- **Secciones:** Partida tiene 10 categorías (Idioma, Partidas guardadas, Ayuda emergente,
  Controles de juego, Tutorial, Retratos, Eventos, Experiencia, Multijugador, Cuenta), Gráficos 8
  (Pantalla, Estilo, Interfaz, Calidad, Mapa y tres Avanzados) y Audio 2 (General, Efectos de
  sonido específicos). Páginas: 1, 2 y 3 nativos (`MenuShortcut`) anunciados como `NativeKey`, o
  receptores propios con `SettingsPage.OnClick`.
- **Listas (Izquierda/Derecha):** segmentadas con todas sus opciones; desplegables con tabla de
  claves. Tablas verificadas en 0.3.3: «Mostrar atajos de opciones de eventos»
  (`ONLY_TOOLTIPS`, `OPTIONS_AND_TOOLTIPS`, `NOWHERE`), «Intervalo de autoguardado», «Modo ayuda
  emergente», resaltado del señor supremo y «Fronteras costeras» (claves de formatos distintos:
  `MONTHLY`, `SETTING_TOOLTIP_MODE_LOCK_ON_TIMER`, `screen_edge_scroll_mode_free`, `OPTION_HIGH`).
  **Idioma** usa claves `l_<idioma>` (`l_spanish`, posición 4): la tabla puede salir de las
  carpetas de localización, comprobando el orden con `GetEnumIndex`. Resolución, modo de
  pantalla, monitor y tarjeta gráfica no se pueden tabular: solo lectura. Antes de elegir,
  comprobar que la opción actual es la esperada en esa posición (como 0.3.3).
- **Deslizadores (Izquierda/Derecha):** solo lectura salvo que funcione el experimento pendiente
  de 0.3.3, nunca probado: enlazar el `value` de la barra a una variable (en «Velocidad de
  desplazamiento», ±5) y observar si el código aplica el cambio al ajuste (`scroll_speed` en
  `pdx_settings.txt` y el valor formateado). Si falla, anunciar «Este deslizador no se puede
  cambiar con el teclado». Afecta a los cuatro retardos de ayuda emergente, la velocidad de
  desplazamiento, la **escala de la interfaz** y los **volúmenes de Audio**.
- **Escape:** nativo, guarda y cierra; anunciarlo («Configuración guardada», más el aviso de
  reinicio si `RequireRestart`). Ofrecer «Descartar cambios» y «Guardar y cerrar» como elementos
  finales con Ctrl+Intro.

## Primeros pasos de la nueva sesión

1. Leer `AGENTS.md`, este documento y los tres archivos de la rama citados arriba.
2. Comprobar la versión instalada (1.20.1.2 frente a la 1.20.0.x de las sondas) y que
   `setting_types.gui` y `settings_layout.txt` no cambiaron (hashes del generador).
3. Proponer al jugador una sonda pequeña, sin accesibilidad todavía, que responda:
   - si Ctrl+Espacio en la casilla nativa sigue funcionando y si roba la tecla fuera de la
     ventana;
   - si Ctrl+Intro en el botón nativo de acción roba Empezar en el menú principal;
   - el tipo de los elementos de `AccessSettingsOrder`;
   - si los ajustes con `ShouldShow` falso se crean (ordinales frente a `settings_layout.txt`);
   - el `value` enlazado del deslizador;
   - qué `enabled` gana en la X durante el foco de evento.
4. Con las respuestas, decidir con el jugador el alcance (solo menú de pausa, o también
   Configuración desde el menú principal, donde el emisor es `shortcut_diagnostics.transport()`) y
   construir la hoja.

## Pendiente de decidir con el jugador

- Tecla del botón nativo «Reiniciar consejos reactivos» (Ctrl+Espacio o Ctrl+Intro tras sonda).
- Páginas con 1/2/3 nativos o con teclas propias.
- Alcance: menú de pausa primero o también el menú principal.
- Si Escape debe seguir guardando (fiel al juego) con «Descartar cambios» en el recorrido.
