# Validación del jugador y revisión de 0.1.35

El jugador confirmó «Perfecto» y pidió revisar el log antes del commit.
Se examinó la sesión `c0f9d43d-811b-4267-8003-80ade2498882`, con CK3
1.20.0.3 y 0.1.35. La instantánea revisada contiene 446 controles y 452
anuncios Tolk aceptados, sin fallos funcionales de protocolo, salida del
lector o GUI. `reader.stderr.txt` está vacío.

El recorrido físico registra apertura por G, Intro, Retroceso, flechas,
Fin y Re Pág. No se atribuye a esta sesión una prueba de Inicio, Av Pág,
selección del gobernante ni comienzo de campaña. Tampoco se volvieron a
recorrer los tres titulares afectados por apodos; su corrección mantiene
la reproducción exacta de la sesión anterior y sus regresiones específicas.

El contador acotado de diagnóstico de Abajo llegó a 256 y produjo el aviso
previsto `Contador saturado: geography_down; recuento posterior incompleto.`
Es un límite del recuento auxiliar. Se aceptaron 43 anuncios posteriores
al aviso; la navegación y la voz continuaron. No usar ese contador para
afirmar cuántas pulsaciones se ejecutaron después de saturarse.

Los errores del motor corresponden a tutorial, historia de personajes,
sucesión y efectos de religión en archivos nativos. No aparecen errores
de GUI ni de las funciones del adaptador durante el recorrido revisado.
Algunas regiones conservan el nombre técnico que entrega el juego.

La revisión se hizo mientras CK3 seguía abierto, sin modificar ni truncar
sus logs. La evidencia registra el instante final de la captura examinada;
no es una certificación de futuras acciones de esa sesión.

Pasan las 201 pruebas generales y las 25 pruebas de instalación, migración
y reversión en perfiles aislados. Comandos ejecutados:

```powershell
python -B -m unittest discover -s tests -q
./tests/test-dev-install.ps1
```

[Evidencia de la sesión](evidencia/validacion-geografia-0.1.35.json).
