"""Lectura de colecciones mediante los modelos vivos ya validados por la sonda .4."""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from bookmark_inventory import BookmarkInventory, IdentityExpression, character_identity, load_inventory, resolve_identity
from gui_source import Block, apply_edits, parse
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
    maximum: int
    description: str = "''"
    authoritative_focus: bool = False


def selected_key(predicate: str, keys: tuple[str, ...]) -> str:
    value = "'unknown'"
    for key in reversed(keys):
        value = f"Select_CString({predicate.format(key=key)}, '{key}', {value})"
    return value


def specs(inventory: BookmarkInventory) -> tuple[CollectionSpec, ...]:
    group = selected_key("GameSetup.IsBookmarkGroupSelected(GetBookmarkGroup('{key}'))", inventory.groups)
    scenario = selected_key("GameSetup.IsBookmarkSelected(GetBookmark('{key}'))", inventory.bookmark_keys)
    scenario_identity = resolve_identity('Bookmark.Self', 'GetBookmark', inventory.bookmark_keys)
    scenario_description = "''"
    for key in reversed(inventory.bookmark_keys):
        scenario_description = (
            f"Select_CString(EqualTo_string({scenario_identity.value}, "
            f"'{key}'), Localize('{key}_desc'), {scenario_description})"
        )
    return (
        CollectionSpec('groups', 'GameSetup.AccessBookmarkGroups', "'groups'",
            resolve_identity('BookmarkGroup.Self', 'GetBookmarkGroup', inventory.groups),
            'BookmarkGroup.GetName', "'(bool)yes'", 'GameSetup.IsBookmarkGroupSelected(BookmarkGroup.Self)',
            'game/gui/frontend_bookmarks.gui:582', len(inventory.groups)),
        CollectionSpec('scenarios', 'GameSetup.GetBookmarksInGroup(GameSetup.GetSelectedBookmarkGroup)', group,
            scenario_identity,
            'Bookmark.GetName', 'Bookmark.HasRequiredDLC', 'GameSetup.IsBookmarkSelected(Bookmark.Self)',
            'game/gui/frontend_bookmarks.gui:708', inventory.maximum_grouped_bookmarks,
            scenario_description),
        CollectionSpec('characters', 'GameSetup.GetSelectedBookmarkCharacters', scenario,
            character_identity(inventory), 'BookmarkCharacter.GetName', 'BookmarkCharacter.ShouldDisplay',
            'GameSetup.IsCharacterSelected(BookmarkCharacter.Self)', 'game/gui/frontend_bookmarks.gui:193',
            inventory.maximum_characters, 'BookmarkCharacter.GetDescription'),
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


def _position_name(spec: CollectionSpec, count: int) -> str:
    return f'aac_col_pos_{spec.key}_{count}'


def _slot_name(spec: CollectionSpec, index: int) -> str:
    return f'aac_col_slot_{spec.key}_{index}'


def _move_position(spec: CollectionSpec, count: int, direction: str, variable: str | None = None) -> str:
    current = get(variable or _position_name(spec, count))
    delta = 1 if direction == 'down' else -1
    fallback = f"'p{max(0, min(count - 1, delta))}'"
    result = fallback
    for index in reversed(range(count)):
        target = max(0, min(count - 1, index + delta))
        result = f"Select_CString(EqualTo_string({current}, 'p{index}'), 'p{target}', {result})"
    return result


def _projection(spec: CollectionSpec, count: int, start: int) -> str:
    return f'aac_col_restore_{spec.key}_{count}_{start}'


def _focused_identity(spec: CollectionSpec) -> str:
    """Resuelve la fila visible desde el conteo vivo y el cursor acotado."""
    result = "''"
    for count in reversed(range(1, spec.maximum + 1)):
        position = get(_position_name(spec, count))
        slot = "''"
        for index in reversed(range(count)):
            slot = (f"Select_CString(EqualTo_string({position}, 'p{index}'), "
                    f"{get(_slot_name(spec, index))}, {slot})")
        result = f"Select_CString(GetVariableSystem.HasValue('aac_col_seen', 'c{count}'), {slot}, {result})"
    return result


def _native_actions(tree: Block) -> dict[str, tuple[str, ...]]:
    descendants = tree.descendants()

    def actions(containing: str, *, additionally: str = '') -> tuple[str, ...]:
        matches = []
        for block in descendants:
            callbacks = tuple(p.value for p in block.properties if p.key == 'onclick')
            if any(containing in value for value in callbacks) and (
                    not additionally or any(additionally in value for value in callbacks)):
                matches.append(callbacks)
        if len(matches) != 1:
            raise ValueError(f'Acción nativa no única: {containing}')
        return matches[0]

    return {
        'groups': actions('GameSetup.SelectBookmarkGroup'),
        'scenarios': actions('GameSetup.SetSelectedBookmark', additionally='bookmark_tab_reset'),
        'characters': actions('GameSetup.SetSelectedCharacter'),
    }


def _activation(spec: CollectionSpec, actions: tuple[str, ...]) -> str:
    gate = (f"And(And({MODIFIERS}, {selected(spec)}), And(GetVariableSystem.HasValue('aac_col_activation_ready', 'yes'), "
            f"And({spec.visible}, And({spec.identity.known}, "
            f"EqualTo_string({spec.identity.value}, {get('aac_col_focus_identity')})))))")
    lifecycle = [
        set_value('aac_inspect_mode', "''", 'onclick'),
        set_value('aac_inspect_status', "''", 'onclick'),
        set_value('aac_col_activation_ready', "''", 'onclick'),
        set_value('aac_col_generation', "''", 'onclick'),
        set_value('aac_collection_pending', "''", 'onclick'),
        set_value('aac_col_phase', "''", 'onclick'),
        set_value('aac_col_move', "'stay'", 'onclick'),
        set_value('aac_col_journal', "''", 'onclick'),
    ]
    callbacks = '\n'.join(f'onclick = "{value}"' for value in actions)
    return f'''button = {{
        name = aac_collection_activate_{spec.key}
        size = {{ 1 1 }}
        alpha = 0
        shortcut = confirm
        enabled = "[{gate}]"
        {chr(10).join(lifecycle)}
        {callbacks}
    }}'''


def message(session: str, spec: CollectionSpec, kind: str) -> str:
    header = [f"'help help AAC4|{session}|bookmarks|'", get('aac_col_generation'), "'|'",
        get('aac_revision' if kind == 'navigate' else 'aac_col_revision'), f"'|{spec.key}|'", get('aac_col_context'), f"'|{kind}|'",
        get('aac_col_journal' if kind == 'navigate' else 'aac_col_intent'), "'|'", get('aac_col_count')]
    if kind == 'row':
        fields = [spec.identity.value, 'IntToString(PdxGuiWidget.GetIndexInDataModel)',
            f"Select_CString({spec.visible}, 'yes', 'no')",
            f"Select_CString({spec.selected}, 'yes', 'no')",
            f"Select_CString(And({spec.visible}, {spec.identity.known}), 'yes', 'no')",
            spec.identity.status]
        header += [part for field in fields for part in ("'|'", field)]
        header += ["'|'", f"Select_CString({spec.visible}, {spec.name}, '')",
                   "'|AAC_DESCRIPTION|'",
                   f"Select_CString({spec.visible}, {spec.description}, '')"]
    elif spec.authoritative_focus and kind in ('end', 'navigate'):
        header += ["'|'", get('aac_col_focus_identity'), "'||||||'", "'|AAC_DESCRIPTION|'"]
    else:
        header += ["'|||||||'", "'|AAC_DESCRIPTION|'"]
    return concatenate([*header, "'|AAC_END|'", "' " + 'x' * 8192 + "'"])


def scan(session: str, spec: CollectionSpec, actions: tuple[str, ...],
         dependent: tuple[CollectionSpec, ...]) -> str:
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
        ('aac_col_seen', "'c0'"),
        ('aac_col_valid', "'yes'"),
        ('aac_col_observed_selected', "''"),
        ('aac_col_focus_identity', "''"),
        ('aac_col_activation_ready', "''"),
    )]
    initialize += [guarded(_slot_name(spec, index), "''", selected(spec))
                   for index in range(spec.maximum)]
    initialize += [guarded(_position_name(spec, count), "'p0'", selected(spec))
                   for count in range(1, spec.maximum + 1)]
    initialize += [guarded(_projection(spec, count, start), f"'p{start}'", selected(spec))
                   for count in range(1, spec.maximum + 1) for start in range(count)]
    initialize += [guarded('aac_col_restore_identity', get('aac_saved_focus_' + spec.key), selected(spec))]
    # Disparar por condición explícita: un hijo cuya visibilidad propia ya era
    # true no recibe necesariamente _show al mostrarse su padre en CK3.
    complete = f"And({gate}, And({empty}, GetVariableSystem.HasValue('aac_col_phase', Concatenate('row_', {get('aac_col_count')}))))"
    move = f"And({gate}, And({empty}, And(GetVariableSystem.HasValue('aac_col_phase', 'sent'), Not(EqualTo_string({get('aac_col_journal')}, '')))))"
    row_slots = []
    for index in range(spec.maximum):
        slot_gate = (f"And({row_gate}, And({spec.visible}, "
                     f"GetVariableSystem.HasValue('aac_col_seen', 'c{index}')))")
        row_slots.append(guarded(_slot_name(spec, index), spec.identity.value, slot_gate))
        # La posición solo recorre; la identidad recordada decide la restauración.
        restore = (f"And({slot_gate}, And(GetVariableSystem.HasValue('aac_col_row_known', 'yes'), "
                   f"EqualTo_string({get('aac_col_row_identity')}, {get('aac_col_restore_identity')})))")
        row_slots.extend(guarded(_position_name(spec, count), get(_projection(spec, count, index)), restore)
                         for count in range(index + 1, spec.maximum + 1))
    invalid = f"And({row_gate}, And({spec.visible}, Not({spec.identity.known})))"
    observed_selected = (f"And({row_gate}, And({spec.visible}, "
                         f"And({spec.identity.known}, {spec.selected})))")
    seen = get('aac_col_seen')
    next_seen = seen
    for index in reversed(range(spec.maximum)):
        next_seen = f"Select_CString(GetVariableSystem.HasValue('aac_col_seen', 'c{index}'), 'c{index + 1}', {next_seen})"
    focus = _focused_identity(spec)
    ready = (f"And(GetVariableSystem.HasValue('aac_col_valid', 'yes'), "
             f"Not(EqualTo_string({focus}, '')))")
    previous_selection = get(f'aac_col_selected_{spec.key}')
    selection_changed = (f"And(GetVariableSystem.HasValue('aac_col_valid', 'yes'), "
                         f"And(Not(EqualTo_string({previous_selection}, '')), "
                         f"And(Not(EqualTo_string({get('aac_col_observed_selected')}, '')), "
                         f"Not(EqualTo_string({previous_selection}, {get('aac_col_observed_selected')})))))")
    dependent_resets = '\n'.join(
        guarded(_position_name(item, count), "'p0'", selection_changed)
        for item in dependent for count in range(1, item.maximum + 1)
    )
    dependent_resets += '\n' + '\n'.join(
        guarded('aac_saved_focus_' + item.key, "''", selection_changed) for item in dependent)
    return f'''
    widget = {{ name = aac_collection_{spec.key} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{selected(spec)}]"
        state = {{ name = aac_collection_request_{spec.key} duration = 0.01
            trigger_when = "[And({selected(spec)}, Not({gate}))]"
            {chr(10).join(initialize)}
        }}
        state = {{ name = aac_collection_complete_{spec.key}
            trigger_when = "[{complete}]" duration = 0.01
            {guarded('aac_col_focus_identity', focus, complete)}
            {guarded('aac_saved_focus_' + spec.key, focus, complete)}
            {guarded('aac_col_activation_ready', f"Select_CString({ready}, 'yes', '')", complete)}
            {dependent_resets}
            {guarded(f'aac_col_selected_{spec.key}', get('aac_col_observed_selected'),
                     f"Not(EqualTo_string({get('aac_col_observed_selected')}, ''))")}
            {guarded('aac_col_journal', "''", complete) if spec.authoritative_focus else ''}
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
                    {guarded('aac_col_row_identity', spec.identity.value, row_gate)}
                    {guarded('aac_col_row_known', f"Select_CString({spec.identity.known}, 'yes', '')", row_gate)}
                    {chr(10).join(row_slots)}
                    {guarded('aac_col_valid', "''", invalid)}
                    {guarded('aac_col_observed_selected', spec.identity.value, observed_selected)}
                    # Completar el contador antes de llenar el buzón: row_gate exige buzón vacío.
                    {guarded('aac_col_seen', f"Select_CString({spec.visible}, {next_seen}, {seen})", row_gate)}
                    {guarded('aac_collection_pending', message(session, spec, 'row'), row_gate)}
                    {guarded('aac_col_phase', next_row, f"And({gate}, GetVariableSystem.HasValue('aac_col_phase', {current}))")}
                }}
                {_activation(spec, actions)}
            }} }}
        }}
    }}'''


