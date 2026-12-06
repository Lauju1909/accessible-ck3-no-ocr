"""Genera un experimento local de navegación; no distribuye archivos de CK3."""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import uuid
from gui_source import Block, apply_edits, parse, parse_cache
from tutorial import adapt_tutorial, contracts
from new_game import BOOKMARKS, BOOKMARKS_HASH, CONFIRM_ACTIONS, confirm_receiver, protect_bookmarks
import main_menu
from shortcut_diagnostics import TARGETS, COLLECTION_TARGETS, STATES, EXPERIMENTS, instrument, transport

VERSION = '0.10.0-experimental'
GAME_VERSION = '1.21.1.1'
COLLECTION_PROBE_VERSION = '0.1.6-collections-probe.4'

ROOT = Path(__file__).resolve().parents[1]
# El juego puede estar en cualquiera de las bibliotecas de Steam (como Resolve-DevGameRoot de dev-common.ps1).
GAME_CANDIDATES = (Path(r'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III'),
                   Path(r'D:\SteamLibrary\steamapps\common\Crusader Kings III'))
GAME = next((c for c in GAME_CANDIDATES if (c/'binaries/ck3.exe').is_file()), GAME_CANDIDATES[0])
HASHES = {
    'game/gui/hud.gui': '66A7E1318674A8A11825867CE99837EE6DF8919DF1A336C6EBDC0F246BEEA48E',
    'game/gui/shared/portraits.gui': '6E950C8D8B5CF630ACBB5498399DDA4E5F8EFEBA5A84B59E809E0F39BE90B879',
    'game/gui/shared/cooltip.gui': '0CDDFD294AC965B6D7FA21FDA5FBE95C76B9D368CB5ECA06C91437C152FB659C',
    'game/gui/multiplayer_lobby.gui': 'C0C0814306BDC5B0BF7D3F20212F3B23BA99428C3F06C07FDE1ABFC0C57E9518',
    'game/gui/multiplayer_types.gui': 'BB35F5E955C00C91837578F3BE76BE625493C454AD45EF021EE5200B2DBB52B9',
    BOOKMARKS: BOOKMARKS_HASH,
    'game/gui/shared/buttons.gui': '0A9DD1F124F0F9C74E8EF4B62CBD170318B1E1180F67BA235869580271C41014',
    'binaries/ck3.exe': '15C966F3133490915D540C141A7BBB1F3EC08D67E8BA55AE922C86EC8347A48A',
    'game/gui/frontend_main.gui': 'D21B8FA8A573F6BCA4DB5FA50D4A30FB4C2C9A56B4FEBB3832067274D69E8A6C',
    'game/gui/shortcuts.shortcuts': '13BFFE9527D1968216FEAE3E65C4C1192F2512883BFC8A3EC2D674E690D9F73E',
    'game/gui/game_rules.gui': 'DD5D2898135A91EC630DCB30A9C005A871C4EDF172ABA719DB9E21FA679E2A7F',
    'game/gui/window_dlc_info.gui': 'CDA82922B2084F13C8CC1A0747032623DE37E8BBB2434B741894633B061E1D33',
    'game/common/game_rules/00_game_rules.txt': 'C4540625FEEFD0E2FF79DB2F2A73FCECBE9CD680FF5BE3D4E73FE10D6EF1630B',
    'game/common/game_rules/01_empire_faith_gate_rules.txt': 'C04DC35C7D3CD4A0C414A1B61435D013D8601014D378CBED102E7B12733D64A9',
    'game/dlc_metadata/00_dlc_metadata.txt': '5CB8D695C221F2583F226DA60BB2F484D80F92C0D2DBA21DFC96B9E1C6C8D4C4',
}
ORDER = main_menu.ORDER
NAMES = {'continue_button': 'continue', 'continue_button_disabled': 'continue', 'new_game_button': 'new', 'load_game_button': 'load', 'load_game_button_disabled': 'load', 'host_button': 'host', 'join_button': 'join', 'exit_game_button': 'exit'}
GROUPS = {'[OpenAchievements]': 'achievements', '[ToggleEncyclopedia]': 'encyclopedia', '[FrontEndMainView.OnCredits]': 'credits', '[FrontEndMainView.OnLogin]': 'account', '[FrontEndMainView.OnSettings]': 'settings'}

@dataclass(frozen=True)
class Control:
    block: Block
    logical_id: str
    identity: str
    section: str
    label: str
    enabled: str
    description: str
    line: int


