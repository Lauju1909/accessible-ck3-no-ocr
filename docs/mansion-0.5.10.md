# Mansión, 0.5.10 experimental

Petición: adaptar la ventana central de la mansión siguiendo el orden de la captura del jugador. Mayús+V conserva los tooltips; Mayús+Intro queda libre. Escape y Retroceso vuelven un nivel.

## Recorrido

Desde Casa, Intro sobre Residencia abre `domicile_window`. La nueva hoja `domicile_sheet` (AACDM1, `aac_dm_`) toma el foco antes que Casa y tiene estas zonas: cabecera y cambio de nombre cuando está permitido; pestaña lateral de detalles; controles superiores (ocultar/mostrar interfaz, ir a ubicación y cerrar); escena de edificios; traslado cuando la GUI lo permite. Arriba/Abajo recorren elementos; Re/Av Pág e Izquierda/Derecha recorren zonas. Las listas conservan el orden del modelo nativo; no se ha demostrado que coincida con el orden geométrico de una mansión con varios edificios.

Intro sobre un edificio ejecuta la selección nativa y abre el panel derecho. Casillas vacías en modo de gestión: elegir un edificio y abrir su vista previa. Casillas internas: leer su bloqueo, vacantes, ocupación o construcción y seleccionar con el callback del juego. Árbol: lista de nodos del modelo nativo; Intro examina, Mayús+V da `GetNodeTooltip`. La topología entre ramas no se reconstruye en esta entrega.

Efectos y costes diferencian la vista previa de la siguiente mejora real. Costes de oro, tesoro, prestigio, piedad, influencia, rebaño y tiempo aparecen solo si la GUI los presenta. Intro despliega las partidas del ValueBreakdown, con el segundo nivel que soporta el motor común. No se declara profundidad ilimitada. Mayús+V lee la información del elemento; cada partida se puede recorrer y leer. Los recursos del resumen conservan signo y dos decimales.

En Acciones: Ctrl+Intro construye o mejora con `IsValidCommand` y los callbacks originales; el tooltip explica los requisitos si está bloqueado. Intro sobre Demoler o Cancelar abre la confirmación original. No se demuele el edificio principal. No se anuncia una obra como completada al enviar el comando. Escape/Retroceso navegan atrás dentro del panel, cierran el panel, cierran el resumen o cierran la mansión, según el estado. Se conserva el cursor de la escena al volver de un edificio.

## Alcance y evidencia

Implementados los accesos nativos a renombrar y al planificador de traslado; sus ventanas de destino no se adaptan en esta entrega. El gabinete de curiosidades, contactos, seguidores y discípulos de otros tipos de domicilio tampoco se declaran cubiertos. El objetivo es la mansión japonesa mostrada por el jugador.

Pruebas específicas: 10 de mansión y 18 de casas aprobadas. Cubren lectura en orden por zonas, apertura del edificio y su tooltip, casilla vacía sin leer un edificio inexistente, casilla interna bloqueada, desgloses, mejora con el objeto correcto y revalidación, cancelación por confirmación, regreso de un nivel y auditoría de los atajos originales. No sustituyen una sesión viva; falta comprobar el despacho físico, las clases de ventana, los cambios de modo, los costes y acciones en el juego y la recuperación del foco con lector. La suite completa no se ejecuta por indicación del jugador.

Generador: 0.5.10-experimental para CK3 1.20.1.1. La ventana `gui/window_domicile.gui` ya estaba gestionada por la capa de eventos: se reutiliza su inventario de instalación/reversión, sin duplicarlo. `tests/test-domicile-install.ps1` comprueba la actualización entre los payloads 0.5.9 y 0.5.10, sus hashes y la reversión en un perfil aislado, sin ejecutar la batería completa de instalación.

Prueba de instalación específica aprobada: actualización real del payload 0.5.9 al 0.5.10, comparación SHA256 de la GUI instalada y desinstalación, en un perfil aislado. El primer intento detectó un inventario duplicado de window_domicile.gui; se retiró la ampliación redundante y se conservó el inventario original de eventos. El paquete generado para la prueba tiene sesión `d0a7c1d0-c3e6-4cd4-a46c-1dde3dab7f6c`.

Instalado en el perfil habitual reutilizando el payload generado por dev_install.bat y las comprobaciones de Install-DevPayload. start.bat arrancó el juego sin depuración y la compañera detectó NVDA; reader.stderr vacío y SHA256 de window_domicile.gui instalado igual al del payload. Run `ff5dfd08-58be-4462-8127-1e81648cb0d4`. Esto acredita instalación y arranque, no el recorrido de mansión con lector.
