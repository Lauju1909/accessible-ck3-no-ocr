# Generador para CK3 1.20.0.3 — 0.1.18 experimental

Contrato actualizado el 3 de octubre de 2026 contra la instalación Steam local.
El descriptor declara `supported_version="1.20.0.3"` y el manifiesto incluye
`game_version`. El generador comprueba `rawVersion` del launcher y conserva
la verificación SHA-256 exacta; no admite automáticamente otras versiones.

**Resultado:** generación e instalación de 0.1.18 completadas en el perfil
existente de OneDrive. Pasan **127 pruebas Python y 21 de instalación aislada**.
Se releyeron los archivos instalados y se compararon con los hashes del recibo.
No se arrancó CK3. [Evidencia](evidencia/compatibilidad-1.20.0.3.json).

## Revisión del contrato

- `game_rules.gui` y `window_dlc_info.gui` conservan sus hashes de la base anterior.
- Se actualizaron los hashes comprobados del ejecutable, menú principal,
  Nueva partida, botones compartidos, atajos, reglas, DLC y escenarios.
- Se conservan los 15 controles físicos del menú principal (once opciones
  lógicas) y sus callbacks. El generador comprueba las acciones de Nueva partida,
  selección de colecciones, edición de reglas y protección de Empezar.
- Hay 85 reglas, cuatro más: `branched_rite_amount`, `branched_rite_frequency`,
  `heresy_outbreak_frequency` y `northeast_asia_nomad_region`.
- Hay 30 identidades DLC; se añade `dlc_030`. Los tres grupos contienen ahora
  20 escenarios y 102 identidades de personajes visibles definidos. Se añade
  `bm_867_christianity`; el máximo de escenarios por grupo pasa de siete a ocho.
  Estos recuentos proceden de definiciones, no de una sesión viva nueva.

Las pruebas de inventario se actualizaron a estos datos observados. Tres pruebas
adicionales comprueban aceptación del contrato exacto y rechazo tanto de versión
antigua como de archivo alterado con versión correcta.

## Generación y perfil

```powershell
python -B tools/build_mod.py --output out/reglas-0.1.18
python -B -m unittest discover -s tests -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
```

La API de Documentos apunta ahora a `C:\Users\alfre\Documents`. El perfil usado
en la sesión del jugador sigue en OneDrive. Para actualizar y arrancar ese mismo
perfil, pasar explícitamente `-UserDir`; no trasladar partidas ni preferencias:

```powershell
.\dev_install.bat -UserDir "C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III"
.\dev_start.bat -UserDir "C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III"
```

El arranque regenera una sesión e instala antes de ejecutar CK3. Las pruebas
técnicas no confirman el despacho físico de Inicio/Fin/Re/Av Pág ni la voz de los
contenidos nuevos. Los 41 errores de descripción de la sesión anterior siguen
pendientes y esta migración no los corrige.