def expression(value: str, *, localized: bool = False) -> str:
    if value.startswith('[') and value.endswith(']'):
        return value[1:-1]
    if "'" in value or '\n' in value:
        raise ValueError(f'Valor no admitido: {value!r}')
    if localized:
        return f"Localize('{value}')"
    if value in ('yes', 'no'):
        return f"'(bool){value}'"
    raise ValueError(f'Expresión no admitida: {value}')


def concatenate(parts: list[str]) -> str:
    if not parts:
        return "''"
    result = parts[-1]
    for part in reversed(parts[:-1]):
        result = f'Concatenate({part}, {result})'
    return result


def controls(source: str, document: Block) -> list[Control]:
    result: list[Control] = []
    for block in document.descendants():
        logical = NAMES.get(block.get('name') or '') if block.kind == 'button_frontend' else None
        if block.kind == 'button_group':
            logical = GROUPS.get(block.get('onclick') or '')
        if logical is None:
            continue
        label = block.get('text')
        if label is None:
            labels = [n.get('text') for n in block.descendants() if n.kind == 'text_single' and n.get('text')]
            if len(labels) != 1:
                raise ValueError(f'Etiqueta no única: {logical}')
            label = labels[0]
        assert label is not None
        enabled: list[str] = []
        ancestor: Block | None = block
        while ancestor is not None:
            condition = ancestor.get('enabled')
            if condition is not None:
                enabled.append(expression(condition))
            ancestor = ancestor.parent
        available = "'(bool)yes'"
        for condition in enabled:
            available = f'And({available}, {condition})'
        callback = next((p.value for p in block.properties if p.key == 'onclick'), '')
        identity = block.get('name') or f'aac_original_{logical}'
        if logical in ('host', 'join'):
            identity += '_login' if callback == '[FrontEndMainView.OnLogin]' else '_online'
        section = 'single' if logical in ORDER[:3] else 'multi' if logical in ORDER[3:5] else 'utilities'
        tooltip = block.get('tooltip')
        result.append(Control(block, logical, identity, section, expression(label, localized=True), available,
                              expression(tooltip, localized=True) if tooltip else "''", source.count('\n', 0, block.opening)+1))
    expected = {'continue': 2, 'new': 1, 'load': 2, 'host': 2, 'join': 2, 'exit': 1, 'achievements': 1, 'encyclopedia': 1, 'credits': 1, 'account': 1, 'settings': 1}
    actual = {key: sum(c.logical_id == key for c in result) for key in ORDER}
    if actual != expected:
        raise ValueError(f'Inventario incompatible: {actual}')
    return result


def annotation(control: Control, session: str) -> str:
    # Emite desde un hijo del control original: conserva su contexto y visibilidad heredada.
    # La etiqueta y habilitación proceden de las propiedades originales verificadas.
    # El tooltip (Mayús+V) es el del botón; el de Continuar suma el de los iconos de su partida (main_menu).
    tooltip = main_menu.continue_tooltip() if control.identity == 'continue_button' else control.description
    # 0.8.1: al cerrarse Configuración, su fila se relee con «Configuración guardada» delante (settings_sheet.SAVED).
    label = (main_menu.join([main_menu.get(main_menu.SAVED), control.label]) if control.logical_id == 'settings'
             else control.label)
    return main_menu.annotation(session, control.logical_id, control.identity, control.section, control.enabled,
                                label, tooltip, tooltip, legacy=True)


TRANSPORT = transport()
RETURNING_SUB = f"GetVariableSystem.Exists('{main_menu.RETURN_SUB}')"
navigation = main_menu.navigation


def verify_game_contract(game: Path) -> None:
    metadata = json.loads((game/'launcher/launcher-settings.json').read_text(encoding='utf-8-sig'))
    if metadata.get('rawVersion') != GAME_VERSION:
        raise ValueError(f'Versión de CK3 no admitida: {metadata.get("rawVersion")}; se requiere {GAME_VERSION}.')
    for relative, expected in HASHES.items():
        if not (game/relative).is_file() or hashlib.sha256((game/relative).read_bytes()).hexdigest().upper() != expected:
            raise ValueError(f'Contrato de versión no reconocido: {relative}')


