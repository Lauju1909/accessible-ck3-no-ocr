# Validación física de Empezar — 0.1.53

El jugador confirma que inició partida correctamente y aporta una captura
 de campaña pausada el 1 de enero de 867. Revisión del 6 de octubre de
2026 hasta las 03:47:30 UTC (12:47:30 JST), sin cerrar CK3 ni reiniciar logs.

Sesión: 32322ea6-8169-4579-aaf9-f6359cc221fc.
Ejecución: 38208f7f-4359-41b3-9c9e-b18fb8d77e43.
Perfil: OneDrive/Documentos/Paradox Interactive/Crusader Kings III.

## Evidencia observada

- Nueva partida abre y permite navegar hasta Irlanda y Oriel.
- A las 03:40:07 UTC se registra Intro con Ctrl, sin Alt ni Shift,
  desde lobby_character, foco aac_lobby_character/c_oriel/obscured/14060.
  La ficha leída corresponde a Congalach de Oriel.
- A las 12:40:07 JST debug.log contiene exactamente una marca
  AAC_START1 de esta sesión: lobby_character, activate, accepted.
  Después aparecen los ciclos nativos de preparación de campaña.
- La compañera registra 68 anuncios Tolk, todos aceptados, 69 snapshots
  y seis transiciones de ventana. Cero errores de protocolo o desconexión.
  Su último evento es pérdida de primer plano a las 03:40:25 UTC.
- reader.stderr.txt y gui_warnings.log tienen cero bytes.
  El proceso 25980 continúa abierto y responde en la revisión.

## Errores y alcance

error.log contiene 27 líneas nativas: 17 de FRONTEND_CONTINUE_TT, dos
 del tutorial reactive_advice_religion, una de historia japonesa, cinco de
asignación de consejeros chinos y dos de sucesión japonesa. La última es
anterior al inicio (12:37:50 JST). No aparecen errores de GUI, animaciones
o archivos AAC. debug.log contiene avisos nativos de ambiente river_node.
No se atribuyen al mod ni se afirma que CK3 carezca de errores.

No se encontraron bugs del mod en este recorrido. Queda confirmada la
entrada en campaña desde la ficha geográfica mediante Ctrl+Intro. Esta
sesión no prueba el aviso sin selección, requisitos bloqueados ni inicio
desde destacados. Tampoco acredita accesibilidad de la interfaz de campaña,
que sigue pendiente. Las pruebas técnicas anteriores se conservan en los
documentos de implementación y corrección.

[Evidencia estructurada](evidencia/validacion-empezar-0.1.53.json).
