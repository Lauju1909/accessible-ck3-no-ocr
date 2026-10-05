# Ficha: Alt+V y tooltip del relacionado con Shift+V

Instalada en el perfil habitual de OneDrive. Pasan 176 pruebas Python y 23
de instalación/reversión; las 15 pruebas de ficha se repitieron después de
ampliar la comprobación de extremos. Verificados 17 archivos gestionados.
No se arrancó CK3 y se conservaron los registros. Evidencia:
[ficha-teclado-0.1.29.json](evidencia/ficha-teclado-0.1.29.json).

El jugador indicó que la corrección 0.1.28 está mejor y pidió sustituir
Alt+I por Alt+V para facilitar el uso con una mano. Solicitó recorrer los
relacionados individualmente y leer sus tooltips mediante Shift+V.

Implementado en 0.1.29:

- Alt+V abre la ficha desde Nueva partida y repite el campo dentro de ella.
- Re/Av Pág cambia categorías. Personajes relacionados comienza por el primer
  acompañante del modelo vivo; Arriba/Abajo recorre sus nombres y parentescos.
- Shift+V lee solo el tooltip del relacionado enfocado. Repetir Shift+V lo
  vuelve a anunciar. No mueve el cursor ni selecciona a ese hijo como gobernante.
- Alt+V vuelve a anunciar su nombre y parentesco; las flechas descartan la
  lectura del tooltip al cambiar de acompañante.
- Se elimina `related_details` de las categorías y del contrato generado.
- Escape conserva su función de volver a la navegación de Nueva partida.

Los alias `_alt_v` y `_shift_v` existen en el catálogo de CK3 1.20.0.3;
la búsqueda en las GUI no encontró receptores de esas combinaciones. El
registro Windows observa ambas combinaciones y conserva su identidad al
soltar primero el modificador; no consume ni simula entrada. Los receptores
GUI revalidan ventana, sesión y modificadores; Shift+V solo está habilitado
en Relacionados. Los receptores del fondo siguen cediendo con `enabled`.

La colección se captura completa antes de leerla, con el control de propietario,
generación, tamaño y reapertura de 0.1.27. El cursor de acompañantes es temporal
y se reinicia con cada captura; no es un identificador persistente de personaje.
El contrato sigue identificando el campo de colección del propietario, cuyo
valor es ahora el acompañante enfocado. No se añade una identidad por índice
ni se habilitan acciones nativas que esos retratos no tienen.

Prueba: con CK3 cerrado y NVDA abierto, ejecutar
`dev_start_character_details.bat`. Seleccionar Svend con Intro, abrir Alt+V,
llegar con Av Pág a Personajes relacionados y escuchar al primer hijo. Pulsar
Shift+V; Abajo debe anunciar al segundo hijo y Shift+V sus propios datos.
Arriba debe recuperar al primero. Probar los extremos, repetir, salir con
Escape y abrir otro personaje. Alt+I ya no abre ni repite la ficha.

La comprobación técnica no acredita el despacho físico. Pendiente de prueba
con teclado y lector de Alt+V, Shift+V y navegación individual.
