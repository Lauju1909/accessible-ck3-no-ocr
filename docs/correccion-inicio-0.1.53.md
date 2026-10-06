# Corrección del cierre de Nueva partida — 0.1.53

## Evidencia del fallo

Sesión 47b16475-e444-4e08-8dd2-2ab9cda1c278, ejecución
79104408-de68-4aea-889c-3ac60188d8e3. El 6 de octubre, a las 12:24:55 JST,
el jugador pulsó Intro sin Ctrl sobre Nueva partida. El lector conservó
como última instantánea `main/new`; no hay transición observada a bookmarks.
Dos anuncios Tolk aceptados y ninguna entrada `protocol_error`; después
se registró la desconexión del juego. No se atribuye a Ctrl+Intro pulsado.

El informe `crashes/ck3_20261006_122455` contiene un minidump de CK3
1.20.0.3: excepción 0xc0000005 de lectura, dirección 0x368, RVA de
instrucción 0xAF2D66. RDI es cero y RBX es 0x5A; la instrucción lee
`[rdi + rbx*8 + 0x98]`, que coincide con 0x368.

Inspección local del ejecutable y del registro de funciones del volcado:
`IsGameViewOpen` tiene adaptador RVA 0xA98F00, que apunta a 0xA78CE0.
Esa función obtiene el gestor de ventanas, permite que sea nulo y salta a
0xAF2D20, que contiene la instrucción del fallo. No se han modificado
binarios ni utilizado direcciones como parte de la implementación.

## Causa y cambio

El helper de inicio 0.1.52 compartía comprobaciones entre frontend y mapa:
`IsGameViewOpen` y `IsPauseMenuShown`. El frontend nativo no usa esos
getters. Una condición de ventana inactiva en `And` no evita evaluar sus
otros argumentos; la evaluación puede suceder al construir los controles,
sin pulsar el nuevo atajo.

`campaign_start.context` separa ahora explícitamente las dos superficies.
Destacados y su ficha usan el arbitraje de modales del frontend existente.
El mapa conserva las exclusiones nativas de Reglas, pausa y editores que
ya estaban implementadas en esa superficie. Se rechazan superficies
ajenas al contrato. No se cambian las acciones nativas de Empezar.

La prueba de regresión evalúa las condiciones con el frontend inactivo y
un `IsGameViewOpen` que falla si se invoca: falla en bookmarks y character
antes de corregir; las 13 pruebas específicas pasan después. Las pruebas
anteriores daban por disponibles todos los getters y no cubrían esta
fase de creación; no probaron ausencia de crashes del motor.

## Validación y entrega

Sonda aislada preparada con `tools/probe_start_crash.py`, sesión
16f777a8-c538-4bfa-8d25-29fa00458ff2. Genera el payload completo y comprueba
que frontend_bookmarks.gui no contenga ninguno de los dos getters.
Abre Nueva partida mediante el callback original, sin iniciar campaña,
y emite marcas tras crear la pantalla y después de mantenerla abierta.
La sonda no acredita despacho físico de teclas ni voz del jugador.

Ejecución: `opening` y `created` observados a las 12:33:01 JST; transición
a tutorial y anuncios semánticos del motor posteriores. A las 12:35:12 el
proceso propio 29616 seguía respondiendo; error.log tenía cero bytes y no
había informes de crash. No apareció la marca `stable`: no se atribuye a
esa animación la comprobación de permanencia. Se cerró únicamente el proceso
verificado de la sonda, que no había iniciado campaña.

Instalada 0.1.53 en el perfil habitual de OneDrive, generación
32322ea6-8169-4579-aaf9-f6359cc221fc. Comprobados los hashes de los 19 archivos
del recibo y ausencia de ambos getters en el frontend instalado. No se
reiniciaron los registros del perfil habitual. CK3 queda cerrado. Pendiente
confirmación del jugador al abrir Nueva partida con teclado y lector;
la prueba automática no valida Ctrl+Intro físico ni acceso a la campaña.
[Evidencia](evidencia/correccion-inicio-0.1.53.json).


## Confirmación posterior con 0.1.53

El 6 de octubre el jugador inició campaña con Ctrl+Intro desde la ficha
geográfica. Una activación aceptada, 68 anuncios Tolk aceptados y cero
errores observados del mod. El recorrido no valida las otras superficies
ni el aviso sin selección. La interfaz de campaña sigue pendiente.
[Revisión de la sesión](validacion-empezar-0.1.53.md).
