"""Lectura por campos del BookmarkCharacter seleccionado, sin acciones de campaña."""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from bookmark_inventory import character_identity, load_inventory
import character_related
import bookmark_tooltip
from bookmark_accessibility import specs, _native_actions
from gui_source import apply_edits, parse
from semantic_gui import SemanticControl, publisher
from shortcut_diagnostics import Target, get, join, set_value
from tutorial import MODIFIERS
from window_navigation import active, observed

SOURCE = 'game/gui/frontend_bookmarks.gui'
HELP = ('Arriba y abajo recorren los campos. Re Pág y Av Pág cambian de categoría. '
        'Alt+V repite el campo. Escape vuelve a la navegación anterior.')


@dataclass(frozen=True)
class Field:
    key: str
    category: str
    label: str
    value: str
    source: str
    available: str | None = None
    unavailable: str = ''


FIELDS = (
    Field('name', 'Identidad', 'Nombre', 'BookmarkCharacter.GetName', SOURCE + ':1889'),
    Field('age', 'Identidad', 'Edad',
          "Concatenate(IntToString(BookmarkCharacter.GetAge), ' años')",
          'game/localization/spanish/bookmark/bookmark_l_spanish.yml:10',
          'BookmarkCharacter.StartAsExistingRuler', 'No disponible: opción de creación de personaje.'),
    Field('subheading', 'Identidad', 'Subtítulo', 'BookmarkCharacter.GetSubheading', SOURCE + ':4035'),
    Field('difficulty', 'Identidad', 'Dificultad', 'BookmarkCharacter.GetDifficulty', SOURCE + ':4041'),
    Field('culture', 'Cultura, rito y gobierno', 'Cultura', 'BookmarkCharacter.GetCultureName',
          'game/localization/spanish/bookmark/bookmark_l_spanish.yml:8'),
    Field('religion', 'Cultura, rito y gobierno', 'Rito', 'BookmarkCharacter.GetReligionName',
          'game/localization/spanish/bookmark/bookmark_l_spanish.yml:18'),
    Field('government', 'Cultura, rito y gobierno', 'Gobierno', 'BookmarkCharacter.GetGovernmentType.GetName',
          'game/localization/spanish/bookmark/bookmark_l_spanish.yml:64'),
    Field('dynasty', 'Linaje y títulos', 'Dinastía',
          'BookmarkCharacter.GetDynastyTemplate.GetName', SOURCE + ':1962',
          'BookmarkCharacter.HasDynastyTemplate', 'Sin dinastía en esta ficha.'),
    Field('house', 'Linaje y títulos', 'Casa',
          'BookmarkCharacter.GetDynastyHouseTemplate.GetName', SOURCE + ':1973',
          'BookmarkCharacter.HasDynastyHouse', 'Sin casa en esta ficha.'),
    Field('dynasty_motto', 'Linaje y títulos', 'Lema de dinastía',
          'BookmarkCharacter.GetDynastyTemplate.GetMotto', SOURCE + ':1964',
          'BookmarkCharacter.HasDynastyTemplate', 'Sin dinastía en esta ficha.'),
    Field('house_motto', 'Linaje y títulos', 'Lema de casa',
          'BookmarkCharacter.GetDynastyHouseTemplate.GetMotto', SOURCE + ':1975',
          'BookmarkCharacter.HasDynastyHouse', 'Sin casa en esta ficha.'),
    Field('title', 'Linaje y títulos', 'Título',
          'BookmarkCharacter.GetTitleName', SOURCE + ':1984', 'BookmarkCharacter.HasTitle', 'Sin título en esta ficha.'),
    Field('tier', 'Linaje y títulos', 'Rango del título',
          'BookmarkCharacter.GetTitleTierName', 'game/localization/spanish/bookmark/bookmark_l_spanish.yml:6',
          'BookmarkCharacter.HasTitle', 'Sin título en esta ficha.'),
    Field('description', 'Historia', 'Historia y recomendación', 'BookmarkCharacter.GetDescription',
          'game/localization/spanish/bookmark/bookmark_l_spanish.yml:20'),
    Field('related', 'Personajes relacionados', 'Relacionados', "''", SOURCE + ':1706'),
    Field('unavailable', 'Otros datos', 'Rasgos y habilidades',
          "'No disponibles en el contexto de personajes destacados.'", SOURCE + ':1589'),
)
CATEGORIES = tuple(dict.fromkeys(field.category for field in FIELDS))
KEYS = {'up': '_up', 'down': '_down', 'previous': 'zoom_out', 'next': 'zoom_in',
        'repeat': '_alt_v', 'tooltip': '_shift_v', 'close': 'close_window'}
