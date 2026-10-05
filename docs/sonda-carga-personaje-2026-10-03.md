# Sonda de carga y callback Alt+D — 3 de octubre de 2026

## Resultado vivo — 5 de octubre de 2026

El jugador ejecutó la sonda y solicitó revisar el resultado. La sesión
`1c6a0f84-65fa-46c8-a54c-bf07225ce5c6` **pasó la comprobación técnica viva**:

- CK3 publicó la marca de esta sesión con contador cero.
- Dos pulsaciones físicas de Alt+D, cada una con su liberación y sin repetición
  ni entrada inyectada, produjeron contadores uno y dos. Cada incremento fue
  unitario y el contexto capturado dentro del callback fue Nueva partida,
  generación 2, resumen, sin la bienvenida abierta.
- Tolk aceptó los tres avisos. Tras la revisión, el jugador confirmó expresamente:
  «Sí, escuché los tres». El recorrido queda comprobado técnicamente y confirmado
  por el jugador con lector para la marca inicial y los contadores uno y dos.
- No hay eventos de error del protocolo, diagnóstico o salida; `error.log` y
  `reader.stderr.txt` están vacíos. Las cinco salidas Tolk de toda la sesión
  fueron aceptadas. Se verificaron los 17 archivos instalados contra el recibo.

Hubo una pérdida y recuperación del primer plano entre ambas pulsaciones y el
segundo callback llegó correctamente después. Esto no es una validación completa
de pérdida de foco, modificadores, tecla mantenida o cierres repetidos.

La recepción del diagnóstico ocurrió 250 y 484 milisegundos después de las
pulsaciones registradas. Son tiempos de recepción, no latencia auditiva ni el
instante exacto de ejecución del callback. El juego terminó y la compañera
registró la desconexión. La variante de sonda sigue instalada al revisar;
esta revisión no modifica la instalación ni reinicia el juego.

La carga desde arranque y el despacho de Alt+D quedan acreditados para este
recorrido. **El siguiente paso es añadir HasSelectedCharacter, identidad,
nombre y edad**, de forma escalonada y conservando la marca y el contador
independientes. No queda acreditada la recarga en caliente ni se explica por
ello la falta de emisión de las sondas del 3 de octubre. La ficha completa,
sus datos y el inicio de campaña conservan sus pendientes.

[Evidencia conservada en el repositorio](evidencia/validacion-sonda-carga-2026-10-05.json).
Se contrastó el SHA-256 del lector con el informe que generó el comprobador;
los registros revisados no habían cambiado. No se repitieron pruebas de código:
esta revisión es de evidencia viva y documentación.

## Preparación del 3 de octubre

Variante: **0.1.24-character-callback-probe.1**, para el contrato local de CK3
**1.20.0.3**. Preparada a petición del jugador para ejecutarla después. No se
ha arrancado CK3 ni se ha instalado en su perfil durante esta preparación.
La ficha continúa investigada, sin implementar. Esta sonda no lee sus campos.

## Ejecutarla con teclado y lector

1. Cierra CK3 y deja NVDA abierto.
2. Pulsa Windows+R, escribe `D:\repos\ck3\dev_start_character_probe.bat` y pulsa
   Intro. También puedes ejecutar ese archivo desde el Explorador con Intro.
   No necesitas ejecutar antes `dev_start.bat` ni instalar otro payload.
3. En el menú del juego, entra en Nueva partida por el recorrido habitual.
   Si aparece la bienvenida, recorre hasta Cerrar y pulsa Intro.
4. Quédate en Nueva partida, con CK3 en primer plano. No hace falta seleccionar
   un personaje. Espera el anuncio: «Sonda de carga [identificador] recibida
   desde CK3. Contador de Alt D: 0. Pulsa y suelta Alt D una vez; espera el anuncio».
5. Pulsa **Alt+D una sola vez y suelta ambas teclas**. Espera «Contador de Alt D:
   1». Repite una vez, soltando ambas teclas: debe anunciar 2. No mantengas la
   combinación ni pulses de nuevo antes de oír el resultado anterior.
6. Cierra CK3. Espera unos segundos a que termine la compañera. Ejecuta
   `D:\repos\ck3\check_character_probe.bat` desde Windows+R. La consola queda
   abierta para leer los resultados. Si informa que falta el cierre registrado,
   espera y vuelve a ejecutar el comprobador.
7. Conserva lo que oíste y el resultado. Para retirar la variante de diagnóstico,
   con CK3 cerrado ejecuta `D:\repos\ck3\restore_character_probe.bat`.
   Regenera e instala la variante habitual mediante su manifiesto; conserva
   partidas, configuración y registros. No promete reproducir byte por byte
   una compilación anterior con otro identificador de sesión.

Si tras unos quince segundos en Nueva partida no oyes el contador cero, o si
una pulsación no produce el siguiente aviso, no repitas a ciegas: cierra el juego
y ejecuta el comprobador. Ese silencio es un resultado diagnóstico, no demuestra
por sí mismo un fallo de carga ni del callback. Si hay registros de un arranque
válido de la sonda, el informe se conserva incluso cuando falta alguna señal.

