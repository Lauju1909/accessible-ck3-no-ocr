"""Lectura atómica de los rasgos de personalidad visibles del gobernante."""
from __future__ import annotations

from shortcut_diagnostics import get, join, set_value


def owner() -> str:
    return join([get('aac_generation'), "'/'", 'UIntToString(Character.GetID)', "'/'",
                 'IntToString(GetDataModelSize(Character.GetTraitIndices))'])


def ready() -> str:
    return f"And(EqualTo_string({get('aac_traits_owner')}, {owner()}), GetVariableSystem.HasValue('aac_traits_state', 'ready'))"


def failed() -> str:
    return f"And(EqualTo_string({get('aac_traits_owner')}, {owner()}), GetVariableSystem.HasValue('aac_traits_state', 'error'))"


def value(details: bool = False) -> str:
    text = get('aac_traits_details' if details else 'aac_traits_names')
    return f"Select_CString({ready()}, Select_CString(EqualTo_string({text}, ''), 'Sin rasgos de personalidad.', {text}), Select_CString({failed()}, 'No se pudo completar la lectura de rasgos. Vuelve a abrir la ficha.', 'Cargando rasgos.'))"


def observer(gate: str) -> str:
    same = f"EqualTo_string({get('aac_traits_owner')}, {owner()})"
    loading = f"And({gate}, And({same}, GetVariableSystem.HasValue('aac_traits_state', 'loading')))"
    reset = f"And({gate}, Not({same}))"
    # El hijo puede nacer visible: _show no garantiza inicialización.
    # Capturar la autorización antes de escribir owner y revalidar callbacks.
    init = set_value('aac_traits_reset_allowed', f"Select_CString({reset}, 'yes', '')")
    init += '\n' + '\n'.join(set_value(k, f"Select_CString(GetVariableSystem.HasValue('aac_traits_reset_allowed', 'yes'), {v}, {get(k)})") for k, v in (
        ('aac_traits_owner', owner()), ('aac_traits_names', "''"), ('aac_traits_details', "''"),
        ('aac_traits_index', "'0'"), ('aac_traits_state', "'loading'"), ('aac_traits_elapsed', "''")))
    row = f"And({loading}, EqualTo_string({get('aac_traits_index')}, IntToString(PdxGuiWidget.GetIndexInDataModel)))"
    include = f"And(GetVariableSystem.HasValue('aac_traits_row_allowed', 'yes'), Trait.IsPersonality)"
    statements = set_value('aac_traits_row_allowed', f"Select_CString({row}, 'yes', '')")
    for k, text in (('names', join(['Trait.GetNameNoTooltipWithDefault(Character.Self)', "'. '"])),
                    ('details', join(['Trait.GetNameNoTooltipWithDefault(Character.Self)', "'. '",
                                     'Trait.GetFullDescription(Character.Self, Character.GetRite.Self)', "'. '"]))):
        statements += '\n' + set_value('aac_traits_' + k,
            f"Select_CString({include}, Concatenate({get('aac_traits_' + k)}, {text}), {get('aac_traits_' + k)})")
    statements += '\n' + set_value('aac_traits_index', f"Select_CString(GetVariableSystem.HasValue('aac_traits_row_allowed', 'yes'), IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)1')), {get('aac_traits_index')})")
    complete = f"And({loading}, EqualTo_string({get('aac_traits_index')}, IntToString(GetDataModelSize(Character.GetTraitIndices))))"
    return f'''state = {{ name = aac_traits_reset trigger_on_create = yes
        trigger_when = "[{reset}]" duration = 0.01 {init}
    }}
    widget = {{ name = aac_traits_rows size = {{ 1 1 }} alwaystransparent = yes datamodel = "[Character.GetTraitIndices]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes datacontext = "[GetTraitForIndex(int32.GetInt)]"
            state = {{ name = aac_traits_row trigger_when = "[{row}]" duration = 0.01 {statements} }}
        }} }}
    }}
    state = {{ name = aac_traits_complete trigger_when = "[{complete}]" duration = 0.01
        {set_value('aac_traits_state', f"Select_CString({complete}, 'ready', {get('aac_traits_state')})")}
    }}
    state = {{ name = aac_traits_clock trigger_on_create = yes duration = 0.25 next = aac_traits_timeout
        on_finish = "[NOP]"
    }}
    state = {{ name = aac_traits_timeout duration = 0.01 next = aac_traits_clock
        {set_value('aac_traits_elapsed', f"Select_CString({loading}, Concatenate({get('aac_traits_elapsed')}, 't'), '')")}
        {set_value('aac_traits_state', f"Select_CString(And({loading}, EqualTo_string({get('aac_traits_elapsed')}, '{'t' * 12}')), 'error', {get('aac_traits_state')})")}
    }}'''
