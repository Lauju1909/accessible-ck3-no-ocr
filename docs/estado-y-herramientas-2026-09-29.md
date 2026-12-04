# Estado y herramientas para continuar Alfred's Accessible CK3

**0.1.26:** corregida la restauración de selección durante carga tras Escape
y reducida la verbosidad de ficha. La sesión `7208a992` aporta campos vivos
y el fallo reproducido. [Diagnóstico y corrección](correccion-ficha-0.1.26.md);
pendiente de nueva validación física.

**5 de octubre, 0.1.25:** implementada e instalada la lectura del personaje
seleccionado por Alt+I, con campos y categorías. Pasan 167 pruebas Python y
23 de instalación/reversión. Pendiente de validación viva del nuevo atajo y
los datos; no equivale a ficha de campaña. Consultar
[implementación e instrucciones](ficha-personaje-0.1.25.md).

**5 de octubre: carga y Alt+D acreditados en ejecución del jugador.** La sesión
`1c6a0f84` de `0.1.24-character-callback-probe.1` muestra marca de carga de CK3,
contador 0/1/2 y dos callbacks por dos pulsaciones físicas, sin repetición.
Los tres avisos fueron aceptados por Tolk; logs de errores vacíos. El jugador
confirmó oír los tres. Siguiente paso: selección, identidad, nombre y
edad; la ficha y la recarga en caliente no quedan validadas por esta prueba.
[Evidencia y alcance](sonda-carga-personaje-2026-10-03.md).

**Selección de personajes confirmada el 3 de octubre en 0.1.24:** el jugador
confirmó poder seleccionar personajes en CK3 1.20.0.3. La sesión `64fe4fdb`
registra dos activaciones nativas y selección observada de Roberto «Frangópulo»
y Hasan Sabbah en `bm_1066_laamps` («Los exiliados errantes», 1066).
Las 54 salidas Tolk fueron aceptadas y los logs de errores estaban vacíos.
La corrección `GetLandedTitleTemplate` de 0.1.20 queda validada en este recorrido;
la ficha completa y Empezar siguen pendientes. Véase la confirmación posterior
en `docs/personajes-0.1.20.md` y `docs/evidencia/validacion-personajes-0.1.24.json`.


**Confirmación DLC 0.1.23 y ajuste 0.1.24, 3 de octubre:** el jugador confirmó
la voz del estado. Su sesión `be89ec54` valida 30 DLC, recorre 17 identidades y
registra 33 salidas Tolk aceptadas, sin errores de protocolo ni motor.
0.1.24 corrige un aviso espurio al entrar en la primera fila; pasan 145 pruebas
Python. No extender esta confirmación a Ironman, reapertura DLC o tecla mantenida.
[Evidencia del jugador](evidencia/validacion-dlc-0.1.23.json).

**0.1.23 instalada el 3 de octubre:** corregida la voz del estado DLC. La sesión
del jugador entregaba `value` correctamente, pero se omitía por el rol de texto.
Pasan 145 pruebas Python y 21 de instalación; verificados los 17 archivos del
perfil habitual. La confirmación posterior de la voz consta arriba.
[Diagnóstico](evidencia/dlc-estado-0.1.23.json).

