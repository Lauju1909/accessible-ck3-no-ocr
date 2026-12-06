"""Contratos nativos compartidos de la mansión; sin efectos de script."""
from __future__ import annotations

from sheet_engine import Act
from shortcut_diagnostics import get, join
from gui_text import t

W = 'DomicileWindow'
D = 'Domicile'
S = 'DomicileBuildingSlot'
B = 'DomicileBuilding'
P = 'PotentialBuildingItem'
PREFIX = 'aac_dm_'
PANEL = "GetVariableSystem.Exists('show_building_panel')"
OVERVIEW = "GetVariableSystem.Exists('bookmark_overview')"
HIDDEN = "GetVariableSystem.Exists('hide_ui')"
SCENE = f'And(Not({PANEL}), Not({OVERVIEW}))'
SLOT = f'{W}.GetSelectedBuildingSlot'
TREE = f'{W}.GetDomicileLineTree'
PREVIEW = f'{W}.GetSelectedTreePreview'
EDIT = f'{W}.IsEditMode'
EMPTY = f'And(Not({W}.IsInspectLineTreeBuilding), And({SLOT}.IsFree, Not({SLOT}.IsUnderConstruction)))'
INTERNAL_EMPTY = f'And({SLOT}.HasSelectedFreeInternalSlot, Not({SLOT}.HasSelectedInternalSlotUnderConstruction))'
CHOICES = f'And({PANEL}, Or({EMPTY}, {INTERNAL_EMPTY}))'
DETAIL = f'And({PANEL}, Not({CHOICES}))'
NESTED = f'Or(Or({W}.IsInspectLineTreeBuilding, {SLOT}.HasSelectedFreeInternalSlot), {PREVIEW}.IsInternal)'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')


def put(key: str, value: str) -> str:
    return f"GetVariableSystem.Set('{PREFIX}{key}', {value})"


def go(category: str, cursor: str) -> tuple[str, ...]:
    return (put('cat', f"'{category}'"), put('cursor', cursor), put('detail', "''"),
            put('sig', "''"), put('notice', "'category'"))


def close_panel() -> Act:
    return Act("GetVariableSystem.Clear('show_building_panel')", reread=False,
               then=go('scene', f"Select_CString(EqualTo_string({get(PREFIX + 'scene_cursor')}, ''), 'empty:scene', {get(PREFIX + 'scene_cursor')})"))


def build_action() -> Act:
    command = f'{D}.BuildBuilding({B}.Self, {W}.Self)'
    return Act(f'{W}.SetShowConstructionStartedNotification({W}.GetSelectedSlotIndex)',
               enabled=f'IsValidCommand({command})', reason=f'{B}.GetBuildTooltip(Character.Self)', reread=False,
               then=(f'PostCommand({command})', f'{W}.PlayConstructionSfx({B}.Self)',
                     "GetVariableSystem.Clear('show_building_panel')", *go('scene', get(PREFIX + 'scene_cursor'))))


def command_action(command: str, tooltip: str, *, popup: bool = False, before: tuple[str, ...] = ()) -> Act:
    action = f'CreateCommandPopup({command})' if popup else f'PostCommand({command})'
    return Act(before[0] if before else action, enabled=f'IsValidCommand({command})', reason=tooltip,
               reread=False, then=((*before[1:], action) if before else ()) +
               (() if popup else ("GetVariableSystem.Clear('show_building_panel')", *go('scene', get(PREFIX + 'scene_cursor')))))


def selected_label() -> str:
    return join(["'Examinando: '", f'{B}.GetNameAndLevel', "'. '",
                 f"Select_CString({D}.HasBuildingOrHigherTier({B}.Self), 'Ya construido', 'Sin construir')"])

def resource_balance(value: str) -> str:
    """Dos decimales con signo, como las cifras |=2 del resumen nativo."""
    hundredths = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)100'))"
    fraction = f"Modulo_int32(Abs_int32({hundredths}), '(int32)100')"
    return join([f"Select_CString(LessThan_int32({hundredths}, '(int32)0'), '-', '+')",
                 f"IntToString(Divide_int32(Abs_int32({hundredths}), '(int32)100'))", t('decimal'),
                 f"Select_CString(LessThan_int32({fraction}, '(int32)10'), '0', '')", f'IntToString({fraction})'])
