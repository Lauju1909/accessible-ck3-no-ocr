# Descripción de ventaja en rasgos — 0.1.51

La sesión `44a94cd5-ca12-444e-9e24-57aeb43ae6ba` publicó la descripción
de rasgos de Hasan, ID 13641, en `c_qazwin`. El lector rechazó
`advantage_icon` y silenció el mensaje completo.

El decodificador admite ahora ese icono concreto como «Ventaja». Conserva
el texto, los signos y los efectos; cuando el texto contiguo ya expresa
«Ventaja en desierto:» o «Ventaja en tierras áridas:», evita repetir la
etiqueta. La comparación no cruza líneas ni acepta «Desventaja» como
«Ventaja». Los iconos desconocidos siguen produciendo un error.

La reproducción anterior a la corrección fallaba en uno de los 77 mensajes
AAC5 de la sesión. La prueba nueva reproduce todos y comprueba ambos
efectos +2, el efecto de opinión -10, el icono sin etiqueta y un valor
negativo. No cambia la GUI de rasgos ni la selección del personaje.

Pendiente de nueva prueba física con lector: abrir la ficha de Hasan,
ir a Rasgos y consultar la descripción. La revisión de 0.1.50 conserva
su resultado histórico; el arreglo automatizado no certifica la voz oída.
El commit continúa pendiente de una revisión sin bugs, conforme a la
condición del jugador.

Pasan 35 pruebas pertinentes: nueve de textos vivos, cinco de iconos y
21 de colecciones. Instalada en el perfil habitual de OneDrive, generación
`4cfbd0ef-ee4b-4968-809b-0db5319471af`. Los 19 archivos coinciden por hash
con las fuentes y el payload; descriptor y configuración verificados.
CK3 permanece cerrado y los cinco registros de la revisión conservan sus
hashes. Evidencia: `evidencia/ventaja-rasgos-0.1.51.json`.

Validación posterior: el jugador indica «Listo» y `11bb04ed` registra
dos lecturas completas de la descripción, aceptadas por Tolk y sin errores
de protocolo. La revisión no encuentra bugs del mod; se cumple la condición
de commit. Véase `validacion-ventaja-0.1.51.md` para su alcance.
