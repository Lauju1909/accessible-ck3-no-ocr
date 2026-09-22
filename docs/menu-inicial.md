# Alfred's Accessible CK3: primera implementación del menú

## Petición y estado

El usuario ha confirmado el nombre **Alfred's Accessible CK3** y solicita que las flechas enfoquen y anuncien opciones del menú inicial, como continuar, nueva partida y configuración. Este documento evalúa su implementación. Las DLL de Tolk y NVDA ya están validadas por el usuario; se reutilizan.

Fuente examinada: CK3 1.19.0.6 (Scribe), ejecutable x64 con SHA-256 `2D00FF3101EF70B566F2FCBAE292F09263199C80E9DC8F139B82D7D96F83DB86`, vuelto a comprobar durante esta tarea. Instalación: `C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III`.

**Resultado de la evaluación:** inventario comprobado y auditoría viva UIA/MSAA completada para el menú. La superficie de Windows observada no expone los botones. Se recomienda investigar el adaptador nativo descrito abajo; todavía no se han localizado los contratos internos ni implementado el movimiento de foco.

El intento inicial de abrir CK3 mediante Computer Use caducó; después se detectó el juego abierto y se completó la inspección. No queda un bloqueo de autorización para esta evaluación.

## Auditoría del menú en ejecución

Se verificó el menú inicial español en la ventana de CK3, con resolución observada de 1920 × 1080. Computer Use devolvió únicamente `0 pane Crusader Kings III`. Inspect permitió contrastar lo siguiente sobre esa misma ventana:

| Superficie | Observación |
|---|---|
| Ventana | Clase `SDL_app`, proceso CK3; no es el launcher. |
| UI Automation | `UIA_PaneControlTypeId`; `FirstChild` y `LastChild` nulos, `Children: Container has no children`. |
| Patrones UIA | `IsInvokePatternAvailable`, `IsTextPatternAvailable` e `IsValuePatternAvailable`: `false`. `IsLegacyIAccessiblePatternAvailable`: `true`. |
| Proveedor UIA | Proxies de Microsoft para MSAA/HWND; el objeto observado representa el cliente completo. |
| MSAA | Nombre Crusader Kings III, rol `client (0xA)`, implementación `Local oleacc proxy`, `ChildCount: 0`, acción predeterminada y valor nulos. |

Registro resumido: [auditoria-menu-inicial.json](evidencia/auditoria-menu-inicial.json). La ausencia de hijos en ambas superficies impide obtener de ellas las etiquetas y el foco individual de los botones de este menú. No equivale a una afirmación sobre otras versiones, otras pantallas o un futuro proveedor añadido por el mod.

Se enviaron flecha abajo y el atajo `0` mediante Computer Use, sin observar un cambio de foco o apertura de Configuración. **La entrega/interpretación de esas pulsaciones por CK3 no quedó validada**, por lo que no se concluye que el atajo documentado esté roto ni que esta prueba agote la navegación nativa. No se pulsó Intro, no se cargó una campaña y no se alteraron opciones del juego. Las capturas se usaron para verificar la pantalla y las propiedades de Inspect; no se ejecutó OCR ni se incorporó visión a la arquitectura del mod.

## Comportamiento propuesto

1. Al entrar en el menú, identificar su ventana efectiva y establecer un único foco accesible en el primer control visible del recorrido. Anunciar sección y etiqueta actual, sin activar el control.
2. Arriba/abajo recorren las opciones en orden estable, siguiendo los grupos de la interfaz. Izquierda/derecha permiten cambiar de grupo y recuperar la última opción enfocada de ese grupo. Es una propuesta de asignación configurable, no un comportamiento ya implementado.
3. Cada movimiento actualiza el foco y su indicación visual en la GUI original; después anuncia el nombre del control y, cuando corresponda, «no disponible». No pronunciar una lista fija desconectada del estado del juego.
4. Los controles visibles deshabilitados siguen siendo consultables. Sus variantes ocultas no deben aparecer duplicadas. La activación se bloquea y el motivo nativo queda disponible para consulta.
5. En los extremos mantener el foco, sin envolver ni repetir continuamente la frase por una tecla retenida. Permitir repetición de movimiento controlada y descartar anuncios pendientes de opciones que ya se dejaron atrás.
6. Al abrir otro panel o un modal, suspender el recorrido del menú. Al volver, restaurar la opción anterior si aún existe. Fuera de CK3, liberar las flechas y cancelar la entrada retenida.

Las etiquetas deben proceder del juego. En español esta versión usa **Continuar**, **Nueva partida**, **Cargar** y **Configuración**. El ejemplo del usuario expresa la función; no obliga a renombrar los controles originales.

### Confirmación coherente con el foco

