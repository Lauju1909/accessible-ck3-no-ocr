# Consejo: aviso de pestañas y puesto vacío (0.5.6)

Pedido del jugador (16 de octubre de 2026), con un personaje vasallo y sin cónyuge (run 4fefe219):
- **Puesto vacío sin nombre.** Sin cónyuge, el puesto no trae tarea ni nombre y la fila decía «: sin nombrar». Ahora, si el nombre de la tarea
  viene vacío, se usa el nombre del juego del puesto (`Localize('councillor_spouse')`, etc.), en tu consejo y en los del señor.
- **Consejo del señor.** Es otra pestaña nativa (Ctrl+2; Ctrl+3 el del señor principal). La hoja no avisaba de que existía y la traza de teclado
  no registraba Ctrl+cifra, así que el registro no demuestra si se pulsó. Ahora la etiqueta de «Tu consejo» añade «Ctrl+2: consejo del señor»
  (y Ctrl+3 si hay señor principal) mientras no seas independiente, y la traza registra `ctrl_1…ctrl_4`. **Si Ctrl+2 no cambia de pestaña, se
  verá ahora en el registro.** 

## Comprobación (run 2b0c4830)
Confirmado en el registro del jugador: Ctrl+2 y Ctrl+1 cambian de pestaña y se registran (`ctrl_1`, `ctrl_2`); el consejo del señor se lee con
«opinión hacia su señor +22…» y Intro abre la ficha F1; «Cónyuge: sin nombrar» ya lleva nombre; `error.log` sin entradas nuevas (solo
`FRONTEND_CONTINUE_TT`) y `console.cpp:1245` 0 veces. Ctrl+3 no hace nada porque este personaje no tiene señor principal.
Retoque cosmético: en el consejo del señor, el propio jugador salía como «tú, Intriga 11, Eres tú., pariente, con tierras»; ahora sin
relación ni parentesco contigo.