TARGETS = (Target('character_open', 'bookmarks', 'aac_character_open_key'),
           Target('bookmark_tooltip', 'bookmarks', 'aac_bookmark_tooltip_key'),
           *(Target('character_' + key, 'bookmarks', 'aac_character_' + key + '_key') for key in KEYS))


def destination(key: str, direction: str) -> str:
    """Movimiento acotado por identidad de campo, independiente de sus valores."""
    field = next(field for field in FIELDS if field.key == key)
    if direction in ('previous', 'next'):
        index = CATEGORIES.index(field.category) + (-1 if direction == 'previous' else 1)
        category = CATEGORIES[max(0, min(len(CATEGORIES) - 1, index))]
        return next(field.key for field in FIELDS if field.category == category)
    if direction in ('up', 'down'):
        category_fields = [entry.key for entry in FIELDS if entry.category == field.category]
        index = category_fields.index(key) + (-1 if direction == 'up' else 1)
        return category_fields[max(0, min(len(category_fields) - 1, index))]
    if direction == 'repeat':
        return key
    raise ValueError(f'Movimiento de ficha desconocido: {direction}')


def field_control(field: Field, known: str) -> SemanticControl:
    label = f"Select_CString(GetVariableSystem.HasValue('aac_character_category_notice', 'yes'), '{field.category}. {field.label}', '{field.label}')"
    # Una cadena vacía no debe confundirse con un fallo de transporte.
    value = f"Select_CString(EqualTo_string({field.value}, ''), 'Sin texto en esta ficha.', {field.value})"
    return SemanticControl('character', field.key, 'text', label, field.source,
                           value=value,
                           condition=f"And(Not(GetVariableSystem.HasValue('aac_character_tooltip', 'yes')), And(GameSetup.HasSelectedCharacter, {known}))")


