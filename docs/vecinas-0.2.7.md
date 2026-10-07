# Vecinas 0.2.7: Ctrl+Mayús+1…0

Estado: **implementado y comprobado técnicamente; pendiente de prueba física.**

## Prueba de la sonda con Ctrl+Mayús+1 (run 0eaa2311)

Partida nómada en Itil (cumana, Tengrismo). Confirmado: Alt+X con la capital;
Ctrl+Mayús+1 anuncia «Uzen, norte» y la segunda pulsación abre su vista, que
se anuncia; desde la vista se encadenan Jecato de Jambalar y Jecato de Samar
(noreste); Alt+X lee cada vista. Sin colisiones de claves ni errores de
protocolo; un `console.cpp:1245` en el menú.

Observado: entre 03:48:29 y 03:48:46 UTC dos Alt+X y un Ctrl+Mayús+1 no
respondieron y otro llegó unos 8 s tarde; después todo fue inmediato. Ya pasó
en la sonda anterior al abrir la vista por primera vez; esta vez sin abrirla.
Causa no demostrada. Dos veces la segunda pulsación solo repitió el anuncio y
hizo falta una tercera: probablemente se soltó Ctrl o Mayús entre ambas, lo que
desarma por diseño.

## Diseño

- Diez receptores `_ctrl_shift_1…_ctrl_shift_0` en `hud.gui`, con `enabled`:
  partida de un jugador, foco Campaña, sin menú de pausa, Ctrl+Mayús sin Alt.
  Ninguna GUI de CK3 usa esas combinaciones.
- Pulsar una cifra la arma y pide `neighbor`; la misma cifra armada pide
  `select`; otra cifra arma la nueva. Soltar Ctrl o Mayús desarma.
- Un productor por casilla en la capital (`hud.gui`) y otro en la vista
  (`window_county_view.gui`), excluyentes por `county_view_open`. La selección
  se resuelve en el productor con datos vivos, de modo que una segunda pulsación
  rápida abre igualmente; si la casilla es mar o está vacía, se anuncia.
- Datos: para cada casilla, tres textos de provincia (`AAC_PROVINCE_TARGET_N`,
  `_BARONY_N`, `_DIRECTION_N`) con una entrada por condado que tiene vecina en
  esa casilla (unos 5 MB). Valores técnicos: clave de condado o de mar,
  baronía capital o `none`, rumbo con `:mar` (estrecho) o `:sea` (mar).
- Claves de localización: una por valor distinto (7.151), con MurmurHash3 x86
  de 32 bits frente a las 332.206 claves del juego; sin colisiones.
- Nombres: condado con `GetTitleByKey(...).GetNameNoTooltip` («Condado de …»);
  mar con `Localize(clave)`. Ambos reciben siempre claves válidas porque
  `Select_CString` no cortocircuita.
- Anuncios: «Condado de Maguncia, norte.», «…, por mar.», «Estrecho de Dover,
  noreste.», «Estrecho de Dover no se puede seleccionar.», «Sin vecina en esa
  posición.». Alt+X: condado, cultura, rito y gobernante («tú» si es propio).

## Qué debe confirmar la prueba

1. Ctrl+Mayús+1…9 y 0 desde la capital y desde la vista: nombre y rumbo en el
   orden horario.
2. Segunda pulsación de la misma cifra abre la vista; otra cifra cambia de casilla.
3. Un condado costero: mar anunciado y no seleccionable; cifra sin vecina.
4. Sin `pdx_localize.cpp:267` ni errores de `customizable_localization` en
   `error.log`; anotar si la carga o las pulsaciones se notan más lentas.

## Prueba del jugador (run 33f3da96)

El jugador no encontró fallos. Partida en Irlanda: las diez casillas desde
Dubhlinn en orden horario con rumbos correctos, mares nombrados («Mar de
Irlanda», «Canal de san Jorge»), «Sin vecina en esa posición», y selección
encadenada Leinster > Ossory > Dubhlinn > Oriel con anuncio de la vista; Alt+X
lee la vista. `error.log` sin colisiones, sin errores de localización
personalizable ni `console.cpp:1245`; sin errores de protocolo. Pendientes
menores, aplazados por el jugador: zonas marinas homónimas en varias casillas,
selecciones que necesitaron más de dos pulsaciones y latencias de 2–4 s.
