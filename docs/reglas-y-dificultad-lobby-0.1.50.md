# Reglas y dificultad en Elegir otro personaje — 0.1.50

La petición se limita a la elección inicial de un jugador, después de
«Elegir otro personaje». No añade estos atajos a los personajes predefinidos.

- **Alt+R** abre `OpenGameRules`, la ventana original ya adaptada. Conserva
  la lectura, flechas para recorrer y ajustar, Inicio/Fin, Re/Av Pág,
  Aplicar y Cerrar. Categorías y preajustes conservan su cobertura anterior.
- **X** solicita el nivel inmediatamente superior de dificultad; **Z**, el
  inferior. El orden es Muy fácil, Fácil, Normal, Difícil, Muy difícil.
  En los extremos se anuncia el límite y no se cambia ni aplica nada.
- Los atajos funcionan en el mapa, el navegador geográfico y su ficha.
  Tras cerrar o aplicar Reglas se recuperan el origen, ruta, territorio y
  campo. La ficha sigue consultando la dificultad viva.

## Enlace con el juego

`multiplayer_lobby.gui:935` aporta `OpenGameRules`.
`game_rules.gui:270` aporta el contexto `AccessGameRules`, la regla
`difficulty`, los callbacks `GuiGameRule.Prev/Next` y `ApplySettings`.
El nombre y los avisos de logros se leen del ajuste vivo.

Las definiciones de dificultad no están ordenadas por intensidad. Se busca
el nivel pedido mediante los callbacks originales, observando cada paso y
sin aplicar opciones intermedias. La búsqueda admite orden circular o
extremos: invierte una vez si no avanza y está limitada a diez pasos.
Solo se aplica al observar el destino; un pulso posterior comprueba y publica
el resultado. Se impiden solicitudes solapadas. Un estado desconocido o un
cambio de contexto no provoca una aplicación automática.
El ajuste rápido confirmado retira la comprobación antigua de dificultad
para que reabrir Reglas no anuncie un desacuerdo espurio con el valor anterior.

La ventana de Reglas y sus adaptadores son compartidos. Se amplía el
contrato de padres y se añade observación modal en el lobby, con
inicialización idempotente al crear y mostrar. El transporte del mapa
también vacía ahora el canal de identidades de Reglas. Los receptores del
fondo y los respaldos nativos de Escape ceden mediante `enabled`; el panel
geográfico se oculta mientras la ventana nativa está abierta, conservando
su posición. Un anuncio de dificultad no es sobrescrito por la fila del mapa.

Los atajos requieren la superficie y sesión correctas, antes de empezar,
sin Reglas/preajustes, pausa, barbería, diseñador ni buscador de títulos.
X/Z rechazan modificadores; Alt+R exige Alt sin Ctrl ni Shift. Se añaden
sus eventos al diagnóstico de teclado, que no consume entrada.

La auditoría de Alt+R no demostró un conflicto activo con Fe durante esta
elección inicial. No se altera el HUD ni sus atajos de campaña. La prueba
física deberá comprobar que Alt+R abre únicamente Reglas.
X/Z también son alias nativos de velocidad en el HUD, bajo la visibilidad
de `TimelineWidget.ShouldBeVisible`. Su presencia en el catálogo no prueba
un receptor activo durante la elección inicial; queda por verificar el
despacho físico en esta superficie.

## Verificación

Pasan 261 pruebas generales (311,890 segundos), las 12 pruebas específicas
finales tras el último ajuste y 25 pruebas de instalación/reversión.
Instalada en el perfil habitual de OneDrive, generación
`a01af501-b4dd-4e1e-8e4f-76d5c3d6e80a`: los 19 archivos coinciden con
el payload final y las fuentes del lector. Descriptor y configuración
verificados. CK3 permanece cerrado; los cuatro registros anteriores
conservan sus hashes. Véase la evidencia
`evidencia/reglas-y-dificultad-lobby-0.1.50.json`.

Las pruebas contrastan los callbacks y ajustes con la instalación original,
recorren los cinco niveles en ambos sentidos con varios órdenes y extremos,
verifican una aplicación por solicitud, cancelación de generaciones caducadas,
voz, límites y exclusión modal. También ejercitan edición, Aplicar y reapertura
del adaptador de Reglas con origen en el lobby, retorno a los tres orígenes y
transmisión de identidades por el emisor real.

Pendiente de prueba física con teclado y lector. Las pruebas de expresiones
GUI no certifican el despacho del teclado ni la voz oída. No se inicia una
campaña para validar estas funciones.

Recorrido propuesto: entrar en Elegir otro personaje, pulsar X y Z,
abrir Reglas con Alt+R, editar una regla, enfocar Aplicar y pulsar Intro,
reabrir y comprobar el ajuste. Repetir desde una región, un territorio y
la ficha; comprobar que el retorno conserva el foco y que X/Z no ajustan
la dificultad mientras Reglas está abierta.