def keyboard(session: str) -> str:
    same_session = f"GetVariableSystem.HasValue('aac_character_session', '{session}')"
    result = ''
    for direction, shortcut in KEYS.items():
        modifiers = 'And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown)))' if direction == 'repeat' else MODIFIERS
        if direction == 'tooltip':
            modifiers = "And(IsShiftDown, Not(Or(IsCtrlDown, IsAltDown)))"
        gate = f'And({same_session}, And({active("character")}, {modifiers}))'
        # La salida se difiere: el mismo Escape no llega a Atrás en el padre.
        if direction == 'close':
            action = "PdxGuiWidget.AccessParent.TriggerAnimation('aac_character_close_deferred')"
            statements = set_value('aac_character_close_allowed', f"Select_CString({gate}, 'yes', '')", 'onclick')
            statements += f'\nonclick = "[{action}]"'
        else:
            changes = [('aac_semantic_signature', "''"), ('aac_bm_pending', "''"),
                       ('aac_related_tooltip', "'yes'" if direction == 'tooltip' else "''")]
            tooltip = "Select_CString(GetVariableSystem.HasValue('aac_character_focus', 'related'), '', 'yes')" if direction == 'tooltip' else "''"
            changes.append(('aac_character_tooltip', tooltip))
            changes.append(('aac_character_category_notice', "'yes'" if direction in ('previous', 'next') else "''"))
            if direction != 'tooltip':
                value = "'name'"
                for field in reversed(FIELDS):
                    value = f"Select_CString(GetVariableSystem.HasValue('aac_character_focus', '{field.key}'), '{destination(field.key, direction)}', {value})"
                changes += [('aac_character_focus', value)]
                if direction in ('up', 'down'):
                    cursor = character_related.move(direction)
                    changes += [('aac_related_cursor', cursor)]
            # Capturar la autorización antes de que cambiar la ventana invalide active().
            statements = set_value('aac_character_allowed', f"Select_CString({gate}, 'yes', '')", 'onclick')
            for name, value in changes:
                statements += '\n' + set_value(name, f"Select_CString(GetVariableSystem.HasValue('aac_character_allowed', 'yes'), {value}, {get(name)})", 'onclick')
        result += f'''button = {{ name = aac_character_{direction}_key size = {{ 1 1 }} alpha = 0
            shortcut = {shortcut} enabled = "[{gate}]" {statements}
        }}'''
    # Revalidar al terminar la animación para no cerrar otra ventana/modal.
    result += f'''state = {{ name = aac_character_close_deferred duration = 0.01
        {set_value('aac_character_open', f"Select_CString(And(GetVariableSystem.HasValue('aac_character_close_allowed', 'yes'), And({same_session}, {active('character')})), '', {get('aac_character_open')})")}
    }}'''
    for shortcut in ('confirm', 'confirm_2', '_left', '_right', '_home', '_end'):
        result += f'''button = {{ name = aac_character_guard_{shortcut} size = {{ 1 1 }} alpha = 0
            shortcut = {shortcut} enabled = "[{active('character')}]" onclick = "[NOP]"
        }}'''
    return result


