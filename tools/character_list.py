"""Filas de las listas de personajes del juego (CharacterSelectionList) para las hojas (0.3.6).

45 ventanas de CK3 usan la misma plantilla (vbox_character_list de shared/lists.gui:
modelo CharacterSelectionList.GetList, fila CharacterListItem): nombrar consejero,
nombrar un puesto de la corte, matrimonio, aliados al declarar la guerra, agentes
de conjura… (docs/evaluacion-acciones-2026-10-11.md). La fila es siempre la
misma con un dato propio por ventana (aptitud, habilidad del puesto).

Decisión del jugador (11 de octubre de 2026): la fila dice nombre, edad, relación,
opinión y el dato propio; el resto (habilidades, relación completa) con Mayús+V.
Las expresiones se evalúan con Character en contexto (datacontext de la fila).
"""
from __future__ import annotations

from gui_expr import signed, years
from sheet_engine import Act, Rows
from shortcut_diagnostics import join

ROW_CONTEXT = 'CharacterListItem.GetCharacter'
# Habilidades en el orden de la fila nativa (widget_character_list_item).
SKILLS = ('diplomacy', 'martial', 'stewardship', 'intrigue', 'learning', 'prowess')


def optional(value: str) -> str:
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate(', ', {value}))"


def text(extra: str | None = None) -> str:
    """«Ragnar, 28 años, Tu cortesano, opinión +5, Aptitud: Buena» (sin relación consigo mismo)."""
    relation = 'Character.GetRelationToString(GetPlayer)'
    parts = ['Character.GetUINameNoTooltip', "', '", years('Character.GetAge'),
             f"Select_CString(Character.HasRelationTo(GetPlayer), Concatenate(', ', {relation}), '')",
             f"Select_CString(Character.IsLocalPlayer, '', Concatenate(', opinión ', {signed('Character.GetOpinionOf(GetPlayer)')}))"]
    if extra:
        parts.append(optional(extra))
    return join(parts)


def skills() -> str:
    """«Diplomacia 12, Marcial 9, …» con los nombres de los conceptos del juego (game_concept_martial)."""
    parts = []
    for n, key in enumerate(SKILLS):
        parts += ([] if not n else ["', '"]) + [f"Localize('game_concept_{key}')", "' '",
                                                 f"IntToString(Character.GetSkill('{key}'))"]
    return join(parts)


def detail(extra: str | None = None) -> str:
    """Mayús+V: habilidades y relación completa."""
    parts = [skills(), "'. '", 'Character.GetRelationToStringExtended(GetPlayer)']
    if extra:
        parts += ["'. '", extra]
    return join(parts)


def skill_of(name: str) -> str:
    """«Diplomacia 12»: la habilidad cuyo nombre localizado es «name» (la del puesto del consejo).

    El nombre del juego puede ser el de la habilidad («Marcialidad») o el del concepto
    («Marcial»); si no coincide ninguno no se dice nada.
    """
    result = "''"
    for key in reversed(SKILLS):
        same = f"Or(EqualTo_string({name}, Localize('{key}')), EqualTo_string({name}, Localize('game_concept_{key}')))"
        result = (f"Select_CString({same}, "
                  f"Concatenate({name}, Concatenate(' ', IntToString(Character.GetSkill('{key}')))), {result})")
    return result


def candidates(key: str, model: str, *, extra: str | None = None, more: str | None = None,
               action: str | Act | None = None, person: bool = False, ctrl: tuple[Act, ...] = (),
               available: str = "'(bool)yes'", person_then: tuple[str, ...] = ()) -> Rows:
    """Segmento de la lista de candidatos de una ventana (modelo CharacterSelectionList.GetList)."""
    return Rows(key, model, text(extra), detail(more), context=ROW_CONTEXT, person=person, action=action, ctrl=ctrl,
                available=available, person_then=person_then)
