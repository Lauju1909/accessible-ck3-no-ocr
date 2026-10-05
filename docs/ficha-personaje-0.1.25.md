# Lectura del personaje seleccionado — 0.1.25

**Revisión posterior:** la prueba del jugador encontró un desfase de selección
al volver de la ficha y exceso de verbosidad. [0.1.26 corrige ambos problemas](correccion-ficha-0.1.26.md)
y los formatos rechazados; la descripción siguiente conserva la entrega anterior.

Implementación del 5 de octubre de 2026 para **CK3 1.20.0.3 (Crozier)**.
Alt+I abre la lectura de la ficha del personaje destacado seleccionado en
Nueva partida. Los valores proceden de `GameSetup.GetSelectedCharacter`,
con contexto `BookmarkCharacter`; no se usa la fila enfocada como selección.

Estado: **implementado y comprobado técnicamente**. Pendiente de ejecución
viva y confirmación del jugador con teclado y lector para Alt+I y los nuevos
campos. La confirmación anterior de la sonda Alt+D solo acredita su propio
recorrido y la carga desde arranque.

**Instalada en el perfil habitual:** se verificaron los 17 archivos contra el
recibo de instalación. Pasan **167 pruebas Python**, incluidas **10 específicas
de la ficha**, y **23 de instalación/reversión**. Se verificó la sintaxis
PowerShell y el lanzador BAT. No se arrancó CK3 ni se reiniciaron los registros
del jugador durante esta entrega. [Versiones, hashes y evidencia técnica](evidencia/ficha-personaje-0.1.25.json).

## Campos y teclado

| Categoría | Campos |
| --- | --- |
| Identidad | Nombre, edad, subtítulo y dificultad. |
| Cultura, rito y gobierno | Cultura, rito y gobierno. |
| Linaje y títulos | Dinastía, casa, título y rango. |
| Historia | Descripción e historia/recomendación original del destacado. |
| Otros datos | Explicación de los datos todavía no disponibles. |

- **Alt+I:** abre la lectura en Nombre; dentro de ella, repite el campo.
- **Arriba/Abajo:** campo anterior/siguiente dentro de la categoría, sin vuelta
  circular. Se anuncia su posición y la categoría.
- **Re Pág/Av Pág:** categoría anterior/siguiente, empezando por su primer campo.
- **Escape:** sale del modo de lectura y recupera la navegación anterior.
  Mantiene la selección y la ficha nativa del juego.

Si no hay selección, se anuncia y se permite volver con Escape. Si la identidad
no pertenece al contrato, se anuncia el problema sin atribuir datos a otra
persona. Las ausencias de dinastía, casa y título tienen respuestas explícitas
y productores separados que no consultan objetos ausentes. Una opción de
creación de personaje no anuncia una edad ficticia. Un texto vacío se distingue
de un error de lectura. Los datos localizados se evalúan en el motor; los iconos
de gobierno tienen descripción verbal y los párrafos originales se conservan.

## Cómo probarlo

1. Cierra CK3 si está abierto y mantén NVDA abierto.
2. Ejecuta `D:\repos\ck3\dev_start_character_details.bat`. Genera e instala
   0.1.25 con una sesión nueva y arranca el perfil habitual. Resuelve Documentos
   mediante la API de Windows y prefiere la instalación propia ya documentada
   de OneDrive. No crea un perfil aislado ni requiere ratón.
3. Entra en Nueva partida con teclado y cierra la bienvenida si aparece.
4. Recorre Personajes con las flechas y pulsa **Intro** para seleccionar uno.
   Mover el cursor sobre una fila no sustituye este paso.
5. Pulsa y suelta **Alt+I**. Debes escuchar el nombre seleccionado y la ayuda.
   Pulsa **Abajo** para la edad. Usa **Av Pág** para cultura, rito y gobierno;
   **Arriba/Abajo** recorre los campos de cada categoría.
6. Pulsa **Alt+I** para repetir un campo y **Escape** para volver. Selecciona
   otro personaje con Intro y abre de nuevo con Alt+I: deben cambiar el nombre
   y la edad cuando correspondan. Comprueba una segunda apertura y cierre.
7. Comunica lo que escuchaste, especialmente cualquier silencio, error o dato
   que no corresponda a la selección. Evita otro arranque antes de revisar los
   registros, porque el lanzador reinicia los logs al comenzar cada sesión.

El lanzador histórico `dev_start_character_probe.bat` sigue siendo la sonda
diagnóstica **sin campos** de 0.1.24 y usa Alt+D; no es el lanzador de esta ficha.
La instalación normal 0.1.25 no añade un receptor Alt+D.

## Integración y diagnóstico

Se reutilizan la pila de ventanas observadas, el protocolo AAC5, el transporte
único y la cola de Tolk. La ruta de lectura es `bookmarks>character`. Cada campo
lleva sesión, generación, revisión y una identidad compuesta por escenario,
clave técnica de personaje y campo; el manifiesto valida estas identidades.
El modelo conserva procedencia, rol, estado y texto. No se guardan referencias
externas a objetos del motor ni se consultan datos desde el hilo de voz.

Los receptores del fondo se deshabilitan con `enabled` durante la lectura,
incluidos los antiguos que usaban un `shortcut` condicional. Los receptores de
la ficha tienen atajos fijos. La salida por Escape se difiere y revalida en la
GUI para que la misma pulsación no active Atrás. Intro y Alt+C permanecen
protegidos; no se añade una acción de selección o inicio de campaña.

La instrumentación AACD1 registra carga de los receptores y callbacks de
apertura, recorrido, repetición y cierre independientemente de los getters de
personaje. La compañera observa Alt+I solo con CK3 en primer plano y distingue
pulsación, liberación y repetición; no consume ni envía entrada. La voz de los
campos solo procede de mensajes semánticos emitidos por el juego.

Revisar primero `reader.jsonl` y `session.json` de
`C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III\aac-dev-logs\current`.
Correlacionar `key_input` (`alt_i`), diagnósticos `character_open` y transiciones
a `bookmarks>character` con los `control_state` y las salidas `tolk_output`.
Los errores de decodificación quedan registrados y, en la ficha activa sin
otra lectura válida, se anuncia que no pudo leerse el campo. Consultar solo
fragmentos de los logs del motor; no truncar una sesión viva.

## Comprobaciones y pendientes

Las pruebas incluyen generación contra los archivos instalados y sus hashes,
lectura de los productores generados a través del decodificador real, cambio
de identidad y edad, campos opcionales sin objetos disponibles, ausencia de
selección, texto sin resolver, iconos contrastados con la localización local,
cesión de receptores, categorías, repetición, salida diferida y rechazo de
sesión/modal/modificadores incompatibles. Estas pruebas de lógica no emulan
el despacho físico ni demuestran que el jugador haya oído los datos.

Comandos de verificación:

```powershell
python -B -m unittest discover -s tests -p test_character_details.py -q
python -B -m unittest discover -s tests -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
git diff --check
```

Quedan pendientes la prueba viva de los campos y Alt+I, los relacionados y
tooltips adicionales, y los proveedores de `Character` para lobby y campaña.
Rasgos y habilidades se anuncian como no disponibles en este contexto; no se
reconstruyen desde archivos de historia. La adaptación no inicia campañas.
El historial y la salida existentes no equivalen a implementar navegación
braille ni enlaces interactivos de tooltips.

Antecedentes: [contrato de la ficha](ficha-personaje-investigacion-2026-10-03.md),
[auditoría de Alt+I](atajos-ficha-personaje-2026-10-05.md) y
[sonda confirmada](sonda-carga-personaje-2026-10-03.md).
