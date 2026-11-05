# Configuración accesible desde el menú de pausa (0.6.24)

Estado: **implementado y comprobado técnicamente; sin probar por el jugador.** Parte de
[evaluacion-configuracion-2026-11-06.md](evaluacion-configuracion-2026-11-06.md) y de las sondas 0.3.2
(rama `trabajo/menu-pausa-0.3.3`, `docs/sonda-menu-pausa-0.3.2.md`). Módulo nuevo `tools/settings_sheet.py`
(hoja `pause_settings`, `AACST1`, prefijo `aac_cfg_`, capa `pause`, `submenu='settings'`) y pruebas en
`tests/test_settings_sheet.py`.

## Decisiones del jugador (6 de noviembre de 2026)

- **Alcance:** solo Configuración abierta desde el menú de pausa (Escape en la partida). En el menú principal sigue nativa.
- **Escape** guarda y cierra como el juego; se dice «Configuración guardada» (y el aviso de reinicio) al volver al menú.
- **Páginas:** las teclas **1, 2 y 3** nativas. Re Pág/Av Pág cambian de **categoría**.
- **Botón «Reiniciar consejos reactivos»:** Ctrl+Espacio, como las casillas.

## Teclas

| Tecla | Acción |
|---|---|
| Intro en «Configuración, tecla 0» del menú de pausa (o la tecla 0) | Abre la ventana. Dice «Configuración. Partida. Idioma. Idioma, Español». |
| Arriba / Abajo | Ajuste anterior / siguiente de la página. Al cruzar de categoría se dice su nombre. En el borde se repite. |
| Re Pág / Av Pág | Categoría anterior / siguiente. |
| Inicio / Fin | Primer / último ajuste de la página. |
| Izquierda / Derecha | Lista de opciones: opción anterior / siguiente. Deslizador: ver «Límites». |
| **Ctrl+Espacio** | Marca o desmarca una casilla; pulsa el botón de acción («Reiniciar consejos reactivos»). |
| **Ctrl+Intro** | Guardar y cerrar (lo mismo que Escape, la X y «Vale»). |
| Alt+V | Repite el ajuste. |
| Mayús+V | Lee el tooltip del ajuste. |
| 1, 2, 3 | Páginas Partida, Gráficos y Audio (nativas). Al cambiar se dice «Pestaña Gráficos. Pantalla. …». |
| Escape | Nativo: guarda y cierra. |

**Intro ya no hace nada dentro de Configuración:** «Vale» (que lleva Intro por su tipo y Escape por `close_window`) se deshabilita
mientras la hoja está abierta; Escape y la X (que llevan el mismo `close_window`) siguen cerrando. Por eso Ctrl+Intro es el «guardar y cerrar».

Cada cambio de valor se anuncia (solo el valor nuevo: «activado», «Todos los meses»). Una lectura dice título, valor y, si procede,
«requiere reiniciar»; las casillas dicen «activado» o «desactivado»; el botón, «botón, tecla Control Espacio».

## Cómo funciona (lo que las sondas obligan a hacer así)

1. **Ningún ciclo `wait`/`step` dentro de la ventana** (se crea oculta en el menú principal y nunca corrieron). Los productores de los
   tipos de ajuste usan solo estados `trigger_when`. El único ciclo es el conductor de la ronda de recogida en `meta_info`.
2. **Todo texto de Configuración es `CUTF8String`**: pasa por `GetString_CUTF8String`. Una prueba exige la conversión en cada línea
   generada.
3. **Atajos solo donde es seguro.** Un atajo en un control nativo se queda la tecla en el menú principal aunque `enabled` sea falso
   (0.3.3: con Intro, Continuar y Nueva partida dejaron de responder). Los únicos atajos sobre controles nativos son **Ctrl+Espacio** en
   la casilla y en el botón de acción; Ctrl+Espacio no lo usa nada más. El resto son receptores propios de la raíz de la ventana, que
   ceden con `enabled` (sondas B y C1). Izquierda/Derecha solo dejan una petición (`aac_cfg_step`); la ejecutan, con `trigger_when`, los
   widgets de la lista enfocada. Ningún receptor ni control con atajo está habilitado fuera del menú de pausa (prueba de generación).
4. **Cursor por ordinales.** Al abrir y al cambiar de página, una ronda de recogida (0,3 s tras la petición, dura 0,2 s) numera los
   ajustes visibles con ordinales unarios (`aac_cfg_t<n>` título, `aac_cfg_p<n>` anterior; cada categoría llega *después* de sus
   ajustes: `aac_cfg_k<n>`, `aac_cfg_kp`, `aac_cfg_kn`). El ajuste enfocado se reconoce por su título (`aac_cfg_title`).
