"""Lectura atómica de la colección viva de acompañantes de una ficha.

El índice solo serializa el recorrido; la identidad publicada es la del campo
de colección de su propietario, nunca un índice presentado como personaje.
"""
from __future__ import annotations

from gui_expr import years
from shortcut_diagnostics import get, join, set_value
from window_navigation import active


def snapshot_key(owner: str) -> str:
    return join([owner, "'/'", get('aac_generation'), "'/'",
                 'IntToString(GetDataModelSize(GameSetup.GetSelectedCharacter.GetRelatedCharacters))'])


def available(owner: str) -> str:
    return (f"And(EqualTo_string({get('aac_related_owner')}, {snapshot_key(owner)}), "
            "GetVariableSystem.HasValue('aac_related_state', 'ready'))")


def slot(kind: str) -> str:
    return f"GetVariableSystem.Get(Concatenate('aac_related_{kind}_', {get('aac_related_cursor')}))"


def move(direction: str) -> str:
    gate = "And(GetVariableSystem.HasValue('aac_character_focus', 'related'), GetVariableSystem.HasValue('aac_related_state', 'ready'))"
    target = slot('previous' if direction == 'up' else 'next')
    return f"Select_CString(And({gate}, Not(EqualTo_string({target}, ''))), {target}, {get('aac_related_cursor')})"


def value(owner: str) -> str:
    text = f"Select_CString(GetVariableSystem.HasValue('aac_related_tooltip', 'yes'), {slot('tooltip')}, {slot('name')})"
    text = f"Select_CString(EqualTo_int32(GetDataModelSize(GameSetup.GetSelectedCharacter.GetRelatedCharacters), '(int32)0'), '', {text})"
    return (f"Select_CString({available(owner)}, Select_CString(EqualTo_string({text}, ''), "
            f"'No hay personajes relacionados en esta ficha.', {text}), "
            "Select_CString(GetVariableSystem.HasValue('aac_related_state', 'error'), "
            "'No se pudo completar la lectura de relacionados. Cierra y vuelve a abrir la ficha.', "
            "'Cargando personajes relacionados.'))")


def name(owner: str) -> str:
    present = "Not(EqualTo_int32(GetDataModelSize(GameSetup.GetSelectedCharacter.GetRelatedCharacters), '(int32)0'))"
    return f"Select_CString(And({available(owner)}, And({present}, Not(EqualTo_string({slot('relation')}, '')))), {slot('relation')}, 'Personajes')"


def observer(owner: str, known: str) -> str:
    key = snapshot_key(owner)
    gate = f'And({active("character")}, And(GameSetup.HasSelectedCharacter, {known}))'
    same = f'EqualTo_string({get("aac_related_owner")}, {key})'
    loading = f"And({gate}, And({same}, GetVariableSystem.HasValue('aac_related_state', 'loading')))"
    init = [('aac_related_owner', key), ('aac_related_names', "''"),
            ('aac_related_details', "''"), ('aac_related_index', "'0'"),
            ('aac_related_cursor', "'0'"), ('aac_related_tooltip', "''"),
            ('aac_related_state', "'loading'")]
    initialize = '\n'.join(set_value(name, expression) for name, expression in init)
    row_gate = (f"And({loading}, EqualTo_string({get('aac_related_index')}, "
                'IntToString(PdxGuiWidget.GetIndexInDataModel)))')
    label = join(['BookmarkCharacter.GetName', "', '", years('BookmarkCharacter.GetAge')])
    updates = [('aac_related_names', join([get('aac_related_names'), label, "'. '"])),
               ('aac_related_details', join([get('aac_related_details'), label, "'. '",
                                            'BookmarkCharacter.GetTooltip', "'. '"])),
               ('aac_related_index', 'IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, \'(int32)1\'))')]
    statements = set_value('aac_related_row_allowed', f"Select_CString({row_gate}, 'yes', '')")
    index = 'PdxGuiWidget.GetIndexInDataModel'
    last = "Add_int32(GetDataModelSize(GameSetup.GetSelectedCharacter.GetRelatedCharacters), '(int32)-1')"
    slots = [('relation', 'BookmarkCharacter.GetRelation'),
             ('name', label), ('tooltip', 'BookmarkCharacter.GetTooltip'),
             ('previous', f"IntToString(Max_int32('(int32)0', Add_int32({index}, '(int32)-1')))"),
             ('next', f"IntToString(Min_int32({last}, Add_int32({index}, '(int32)1')))" )]
    for kind, expression in slots:
        destination = f"Concatenate('aac_related_{kind}_', IntToString({index}))"
        statements += f"\non_finish = \"[GetVariableSystem.Set({destination}, Select_CString(GetVariableSystem.HasValue('aac_related_row_allowed', 'yes'), {expression}, GetVariableSystem.Get({destination})))]\""
    for name, expression in updates:
        statements += '\n' + set_value(name, f"Select_CString(GetVariableSystem.HasValue('aac_related_row_allowed', 'yes'), {expression}, {get(name)})")
    complete = f"And({loading}, EqualTo_string({get('aac_related_index')}, IntToString(GetDataModelSize(GameSetup.GetSelectedCharacter.GetRelatedCharacters))))"
    return f'''
    widget = {{ name = aac_related_reset size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({gate}, Not({same}))]"
        state = {{ name = _show duration = 0.01 {initialize} }}
    }}
    widget = {{ name = aac_related_observer size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{loading}]"
        datamodel = "[GameSetup.GetSelectedCharacter.GetRelatedCharacters]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            state = {{ name = aac_related_row trigger_when = "[{row_gate}]" duration = 0.01
                {statements}
            }}
        }} }}
    }}
    widget = {{ name = aac_related_complete size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{complete}]"
        state = {{ name = _show duration = 0.01
            {set_value('aac_related_state', f"Select_CString({complete}, 'ready', {get('aac_related_state')})")}
        }}
    }}
    widget = {{ name = aac_related_timeout size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{loading}]"
        state = {{ name = _show duration = 3
            {set_value('aac_related_state', f"Select_CString({loading}, 'error', {get('aac_related_state')})")}
        }}
    }}'''
