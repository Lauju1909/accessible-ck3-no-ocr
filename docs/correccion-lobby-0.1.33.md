# Activación del navegador en el lobby — 0.1.33

## Fallo observado

**Resultado posterior:** volvió a fallar al jugador en `a6ceeec0`. La marca
de creación permitió aislar que `_show` no se ejecutaba en el widget recién
creado. Véase [la corrección 0.1.34](correccion-arranque-lobby-0.1.34.md).

Sesión `f86c7b85-ba9b-44ce-bca8-dc8a821c1b68`, CK3 1.20.0.3 y mod 0.1.32.
El jugador llegó al mapa y G no abrió la lista. El hook registró once
pulsaciones de G, siete sin modificadores. Solo se recibió la transición
AACW1 a `bookmarks`; no hubo transición a `lobby` o `geography`, ni diagnóstico
del receptor `geography_open`. Los ocho anuncios Tolk fueron aceptados.
El último snapshot seguía en Elegir otro personaje; es un estado atrasado,
no una prueba de que el juego permaneciese en Nueva partida.

La evidencia no distingue entre falta de inicialización del widget, pérdida
de la marca `aac_lobby_requested` y fallo del transporte. Tampoco acredita un
conflicto físico de la tecla. Se conserva en
[geografia-f86c7b85-0.1.32.json](evidencia/geografia-f86c7b85-0.1.32.json).

## Corrección

- Se añade un bloque explícito `aac_lobby_accessibility` al tipo nativo
  `JominiMultiplayerLobby`; la instancia lo rellena mediante `blockoverride`.
  Los controles, observadores y emisor son hijos del widget insertado.
- El ciclo `_show` de ese widget inicializa el adaptador desde el propio
  contexto de lobby de un jugador. No depende de una marca del frontend.
  `_hide` limpia sus estados y una reapertura vuelve a inicializarlos.
- La inicialización original de CK3, incluyendo abrir `lobby_helper_window`,
  permanece intacta. No se sustituye la selección por efectos de script.
- Los botones nativos de Empezar quedan deshabilitados en un jugador aunque
  el adaptador todavía no haya inicializado. Su condición nativa se conserva
  en multijugador; esta versión no acredita accesibilidad multijugador.
- Se retira del productor accesible `Localize('PICK_ANY_CHARACTER')`, que
  produjo 72 errores y perdió el año. Se anuncia «Elegir otro personaje» y
  la fecha viva con `GameSetup.GetSelectedDate.GetStringLong`, ya utilizada
  por el resumen. El texto visual original de CK3 se conserva.

Se añaden marcas de diagnóstico `AAC_LOBBY1` en `debug.log` para creación,
entrada antes de inicializar e inicialización terminada. Incluyen sesión,
marca anterior, estado local, generación y modo single/multi. Se emiten
directamente desde el ciclo de vida, sin depender del emisor AACW1/AAC5.
No producen voz adicional ni ejecutan acciones de juego.

## Verificación

Las pruebas de regresión comprueban el bloque de inserción en ambas GUI,
el funcionamiento de G y AACW1 sin marca previa, reapertura, exclusión del
modo multijugador, señal independiente de carga, fecha viva y protección
de Empezar antes de inicializar. Se conservan las pruebas del inventario
real de 700 regiones y del retorno por identidad.

Resultado: 21 pruebas específicas y 198 de la suite general aprobadas.
Instalada en el perfil habitual de OneDrive; comprobados los hashes de los 19
archivos gestionados, sesión de generación `6d3050b6-aaa4-499f-b9f3-a7f41c8e0280`.
[Evidencia de la corrección](evidencia/correccion-lobby-0.1.33.json).

Comandos:

```powershell
python -B -m unittest discover -s tests -p test_geography.py -q
python -B -m unittest discover -s tests -q
```

La ejecución real de esta corrección con teclado y lector sigue pendiente.
Probar con `dev_start.bat`: Nueva partida → Elegir otro personaje → Intro.
Debe anunciar la pantalla y la instrucción para G; después pulsar G,
recorrer con flechas, entrar con Intro y volver con Retroceso. Si falla,
las marcas nuevas permiten distinguir carga, inicialización y transporte.
No se ha arrancado el juego ni borrado el log de la sesión fallida.
