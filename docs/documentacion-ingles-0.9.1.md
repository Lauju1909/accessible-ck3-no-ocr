# Documentación para jugadores en inglés (0.9.1)

Pedido del jugador (6 de diciembre de 2026): la comunidad de jugadores es sobre todo anglófona, así que como mínimo el inglés debe estar listo. Se empieza por la documentación; la traducción del mod viene después.

## Qué se hizo

**Implementado**:

- Documentos en inglés, idioma principal para los jugadores:
  - `STATUS.md`, traducción de `ESTADO.md`;
  - `KEYS.md`, traducción de `ATAJOS.md`;
  - `THIRD-PARTY-NOTICES.md`, en inglés. El texto en español pasa a `COMPONENTES-DE-TERCEROS.md`.
- Cada documento nombra su pareja en el otro idioma con el nombre del archivo, sin enlace, porque en la release están en carpetas distintas.
- `README.md` empieza en inglés (descripción, enlaces, aviso de idioma y licencia) y sigue con un bloque «En español» antes del historial de entregas.
- Los textos en inglés avisan de que **el mod habla en español**. Lo que se oye se cita en español con su significado en inglés entre paréntesis, por ejemplo «Ventana del juego sin lectura todavía» (game window not readable yet). Las teclas usan sus nombres en inglés (Enter, Shift, Page Up, Backspace, Delete).
- El punto «Idioma» de `ESTADO.md` y `STATUS.md` cuenta lo observado con el juego en inglés (sección siguiente) y que la traducción del mod está prevista.

**Release** (`build_release.py`):

- En la raíz, `README.txt` (inglés, plantilla `tools/release/README.txt`) y `LEEME.txt`, cada uno con el otro idioma al principio.
- `LICENSE` en la raíz.
- La documentación en `documents/english/` y `documents/spanish/`.
- `check_docs` se niega a armar la release si falta un documento en algún idioma o una plantilla. También se niega si `STATUS.md`, `KEYS.md`, `ESTADO.md` o `ATAJOS.md` no dicen la versión del mod («0.9.1 experimental») y la del juego, para que una traducción sin actualizar no viaje con una versión nueva.

**Regla nueva** en `AGENTS.md` y `CLAUDE.md`: al cambiar un documento para jugadores, actualizar su pareja en la misma entrega.

## El registro con el juego en inglés

El jugador puso CK3 en inglés (`pdx_settings.txt`: `l_english`) y jugó unos cuatro minutos con la release `431a7402` (run `dd736d45`, sin modo depuración). **Observado** en `reader.jsonl`:

- Los textos del juego salen en inglés: menú («Continue», «New Game»), títulos («Earldom of Dubhlinn»), rasgos, tooltips y fecha («1st of January, 1067 AD»).
- Las palabras del mod salen en español, mezcladas en la misma frase:
  - «Cultura: Norse-Gael. Rito: … Gobernante: you.»
  - «41 años»
  - «Rasgos. Lustful. 1 de 4.»
  - «Oro: 16, +1,7 al mes»
  - «Velocidad 3. En pausa.»
- En los tooltips, el nombre que el mod pone a un icono se duplica con el del juego: «Intrigue: Intriga. +2».
- La fe se oyó como «Catolicismo», en español, con el juego en inglés. **Sin explicar**: no está en el mod generado; una posibilidad no comprobada es que venga de la partida guardada en español.
- No hay `console.cpp:1245`. `error.log` solo trae un error del propio juego (`scheme_manager.cpp`, «Steal Artifact»).
- Iconos sin nombre en la compañera: `trade_category_fabrics` y `court_physician_icon`.
- Aparte del idioma, con F1 abierta salió dos veces «Ventana del juego sin lectura todavía» sin una tecla justo antes (00:43:11 y 00:43:31 UTC). Pendiente de investigar.

## Cómo se traduciría el mod (propuesto, sin implementar)

- **GUI**: los textos propios del generador (unos 1.570 literales en 142 archivos de `tools/`) pasan a claves de localización `Localize('AAC_…')`, que la GUI ya usa con claves del juego. El generador escribe los `.yml` de los nueve idiomas de CK3: español en `spanish`, inglés en `english` y en los demás. El juego elige el suyo, así que el inglés por defecto sale sin detectar nada.
- **Compañera**: unos 270 textos pasan a un catálogo por idioma. El mod le enviaría al arrancar una clave que el propio juego traduce, para saber el idioma cargado; como respaldo, `pdx_settings.txt`.
- **Números y teclas**: separador decimal según el idioma y nombres de teclas en inglés.
- **Prueba** que falle si queda español fuera de los catálogos.
- **Riesgo**: el presupuesto de longitud de las expresiones del HUD (`test_expression_budget`), por el pico de memoria de 0.7.14; las claves tienen que ser cortas.

## Comprobado técnicamente

- `build_release.py` arma la release con `README.txt`, `LEEME.txt`, `LICENSE` y las dos carpetas de `documents`.
- `check_docs` rechaza una release con un documento ausente o sin la versión actual.
- Sin prueba del jugador: la documentación en inglés no se ha leído con NVDA dentro del paquete.