El lanzador consulta Documentos mediante la API de Windows y prefiere el perfil
habitual documentado si tiene recibo propio:
`C:\Users\alfre\OneDrive\Documentos\Paradox Interactive\Crusader Kings III`.
Imprime el perfil elegido y exige una instalación gestionada existente; no crea
otro perfil de investigación ni automatiza una selección de personajes.
Todos los BAT aceptan `-UserDir "ruta del perfil"` para una elección explícita.

## Qué demuestra cada señal

- El manifiesto y los hashes acreditan la preparación e instalación en disco.
- El `_show` de Nueva partida escribe una marca única de esta compilación.
  Un observador separado publica marca, contador y contexto mediante AACD1,
  usando el transporte del adaptador. Recibir esa marca demuestra ejecución de
  la ruta instrumentada de esa GUI; no certifica cada control ni getter.
- El receptor de Alt+D incrementa un contador y guarda el contexto **dentro
  del callback**. No consulta `GetSelectedCharacter`, edad o rasgos, no publica
  directamente y no invoca acciones nativas de selección o inicio.
- El observador vuelve a leer el contador. La compañera anuncia cero y los
  cambios solo tras recibir un AACD1 válido de la sesión y marca esperadas.
  No anuncia carga a partir de una copia, un manifiesto o una tecla capturada.
- El observador de Windows registra únicamente la combinación Alt+D y su
  liberación cuando la sonda está habilitada y CK3 está en primer plano. No
  consume entrada ni envía teclas. La letra D sin Alt no se registra.
- El comprobador exige una sesión coherente, contadores 0, 1 y 2, dos ciclos
  físicos sin repetición ni entrada inyectada, contexto de callback correcto y
  recepción del primer incremento antes de la segunda pulsación. `last_snapshot`
  no se usa como prueba del foco en el instante de la tecla.
- La aceptación de Tolk se informa aparte. La audición solo se confirma con el
  jugador; el JSON deja `player_heard` sin confirmar.

El contador se conserva al reabrir Nueva partida dentro de la misma sesión y
se reinicia con una sesión distinta. Se satura en 256; no vuelve silenciosamente
a cero. La prueba prevista consta solo de dos pulsaciones.

## Atajos, alcance y reversión

La fuente local declara `_alt_d = "alt+d"`. Los usos encontrados de `domicile`,
`faith_details`, `holy_site_inventory` y `mass_directives` están en `hud.gui`,
`window_faith.gui`, `window_holy_site.gui` y `window_my_realm.gui`; no se han
adaptado esas ventanas de campaña.

El receptor tiene atajo fijo `_alt_d`, `enabled` acotado a Nueva partida
efectiva, sin modal ni Ctrl/Mayús, y revalida las condiciones dentro del callback.
La generación se detiene si encuentra en la GUI de Nueva partida un receptor
con alguno de esos alias: habría que resolver su cesión mediante `enabled`.
No se usa el cambio dinámico a `tab_14`. La ausencia estática de competidores no
certifica todavía el despacho físico; esa es parte de la prueba solicitada.

El generador conserva los callbacks existentes y las protecciones de Empezar.
La sonda no se combina con la sonda de colecciones ni navegación automática.
El instalador admite la variante por contrato y verifica los 17 archivos antes
del arranque. La instalación base de Steam permanece en solo lectura.

## Registros y comprobaciones

El arranque usa el reinicio normal de logs, siempre con CK3 cerrado. Conserva
copias de manifiesto y recibo en `aac-dev-logs/current/`, junto a `session.json`
y `reader.jsonl`. Ejecuta el comprobador **antes de otro arranque**, porque los
registros actuales se reinician al arrancar de nuevo.

Cada comprobación guarda un informe independiente en
`D:\repos\ck3\runtime\character-callback-probe\<sesión>\<fecha UTC>\`:
`result.json`, `events.jsonl`, manifiesto, recibo y datos de arranque. Si el log
del motor tiene contenido, conserva solo sus últimos 8192 bytes para revisión.
No vuelca todas las sesiones ni trunca una sesión viva. Los archivos bajo
`runtime/` están ignorados por Git.

Comandos de comprobación técnica usados en la preparación:

```powershell
python -B tools/build_mod.py --output out/character-callback-probe-prepared --character-probe
python -B -m unittest discover -s tests -p test_character_callback_probe.py -q
python -B -m unittest discover -s tests -q
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-install.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-dev-logs.ps1
git diff --check
```

Las pruebas específicas evalúan callbacks generados, usan el decodificador real,
contrastan la generación con la instalación local y rechazan falsos positivos
por teclas sin callback, mensajes sin teclas, sesiones antiguas, repeticiones,
mensajes tardíos y manifiestos alterados. No simulan el registro de atajos de
CK3 ni demuestran una prueba humana. La evidencia de preparación se guarda en
[el informe técnico](evidencia/sonda-carga-personaje-2026-10-03.json).

Resultado: **157 pruebas Python** (incluidas 12 específicas), **23 de instalación
y retirada** y **6 de reinicio de logs**, todas aprobadas. Generación, sintaxis
PowerShell y revisión de espacios correctas. Los 17 archivos del perfil habitual
coinciden con su recibo y no se modificaron durante esta preparación.

La [investigación anterior](ficha-personaje-investigacion-2026-10-03.md) conserva
sus resultados: las sondas temporales no publicaron detalles y la causa no se
aisló. Esta variante prepara una comprobación más acotada; no la da por superada.