@parse_cache()
def generate(game: Path, output: Path, session: str, test: bool,
             experiment: str = 'baseline', *,
             collection_probe: bool = False, character_probe: bool = False) -> dict[str, object]:
    uuid.UUID(session)
    if experiment not in EXPERIMENTS or (test and experiment != 'baseline'):
        raise ValueError('Variante de teclado incompatible con navegación automática.')
    if collection_probe and (test or experiment != 'baseline'):
        raise ValueError('La sonda de colecciones requiere la variante baseline sin navegación automática.')
    if character_probe and (collection_probe or test or experiment != 'baseline'):
        raise ValueError('La sonda Alt+D requiere baseline sin otras sondas ni navegación automática.')
    from character_callback_probe import TARGET as probe_target, VERSION as probe_version
    from character_details import TARGETS as detail_targets
    from lobby_accessibility import TARGETS as lobby_targets
    details = not (character_probe or collection_probe or test) and experiment == 'baseline'
    probe_targets = (probe_target,) if character_probe else ()
    extra_targets = (*detail_targets, *lobby_targets) if details else probe_targets
    allowed = {'gui/frontend_bookmarks.gui', 'gui/frontend_main.gui', 'gui/game_rules.gui',
               'gui/window_dlc_info.gui', 'gui/multiplayer_lobby.gui', 'gui/multiplayer_types.gui',
               'gui/hud.gui', 'descriptor.mod', 'aac-manifest.json'}
    from event_accessibility import read_contract as event_files, generate as generate_events, contract as event_contract, verify as verify_events
    allowed.update(event_files()['outputs'])
    allowed.update(event_files()['localization_outputs'])
    from province_navigation import CUSTOM_FILE as province_custom, localization_outputs as province_locs
    allowed.update({province_custom, *province_locs()})
    # 0.9.2: textos propios de la interfaz por idioma (gui_text).
    import gui_text
    allowed.update(gui_text.localization_outputs())
    unexpected = [str(p.relative_to(output)) for p in output.rglob('*') if p.is_file() and p.relative_to(output).as_posix() not in allowed]
    if unexpected:
        raise ValueError(f'El destino contiene archivos ajenos o de otra sonda; usa una carpeta nueva: {unexpected}')
    verify_game_contract(game)
    source = (game/'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig')
    tree = parse(source)
    roots = [b for b in tree.children if b.get('name') == 'mainmenu_panel_bottom']
    if len(roots) != 1:
        raise ValueError('Raíz de menú no única')
    root = roots[0]
    inventory = controls(source, tree)
    # 0.8.1: Intro abre también Cargar y Configuración, que solo tienen lectura con las hojas (details).
    import settings_sheet
    front = '\n' + settings_sheet.front_widgets(session) + '\n' + main_menu.return_watch() if details else ''
    confirmable = main_menu.OPENABLE if details else main_menu.CONFIRMABLE
    edits: list[tuple[int, int, str]] = [(root.closing, root.closing, navigation(test, confirmable) + TRANSPORT + front)]
    edits.extend(main_menu.edits(tree, session))
    for control in inventory:
        edits.append((control.block.closing, control.block.closing, annotation(control, session)))
    new_button = next(c for c in inventory if c.logical_id == 'new')
    native_actions = [p.value for p in new_button.block.properties if p.key == 'onclick']
    if native_actions != ['[FrontEndMainView.OnNewGame]']:
        raise ValueError('La acción original de Nueva partida ha cambiado.')
    edits.append((new_button.block.closing, new_button.block.closing,
                  confirm_receiver('new')))
    continue_button = next(c for c in inventory if c.identity == 'continue_button')
    if [p.value for p in continue_button.block.properties if p.key == 'onclick'] != ['[FrontEndLoadView.OnContinue]']:
        raise ValueError('La acción original de Continuar ha cambiado.')
    edits.append((continue_button.block.closing, continue_button.block.closing,
                  confirm_receiver('continue')))
    # La marca de Configuración abierta desde el menú principal va en el propio botón (Intro, la tecla 0 o el clic).
    front_mark = f"onclick = \"[GetVariableSystem.Set('{settings_sheet.FRONT_FLAG}', 'yes')]\""
    settings_button = next(c for c in inventory if c.logical_id == 'settings')
    if details:
        load_button = next(c for c in inventory if c.identity == 'load_game_button')
        for control, expected in ((load_button, CONFIRM_ACTIONS['load']), (settings_button, CONFIRM_ACTIONS['settings'])):
            if [p.value for p in control.block.properties if p.key == 'onclick'] != [expected]:
                raise ValueError(f'La acción original de {control.logical_id} ha cambiado.')
        edits.append((load_button.block.closing, load_button.block.closing, confirm_receiver('load')))
        # Sin partidas guardadas se ve el botón apagado: su Intro queda bloqueado desde el propio botón.
        idle_load = next(c for c in inventory if c.identity == 'load_game_button_disabled')
        edits.append((idle_load.block.closing, idle_load.block.closing, main_menu.block_receiver('load')))
        edits.append((settings_button.block.closing, settings_button.block.closing,
                      confirm_receiver('settings', (front_mark,))))
    # Todas las acciones originales suspenden el cursor antes de abrir otra superficie.
    for block in tree.descendants():
        callbacks = [p for p in block.properties if p.key == 'onclick']
        if callbacks:
            mark = front_mark + '\n' if details and block is settings_button.block else ''
            edits.append((callbacks[0].start, callbacks[0].start,
                          'onclick = "[GetVariableSystem.Clear(\'aac_active\')]"\n' + mark))
        for prop in block.properties:
            if prop.key == 'shortcut' and prop.value in ('confirm', 'confirm_2'):
                edits.append((prop.start, prop.end, '# Confirmación desactivada en el prototipo de lectura.'))
    for state in root.children:
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            action = "GetVariableSystem.Set('aac_active', 'yes')" if state.get('name') == '_show' else "GetVariableSystem.Clear('aac_active')"
            if state.get('name') == '_show':
                actions = [
                    "GetVariableSystem.Set('aac_generation', Select_CString(GetVariableSystem.Exists('aac_return_main'), Concatenate(GetVariableSystem.Get('aac_generation'), 'g'), GetVariableSystem.Get('aac_generation')))",
                    "GetVariableSystem.Set('aac_revision', Select_CString(GetVariableSystem.Exists('aac_return_main'), 'r', GetVariableSystem.Get('aac_revision')))",
                    "GetVariableSystem.Set('aac_focus', Select_CString(GetVariableSystem.Exists('aac_return_main'), 'new', GetVariableSystem.Get('aac_focus')))",
                    "GetVariableSystem.Set('aac_pending', Select_CString(GetVariableSystem.Exists('aac_return_main'), '', GetVariableSystem.Get('aac_pending')))",
                    "GetVariableSystem.Set('aac_dispatch', Select_CString(GetVariableSystem.Exists('aac_return_main'), '', GetVariableSystem.Get('aac_dispatch')))",
                    action,
                    "GetVariableSystem.Clear('aac_tip')",
                    "GetVariableSystem.Clear('aac_nav')",
                    # 0.8.1: al volver de la vista de cargar, generación nueva (la compañera cambia de ventana) con el
                    # cursor donde estaba; main_menu.RETURN_SUB lo deja el botón Volver de esa vista.
                    f"GetVariableSystem.Set('aac_generation', Select_CString({RETURNING_SUB}, Concatenate(GetVariableSystem.Get('aac_generation'), 'g'), GetVariableSystem.Get('aac_generation')))",
                    f"GetVariableSystem.Set('aac_revision', Select_CString({RETURNING_SUB}, 'r', GetVariableSystem.Get('aac_revision')))",
                    f"GetVariableSystem.Set('aac_pending', Select_CString({RETURNING_SUB}, '', GetVariableSystem.Get('aac_pending')))",
                    f"GetVariableSystem.Set('aac_dispatch', Select_CString({RETURNING_SUB}, '', GetVariableSystem.Get('aac_dispatch')))",
                    f"GetVariableSystem.Clear('{main_menu.RETURN_SUB}')",
                ]
                edits.append((state.closing, state.closing, '\n' + '\n'.join(f'on_finish = "[{a}]"' for a in actions) + '\n'))
            else:
                edits.append((state.closing, state.closing, f'\non_start = "[{action}]"\n'))
    result = apply_edits(source, edits)
    # Los callbacks de CK3 deben permanecer, con su orden local intacto.
    for control in inventory:
        for prop in control.block.properties:
            if prop.key == 'onclick' and prop.value not in result:
                raise ValueError('Se perdió un callback nativo')
    (output/'gui').mkdir(parents=True, exist_ok=True)
    (output/'gui/frontend_main.gui').write_text(instrument(result, 'main', session, extra_targets=extra_targets), encoding='utf-8-sig')
    bookmarks = (game/BOOKMARKS).read_text(encoding='utf-8-sig')
    collection_reading = not collection_probe and experiment == 'baseline' and not test
    adapted = adapt_tutorial(protect_bookmarks(bookmarks), session,
                             transport(collections=True, windows=True, extra_targets=extra_targets) if collection_reading else TRANSPORT,
                             collections=collection_reading)
    collections: dict[str, object] = {}
    if collection_reading:
        from bookmark_accessibility import adapt
        adapted, collections = adapt(adapted, game, session, other=details)
    from setup_windows import adapt_bookmarks, adapt_modal
    from setup_identities import load_families
    from semantic_gui import CONTROLS
    from window_navigation import PARENTS
    families = load_families(game)
    rule_contracts = {}
    dlc_contracts = {}
    character_contracts = {}
    geography_contracts = {}
    if collection_reading:
        adapted = adapt_bookmarks(adapted, session)
        from rules_inventory import initialization as initialize_rules
        from rules_accessibility import contracts as rules_contracts
        rule_contracts = rules_contracts(game, families[0])
        bt = parse(adapted)
        bookmark_root = next(b for b in bt.children if b.get('name') == 'frontend_bookmarks')
        show = next(b for b in bookmark_root.children if b.get('name') == '_show')
        setting_keys = '\n'.join(
            f'on_start = "[GetVariableSystem.Set(\'aac_rules_setting_{identity.removeprefix("aac_rule_")}_{setting}\', \'yes\')]"'
            for identity, spec in rule_contracts.items() for setting in spec['settings'])
        adapted = apply_edits(adapted, [(show.closing, show.closing, initialize_rules(families[0]) + '\n' + setting_keys)])
        from dlc_accessibility import adapt as adapt_dlcs, contracts as make_dlc_contracts
        adapted = adapt_dlcs(adapted, families[1], session)
        dlc_contracts = make_dlc_contracts(families[1])
    for filename, root_name, window in (('game_rules.gui', 'game_rules', 'rules'),
                                         ('window_dlc_info.gui', 'dlc_info', 'dlc_info')):
        modal = (game/'game/gui'/filename).read_text(encoding='utf-8-sig')
        original_modal = modal
        if collection_reading:
            modal = adapt_modal(modal, root_name, window, session)
            if window == 'rules':
                modal = adapt_modal(modal, 'game_rules_preset', 'rules_preset', session)
                from rules_accessibility import adapt as adapt_rules
                modal = adapt_rules(modal, original_modal, session, families[0])
        (output/'gui'/filename).write_text(modal, encoding='utf-8-sig')
    if character_probe:
        from character_callback_probe import adapt as adapt_character_probe
        adapted = adapt_character_probe(adapted, session)
    if details:
        from geography_inventory import load_geography
        from lobby_accessibility import adapt_bookmarks as adapt_other, adapt_lobby, adapt_types
        geography = load_geography(game)
        adapted, geography_contracts = adapt_other(adapted, session)
        from character_details import adapt as adapt_character_details
        adapted, character_contracts = adapt_character_details(adapted, game, session)
        from campaign_start import adapt_bookmarks as start_bookmarks, adapt_lobby as start_lobby, adapt_types as start_types, finish_surface
        adapted, start_contracts = start_bookmarks(adapted, session)
        character_contracts.update(start_contracts)
        adapted = finish_surface(adapted)
    for filename in ('multiplayer_lobby.gui', 'multiplayer_types.gui'):
        lobby_source = (game / 'game/gui' / filename).read_text(encoding='utf-8-sig')
        if details:
            if filename == 'multiplayer_lobby.gui':
                lobby_source, new_contracts = adapt_lobby(lobby_source, geography, session)
                geography_contracts.update(new_contracts)
                lobby_source, start_contracts = start_lobby(lobby_source, session)
                geography_contracts.update(start_contracts)
            else:
                lobby_source = adapt_types(lobby_source)
                lobby_source, _ = start_types(lobby_source, session)
            lobby_source = finish_surface(lobby_source)
        (output / 'gui' / filename).write_text(lobby_source, encoding='utf-8-sig')
    from campaign_clock import adapt as adapt_clock, contract as clock_contract
    hud = (game/'game/gui/hud.gui').read_text(encoding='utf-8-sig')
    if details:
        import re
        for gui in (game/'game/gui').rglob('*.gui'):
            if re.search(r'(?:shortcut\s*=\s*"?_shift_z\b|shift\+z)', gui.read_text(encoding='utf-8-sig'), re.IGNORECASE):
                raise ValueError(f'Shift+Z tiene otro receptor: {gui}')
        hud = adapt_clock(hud, (game/'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig'), session)
    province_overlays: tuple[str, ...] = ()
    # Los datos se escriben siempre, como la localización de eventos; la GUI solo con details.
    from province_navigation import adapt_hud as province_hud, adapt_view as province_view, write_data as province_data
    province_map = province_data(game, output)
    if details:
        hud = province_hud(hud, session)
        county_view = (game/'game/gui/window_county_view.gui').read_text(encoding='utf-8-sig')
        (output/'gui/window_county_view.gui').write_text(province_view(county_view, session), encoding='utf-8-sig')
        province_overlays = ('gui/window_county_view.gui',)
        from campaign_summary import adapt_hud as summary_hud
        hud = summary_hud(hud, session)
        # 0.3.10: anuncio de los toasts y del feed de mensajes (AACNT1).
        from notifications import build as notifications_hud
        hud = notifications_hud(game, hud, session)
        # Hojas de campaña del registro (campaign_sheets): HUD, ventanas adaptadas y auditoría de atajos.
        from campaign_sheets import SHEETS
        from sheet_engine import key_bindings
        bindings = key_bindings((game/'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
        for sheet in SHEETS:
            hud, windows = sheet.load().build(game, hud, session, bindings)
            for relative, text in windows.items():
                # 0.3.6: las confirmaciones del juego están en gui/shared/dialogs.gui.
                (output/relative).parent.mkdir(parents=True, exist_ok=True)
                (output/relative).write_text(text, encoding='utf-8-sig')
                province_overlays += (relative,)
        # 0.4.4: sonda de acantonamiento (AACSP1): modo de acantonar, vista del regimiento e icono del mapa.
        import station_probe
        hud = station_probe.adapt_hud(hud, session)
        adapters = {'origin': lambda text: station_probe.adapt_origin(text, session),
                    'maa': lambda text: station_probe.adapt_maa(text, session), 'icons': station_probe.adapt_icons}
        for relative, part in station_probe.FILES.items():
            target = output/relative
            text = target.read_text(encoding='utf-8-sig') if relative in province_overlays else \
                (game/'game'/relative).read_text(encoding='utf-8-sig')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(adapters[part](text), encoding='utf-8-sig')
            province_overlays += (relative,)
        from main_tab_sheet import adapt_hud_probe, keep_meta_info
        hud = keep_meta_info(adapt_hud_probe(hud, session))
        # 0.8.1: vista de cargar del menú principal (misma hoja que la del menú de pausa, con emisor propio).
        import front_load_sheet
        (output/front_load_sheet.OUTPUT).write_text(
            front_load_sheet.adapt((game/front_load_sheet.SOURCE).read_text(encoding='utf-8-sig'), session), encoding='utf-8-sig')
        province_overlays += (front_load_sheet.OUTPUT,)
    # El instalador gestiona un inventario fijo (dev-common.ps1): sin hojas (sondas), el
    # detalle de decisión, el nombramiento de consejero (0.3.6), el matrimonio y dos ventanas de
    # situación (0.3.7), las propuestas y las memorias (0.3.9), llamar a la guerra e intervenir
    # (0.4.2), el enfoque de educación (0.4.3) y la vista del regimiento y los iconos del mapa
    # (0.4.4), la lista de muertes (0.5) y casa y dinastía (0.5.7) salen sin adaptar, como
    # las salidas de eventos desactivadas.
    if not details:
        for name in ('window_decisions_detail.gui', 'window_council_potential_councillor.gui', 'interaction_marriage.gui',
                     'window_situation.gui', 'window_tgp_natural_disaster.gui', 'interaction_notification_window.gui',
                     'interaction_interfere_in_war_notification.gui', 'interaction_marriage_notification_window.gui',
                     'interaction_call_ally_notification_window.gui', 'window_memories.gui',
                     'interaction_call_ally.gui', 'interaction_interfere_in_war.gui',
                     'window_character_focus.gui', 'window_menatarms.gui', 'map_icon_layer.gui',
                     'window_menatarms_type_view.gui', 'window_levy.gui', 'window_hired_troops_detail.gui',
                     'window_army_automation_options.gui', 'window_kill_list.gui',
                     'window_dynasty_house_members.gui', 'window_house_aspiration.gui',
                     'window_house_relation_history.gui', 'window_title_claimants.gui', 'window_tutorial.gui', 'window_diarchy.gui', 'window_rite_creation.gui', 'window_epidemics.gui', 'window_activity_list.gui', 'window_activity_planner.gui', 'window_army.gui', 'window_combat.gui', 'interaction_transfer_vassal.gui',
                     'interaction_modify_vassal_window.gui'):
            (output/'gui'/name).write_text((game/'game/gui'/name).read_text(encoding='utf-8-sig'), encoding='utf-8-sig')
        # 0.7.6: widgets de opciones de las decisiones (decision_detail_sheet.OPTION_WIDGETS).
        from decision_detail_sheet import OPTION_WIDGETS
        (output/'gui/decision_view_widgets').mkdir(parents=True, exist_ok=True)
        for name in OPTION_WIDGETS:
            relative = f'gui/decision_view_widgets/{name}'
            (output/relative).write_text((game/'game'/relative).read_text(encoding='utf-8-sig'), encoding='utf-8-sig')
    (output/'gui/hud.gui').write_text(hud, encoding='utf-8-sig')
    (output/'gui/frontend_bookmarks.gui').write_text(instrument(adapted, 'bookmarks', session, experiment,
        collections=collection_reading, extra_targets=extra_targets if details else ()), encoding='utf-8-sig')
    collection_contract: dict[str, object] = {'enabled': False}
    if collection_probe:
        from probe_bookmark_collections import instrument_payload

        collection_contract = instrument_payload(game, output, session, auto_open=False)
    generate_events(game, output, session, details, province_overlays)
    # 0.9.3: las frases que el generador escribe en español pasan a Localize al final, sobre todos los .gui del mod.
    phrases_used = gui_text.localize_output(output)
    # 0.9.2: en todas las variantes, porque las expresiones comunes (gui_expr) ya piden Localize('AAC_…').
    gui_text.write_localization(game, output)
    version = probe_version if character_probe else COLLECTION_PROBE_VERSION if collection_probe else VERSION
    display_name = "Alfred's Accessible CK3 - sonda de colecciones" if collection_probe else "Alfred's Accessible CK3"
    if character_probe:
        display_name += ' - sonda de carga y Alt+D'
    (output/'descriptor.mod').write_text(f'version="{version}"\nname="{display_name}"\nsupported_version="{GAME_VERSION}"\ntags={{ "Utilities" }}\n', encoding='utf-8')
    diagnostics = {'protocol': 'AACD1', 'experiment': experiment,
                   'targets': [t.identity for t in (*TARGETS, *(COLLECTION_TARGETS if collection_reading else ()), *extra_targets)] + list(STATES),
                   'shortcut_queries': 'unvalidated', 'counter_limit': 256,
                   'guard_policy': 'fixed-shortcuts-live-enabled-v1'}
    manifest: dict[str, object] = {'session': session, 'version': version, 'test_navigation': test, 'hashes': HASHES, 'reading_controls': contracts(), 'gui_diagnostics': diagnostics, 'collection_probe': collection_contract, 'collections': collections,
        'controls': [{'logical_id': c.logical_id, 'identity': c.identity, 'section': c.section, 'source': f'game/gui/frontend_main.gui:{c.line}'} for c in inventory] + main_menu.controls()}
    manifest['windows'] = PARENTS if collection_reading else {}
    manifest['campaign_clock'] = clock_contract() if details else {'enabled': False}
    manifest['event_accessibility'] = event_contract() if details else {'enabled': False}
    from province_navigation import contract as province_contract, verify as verify_province
    manifest['province_navigation'] = province_contract(province_map) if details else {'enabled': False}
    from campaign_sheets import SHEETS, manifest_entry
    manifest['sheets'] = {}
    for sheet in SHEETS:
        manifest[sheet.manifest] = sheet.load().contract() if details else {'enabled': False}
        if details:
            manifest['sheets'][sheet.window] = manifest_entry(sheet, manifest[sheet.manifest])
    from campaign_summary import contract as summary_contract
    manifest['campaign_summary'] = summary_contract() if details else {'enabled': False}
    # 0.8.1: Cargar y Configuración desde el menú principal (protocolos de las hojas de la pausa).
    import front_load_sheet
    manifest['front_menus'] = ({'enabled': True, 'load': front_load_sheet.contract(),
                                'settings': {'protocol': 'AACST1', 'open': 'Intro en Configuración (o la tecla 0)'}}
                               if details else {'enabled': False})
    from notifications import contract as notifications_contract
    manifest['notifications'] = notifications_contract() if details else {'enabled': False}
    # 0.4: centros de los condados (provinces.png) para el rumbo de los vecinos del señorío (Ctrl+Mayús+G).
    from station_probe import contract as station_contract
    manifest['station_probe'] = station_contract() if details else {'enabled': False}
    # 0.7.5: centro y condado de cada provincia y vecindad por tierra o estrecho de cada condado: la compañera dice
    # el rumbo y los condados de distancia de la ubicación de un personaje en F1 (AACLOC).
    manifest['neighbors_map'] = ({'enabled': True, 'centers': {county: [round(x), round(y)] for county, (x, y)
                                                              in sorted(province_map.centers.items())},
                                  'provinces': {str(province): list(point) for province, point
                                                in sorted(province_map.provinces.items())},
                                  'links': {county: [n.key for n in neighbors if n.kind != 'sea']
                                            for county, neighbors in sorted(province_map.neighbors.items())}}
                                 if details else {'enabled': False})
    manifest['hashes'] = {**HASHES, **verify_events(game), **verify_province(game)}
    manifest['game_version'] = GAME_VERSION
    manifest['translation'] = {'enabled': True, 'languages': list(gui_text.LANGUAGES), 'catalogs': sorted(gui_text.CATALOGS),
                               'reference': gui_text.REFERENCE, 'language_key': gui_text.LANGUAGE_KEY,
                               'language_mark': gui_text.LANGUAGE_MARK, 'keys': len(gui_text.keys()),
                               'phrases': len(gui_text.PHRASES), 'phrases_used': len(phrases_used),
                               'untranslated_outputs': sorted(gui_text.UNTRANSLATED_OUTPUTS)}
    manifest['semantic_controls'] = {c.identity: c.contract() for c in CONTROLS} if collection_reading else {}
    manifest['semantic_controls'].update(rule_contracts)
    manifest['semantic_controls'].update(dlc_contracts)
    manifest['semantic_controls'].update(character_contracts)
    manifest['semantic_controls'].update(geography_contracts)
    if details:
        manifest['campaign_start'] = dict(enabled=True, shortcut='Ctrl+Intro', windows=['bookmarks', 'character', 'lobby', 'geography', 'lobby_character'], initial_single_player_only=True, native_requirements=True, no_selection_announcement=True, campaign_accessibility=True)
        manifest['character_details'] = dict(enabled=True, shortcut='Alt+V', provider='BookmarkCharacter',
                                            selected_only=True, selects_focused_before_reading=True,
                                            tooltip_shortcut='Shift+V',
                                            starts_campaign=False, protocol='AAC5')
        manifest['lobby_character_details'] = dict(enabled=True, shortcut='Alt+V', tooltip_shortcut='Shift+V',
            provider='LobbyView.GetSelectedPlayable.GetCharacter', focused_holder='Title.GetHolder',
            selected_only=True, selects_focused_before_reading=True, starts_campaign=False, protocol='AAC5')
        manifest['lobby_options'] = dict(enabled=True, rules='Alt+R', difficulty_up='X', difficulty_down='Z',
            shared_rules_window=True, initial_single_player_only=True, difficulty_limits='clamped',
            difficulty_value='observed-after-apply', starts_campaign=False)
        manifest['geography'] = dict(enabled=True, regions=len(geography.regions), menus=len(geography.menus),
            visible_regions=len(geography.regions) - len(geography.excluded_regions),
            root_regions=len(geography.menus['root'].entries),
            nested_regions=len(geography.regions) - len(geography.excluded_regions) - len(geography.menus['root'].entries),
            excluded_regions=geography.excluded_regions,
            entries=sum(len(menu.entries) for menu in geography.menus.values()),
            hierarchy='original-de-jure-geographical-membership', names='live-game-data',
            shortcuts={'open': 'G', 'enter': 'Intro', 'back': 'Retroceso', 'character': 'Alt+V', 'tooltip': 'Shift+V'},
            starts_campaign=False, selects_character=True, vacant_duchies='counties-at-end',
            non_county_provinces=list(geography.non_county_provinces))
    manifest['identity_families'] = {f.name: f.contract() for f in families} if collection_reading else {}
    if character_probe:
        from character_callback_probe import contract as character_probe_contract
        manifest['character_probe'] = character_probe_contract(session)
    (output/'aac-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return manifest

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path, default=GAME)
    parser.add_argument('--output', type=Path, default=ROOT/'out/menu-v0.1')
    parser.add_argument('--session', default=str(uuid.uuid4()))
    parser.add_argument('--test-navigation', action='store_true')
    parser.add_argument('--collection-probe', action='store_true')
    parser.add_argument('--character-probe', action='store_true')
    args = parser.parse_args()
    data = generate(args.game, args.output, args.session, args.test_navigation,
                    collection_probe=args.collection_probe, character_probe=args.character_probe)
    print(json.dumps({'output': str(args.output), 'session': data['session'],
                      'controls': len(data['controls']),
                      'collection_probe': data['collection_probe']['enabled']}))