5. **Lectura con la firma de las hojas.** Cada tipo de ajuste lleva un productor propio (casilla, deslizador, botón, texto, lista
   desplegable y segmentada) que publica cuando cambia la firma (generación, ordinal y detalle) en el buzón `aac_pause_settings_outbox`,
   igual que `Sheet.producer` pero sin ciclos. Los avisos cortos (valor nuevo, «Sin más opciones») salen por el `said` del motor.
6. **Cierre.** `_hide` deja «Configuración guardada. [Algunos ajustes no tendrán efecto hasta que reinicies el juego.]» en
   `aac_cfg_saved`; la fila «Configuración» del menú de pausa lo antepone al releerse al cerrar la ventana y la propia hoja lo borra a
   los 1,5 s. La fila queda enfocada al abrir Configuración (también con la tecla 0).
7. **Eventos debajo.** `event_accessibility.block_background` trata `gui/settings/setting_types.gui` como el menú de pausa
   (`Or(IsPauseMenuShown, …)`): sin esto, con un evento enfocado, Escape y los receptores propios quedarían deshabilitados.

## Límites conocidos

- **Identidad por título traducido.** El contrato pide no identificar por texto; las sondas no dieron otra identidad (los elementos de
  `AccessSettingsOrder` no son `PdxSetting`). Dos ajustes con el mismo título en una página se confundirían. Pendiente: comprobar
  en el juego que no hay títulos repetidos por página.
- **Deslizadores: solo lectura** (cuatro retardos de ayuda emergente, velocidad de desplazamiento, escala de la interfaz y volúmenes de
  Audio). El atajo llega a la flecha pero la barra solo avanza con el ratón y no hay función de script que fije un valor. Izquierda/Derecha
  dicen «Este deslizador aún no se puede cambiar con el teclado». **Experimento incluido (sin probar)**: en «Velocidad de desplazamiento»
  la barra se enlaza a una variable y Derecha/Izquierda intentan ±5; si el código aplica el cambio se oye el valor nuevo, y si no, a los
  0,6 s «El deslizador no cambió».
- **Listas con tabla de claves:** Mostrar atajos de opciones de eventos, Intervalo de autoguardado, Modo ayuda emergente, Resalte del señor
  supremo y Fronteras costeras (antes de elegir se comprueba que la opción actual es la esperada en esa posición), y las **segmentadas**
  con todas sus opciones. **Idioma, Modo de pantalla, Resolución, Monitor y Tarjeta gráfica** dicen «Esta lista aún no se puede cambiar con
  el teclado» (sus claves no están en archivos del juego). Si el ratón abre un desplegable, sus claves se aprenden.
- **Campos de texto** (si hubiera alguno): solo lectura.
- **«Descartar cambios»** (`JominiSettingsWindow.Restore`, solo con `HasChanged`) no tiene tecla en esta entrega.
- **«Reiniciar consejos reactivos»** abre una confirmación propia del juego (`HasOpenResetReactiveTutorialPopup`): la hoja la lee y se
  calla mientras está abierta; Intro acepta y Escape cancela con sus teclas nativas.
- **Escape con un evento enfocado debajo:** la X de la cabecera recibe dos `enabled` (el de la ventana y el de `buttons.gui`, que el mod
  condiciona al foco de eventos); no se sabe cuál gana. Si Escape no cerrara con un evento debajo, es esto.

## Qué revisar tras la prueba

`reader.jsonl` (mensajes `AACST1`, avisos `nativekey`), `error.log` (propiedades no válidas o funciones de datos en `setting_types.gui`),
`debug.log` (`console.cpp:1245`). **Antes de dar la entrega por buena:** Intro en Continuar y Nueva partida del menú principal, y
Ctrl+Intro en Empezar (regresión de 0.3.3: no deben cambiar); abrir y cerrar Configuración dos veces; Gráficos y Audio con 2 y 3.

## Prueba para el jugador

1. `dev_install.bat` y `start.bat`; cargar la partida con Continuar.
2. **Escape**, **Abajo** hasta «Configuración, tecla 0», **Intro**: «Configuración. Partida. Idioma…».
3. **Abajo** varias veces, **Av Pág**, **Re Pág**, **Fin**, **Inicio**, **Mayús+V** y **Alt+V** en algún ajuste.
4. En «Mostrar DLC de evento» (categoría Eventos): **Ctrl+Espacio** dos veces.
5. En «Mostrar atajos de opciones de eventos»: **Derecha** e **Izquierda**.
6. En «Velocidad de desplazamiento»: **Derecha** y **Izquierda** (el experimento).
7. En «Idioma»: **Derecha** (debe decir que no se puede).
8. **2** (Gráficos) y **3** (Audio); recorrer con Av Pág; **1** (Partida).
9. En «Reiniciar consejos reactivos»: **Ctrl+Espacio** (se lee la confirmación) y **Escape** (cancela).
10. **Ctrl+Intro** (o Escape): «Configuración guardada. Configuración, tecla 0».
11. Salir al menú principal y comprobar **Intro** en Continuar y Nueva partida.