En `frontend_main.gui:674–675`, el botón Continuar declara los atajos `confirm` y `confirm_2`. En `shortcuts.shortcuts:5–6`, estos son Intro y Alt+C. Cambiar solo la etiqueta anunciada dejaría un riesgo funcional: oír «Configuración» y que Intro siga ejecutando Continuar.

El primer adaptador debe controlar esa coherencia. Cuando se habilite activar con Intro, resolverlo hacia el control enfocado y consumir la pulsación una sola vez, evitando el manejador global de Continuar. Si una primera prueba solo implementa movimiento y lectura, bloquear temporalmente la confirmación incompatible y describir explícitamente esa limitación; no presentarla como menú plenamente operable. No enviar Intro al juego como sustituto genérico de activar un widget.

Si el control no admite foco de teclado nativo, un foco accesible propio puede ser válido **solo si** se vincula a su identidad viva, lo resalta en la GUI y su confirmación utiliza el mismo control. No anunciar que Windows o el motor trasladaron su foco cuando lo que existe es ese cursor accesible.

## Inventario semántico de partida

Referencias relativas a `game/gui/frontend_main.gui`. Los métodos listados son expresiones de GUI observadas, no funciones C++ externas ya localizadas. Los números de línea pertenecen a la versión indicada.

| Opción / grupo | Referencia de control y acción | Estado que debe leerse |
|---|---|---|
| Continuar / un jugador | `continue_button` (668), `FrontEndLoadView.OnContinue` (672) | `CanDoContinue` determina variante visible; `SaveGameItem.HasMissingDLCs` puede deshabilitar la variante con partida. La variante sin partidas es `continue_button_disabled` (656). |
| Nueva partida / un jugador | `new_game_button` (778), `FrontEndMainView.OnNewGame` (782) | Visibilidad y habilitación efectivas, incluidos ancestros y modal. |
| Cargar / un jugador | `load_game_button` (810), `FrontEndMainView.OnLoad` (815) | Alterna con `load_game_button_disabled` (798) según `CanDoContinue`. |
| Organizar partida / multijugador | `host_button` (848 o 895) | Rama con sesión: `OnHost` y `JominiIsMultiplayerAccessible`; rama sin sesión: `OnLogin`. No elegir por el nombre duplicado solamente. |
| Unirse a partida / multijugador | `join_button` (869 o 920) | Rama con sesión: `OnMultiPlayer`; rama sin sesión: `OnLogin`. Resolver el control real de la rama visible. |
| Salir a escritorio / menú | `exit_game_button` (948), `FrontEndMainView.OnQuit` (952) | Consultable sin activarlo al navegar. |
| Logros / utilidades | `button_group` con `OpenAchievements` (973), icono `achievements` (981), texto (995) | `AreAchievementsAvailable` (974). La unidad accesible es el grupo activable, no un segundo control para su icono. |
| Enciclopedia / utilidades | Grupo con `ToggleEncyclopedia` (1002), texto `HEADING_ENCYCLOPEDIA` (1021) | Etiqueta del hijo, acción del grupo. |
| Créditos / utilidades | Grupo con `FrontEndMainView.OnCredits` (1028), texto (1047) | Agrupar icono, texto y acción. |
| Cuenta / configuración | Grupo con `FrontEndMainView.OnLogin` (1060), texto `ACCOUNT` (1081) | No interceptar las flechas dentro de edición de texto o autenticación. |
| Configuración / configuración | Grupo con `FrontEndMainView.OnSettings` (1089), hijo `settings` (1096), texto `SETTINGS` (1109) | La acción pertenece al padre. `menu_10` es su atajo declarado; el icono por sí solo no es la identidad de la acción. |

Este inventario fija el núcleo de la primera entrega; no es un volcado de los controles vivos ni cubre toda la pantalla. Suscripción, personaje de la semana, reglas de juego, DLC y enlaces adicionales deben constar como cobertura pendiente y entrar en grupos posteriores. No se debe anunciar «menú completo» mientras falten.

## Mejor vía técnica

**Preferir acceso semántico al control vivo y separar el adaptador de la navegación y la voz.** La parte que requiere prueba es cómo obtener esos controles en esta versión.

### 1. Superficie accesible existente: insuficiente en esta prueba

La auditoría anterior no encontró opciones individuales, etiquetas ni acciones en UIA/MSAA. Por tanto, no elegir para esta primera entrega una aplicación que intente recorrer los botones a través de la superficie de Windows actualmente expuesta. Reabrir esta alternativa si una versión, configuración o proveedor nuevo cambia la evidencia.

Si en el futuro existe una superficie suficiente, un componente externo puede recorrer los elementos y solicitar foco. Microsoft distingue [SetFocus](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationelement-setfocus), que mueve el foco, de [Invoke](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationinvokepattern-invoke), que ejecuta la acción. Evitar duplicar anuncios si el lector ya responde al foco. Esta opción reduce la dependencia de detalles binarios, pero requiere elementos y patrones que no se observaron aquí.

