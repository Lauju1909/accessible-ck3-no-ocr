"""Lectura de colecciones mediante los modelos vivos ya validados por la sonda .4."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bookmark_inventory import BookmarkInventory, IdentityExpression, character_identity, load_inventory, resolve_identity
from gui_source import apply_edits, parse
from shortcut_diagnostics import get, set_value
from tutorial import MODIFIERS, active, concatenate, sequence


@dataclass(frozen=True)
class CollectionSpec:
    key: str
    model: str
    context: str
    identity: IdentityExpression
    name: str
    visible: str
    selected: str
    source: str


def selected_key(predicate: str, keys: tuple[str, ...]) -> str:
    value = "'unknown'"
    for key in reversed(keys):
        value = f"Select_CString({predicate.format(key=key)}, '{key}', {value})"
    return value


def specs(inventory: BookmarkInventory) -> tuple[CollectionSpec, ...]:
    group = selected_key("GameSetup.IsBookmarkGroupSelected(GetBookmarkGroup('{key}'))", inventory.groups)
    scenario = selected_key("GameSetup.IsBookmarkSelected(GetBookmark('{key}'))", inventory.bookmark_keys)
    return (
        CollectionSpec('groups', 'GameSetup.AccessBookmarkGroups', "'groups'",
            resolve_identity('BookmarkGroup.Self', 'GetBookmarkGroup', inventory.groups),
            'BookmarkGroup.GetName', "'(bool)yes'", 'GameSetup.IsBookmarkGroupSelected(BookmarkGroup.Self)',
            'game/gui/frontend_bookmarks.gui:582'),
        CollectionSpec('scenarios', 'GameSetup.GetBookmarksInGroup(GameSetup.GetSelectedBookmarkGroup)', group,
            resolve_identity('Bookmark.Self', 'GetBookmark', inventory.bookmark_keys),
            'Bookmark.GetName', 'Bookmark.HasRequiredDLC', 'GameSetup.IsBookmarkSelected(Bookmark.Self)',
            'game/gui/frontend_bookmarks.gui:708'),
        CollectionSpec('characters', 'GameSetup.GetSelectedBookmarkCharacters', scenario,
            character_identity(inventory), 'BookmarkCharacter.GetName', 'BookmarkCharacter.ShouldDisplay',
            'GameSetup.IsCharacterSelected(BookmarkCharacter.Self)', 'game/gui/frontend_bookmarks.gui:193'),
    )


def selected(spec: CollectionSpec) -> str:
    return f"And({active('bookmarks')}, GetVariableSystem.HasValue('aac_bookmarks_focus', '{spec.key}'))"


def valid(spec: CollectionSpec) -> str:
    checks = [selected(spec),
        f"GetVariableSystem.HasValue('aac_col_section', '{spec.key}')",
        f"EqualTo_string({get('aac_col_generation')}, {get('aac_generation')})",
        f"EqualTo_string({get('aac_col_context')}, {spec.context})",
        f"EqualTo_string({get('aac_col_count')}, IntToString(GetDataModelSize({spec.model})))"]
    result = checks[-1]
    for check in reversed(checks[:-1]):
        result = f'And({check}, {result})'
    return result


def guarded(name: str, value: str, condition: str) -> str:
    return set_value(name, f'Select_CString({condition}, {value}, {get(name)})')


def message(session: str, spec: CollectionSpec, kind: str) -> str:
    header = [f"'help help AAC3|{session}|bookmarks|'", get('aac_col_generation'), "'|'",
        get('aac_revision' if kind == 'navigate' else 'aac_col_revision'), f"'|{spec.key}|'", get('aac_col_context'), f"'|{kind}|'",
        get('aac_col_journal' if kind == 'navigate' else 'aac_col_intent'), "'|'", get('aac_col_count')]
    if kind == 'row':
        fields = [spec.identity.value, 'IntToString(PdxGuiWidget.GetIndexInDataModel)',
            f"Select_CString({spec.visible}, 'yes', 'no')",
            f"Select_CString({spec.selected}, 'yes', 'no')",
            f"Select_CString(And({spec.visible}, {spec.identity.known}), 'yes', 'no')",
            spec.identity.status, f"Select_CString({spec.visible}, {spec.name}, '')"]
        header += [part for field in fields for part in ("'|'", field)]
    else:
        header += ["'|||||||' "]
    return concatenate([*header, "'|AAC_END|'", "' " + 'x' * 8192 + "'"])


def scan(session: str, spec: CollectionSpec) -> str:
    gate = valid(spec)
    empty = f"EqualTo_string({get('aac_collection_pending')}, '')"
    current = "Concatenate('row_', IntToString(PdxGuiWidget.GetIndexInDataModel))"
    next_row = "Concatenate('row_', IntToString(Add_int32(PdxGuiWidget.GetIndexInDataModel, '(int32)1')))"
    row_gate = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_col_phase', {current})))"
    context_changed = f"And(Not(EqualTo_string({get('aac_col_generation')}, '')), Not(EqualTo_string({get('aac_col_context')}, {spec.context})))"
    initialize = [guarded('aac_col_journal', "''", context_changed), sequence('bookmarks')]
    initialize += [guarded(name, value, selected(spec)) for name, value in (
        ('aac_col_section', f"'{spec.key}'"),
        ('aac_col_generation', get('aac_generation')),
        ('aac_col_revision', get('aac_revision')),
        ('aac_col_context', spec.context),
        ('aac_col_count', f'IntToString(GetDataModelSize({spec.model}))'),
        ('aac_col_intent', f"Select_CString(Not(EqualTo_string({get('aac_col_move')}, '')), {get('aac_col_move')}, 'stay')"),
        ('aac_col_move', "'stay'"),
        ('aac_collection_pending', message(session, spec, 'begin')),
        ('aac_col_phase', "'row_0'"),
    )]
    # Disparar por condición explícita: un hijo cuya visibilidad propia ya era
    # true no recibe necesariamente _show al mostrarse su padre en CK3.
    complete = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_col_phase', Concatenate('row_', {get('aac_col_count')}))))"
    move = f"And({gate}, And({empty}, And(GetVariableSystem.HasValue('aac_col_phase', 'sent'), Not(EqualTo_string({get('aac_col_journal')}, '')))))"
    return f'''
    widget = {{ name = aac_collection_{spec.key} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{selected(spec)}]"
        state = {{ name = aac_collection_request_{spec.key} duration = 0.01
            trigger_when = "[And({selected(spec)}, Not({gate}))]"
            {chr(10).join(initialize)}
        }}
        state = {{ name = aac_collection_complete_{spec.key}
            trigger_when = "[{complete}]" duration = 0.01
            {guarded('aac_collection_pending', message(session, spec, 'end'), complete)}
            {guarded('aac_col_phase', "'sent'", gate)}
        }}
        state = {{ name = aac_collection_dispatch_{spec.key}
            trigger_when = "[{move}]" duration = 0.01
            {sequence('bookmarks')}
            {guarded('aac_collection_pending', message(session, spec, 'navigate'), move)}
            {guarded('aac_col_journal', "''", gate)}
        }}
        widget = {{ name = aac_collection_rows_{spec.key} size = {{ 1 1 }} alwaystransparent = yes
            datamodel = "[{spec.model}]"
            item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
                state = {{ name = aac_collection_row_{spec.key}
                    trigger_when = "[{row_gate}]" duration = 0.01
                    {guarded('aac_collection_pending', message(session, spec, 'row'), row_gate)}
                    {guarded('aac_col_phase', next_row, f"And({gate}, GetVariableSystem.HasValue('aac_col_phase', {current}))")}
                }}
            }} }}
        }}
    }}'''


def navigation() -> str:
    order = ('summary', 'groups', 'scenarios', 'characters', 'back')
    result = ''
    for direction, delta in (('left', -1), ('right', 1)):
        target = get('aac_bookmarks_focus')
        for i, name in reversed(tuple(enumerate(order))):
            target = f"Select_CString(GetVariableSystem.HasValue('aac_bookmarks_focus', '{name}'), '{order[max(0, min(len(order)-1, i+delta))]}', {target})"
        gate = f'And({MODIFIERS}, {active("bookmarks")})'
        result += f'''
        state = {{ name = aac_collection_section_{direction} duration = 0.01
            {sequence('bookmarks')}
            {guarded('aac_bookmarks_focus', target, gate)}
            {guarded('aac_col_move', "'stay'", gate)}
            {guarded('aac_collection_pending', "''", gate)}
            {guarded('aac_col_generation', "''", gate)}
            {guarded('aac_col_journal', "''", gate)}
        }}
        button = {{ name = aac_collection_key_{direction} size = {{ 1 1 }} alpha = 0
            shortcut = _{direction} enabled = "[{gate}]"
            onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_collection_section_{direction}')]"
        }}'''
    collection_active = f"And({active('bookmarks')}, Not(Or(GetVariableSystem.HasValue('aac_bookmarks_focus', 'summary'), GetVariableSystem.HasValue('aac_bookmarks_focus', 'back'))))"
    for direction in ('up', 'down'):
        gate = f'And({MODIFIERS}, {collection_active})'
        # Lote ordenado: no vaciar hasta transferirlo al buzón exclusivo.
        # Las nuevas pulsaciones se acumulan mientras ese buzón esté ocupado.
        result += f'''
        state = {{ name = aac_collection_move_{direction} duration = 0.01
            {guarded('aac_col_journal', f"Concatenate({get('aac_col_journal')}, '{'D' if direction == 'down' else 'U'}')", gate)}
        }}
        button = {{ name = aac_collection_key_{direction} size = {{ 1 1 }} alpha = 0
            shortcut = _{direction} enabled = "[{gate}]"
            onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_collection_move_{direction}')]"
        }}'''
    return result


def adapt(source: str, game: Path, session: str) -> tuple[str, dict[str, object]]:
    from probe_bookmark_collections import GROUPS, GROUPS_HASH, BOOKMARK_DEFINITIONS, BOOKMARK_DEFINITIONS_HASH, _verify_hash
    _verify_hash(game / GROUPS, GROUPS_HASH)
    _verify_hash(game / BOOKMARK_DEFINITIONS, BOOKMARK_DEFINITIONS_HASH)
    inventory = load_inventory(game / GROUPS, game / BOOKMARK_DEFINITIONS)
    if any(bookmark.group is None for bookmark in inventory.bookmarks):
        raise ValueError('Escenarios sin grupo requieren un adaptador adicional.')
    rows = specs(inventory)
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'frontend_bookmarks')
    edits = []
    for b in tree.descendants():
        name = b.get('name') or ''
        if name in ('aac_bookmarks_key_up', 'aac_bookmarks_key_down', 'aac_tutorial_key_up', 'aac_tutorial_key_down'):
            window = 'tutorial' if 'tutorial' in name else 'bookmarks'
            gate = f'And({MODIFIERS}, {active(window)})'
            if window == 'bookmarks':
                gate = f"And({gate}, Or(GetVariableSystem.HasValue('aac_bookmarks_focus', 'summary'), GetVariableSystem.HasValue('aac_bookmarks_focus', 'back')))"
            key = next(p for p in b.properties if p.key == 'shortcut')
            edits.append((key.start, key.end, f'shortcut = _{name.rsplit("_", 1)[-1]}\nenabled = "[{gate}]"'))
        if name in ('aac_enter_bookmarks', 'aac_enter_tutorial'):
            state = next(c for c in b.children if c.kind == 'state')
            edits.append((state.closing, state.closing, '\n' + '\n'.join(
                set_value(var, "''") for var in ('aac_col_generation', 'aac_collection_pending', 'aac_col_phase', 'aac_col_move', 'aac_col_journal'))))
    edits.append((root.closing, root.closing, navigation() + ''.join(scan(session, row) for row in rows)))
    contract = {}
    for row in rows:
        identities = (list(inventory.groups) if row.key == 'groups' else list(inventory.bookmark_keys)
                      if row.key == 'scenarios' else [f'{b}:{t}' for b, t in inventory.visible_character_pairs])
        contexts = ['groups'] if row.key == 'groups' else list(inventory.groups) if row.key == 'scenarios' else list(inventory.bookmark_keys)
        members = ({group: [b.key for b in inventory.bookmarks if b.group == group] for group in inventory.groups}
                   if row.key == 'scenarios' else {})
        contract[row.key] = dict(identities=identities, contexts=contexts, source=row.source, members=members)
    return apply_edits(source, edits), contract
