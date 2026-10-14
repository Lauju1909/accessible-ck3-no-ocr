# Vista de ejército (F3) terminada — 0.4.4

Confirmado por el jugador el 15 de octubre de 2026 (runs fc08a29a, cf37e8ca, 88c65d4c y
924181a9). Cada ventana es una hoja del motor (`sheet_engine.py`) encima de F3.

## F3 (`military_sheet.py`, AACM1)

- Resumen: soldados, levas, caballeros, hombres de armas, mantenimiento, refuerzo mensual
  (Intro lo activa o desactiva), «Reclutar ejércitos», «Reclutar todos» (hombres de armas) y
  «Disolver todos», los tres con Ctrl+Intro (el botón nativo cede Intro y Alt+C).
- Pestañas Ctrl+1…3 (Tus tropas, ejércitos provinciales con gobierno administrativo,
  Mercenarios) y subpestañas Alt+1…3 (Mercenarios, Mercenarios especiales, Órdenes militares).
- Intro sobre «Levas», «Caballeros», un regimiento, «Crear regimiento» o una compañía o
  gobernante abre su vista; sobre una orden militar abre su título (el juego no tiene detalle).
- Filas de compañías con su coste o el tiempo que queda de contrato; órdenes con su coste.
  Ctrl+Intro contrata.

## Vistas

- Regimiento (`regiment_sheet.py`, AACRG1): tamaño, acantonamiento (sonda, Intro), aumentar,
  reducir y destruir con Ctrl+Intro, coste. Ver docs/sonda-acantonamiento-0.4.4.md.
- Caballeros (`knights_sheet.py`, AACKN1): lista, ficha con Intro, permiso con Ctrl+Intro.
- Crear regimiento (`maa_type_sheet.py`, AACMT1): tipos con coste; Ctrl+Intro crea.
- Levas (`levy_sheet.py`, AACLV1): vivas, máximo, mantenimiento, estadísticas.
- Detalle de tropas contratables (`hired_troop_sheet.py`, AACHT1): origen, líder, coste del
  contrato, Contratar, Reclutar, Prorrogar, regimientos.
- Mayús+V da las estadísticas de un tipo (`maa_stats.py`).

## Sin hacer

- Puntos de reunión (dependen del mapa) y opciones de automatización.
- Detalles menores: «181 Oro. por un contrato» (el coste del juego trae su punto) y el aviso
  falso «La ficha de personaje no respondió» al abrir la del capitán (run 924181a9).
- La compañía muestra el total de soldados, pero solo lista los hombres de armas: las levas
  de la compañía no aparecen como regimiento, igual que en la ventana del juego.
