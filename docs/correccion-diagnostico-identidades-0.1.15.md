# Corrección de diagnóstico e identidades — 0.1.15 experimental

## Evidencia de entrada

El jugador no percibió fallos durante la sesión viva de 0.1.14
`0cf89488-ced5-490d-a39c-1ecbe95f6267`. El registro confirma apertura y cierre de
Reglas y DLC, recuperación de Opciones, 67 emisiones Tolk aceptadas y validación
de las 29 identidades de DLC.

La revisión encontró dos defectos relacionados con esta implementación:

- AACD1 produjo 41 errores `Ventana AACD1 inválida.` porque su frontera de
  entrada solo aceptaba `main`, `tutorial` y `bookmarks`.
- Reglas emitió `begin` con 81 filas, pero ninguna fila ni `end`. El productor
  construía una sola expresión anidada con las 81 comparaciones. DLC, con 29
  candidatos, sí completó todas sus filas y la validación.

Los 128 errores de referencias persistentes del motor preceden la apertura de
ambas ventanas y mencionan contenido ajeno al mod. No forman parte de esta
corrección.

## Cambios

`companion/gui_diagnostics.py` acepta las ocho ventanas del contrato actual:
vacía, menú principal, bienvenida, Nueva partida, Reglas, preajustes, DLC e
información de DLC. Los valores ajenos siguen rechazándose en la frontera.

`tools/identity_gui.py` conserva la comparación por objetos del motor, pero para
inventarios grandes la reparte en bloques de hasta 24 candidatos. Cada fila
acumula cero, una o varias coincidencias antes de emitirla; por tanto mantiene
los resultados `unknown`, `known` y `ambiguous` sin elegir silenciosamente la
primera coincidencia. El modelo, generación, contexto y buzón se revalidan en
cada fase. DLC conserva el recorrido corto que ya funcionó en el motor.

## Comprobación técnica

```powershell
python -m unittest discover -s tests -p 'test_*.py'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
git diff --check
```

Resultado: 101 pruebas Python y 21 pruebas de instalación aislada aprobadas;
compilación sintáctica de los cuatro archivos Python tocados aprobada. La prueba
nueva cubre las ventanas modales admitidas y exige que 81 candidatos se dividan
en cuatro bloques acotados.

Estado: **implementado y comprobado técnicamente**. La sesión de 0.1.14 confirma
el recorrido de ventanas, pero no confirma esta corrección. Falta abrir Reglas en
0.1.15 y observar 81 filas, `end`, una validación válida y ausencia de errores
AACD1 antes de habilitar acciones sobre reglas.

La versión se instaló en el perfil habitual con la sesión
`5ec15c3b-d330-4a60-b5b2-fb4195aaebd0`, estando CK3 cerrado. Los hashes y el
recorrido de validación quedan en
[`evidencia/correccion-diagnostico-identidades-0.1.15.json`](evidencia/correccion-diagnostico-identidades-0.1.15.json).
