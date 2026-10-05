# Inicialización efectiva del lobby — 0.1.34

## Diagnóstico de la sesión del jugador

En `a6ceeec0-b700-4628-9985-51f99ba0031a`, con 0.1.33, hubo dos
pulsaciones de G sin modificadores y ninguna transición a `lobby` o
`geography`. La marca independiente `AAC_LOBBY1` acredita la creación del
widget: conserva la solicitud de entrada, la generación `gg` y el modo de
un jugador. No aparecen las marcas de `_show` ni de inicialización terminada.

El adaptador existía, pero su inicialización dependía de un `_show` que no
se ejecutó al crearse visible. La prueba anterior invocaba ese estado
directamente y no detectaba esta diferencia del ciclo de vida real.
[Evidencia de la sesión fallida](evidencia/lobby-a6ceeec0-0.1.33.json).

## Corrección

El widget comienza inactivo y un estado explícito con `trigger_on_create`
lo prepara después de construir sus hijos. Así los observadores pasan
realmente de ocultos a visibles y publican la ventana efectiva. `_show`
solicita el mismo inicializador para una reapertura. La preparación es
idempotente, requiere que el widget siga vivo y excluye multijugador;
un callback atrasado después de `_hide` no puede reactivarlo.

Las regresiones cubren creación sin `_show`, reapertura, doble
inicialización, cierre antes del callback, multijugador y protección de
Empezar. La prueba del motor utiliza un perfil separado dentro de
`runtime/tutorial-probe`: abre Nueva partida y el mapa mediante callbacks
nativos. Las sondas no se incluyen en el mod instalado.

## Comprobación y entrega

Pasan 199 pruebas generales, incluidas 22 de geografía. Comando ejecutado:

```powershell
python -B -m unittest discover -s tests -q
```

La primera sonda (`2ebee57d`) acreditó `created`, `initialized`, AACW1
`lobby` y la instrucción para G. Su cadena de navegación se programó al
crear el widget y no esperó a que el lobby estuviera preparado; no acreditó
la navegación. La segunda (`8f1261ae`) esperó los estados reales de ventana
y lista preparada antes de invocar los mismos callbacks de cada control:

1. Abrir la lista: `global_flood_region`, posición 1 de 700. Este nombre
   técnico es el que devuelve el juego; no se inventó una traducción.
2. Entrar: subregión Río Amarillo, posición 1 de 32.
3. Entrar: Reino de Guannei, titular Wáng Li Cān de Guannei, posición 1 de 5.
4. Volver dos niveles: se recuperan exactamente las identidades de Río
   Amarillo y de la región raíz.
5. Cerrar al lobby, reabrir las regiones y volver a cerrar al lobby.

Se recibieron 12 controles semánticos válidos y cero errores del
decodificador de la compañera. El motor no registró errores GUI durante
esta sonda; sí conserva errores nativos de historia, sucesión y scripts.
La sonda no ejecutó Tolk y no es una prueba de voz ni teclado físico.

0.1.34 está instalada en el perfil habitual de OneDrive, con CK3 cerrado.
Se verificaron los hashes de los 19 archivos gestionados y la ausencia de
callbacks de la sonda en el payload instalado. Sesión de generación:
`b1bbeb49-0176-40d5-b5d6-0782b09ff1ac`.
[Evidencia con mensajes, hashes y límites](evidencia/correccion-arranque-lobby-0.1.34.json).

## Límites

Una sonda interna no acredita el despacho de pulsaciones físicas ni que el
lector haya pronunciado el texto. La confirmación del jugador sigue
pendiente. La navegación termina en condados; la selección del gobernante
y el inicio de campaña conservan su alcance pendiente.

Para la prueba humana: arrancar con `dev_start.bat`, entrar en Nueva
partida y en Elegir otro personaje. Debe anunciarse la instrucción de G.
G abre las regiones; flechas recorren, Intro entra y Retroceso vuelve al
elemento anterior.