def navigation(rows: tuple[CollectionSpec, ...], *, other: bool = False) -> str:
    order = ('summary', 'groups', 'scenarios', 'characters', *(('other',) if other else ()), 'options', 'back')
    result = ''
    for direction, delta in (('left', -1), ('right', 1)):
        target = get('aac_bookmarks_focus')
        for i, name in reversed(tuple(enumerate(order))):
            target = f"Select_CString(GetVariableSystem.HasValue('aac_bookmarks_focus', '{name}'), '{order[max(0, min(len(order)-1, i+delta))]}', {target})"
        gate = f'And({MODIFIERS}, {active("bookmarks")})'
        result += f'''
        state = {{ name = aac_collection_section_{direction} duration = 0.01
            {guarded('aac_inspect_mode', "''", gate)}
            {guarded('aac_inspect_status', "''", gate)}
            {sequence('bookmarks')}
            {guarded('aac_bookmarks_focus', target, gate)}
            {guarded('aac_col_move', "'stay'", gate)}
            {guarded('aac_collection_pending', "''", gate)}
            {guarded('aac_col_generation', "''", gate)}
            {guarded('aac_col_journal', "''", gate)}
            {guarded('aac_col_activation_ready', "''", gate)}
        }}
        button = {{ name = aac_collection_key_{direction} size = {{ 1 1 }} alpha = 0
            shortcut = _{direction} enabled = "[{gate}]"
            onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_collection_section_{direction}')]"
        }}'''
    collection_active = f"And({active('bookmarks')}, Or(GetVariableSystem.HasValue('aac_bookmarks_focus', 'groups'), Or(GetVariableSystem.HasValue('aac_bookmarks_focus', 'scenarios'), GetVariableSystem.HasValue('aac_bookmarks_focus', 'characters'))))"
    for direction in ('up', 'down'):
        gate = f'And({MODIFIERS}, {collection_active})'
        # Lote ordenado: no vaciar hasta transferirlo al buzón exclusivo.
        # Las nuevas pulsaciones se acumulan mientras ese buzón esté ocupado.
        result += f'''
        state = {{ name = aac_collection_move_{direction} duration = 0.01
            {guarded('aac_inspect_mode', "''", gate)}
            {guarded('aac_inspect_status', "''", gate)}
            {guarded('aac_col_journal', f"Concatenate({get('aac_col_journal')}, '{'D' if direction == 'down' else 'U'}')", gate)}
            {chr(10).join(guarded(_position_name(spec, count), _move_position(spec, count, direction), selected(spec))
                           for spec in rows for count in range(1, spec.maximum + 1))}
            {chr(10).join(guarded(_projection(spec, count, start), _move_position(spec, count, direction, _projection(spec, count, start)), selected(spec))
                           for spec in rows for count in range(1, spec.maximum + 1) for start in range(count))}
            {chr(10).join(guarded('aac_col_focus_identity', _focused_identity(spec), f"And({selected(spec)}, GetVariableSystem.HasValue('aac_col_activation_ready', 'yes'))")
                           for spec in rows)}
            {chr(10).join(guarded('aac_saved_focus_' + spec.key, _focused_identity(spec), f"And({selected(spec)}, GetVariableSystem.HasValue('aac_col_activation_ready', 'yes'))")
                           for spec in rows)}
        }}
        button = {{ name = aac_collection_key_{direction} size = {{ 1 1 }} alpha = 0
            shortcut = _{direction} enabled = "[{gate}]"
            onclick = "[PdxGuiWidget.AccessParent.TriggerAnimation('aac_collection_move_{direction}')]"
        }}'''
    return result