## Primera prueba del jugador (6 de noviembre de 2026, 01:36–01:47; `reader.jsonl`, `error.log`, `debug.log`)

Sin errores del mod ni `console.cpp:1245`; 194 mensajes AACST1 aceptados. **Confirmado por el registro:** abrir con Intro («Configuración. Partida. Idioma…»),
recorrido de las tres páginas con Arriba/Abajo, Re Pág/Av Pág, cambio de categoría dicho, Mayús+V (tooltips completos), Alt+V, 1/2/3 («Pestaña Gráficos. Pantalla…»),
**Ctrl+Espacio** en una casilla (Sincronización vertical: «desactivado»), **listas** con Izquierda/Derecha (autoguardado, modo de ayuda emergente, atajos de eventos,
con «Sin más opciones» en los bordes), listas sin tabla («Esta lista aún no se puede cambiar») y «Configuración guardada. Configuración, tecla 0.» al cerrar con Escape.

- **El experimento del deslizador funcionó.** Izquierda en «Velocidad de desplazamiento» pasó 50% → 45% → 40% y `pdx_settings.txt` guardó `scroll_speed = 40`: enlazar el
  `value` de la barra a una variable basta para que el juego aplique el cambio. **Fallo:** tras cada cambio se oía «El deslizador no cambió» (el aviso de 0,6 s no se
  cancelaba al observar el cambio). Corregido: el vigilante de valor limpia la petición y el aviso solo sale si no hubo cambio («Sin cambio: límite del deslizador»).
- **Deslizadores ampliados** (`NUDGE_STEPS`): velocidad de desplazamiento (±5), los cinco volúmenes de Audio (±0,05: se guardan de 0 a 1) y los cuatro retardos de ayuda
  emergente (±0,05 s). **Escala de GUI y de renderizado quedan de solo lectura** (unidad desconocida; un paso mal calculado dejaría la interfaz inservible).
  **Sin probar** los volúmenes y los retardos: oír el valor nuevo y que no se salga de rango.
- **Sin probar aún:** Ctrl+Intro, «Reiniciar consejos reactivos» con Ctrl+Espacio y su confirmación, Intro en el menú principal tras salir.
- **Sin tabla de claves** (lo dijeron en el recorrido): preajuste de calidad, reproductor, filtrado de texturas, FPS máximo, objetos del mapa, calidad de malla, muestreo
  múltiple, modo de pantalla, resolución, idioma… Siguen de solo lectura.
- «Configuración guardada» llegó dos veces al mismo tiempo (una con la generación de la ventana, rechazada en silencio, y otra aceptada): se oyó una sola vez.

## Segunda prueba del jugador (6 de noviembre de 2026, 02:00)

Sin errores del mod ni `console.cpp:1245`. **Confirmado:** volúmenes de Audio con Izquierda/Derecha en pasos de 5% (General, Música, Ambiente: 100% → 0% y 50% → 80%, el valor nuevo se oye);
Ctrl+Espacio en casillas (varias veces, alterna «activado»/«desactivado»); «Reiniciar consejos reactivos» con Ctrl+Espacio lee la confirmación («Intro acepta y Escape cancela») y Escape cancela y vuelve
al botón; Escala de GUI y listas sin tabla dicen que no se pueden cambiar; reapertura en la última página con «Configuración guardada» al cerrar.
**Límite observado:** con pulsaciones muy seguidas (mantener la flecha) solo avanza un paso cada ~0,6 s y las demás se pierden; a veces sale «Sin cambio: límite del deslizador» sin haber llegado al límite.
**Sin ver:** Ctrl+Intro, retardos de ayuda emergente, Intro en el menú principal tras salir.

## Tercera prueba del jugador (6 de noviembre de 2026, 02:16): deslizadores con la tecla mantenida (comportamiento aceptado)

Sin errores del mod ni `console.cpp:1245`. El falso «Sin cambio» desapareció. **Comportamiento conocido, aceptado por el jugador (se deja como está):** al **mantener** Izquierda o Derecha en un deslizador llegan unas 30 pulsaciones por segundo,
pero el juego aplica el valor de la barra con retraso (un cambio ocupa más de un segundo) y las demás se descartan: el valor sube o baja un solo paso (5%, o 0,05 s en los retardos) cada 1–4 s y, mientras tanto, **suena muchas veces
como si cambiara con rapidez** aunque el valor solo cambie 5% o 10%. Con la 0.6.24 final los receptores de Izquierda y Derecha se deshabilitan mientras hay un cambio en curso (petición de paso o deslizador pendiente, `idle` en
`settings_sheet.receivers`); no se pudo comprobar con el registro si eso reduce el sonido (el origen —el botón propio o la barra del juego— sigue sin determinarse). Para cambiar un deslizador con comodidad hay que **pulsar**
la flecha una vez por paso. Alternativas descartadas por el jugador: Ctrl+flecha con pasos de 20% y un paso mayor.
