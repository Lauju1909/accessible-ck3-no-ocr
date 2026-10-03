# Navegación rápida de reglas — 0.1.18 experimental

Actualización del 3 de octubre de 2026. Implementada en el código fuente y
comprobada mediante pruebas de lógica. **Actualización posterior: generada e
instalada para CK3 1.20.0.3**, con 127 pruebas Python y 21 de instalación aprobadas.
Pendiente de prueba física con teclado y lector.
Véase [la migración y el comando de arranque](compatibilidad-1.20.0.3.md).

## Resultado de la sesión anterior

El jugador confirmó recorrido, modificación y persistencia al reabrir en 0.1.17.
La sesión `046c7454-e28d-40c2-9a4f-6f76ae542a4d` contiene dos inventarios válidos
de 81 reglas (generaciones 3 y 5), 27 coincidencias de ocho reglas después de
Aplicar y ninguna discrepancia registrada. Las 256 salidas Tolk fueron aceptadas;
`reader.stderr.txt` está vacío. Esto acredita reapertura en la misma sesión,
no persistencia tras reiniciar el juego. [Evidencia](evidencia/validacion-reglas-046c7454-0.1.17.json).

Hay 41 errores de protocolo pendientes: 20 descripciones con caracteres de
control y 21 iconos no reconocidos (`conqueror_icon`: 9, `disaster`: 4,
`gold_icon`: 6, `government_type_adventurer`: 2). No declarar lectura completa.

## Teclado implementado

| Tecla | Resultado |
|---|---|
| Inicio | Primera regla. |
| Fin | Última regla; Abajo llega a Aplicar e Intro aplica. |
| Re Pág | Retrocede 20 reglas, con límite en la primera. |
| Av Pág | Avanza 20 reglas, con límite en la última. |

Cada regla incluye «Regla N de TOTAL» en su descripción. Los saltos conservan
el orden y la identidad del modelo vivo; no crean categorías nuevas ni alteran
ajustes. Desde la ayuda, Re/Av Pág entra en la primera regla; desde Aplicar o
Cerrar vuelve a la última. Los saltos permanecen dentro de las filas.

`tools/rules_navigation.py` genera receptores de atajo fijo con `enabled`
condicional. Se deshabilitan durante carga, edición o navegación pendientes,
con modificadores, contexto caducado o modal hijo. Los saltos de página se
consumen una sola vez en el receptor de la fila. El observador de teclado registra
estas cuatro teclas sin consumirlas ni producir entrada.

La instalación actual declara `_home`, `_end`, `_page_up` y `_page_down` en
`game/gui/shortcuts.shortcuts`. Inicio también tiene uso nativo para la capital;
Re/Av Pág, para zoom. El nuevo alcance se limita al modal Reglas de Nueva partida.
El arbitraje físico frente al motor sigue pendiente.

## Comprobaciones y bloqueo inicial resuelto

Pasan siete pruebas de navegación y cuatro del observador de teclado:

```powershell
python -B -m unittest discover -s tests -p test_rules_navigation.py -v
python -B -m unittest discover -s tests -p test_keyboard_trace.py -v
```

Cubren límites con 1, 19, 20, 21, 45 y 81 filas, llegada a Aplicar sin activarlo,
identidad, salto único, contexto cambiado, carga, edición, modal y modificadores.
Son pruebas del código generado en un evaluador, no del despacho físico de CK3.

Durante la preparación inicial, la instalación Steam declaró **1.20.0.3 (Crozier)** en
`launcher/launcher-settings.json`. El generador seguía contratado para **1.19.0.6**.
`python -B tools/build_mod.py --output out/reglas-0.1.18` rechazó correctamente
el hash de `game/gui/frontend_bookmarks.gui`. Ese rechazo quedó resuelto mediante
la revisión y actualización del contrato, conservando sus comprobaciones;
véase la migración enlazada arriba. La generación e instalación ya se completaron.

El registro revisado procede del perfil histórico de OneDrive indicado en la
evidencia. La API de Documentos resuelve ahora `C:\Users\alfre\Documents`;
comprobar el perfil efectivo antes de otro arranque de desarrollo.

Con el payload compatible instalado: abrir Reglas, esperar el inventario,
probar Inicio/Fin, Fin → Abajo → Aplicar, y Re/Av Pág en medio y en ambos extremos.
Verificar anuncio de posición y ausencia de cambios al navegar. Editar, Aplicar
y reabrir para comprobar que el recorrido existente permanece funcional.