### 2. Acceso interno: elegir el adaptador por capacidades demostradas

La [comparación del código de Battle Brothers y Kenshi](comparacion-battle-brothers-kenshi.md) precisa esta recomendación: usar un cursor lógico propio ligado a controles vivos. No requiere foco de Windows ni que cada botón admita foco nativo. Primero verificar si GUI/script de CK3 proporciona texto/estado, entrada, acción original y emisión estructurada; si falta alguna capacidad, investigar un adaptador C++ x64 para cubrirla. Debe identificar la raíz del menú, resolver variantes activas y grupos compuestos, obtener texto evaluado y disponibilidad, y asociar foco/activación a los widgets originales. Tolk recibe el anuncio final mediante un hilo serializado, dentro del proceso o en una compañera según la vía demostrada.

El flujo propuesto es:

```text
flecha → intención → instantánea del menú activo → identidad del destino
      → comprobar destino y actualizar cursor accesible → anuncio por Tolk
```

Las llamadas al motor se realizan en el hilo válido del juego. El hilo de voz no recorre widgets. Cada referencia incorpora generación y se invalida al destruir/recrear el menú. El adaptador solo acepta versiones verificadas y no actúa ante datos caducados.

No están localizados todavía el cargador, las funciones ni la ABI necesarios. Encontrar cadenas como `PdxGuiFocusEvent` en el ejecutable es una pista de investigación, no un contrato invocable.

### 3. Papel del mod de GUI

La cadena observada es `button_frontend` → `button_normal` → `button` → `game_button`; sus definiciones están en `shared/buttons.gui`, `shared/sounds.gui` y `preload/defaults.gui`. Hay propiedades `focuspolicy` y `tabfocusroot` utilizadas por otras interfaces del motor. Su existencia no demuestra navegación por flechas en el menú ni comunicación con lectores.

Investigar si un cambio mínimo de GUI puede facilitar el foco, asignar nombres estables a grupos o presentar un resaltado. Mantener los widgets y sus acciones originales. No modificar globalmente todos los botones para resolver una sola pantalla; ese cambio alcanzaría otras ventanas.

No adoptar un contador de opciones que envíe los atajos 1, 2 o 0 sin comprobar contexto. Tampoco un lector del portapapeles, logs ordinarios o un listado de claves de localización como sustituto del estado vivo. Sí es admisible transportar por log mensajes semánticos producidos por el propio mod, como hace Battle Brothers; falta demostrar ese productor en CK3. Los archivos incluyen funciones de portapapeles ligadas a contextos concretos, pero no se ha demostrado un canal general adecuado para este menú.

## Orden de implementación y pruebas

1. **Auditoría viva completada:** UIA/MSAA no exponen los controles del menú en esta prueba. Conservar esa evidencia y avanzar al acceso interno; no repetir la auditoría sin un motivo concreto.
2. **Probar un control:** preferir Configuración, sin cargar una campaña. Obtener etiqueta y estado del control vinculado al cursor accesible; anunciar, abrir la ventana, leer un dato vivo y volver. Añadir resaltado cuando la integración lo permita; no exigir transferencia de foco nativo al botón. No repetir un diagnóstico general de las DLL.
3. **Añadir movimiento:** recorrer los controles del inventario con identidad estable y modalidad correcta; incluir ambas variantes de Continuar/Cargar como una sola opción visible.
4. **Resolver confirmación:** probar Configuración → volver con Intro controlado por el foco, sin activar Continuar accidentalmente. La navegación sola nunca ejecuta acciones.
5. **Ampliar cobertura:** resto de grupos del menú, anuncio de razones y retorno de subventanas.

Pruebas de aceptación:

- Arriba/abajo cambian el control vinculado y el anuncio; no solo una variable de una lista de nombres. El resaltado visual permite seguir la selección, pero no sustituye ni condiciona la prueba del vínculo semántico.
- Continuar y Cargar se leen correctamente con y sin guardados; una partida con DLC faltante conserva su indisponibilidad.
- Logros, Enciclopedia y Configuración no se duplican como icono, texto y grupo.
- Una opción deshabilitada es legible, pero no se ejecuta. Las variantes ocultas no son recorribles.
- Un diálogo nuevo suspende las flechas del menú inferior; regresar restaura el foco.
- Alt+Tab y edición de texto liberan el teclado; no se consumen comandos del lector ni se arrastran modificadores.
- Intro sobre Configuración abre Configuración una vez; nunca inicia Continuar.
- Cambio de escala o resolución no altera la identidad ni exige recalibrar coordenadas.
- Los registros distinguen movimiento solicitado, foco confirmado y envío del anuncio. El usuario confirma la correspondencia audible del recorrido real.

Hasta completar estas pruebas, el resultado se describe como investigación o prototipo parcial según corresponda, no como funcionalidad instalada.
