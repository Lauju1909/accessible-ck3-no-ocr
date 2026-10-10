# Sonda: Intro deja de responder en el menú principal (10 de octubre de 2026)

Estado: **causa localizada con pruebas físicas del jugador.** `main` sigue en 0.3.1
sin cambios de código; el trabajo del menú de pausa está en la rama
`trabajo/menu-pausa-0.3.3` (docs/menu-pausa-configuracion-0.3.3.md en esa rama).

## Síntoma

Con 0.3.3 instalada, en el menú principal Intro no activaba Continuar ni Nueva
partida: el contador de `main_continue_enter`, `main_new_enter` y de las
protecciones `main_confirm_guard`/`main_alt_guard` quedaba en 0 (nadie del mod
recibía la tecla). Las flechas sí funcionaban. Dos correcciones a ciegas
(condición `enabled` de la casilla; retirar el atajo del desplegable) no
bastaron. Volver a 0.3.1 lo resolvió.

## Comparación de salidas

Con la sesión normalizada, 0.3.3 solo cambiaba `frontend_main.gui` (38
variables más que limpiar al volver al menú: 185 órdenes en el `_show`),
`frontend_ingame_menu.gui`, `settings/setting_types.gui` y `hud.gui`.

## Pruebas (cada una es 0.3.1 más un solo cambio)

| Sonda | Cambio | Continuar / Nueva partida |
|---|---|---|
| A | Limpieza de las 38 variables en el menú principal (185 órdenes) | funcionan |
| B | Un botón propio invisible con `shortcut = confirm`, siempre deshabilitado, en la raíz de `jomini_settings_window` | funcionan |
| C | Los cuatro atajos Intro de 0.3.3, copiados literalmente: dos receptores en la raíz del menú de pausa y Intro en la casilla (`setting_bool_cb`) y el botón de acción (`setting_callback_button`) nativos de Configuración | **fallan** |
| C1 | Solo los dos receptores de la raíz del menú de pausa | funcionan |

## Conclusión

Un atajo en los **controles nativos de Configuración que crea el código**
(casilla, botón de acción; y presumiblemente el desplegable) se queda con la
tecla en el menú principal **aunque su `enabled` sea falso**, porque la ventana
existe oculta allí. Los receptores propios del mod con Intro y `enabled` falso
no lo hacen, tampoco dentro de esa ventana ni en el menú de pausa. Hipótesis no
comprobada: el código gobierna el estado habilitado de esos controles y anula el
`enabled` de la GUI.

**Regla:** no poner `shortcut` en controles nativos creados por el código de
Configuración (`setting_bool_cb`, `setting_callback_button`, el desplegable de
`jomini_setting_enum`, las flechas del deslizador). Antes de entregar un atajo
en una ventana que existe oculta en el menú principal, comprobar Continuar y
Nueva partida.

Nota: en la sonda 0.3.2 la casilla llevó Ctrl+Espacio y la flecha del
deslizador Ctrl+Izquierda/Derecha sin daño visible, pero esas teclas no tienen
uso en el menú principal; no prueba que su `enabled` funcionara.

## Consecuencia para el menú de pausa

- El menú de pausa puede llevar sus receptores de Intro en su raíz (C1).
- Marcar casillas y pulsar el botón de acción de Configuración con el teclado
  necesita otra vía: no hay función de script para cambiar un ajuste booleano y
  el atajo en el control nativo queda descartado.
