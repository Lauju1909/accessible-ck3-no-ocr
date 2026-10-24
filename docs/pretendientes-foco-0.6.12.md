# Revisión de la prueba de F2 y pretendientes completos — 0.6.12

Prueba del jugador del 24 de octubre de 2026 (sesión 8cff41dc, 0.6.11) con tres capturas: Mi señorío, la vista del título
y la lista de pretendientes. Pedidos: revisar el registro; que los pretendientes digan lo que muestra su tarjeta; que al cerrar
los pretendientes el foco vuelva a donde estaba; y arreglar los silencios, los «Sin texto» y el aviso mudo de la sección 2.

Estado: **implementado y comprobado técnicamente** (`tests/test_realm_sheet.py` 18, `tests/test_title_sheet.py` 17).
**Sin probar en el juego.**

## Lo que dijo el registro

`reader.jsonl` y `error.log` de la sesión 8cff41dc; ningún `console.cpp:1245`.

| Síntoma | Causa | Corrección |
|---|---|---|
| Av Pág de Resumen a Dominio no decía nada, y la fila del ducado tampoco (al subir desde el condado: silencio) | `Title.IsHeldBy` figura en `data_types` pero la GUI no la encuentra (`error.log`: «Could not find data system function 'IsHeldBy'»). Toda la expresión del ducado fallaba y su productor no publicaba | `ObjectsEqual(DuchyGroup.GetDuchy.GetHolder, GetPlayer)`, como `buttons.gui`. Una prueba exige que F2 no use `IsHeldBy` |
| «Sin texto» en la categoría Vasallos de la vista del título | El juego deja vacío `DeJureVassalGroupItem.GetOwnedBy` en algunos grupos (la ventana no muestra cabecera) | La cabecera dice cuántos títulos tiene el grupo («1 título») |
| Escape en los pretendientes llevaba a F2 (Resumen) | Escape lo recibía el cierre de la vista del título, que cierra también los pretendientes (`TitleViewWindow.Close` + `CloseClaimants`), y el foco bajaba a la hoja de debajo | Mientras los pretendientes están abiertos (`aac_cl_open`), ese cierre se deshabilita (`enabled`) y Escape llega al de los pretendientes (`ClaimantsWindow.Close`): el foco vuelve a la vista del título, en «5 pretendientes» |

**Confirmado en el registro (0.6.11):** Intro sobre el título y sobre el ducado abre su vista; «Ley del señorío: Vasallos
autónomos»; Desarrollo y Control como filas propias; «Límite de dominio: 1 de 5 posesiones»; Ingresos con «Intro: desplegar el
desglose». **No se probaron:** desplegar los desgloses, Mayús+V de la posesión, la diarquía y los contratos.

**Otros, sin cambios:**
- El tooltip del escudo (`GetCOADefaultTooltip`) del título principal repite su bloque (titular, política fronteriza, sucesión):
  es el texto del juego.
- Mayús+V sobre Levas dice «Sin información adicional»: el icono nativo solo se titula «Levas»; su desglose está en Intro.
- `error.log` tiene 25 236 errores de `FRONTEND_CONTINUE_TT` del menú principal: es una clave de la localización del juego, no
  una expresión del mod. Queda para revisar.

## Pretendientes: la tarjeta completa

Cada pretendiente se lee en una línea, en el orden de su tarjeta (`window_title_claimants.gui`): nombre; lo que da el retrato
(edad, parentesco, opinión hacia ti e iconos de estado, la misma lista que los cortesanos, `courtier_item.STATUS`); tipo de
derecho y si es un aliado que no es una amenaza; y la casa (escudo y nombre, solo con dinastía,
`Character.GetDynastyHouseNameNoTooltip`). Por ejemplo: «Tadg mac Muiredach Carthaigh, 16 años, Tu hijo, opinión +75,
heredero jugable. Derecho implícito. Casa Carthaigh».

Mayús+V: relación completa, opinión desglosada, tooltip de cada icono del retrato, el concepto del derecho (implícito,
reivindicado o no reivindicado), por qué no es una amenaza si es aliado, y la comparación de fuerzas.

## Pendiente de confirmar en el juego

1. Que Av Pág a Dominio diga «Dominio. Gran ducado de Munster, de iure, no es tuyo. 1 de 1».
2. Que Escape en los pretendientes deje la vista del título abierta y vuelva a «5 pretendientes».
3. Los iconos del retrato reales de los pretendientes y su casa.
4. Lo que quedó sin probar de 0.6.11: desgloses, Mayús+V de la posesión, diarquía y contratos.