def adapt(source: str, game: Path, session: str, *, other: bool = False) -> tuple[str, dict[str, object]]:
    from probe_bookmark_collections import GROUPS, GROUPS_HASH, BOOKMARK_DEFINITIONS, BOOKMARK_DEFINITIONS_HASH, _verify_hash
    _verify_hash(game / GROUPS, GROUPS_HASH)
    _verify_hash(game / BOOKMARK_DEFINITIONS, BOOKMARK_DEFINITIONS_HASH)
    inventory = load_inventory(game / GROUPS, game / BOOKMARK_DEFINITIONS)
    if any(bookmark.group is None for bookmark in inventory.bookmarks):
        raise ValueError('Escenarios sin grupo requieren un adaptador adicional.')
    rows = tuple(replace(spec, authoritative_focus=True) for spec in specs(inventory))
    tree = parse(source)
    native = _native_actions(tree)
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
    dependencies = {
        'groups': tuple(row for row in rows if row.key in ('scenarios', 'characters')),
        'scenarios': tuple(row for row in rows if row.key == 'characters'),
        'characters': (),
    }
    edits.append((root.closing, root.closing, navigation(rows, other=other) + ''.join(
        scan(session, row, native[row.key], dependencies[row.key]) for row in rows)))
    contract = {}
    for row in rows:
        identities = (list(inventory.groups) if row.key == 'groups' else list(inventory.bookmark_keys)
                      if row.key == 'scenarios' else [f'{b}:{t}' for b, t in inventory.visible_character_pairs])
        contexts = ['groups'] if row.key == 'groups' else list(inventory.groups) if row.key == 'scenarios' else list(inventory.bookmark_keys)
        members = ({group: [b.key for b in inventory.bookmarks if b.group == group] for group in inventory.groups}
                   if row.key == 'scenarios' else {})
        contract[row.key] = dict(identities=identities, contexts=contexts, source=row.source, focus='engine',
                                 members=members, activation={
                                     'groups': 'GameSetup.SelectBookmarkGroup',
                                     'scenarios': 'GameSetup.SetSelectedBookmark',
                                     'characters': 'GameSetup.SetSelectedCharacter',
                                 }[row.key])
    return apply_edits(source, edits), contract