def adapt(source: str, game: Path, session: str) -> tuple[str, dict[str, dict[str, object]]]:
    from probe_bookmark_collections import GROUPS, BOOKMARK_DEFINITIONS
    inventory = load_inventory(game / GROUPS, game / BOOKMARK_DEFINITIONS)
    identity = character_identity(inventory)
    owner = identity.value.replace('BookmarkCharacter.', 'GameSetup.GetSelectedCharacter.')
    known_owner = identity.known.replace('BookmarkCharacter.', 'GameSetup.GetSelectedCharacter.')
    controls = [field_control(replace(field, value=character_related.value(owner))
                              if field.key == 'related' else field,
                              identity.known) for field in FIELDS]
    controls = [replace(control, name=character_related.name(owner)) if field.key == 'related' else control
                for field, control in zip(FIELDS, controls, strict=True)]
    contracts = {f'aac_character/{bookmark.key}:{title}/{field.key}': control.contract()
                 for bookmark in inventory.bookmarks for title in bookmark.visible_titles
                 for field, control in zip(FIELDS, controls, strict=True)}
    status = SemanticControl('character', 'status', 'text', "'Ficha del personaje'", SOURCE + ':1589',
                            description="''",
                            value="'No hay un personaje seleccionado. Vuelve con Escape, recorre Personajes y pulsa Intro para seleccionar.'",
                            condition='Not(GameSetup.HasSelectedCharacter)')
    # El estado de error no depende del campo enfocado por el cursor.
    missing = publisher(status, session, focus_expression=f"And({active('character')}, Not(GameSetup.HasSelectedCharacter))")
    unknown = SemanticControl('character', 'unknown', 'text', "'Ficha del personaje'", SOURCE + ':1589',
                              value="'La identidad del personaje seleccionado no está disponible en el contrato. No se publican datos atribuidos a otra persona.'")
    unknown_widgets = publisher(unknown, session, focus_expression=f'And({active("character")}, Not({identity.known}))')
    contracts[status.identity] = status.contract()
    contracts[unknown.identity] = unknown.contract()
    widgets = keyboard(session) + missing + character_related.observer(owner, known_owner)
    failed = SemanticControl('bookmarks', 'selection_failed', 'text', "'Personaje'", SOURCE,
        value="'No se ha confirmado la selección del personaje enfocado. Vuelve a pulsar Alt+V o Shift+V.'")
    widgets += publisher(failed, session, focus_expression=f"And({active('bookmarks')}, GetVariableSystem.HasValue('aac_inspect_status', 'failed'))")
    contracts[failed.identity] = failed.contract()
    native_actions = _native_actions(parse((game / SOURCE).read_text(encoding='utf-8-sig')))['characters']
    tooltip_widgets, tooltip_control = bookmark_tooltip.build(session, specs(inventory)[2], native_actions)
    widgets += tooltip_widgets
    contracts.update({f'aac_character_tooltip/{bookmark.key}:{title}': tooltip_control.contract()
                      for bookmark in inventory.bookmarks for title in bookmark.visible_titles})
    selected_widgets = unknown_widgets
    card_tooltip = replace(tooltip_control, window='character', key='tooltip',
                           condition=f'And(GameSetup.HasSelectedCharacter, {identity.known})')
    contracts.update({f'aac_character/{bookmark.key}:{title}/tooltip': card_tooltip.contract()
                      for bookmark in inventory.bookmarks for title in bookmark.visible_titles})
    tooltip_gate = bookmark_tooltip.conjunction(active('character'), card_tooltip.condition,
        "GetVariableSystem.HasValue('aac_character_tooltip', 'yes')")
    selected_widgets += publisher(card_tooltip, session,
        identity_expression=join(["'aac_character/'", identity.value, "'/tooltip'"]), focus_expression=tooltip_gate)
    for field, control in zip(FIELDS, controls, strict=True):
        expression = join(["'aac_character/'", identity.value, f"'/{field.key}'"])
        if field.available:
            missing_control = replace(control, value=f"'{field.unavailable}'",
                                      condition=f'And({control.condition}, Not({field.available}))')
            # No evaluar getters de objetos ausentes ni depender de Select_CString
            # para cortocircuitar: son productores separados por visibilidad.
            selected_widgets += publisher(missing_control, session, identity_expression=expression).replace(
                f'name = {control.identity}_publisher', f'name = {control.identity}_publisher_missing')
            control = replace(control, condition=f'And({control.condition}, {field.available})')
        selected_widgets += publisher(control, session, identity_expression=expression)
    widgets += f'''widget = {{ name = aac_character_selected_context size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({active('character')}, GameSetup.HasSelectedCharacter)]"
        datacontext = "[GameSetup.GetSelectedCharacter]"
        {selected_widgets}
    }}'''
    tree = parse(source)
    root = next(block for block in tree.children if block.get('name') == 'frontend_bookmarks')
    edits: list[tuple[int, int, str]] = []
    for block in tree.descendants():
        if not any(prop.key == 'shortcut' for prop in block.properties):
            continue
        if any(prop.key == 'shortcut' and prop.value in ('_alt_v', 'alt+v') for prop in block.properties):
            raise ValueError('Alt+V tiene un receptor competidor en Nueva partida.')
        # También gobierna receptores heredados que usaban shortcut dinámico.
        original = block.get('enabled')
        condition = original[1:-1] if original and original.startswith('[') else "'(bool)yes'" if original != 'no' else "'(bool)no'"
        enabled = f'enabled = "[And(Not({observed("character")}), {condition})]"'
        if original is not None:
            prop = next(prop for prop in block.properties if prop.key == 'enabled')
            edits.append((prop.start, prop.end, enabled))
        else:
            edits.append((block.closing, block.closing, '\n' + enabled))
    show = next(block for block in root.children if block.kind == 'state' and block.get('name') == '_show')
    init = '\n'.join((set_value('aac_character_open', "''", 'on_start'),
                      set_value('aac_inspect_mode', "''", 'on_start'),
                      set_value('aac_inspect_status', "''", 'on_start'),
                      set_value('aac_character_tooltip', "''", 'on_start'),
                      set_value('aac_character_focus', "'name'", 'on_start'),
                      set_value('aac_character_session', f"'{session}'", 'on_start')))
    edits.extend(((show.closing, show.closing, '\n' + init), (root.closing, root.closing, '\n' + widgets)))
    return apply_edits(source, edits), contracts