**0.1.22 implementada e instalada el 3 de octubre:** conmutación de Ironman en
Opciones y lista DLC consultable con flechas y navegación rápida. Pasan 143
pruebas Python y 21 de instalación. La sonda del motor comprobó Ironman no/sí/no
y lectura de la última fila DLC en dos aperturas con mapas de 30 identidades;
no hubo errores GUI. Verificados los 17 archivos del perfil habitual de OneDrive.
Falta confirmación del jugador con teclado y lector. Véanse
[implementación](nueva-partida.md#implementación-conjunta-0122--ironman-y-consulta-dlc)
y [evidencia](evidencia/dlc-ironman-0.1.22.json).

**0.1.21 confirmada por el jugador el 3 de octubre:** corregido el temporizador GUI que invalidaba
la segunda apertura de Reglas. La sonda del motor confirmó ambas aperturas con
preparación local en menos de dos segundos. Pasan 133 pruebas Python y 21 de
instalación. El jugador confirmó que la reapertura y la carga ya funcionan; no
se atribuyen tiempos exactos a su confirmación.
Véase [reapertura y carga](reglas-reapertura-0.1.21.md).

**0.1.20 implementada e instalada:** el adaptador de personajes utiliza ahora
`GetLandedTitleTemplate`, verificada en el volcado de CK3 1.20.0.3. Pasan
129 pruebas Python y 21 de instalación. La selección quedó confirmada después en el recorrido 0.1.24 descrito arriba. Véase [corrección y validación](personajes-0.1.20.md).

**Corrección 0.1.19:** la sesión `a72608d7` mostró 86 reglas vivas; el contrato
de 0.1.18 omitía un segundo archivo y bloqueaba toda la lista. Se incorporan
la regla y sus ajustes. Falta validación viva de la corrección. La función
`GetLandedTitpleTemplate` también falla en 1.20.0.3; personajes sigue pendiente.
Véase [diagnóstico y corrección](correccion-reglas-0.1.19.md).

**Actualización del 3 de octubre:** el jugador confirmó edición, Aplicar y
reapertura en 0.1.17; el log confirma ocho reglas y registra 41 errores de
descripción pendientes. 0.1.18 añade Inicio/Fin y saltos de 20 reglas en código,
con 11 pruebas enfocadas aprobadas. Posteriormente se migró el contrato a CK3
1.20.0.3 y se generó e instaló 0.1.18; pasan 127 pruebas Python y 21 de instalación.
Véase [compatibilidad, evidencia y arranque](compatibilidad-1.20.0.3.md). El estado
0.1.16 siguiente es la base confirmada anterior; ya no describe todo el código actual.

## Estado histórico de la base 0.1.16 revisada el 3 de octubre de 2026

Código revisado: commit `cc64223`, **0.1.16 experimental**. El [README](../README.md)
mantiene la matriz vigente. Las 103 pruebas Python pasaron de nuevo el 3 de octubre;
no se arrancó CK3 ni se revalidó la instalación viva en esa revisión.

Ya existen controles con estados/valores/acciones, colecciones y pila de ventanas
para las superficies declaradas. AAC5 transporta controles, AACW1 transiciones y
AACI1 observaciones de identidad, además de los formatos anteriores.
Selección de fechas/escenarios/personajes, descripciones y apertura/cierre de
Reglas/DLC tienen evidencia posterior a la auditoría inicial. El inventario vivo
de 81 reglas quedó comprobado en 0.1.16; el de 29 DLC ya funcionaba antes.
Las filas aún no se pueden recorrer ni editar mediante el adaptador.

La siguiente entrega propuesta es [editar una regla, aplicar y reabrir para
comprobar](nueva-partida.md#continuación-propuesta-reglas-editar-aplicar-y-reabrir).
Después siguen las demás opciones, fichas completas e inicio. Cargar y los otros
destinos también siguen pendientes. Escape del tutorial y los casos de robustez
requieren evidencia específica; no extenderles la de otros modales.

## Historial de versiones y auditoría del 29 de septiembre

Todo lo siguiente conserva el momento de cada investigación. Sus referencias
a «actual», «vigente», «último commit», instalación 0.1.4 y siguientes tareas
pertenecen al historial, no al estado del 3 de octubre. El inventario de
herramientas tampoco constituye una nueva comprobación de sus versiones.

**0.1.16: corregida la conversión del índice de categoría de reglas.** El contrato
exportado devuelve `CVector2i`; `IntToString` se sustituyó por
`GetString_CVector2i` en la captura y revalidación del contexto. Prueba de las 81
filas con tipos estrictos y cambio del segundo componente; registro explícito de
inventarios interrumpidos al cambiar de ventana. La sesión viva `761e4904`
confirmó 81 filas conocidas, finalización y validación correcta en unos 12
segundos, sin errores del lector ni del motor.
[Detalle](correccion-reglas-0.1.16.md).

La sesión `01d0c4a9` de 0.1.15 mantuvo Reglas abierta unos 31 segundos sin filas.
No quedó demostrada la causa atribuida al tamaño de las expresiones en el
apartado histórico siguiente. AACD1 y el inventario DLC sí quedaron comprobados.

**Corrección posterior: 0.1.15 instalada.** La prueba viva de 0.1.14 confirmó
apertura, cierre, lectura básica y recuperación del foco en Reglas y DLC. También
reveló que AACD1 rechazaba los nombres de las nuevas ventanas y que la expresión
monolítica de 81 reglas no emitía filas. 0.1.15 admite todas las ventanas del
contrato y divide la comparación de reglas en bloques de hasta 24 candidatos.
Pasan 101 pruebas Python y 21 de instalación aislada; falta comprobar en CK3 que
las 81 filas y la validación final llegan al receptor.
[Detalle](correccion-diagnostico-identidades-0.1.15.md).

**0.1.13 confirmada por el jugador:** añadida lectura de descripciones e iconos de todas las fechas del contrato actual. En la sesión `2fef4628`, el lector anunció las cinco descripciones de escenarios y los cinco personajes de 1066, incluidos los cinco estilos de vida. Matilda recibió una activación nativa y apareció seleccionada después. No hubo errores ni salidas Tolk rechazadas; Empezar permaneció protegido. Pasan 81 pruebas Python y 19 de instalación aislada. [Detalle](iconos-descripciones-0.1.13.md) y [evidencia viva](evidencia/validacion-jugador-0.1.13.json).

**0.1.12 corrige la regresión de lectura de 0.1.11:** la sesión `d8653aff` registró 25 errores de encuadre y ocho de caracteres de control, sin vistas de colección. Corregidos el separador del productor y el formato vivo del receptor, incluidos enlaces e icono de contenido especial de Temüjin/Yamuja. Pasan 79 pruebas Python y 19 de instalación aislada; reproducción en memoria: 47/47 mensajes aceptados. Pendiente de nueva ejecución y confirmación del jugador. [Detalle](correccion-descripciones-0.1.12.md).

**0.1.11 implementada y pendiente de validación viva:** las flechas anuncian la descripción evaluada después del nombre y estado de escenarios y personajes. Las fechas no tienen descripción propia en el contrato observado. AAC4 conserva párrafos y barras, acepta AAC3 anterior y rechaza texto oculto o sin resolver. Pasaron 76 pruebas Python y 19 de instalación aislada. No se instaló ni se arrancó CK3 durante esta implementación. [Detalles](lectura-descripciones-0.1.11.md).

**0.1.10 corregida y confirmada por el jugador:** en la sesión `b1ed1e3e` las seis confirmaciones de colecciones fueron absorbidas por el bloqueador porque el escaneo llenaba su buzón antes de incrementar el contador. Se invirtió ese orden y una regresión reproduce el fallo previo. La sesión `f02d457e` confirmó con teclado y lector dos activaciones de grupos, dos de escenarios y una de personaje, cada una con una sola llamada y estado seleccionado posterior; el bloqueador de Intro solo actuó sobre el resumen y Atrás recuperó Nueva partida. [Detalles](correccion-escaneo-0.1.10.md) y [evidencia](evidencia/validacion-jugador-0.1.10.json).

**Antecedente 0.1.9:** introdujo el receptor de Intro con atajo fijo y `enabled` condicional, pero su prueba viva falló por el orden del escaneo. 0.1.10 conserva la arquitectura y corrige ese defecto. [Implementación y fallo observado](activacion-colecciones-0.1.9.md).

**Corrección posterior 0.1.8 confirmada por el jugador:** la ejecución anterior `04f5e9c0` reveló cuatro flechas sin callback durante cargas y una carga media de 1,094 s por movimiento. La sesión nueva `464de9f6` registró 17 pulsaciones verticales, 17 callbacks y 17 movimientos en el mismo orden, con 0 pérdidas y latencia de publicación de 47–172 ms. Se alcanzaron las tres fechas, los cinco escenarios y los cinco personajes; todas las salidas Tolk fueron aceptadas y Atrás recuperó Nueva partida. [Implementación](navegacion-colecciones-0.1.8.md) y [evidencia viva](evidencia/validacion-jugador-0.1.8.json). No repetir la sonda de identidades `.4`.

**Actualización posterior: 0.1.7 experimental instalada.** El enlace de grupos, escenarios y personajes con el lector está implementado y comprobado en el motor mediante navegación interna: trece destinos visibles, selección preservada y retorno al menú. Pendiente de confirmación física con teclado y lector. [Recorrido y evidencia](lectura-colecciones-0.1.7.md). Las secciones históricas siguientes conservan su fecha y alcance.

**Estado vigente: 0.1.6 instalada y confirmada por el jugador con lector.** Intro cierra la bienvenida mediante el botón nativo, publica escenario/fecha y Atrás recupera Nueva partida; Intro sobre el resumen permanece bloqueado. La sesión `14910ed8` no contiene Escape, que sigue pendiente junto con los casos de robustez. [Implementación, regla de cesión y evidencia](cesion-atajos-0.1.6.md).

**Actualización posterior:** la prueba del jugador en **`e4398166`, 0.1.5 experimental**, identifica `bookmarks_confirm_guard` como receptor de Intro con Cerrar seleccionado y `bookmarks_escape_guard` como receptor de Escape. El cierre permanece en contador 0 y el modal sigue abierto. Está localizado el despacho a bloqueadores del mod; falta corregir su cesión y validar el cierre nativo. Las consultas de atajos vacías no diagnostican ausencia de asignación. Computer Use falló al inicializarse; la entrada y la captura proceden del jugador. Véase [evidencia viva de cierre](diagnostico-despacho-0.1.5.md). El inventario y la revisión siguientes conservan su alcance anterior.

Revisión del 29 de septiembre de 2026. Se contrastaron el código actual, la documentación histórica, la instalación de CK3, el manifiesto instalado, el diagnóstico compacto más reciente y las herramientas del equipo. Se ejecutaron las 30 pruebas Python existentes: todas aprobadas. CK3 estaba cerrado y NVDA abierto. No se arrancó el juego, no se instaló software ni se cambió el mod instalado.

**Conclusión vigente:** el despacho de Intro al cierre quedó resuelto al deshabilitar el receptor competidor mediante `enabled`. El siguiente alcance funcional son las fichas y el inicio del tutorial; antes conviene completar Escape y los casos de robustez. La lectura y navegación del menú no deben reconstruirse desde cero.

Evidencia compacta de esta revisión: [inventario y comprobaciones](evidencia/inventario-desarrollo-2026-09-29.json).

**Estado real del proyecto.**

La instalación sigue siendo CK3 **1.19.0.6 (Scribe)**, Steam build **23530548**, rama **public**. Se recalcularon y coincidieron los cinco hashes exigidos por `tools/build_mod.py`: ejecutable, menú principal, Nueva partida, plantillas de botones y atajos. Hay 373 archivos `.gui` bajo `game/gui`; esa cifra no mide pantallas accesibles.

El manifiesto del perfil habitual declara **0.1.4-experimental**, 15 variantes de controles para 11 opciones del menú, seis elementos de lectura adicionales y `test_navigation = false`. Documentos se resolvió mediante Windows a `C:\Users\alfre\OneDrive\Documentos`.

| Área | Estado y evidencia |
|---|---|
| Once opciones del menú, estados y anuncio inicial | Implementado, comprobado técnicamente y confirmado por el jugador con lector. Véase [corrección del recorrido](correccion-recorrido-menu.md). |
| Entrada en Nueva partida | Implementada sobre el botón original. La captura y el registro del jugador acreditan llegada al tutorial, pero el primer Intro de la última sesión no produjo transición y el segundo sí. Falta fiabilidad. |
| Título, introducción, recomendación y Cerrar del tutorial | Implementados; existen instantáneas y salidas de voz en el registro real. No equiparar esto con confirmación auditiva de todo el nuevo recorrido. |
| Cerrar el tutorial y volver al menú | Los callbacks internos superaron una sonda; **Intro y Escape fallaron en la prueba física del jugador**. El recorrido por teclado sigue sin completar. |
| Fichas e inicio del tutorial; selección completa de Nueva partida | Pendientes. Leer escenario/fecha no hace accesible toda la pantalla. |
| Cargar, Configuración y demás destinos | Sus opciones se anuncian en el menú; sus recorridos accesibles de apertura, lectura, acciones y retorno siguen pendientes. |
| Campaña, eventos, mapa, personajes y gestión | Fuera de la cobertura implementada. |

El último commit es `9d46332`, del 23 de septiembre. El árbol de trabajo contiene cambios posteriores y archivos nuevos de 0.1.2–0.1.4 sin commit. Esta revisión conserva ese trabajo. La documentación inicial que afirma que no hay repositorio, código o integración describe el punto de partida, no el estado actual.

**Arquitectura que ya se usa.**

La cadena actual es: GUI original adaptada → expresiones evaluadas por CK3 → mensajes propios AAC1/AAC2 en `debug.log` → compañera Python → Tolk → NVDA.

- `tools/gui_source.py` analiza bloques y posiciones; `tools/build_mod.py` verifica hashes y genera cambios sobre la GUI local. `tools/new_game.py` y `tools/tutorial.py` separan la entrada y el modal.
- La navegación y las acciones permanecen en la GUI del juego. La compañera no envía órdenes ni simula pulsaciones. Los productores del menú reutilizan expresiones y contexto de los controles originales.
- `companion/protocol.py` valida sesión, identidad, ventana, generación, revisión y texto. `Focus` conserva el último elemento y un historial acotado; todavía no es un modelo general de colecciones ni una pila completa de ventanas anidadas.
- `companion/main.py` lee incrementalmente el transporte y filtra la salida por primer plano. Solo habla el último elemento recibido de cada bloque; esto deberá evolucionar para colecciones, notificaciones y lecturas extensas.
- `companion/speech.py` mantiene Tolk en un hilo dedicado. Precarga el controller client por ruta absoluta; toda la emisión se realiza por Tolk y SAPI no se activa como alternativa automática.
- `companion/keyboard_trace.py` observa cuatro flechas, Intro y Escape con `WH_KEYBOARD_LL`, solo cuando CK3 tiene el primer plano. Registra pulsaciones; no las consume ni confirma su recepción por el motor.
- Los BAT y scripts PowerShell generan, instalan, arrancan y retiran archivos con manifiesto. `DevPathInfo.cs` apoya comprobaciones de rutas; no constituye un adaptador C++ del motor.

El transporte mediante `help help`, marcador de fin y relleno de 8 KiB es experimental y necesita `-debug_mode`. Transporta semántica producida por el mod; no deduce la pantalla de logs ordinarios. No existe actualmente un cargador nativo de CK3, una API externa general del árbol vivo ni un proyecto CMake/C++ de integración.

**Herramientas instaladas y uso acreditado.**

| Herramienta | Comprobación actual | Uso en el proyecto y utilidad |
|---|---|---|
| Python | 3.12.0 x64; ejecutable y pruebas funcionando | Generadores, compañera, `ctypes`, protocolo, sondas y `unittest`. El código revisado usa biblioteca estándar; no se encontró un requisito nuevo de `pip`. |
| Windows PowerShell | Los lanzadores usan Windows PowerShell; pruebas históricas en 5.1 | Instalación, arranque, reversión, resolución de Documentos y reinicio acotado de logs. |
| Git y ripgrep | Git 2.53.0.windows.1; ripgrep 15.2.0 ejecutados | Historial y búsquedas de contratos en código, GUI, localización y volcados. |
| VS Code | 1.133.0, según registro; extensiones Python, Pylance y debugpy presentes | Editor disponible. Su instalación no prueba que se usara su depurador en investigaciones previas. |
| NVDA y DLL locales | NVDA 2025.3.2; hashes de Tolk/controller client coinciden con la referencia | Salida integrada y navegación del menú confirmadas por el jugador. Reutilizar estas DLL. Procedencia/versiones/licencias de distribución siguen pendientes. |
| Inspect.exe | Presente en Windows SDK 10.0.26100.0 | Ya usado con Computer Use para UIA/MSAA: el menú observado expuso `SDL_app` sin hijos ni patrones útiles de botones. No repetir esa auditoría sin una nueva duda concreta. |
| Accessibility Insights for Windows | **Sí instalado**, 1.1.2924.1, ejecutable verificado | El inventario antiguo no lo había localizado. Alternativa para nuevas auditorías UIA; no hay evidencia de uso previo en CK3. No obtiene controles que el proveedor del juego no expone. |
| Visual Studio Community y Build Tools | Ambos 18.2.1 según `vswhere`; MSVC en carpeta 14.50.35717, `cl.exe` 19.50.35723.0 | Disponibles para una necesidad nativa futura. `dumpbin` ya se usó para arquitectura y exportaciones de DLL. No se encontró integración CK3 compilada con C++. |
| Windows SDK | Directorios 10.0.19041.0 y 10.0.26100.0 presentes, además de versiones anteriores | Inspect y herramientas de desarrollo de Windows. |
| CMake y Ninja | 4.1.1-msvc1 y 1.12.1, verificados ejecutándolos | Incluidos en Visual Studio, fuera del PATH actual. No son dependencias del prototipo Python/GUI. |
| .NET SDK | 8.0.425 y 10.0.401 | Disponibles; no hace falta migrar la compañera Python a C#. |
| WinDbg y CDB | Ejecutables 6.12.0002.633, instalación antigua de Debugging Tools | Encontrados, sin uso acreditado en CK3. No se ha probado su idoneidad para este ejecutable. |
| Java | JDK 24.0.1 según registro | Disponible, sin uso en el proyecto. No acredita que Ghidra esté instalado o preparado. |

Rutas relevantes comprobadas:

```text
C:\Users\alfre\AppData\Roaming\python\python 3.12.0\python.exe
C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\inspect.exe
C:\Program Files (x86)\AccessibilityInsights\1.1\AccessibilityInsights.exe
C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat
C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.50.35717\bin\Hostx64\x64\dumpbin.exe
C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe
C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe
C:\Program Files\Debugging Tools for Windows (x64)\cdb.exe
```

Si se necesita compilar C++, inicializar `VsDevCmd.bat` con destino y host x64. Que `cl`, `cmake` o `ninja` no aparezcan en PATH no significa que falten.

**Cómo entender la GUI con lo disponible.**

1. Leer `.gui`, plantillas heredadas, localización y `shortcuts.shortcuts` con editor y búsquedas. Empezar por `frontend_main.gui`, `frontend_bookmarks.gui` y `shared/buttons.gui`. En la bienvenida, `GameSetup.OnSkipTutorial` está dentro de un `blockoverride`; Escape procede de la plantilla `header_pattern`. Hay que estudiar la composición del botón completo.
2. Consultar los volcados de `dump_data_types` ya obtenidos desde el menú vivo. Están en `runtime/probe/logs/data_types/`. Enumeran nombres, tipos y firmas de expresiones; no son valores vivos, direcciones binarias ni un SDK C++.
3. Instrumentar el control en su contexto y emitir datos por el transporte serializado. En el volcado `data_types_gui.txt:4667` y `:4679` aparecen **`PdxGuiWidget.GetRawShortcut` y `GetShortcut`**. Son candidatos para observar el atajo del botón real y compararlo con los bloqueadores. Antes hay que comprobar contexto y significado de sus resultados; su mera presencia no demuestra evaluación correcta en cualquier widget.
4. Usar los registros propios para relacionar estado del motor, callback alcanzado, cambio de ventana y anuncio. Un marcador debe pasar por el emisor existente: las llamadas de consola simultáneas ya causaron colisiones en experimentos anteriores.
5. Reservar Inspect/Accessibility Insights para superficies nuevas o preguntas específicas. Microsoft documenta navegación de Inspect por teclado y árbol. La auditoría ya hecha impide tratar UIA como fuente suficiente del menú actual. [Inspect](https://learn.microsoft.com/en-us/windows/win32/winauto/inspect-objects), [Accessibility Insights](https://accessibilityinsights.io/docs/windows/getstarted/inspect/).

CK3 incluye recursos de un editor de GUI en `clausewitz/gui/gui_editor/`, con árbol, propiedades, tipos de datos y atajos. Se verificó su presencia; no se encontró evidencia de una sesión de uso ni de que sea operable con teclado y lector en este equipo. Por ello es una ayuda potencial de investigación, no un requisito del recorrido accesible ni una solución al bloqueo. La vía textual y las sondas siguen disponibles.

Paradox documenta la GUI modificable y advierte que los `scripted_widgets` nuevos no heredan los contextos especiales de ventanas creadas por código. Eso respalda trabajar dentro de los contextos nativos actuales, sin suponer que una ventana universal pueda llamar a cualquier acción. [Making Mods](https://forum.paradoxplaza.com/forum/developer-diary/ck3-dev-diary-37-making-mods.1410656/), [Royal Modding](https://www.paradoxinteractive.com/games/crusader-kings-iii/news/dev-diary-87-royal-modding).

**Herramientas opcionales y condición para incorporarlas.**

- **CWTools:** no aparece en las carpetas de extensiones revisadas de VS Code ni VS Code Insiders. Puede ayudar con sintaxis y referencias; su proyecto declara el soporte de CK3 en desarrollo. Solo incorporarlo tras comprobar las reglas de esta versión. No verifica callbacks vivos ni resuelve los atajos. [Proyecto oficial](https://github.com/cwtools/cwtools-vscode).
- **Ghidra y x64dbg:** no localizados en PATH, registro de aplicaciones ni las ubicaciones acotadas revisadas. Esto no descarta copias portables en otras carpetas. Investigar su instalación solo si se demuestra una capacidad ausente de GUI/script. Ghidra serviría para análisis del ejecutable y x64dbg para depuración; su uso con teclado/lector también requiere verificación. [Ghidra](https://github.com/NationalSecurityAgency/ghidra), [x64dbg](https://github.com/x64dbg/x64dbg).
- **MinHook:** no es una dependencia del proyecto actual. Solo tendría sentido para interceptar una función ya identificada y justificada; no descubre el árbol ni aporta un cargador CK3. [Proyecto oficial](https://github.com/TsudaKageyu/minhook).

La inspección de programas incluyó registro HKLM/HKCU, PATH, archivos de Visual Studio/SDK y nombres inmediatos en Program Files, Program Files (x86), programas locales y repositorios. No fue una búsqueda recursiva de todo el disco. No se requiere instalar ninguna de estas opciones para el diagnóstico inmediato.

**Qué se ha usado y qué no conviene repetir.**

La evidencia registra búsquedas y análisis de fuentes, `dumpbin`, Inspect y Computer Use para la auditoría inicial; Python/PowerShell para generación e instalación; `dump_data_types`, animaciones y callbacks internos para sondas; JSONL para protocolo y teclado; y Tolk/NVDA con validación del jugador. Las comparaciones con Battle Brothers y Kenshi aportaron diseño de cursor lógico, separación de responsabilidades y transporte; no un cargador ni ABI reutilizable de CK3.

Computer Use falló al inicializarse en pruebas posteriores. No debe atribuirse a esas pruebas una validación física de teclas. Tampoco el éxito de una animación que llama a `OnSkipTutorial` valida el atajo del botón.

Ya se descartaron como soluciones probadas: `effect debug_log` en el menú sin estado de partida, `version` como transporte porque modifica el portapapeles, y `AccessLogViewer.FlushLog`, cuyo experimento no aisló la causa del bloqueo. Se corrigieron colisiones y movimientos dobles mediante `on_finish`, duraciones explícitas y emisión exclusiva. Conservar esas conclusiones al preparar la siguiente instrumentación.

**Siguiente trabajo concreto.**

El registro actual sigue correspondiendo al 23 de septiembre, sesión **`e053623e-b5c3-4ea8-91d0-880f9a839e08`**. Se recuperó el identificador desde el evento `start` y el manifiesto: el resumen histórico de teclas dejó el campo `session` nulo. Hay 42 eventos de teclado, 16 instantáneas y 15 salidas Tolk aceptadas, sin errores registrados. Solo aparecen las ventanas `main` y `tutorial`.

Se observaron dos Intro cuya última instantánea recibida era Cerrar y tres Escape dentro del tutorial, sin modificadores, repetición ni marca de inyección. No apareció `bookmarks`, y las flechas posteriores continuaron en el modal. Esto confirma la entrada observada por Windows y la ausencia de una transición publicada; **no prueba el foco exacto del motor en el instante de pulsar ni cuál fue el receptor del atajo**.

Orden propuesto para continuar:

1. Instrumentar por separado el botón nativo y los bloqueadores de confirmación/Escape. Registrar identidad, ventana, generación, variables de foco y atajos que puedan consultarse en ese contexto. Correlacionar entrada observada, callback alcanzado y `ShouldShowTutorialPrompt` después de actuar. La comprobación del estado del motor es necesaria porque `last_snapshot` puede llegar atrasada.
2. Contrastar las hipótesis de conflicto entre bloqueadores, resolución de atajos condicionales, herencia de `blockoverride` y contexto del botón. Ensayar una diferencia por vez en un perfil aislado; conservar los callbacks y condiciones nativos y la protección de Empezar. La causa todavía no está demostrada.
3. Corregir la ruta demostrada y validar **menú → Nueva partida → bienvenida → Cerrar → escenario/fecha → Atrás → Nueva partida**, con teclado y NVDA. Comprobar Intro, Escape, tecla mantenida, modificadores, Alt+Tab y nueva sesión; una pulsación no debe cerrar dos niveles. Repetir cuando el estado nativo permita mostrar el diálogo, sin alterar preferencias para forzarlo.
4. Cerrar después el recorrido de Cargar cuando esté disponible; si no hay partidas, anunciarlo y comprobar otra acción reversible disponible. Ampliar Nueva partida con identidades inequívocas de personajes, biografías evaluadas, selección y requisitos antes de habilitar inicio. Mantener coberturas separadas.
5. Antes de crecer a muchas pantallas, convertir el modelo centrado en el último foco en colecciones y pila de ventanas; separar actualización de datos, foco, historial y voz. Documentar cada control, tooltip y estado pendiente.
6. Si GUI/script no proporciona una capacidad concreta pese a pruebas acotadas, abrir investigación nativa de esa capacidad con los contratos de esta versión. Exigir carga reversible, extracción semántica y ejecución en el hilo válido antes de ampliar el adaptador.

También conviene consolidar los cambios actuales en Git tras revisarlos. En la actualización documental posterior de esta misma fecha se corrigieron README, la evaluación general y los documentos de menú, comparación, Nueva partida, tutorial e instalación; los antecedentes y diagnósticos históricos recibieron contexto vigente. Las instrucciones distinguen ahora comportamiento previsto, sonda interna y resultado físico del jugador. Se actualizó también AGENTS.md para evitar repetir investigaciones resueltas. Estas revisiones documentales no modifican código funcional ni reescriben los registros de evidencia históricos.

**Verificación realizada y límites.**

Comando ejecutado: `python -B -m unittest discover -s tests -v`: **30/30 aprobadas**, incluidas generación contra los archivos reales del juego, protocolo fragmentado, identidades/ventanas, protección de inicio y ciclo de instalación/retirada del observador de teclado sin enviar entrada. Las pruebas de voz usan dobles de prueba; esta ejecución no emitió un saludo ni volvió a exigir validar las DLL.

Las 12 pruebas de instalador y seis de gestión de logs constan aprobadas en la documentación de 0.1.4; no se repitieron en esta revisión. No se ejecutó otra sonda viva ni se obtuvo nueva confirmación auditiva. Ninguna herramienta propuesta introduce OCR, reconocimiento visual, coordenadas o decisiones automáticas del jugador.
