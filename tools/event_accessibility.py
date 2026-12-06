"""Adaptador de eventos de CK3 1.20.0.3: foco lógico, texto y acciones nativas."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from pathlib import Path

from gui_source import Block, apply_edits, parse
import event_names
from shortcut_diagnostics import boolean, get, join, set_value
from gui_text import language_pad
from campaign_clock import TIMELINE
import campaign_sheets
import notifications
from campaign_summary import OUTBOX as SUMMARY_OUTBOX, VARIABLES as SUMMARY_VARIABLES

CONTRACT = Path(__file__).with_name('event_contract.json')
EVENT_FOCUS = "GetVariableSystem.HasValue('aac_campaign_focus', 'event')"
BACKGROUND = f'Not({EVENT_FOCUS})'
PAUSE_MENU = 'gui/frontend_ingame_menu.gui'
# 0.6.24: Configuración abierta desde el menú de pausa también está delante del evento.
SETTINGS_WINDOW = 'gui/settings/setting_types.gui'
# 0.7.7: focos desde los que el evento recupera el teclado tras consultar a un protagonista.
INSPECT_RETURN = ("Or(GetVariableSystem.HasValue('aac_campaign_focus', 'campaign'), "
                  "GetVariableSystem.HasValue('aac_campaign_focus', 'native'))")
PLAIN = f'And(Not(Or(IsAltDown, Or(IsCtrlDown, IsShiftDown))), {event_names.NOT_EDITING})'
COUNT = 'GetDataModelSize(EventWindowData.GetOptions)'
INDEX = 'PdxGuiWidget.GetIndexInDataModel'
EXPANDED = 'PdxGuiFoldOut.IsUnfolded'
PREVIEW = "And(PdxGuiFoldOut.IsUnfolded, GetVariableSystem.Exists('event_tooltip'))"
TIP_VISIBLE = "And(PdxGuiFoldOut.IsUnfolded, Or(Not(GetVariableSystem.Exists('event_tooltip')), GetVariableSystem.HasValue('event_tooltip', EventOption.GetText)))"
FINGERPRINT = join(['EventWindowData.GetTitle', "Localize('double_line_break')", 'EventWindowData.GetDescription', "Localize('double_line_break')", f'IntToString({COUNT})'])


@dataclass(frozen=True)
class Provider:
    path: str
    kind: str
    name: str
    surface: str
    visible: str
    letter: bool = False
    foldout: bool = False
    # Retratos por posición (left_portrait…). El evento de corte no los tiene: sus personajes son GetInvolvedCharacters y,
    # al elegir una opción, consultar las posiciones durante el cambio de escena cerró el juego (0.6.23, crash 17:01:20).
    portraits: bool = True


PROVIDERS = (
    *(Provider(f'gui/event_windows/{name}.gui', 'window', name, name, 'EventWindow.IsOnTop', name.endswith('letter_event'))
      for name in ('character_event', 'duel_event', 'letter_event', 'anonymous_letter_event', 'scheme_preparations_event')),
    Provider('gui/event_windows/big_event_window.gui', 'type big_event_window', '', 'big_event_window', 'EventWindow.IsOnTop'),
    Provider('gui/event_windows/fullscreen_event.gui', 'window', 'fullscreen_event', 'fullscreen_event',
             'And(SplashItem.IsSelected, Not(SplashItem.IsResolved))'),
    Provider('gui/window_activity.gui', 'type activity_event_widget', '', 'activity_event',
             "And(EventWindowViewInsert.HasOpenEvent, GetVariableSystem.HasValue('aac_activity_window_active', 'yes'))"),
    Provider('gui/window_activity.gui', 'type activity_event_widget_base', '', 'activity_locale_event',
             "And(EventWindowViewInsert.HasOpenEvent, GetVariableSystem.HasValue('aac_locale_window_active', 'yes'))"),
    Provider('gui/window_activity_locale.gui', 'type widget_activity_locale_fullscreen_event', '', 'activity_locale_fullscreen',
             "And(EventWindowViewInsert.HasOpenEvent, GetVariableSystem.HasValue('aac_locale_window_active', 'yes'))"),
    Provider('gui/window_court_events.gui', 'type widget_court_event', '', 'court_event',
             "And(EventWindowViewInsert.HasOpenEvent, And(CourtEventWindow.IsVisible, GetVariableSystem.HasValue('aac_court_window_active', 'yes')))", foldout=True, portraits=False),
)


# Estado del evento visible para la sonda de ventanas (main_tab_sheet.window_probe).
DIAGNOSIS = 'aac_event_diag'


def read_contract() -> dict:
    return json.loads(CONTRACT.read_text(encoding='utf-8'))


def verify(game: Path) -> dict[str, str]:
    frozen = read_contract()
    hashes = {**frozen['hashes'], **frozen['localization_hashes']}
    for relative, expected in hashes.items():
        if hashlib.sha256((game / relative).read_bytes()).hexdigest().upper() != expected:
            raise ValueError(f'Contrato de eventos modificado: {relative}')
    return hashes


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACE1', surfaces=[p.surface for p in PROVIDERS],
                focus_states=['campaign', 'event'], native_options=True, native_expansion=True,
                repeat_enter_guard=True, background_shortcuts='live-enabled',
                single_player_only=True,
                shortcuts={'previous': 'Arriba', 'next': 'Abajo', 'first': 'Inicio',
                           'last': 'Fin', 'activate': 'Intro', 'expand': 'Alt+E', 'repeat': 'Alt+V'},
                identity='native-widget-lifecycle-generation-and-scoped-row',
                human_validation=False)


def presence(provider: Provider) -> str:
    level = priority(provider)
    higher = f"Or(GetVariableSystem.HasValue('aac_event_priority', '3'), GetVariableSystem.HasValue('aac_event_priority', '2'))" if level == 1 else "GetVariableSystem.HasValue('aac_event_priority', '3')" if level == 2 else "'(bool)no'"
    ownership = f'Or(Not({EVENT_FOCUS}), Not({higher}))'
    return f'And(Not(GameHasMultiplePlayers), And({provider.visible}, And({ownership}, Not(IsPauseMenuShown))))'


def gate(provider: Provider) -> str:
    return f'And({presence(provider)}, Not(EventWindowData.IsShowingTransition))'


def priority(provider: Provider) -> int:
    return 3 if provider.surface == 'fullscreen_event' else 1 if provider.surface.startswith(('activity', 'court')) else 2


def active(provider: Provider) -> str:
    return f"And({gate(provider)}, And({EVENT_FOCUS}, And(GetVariableSystem.HasValue('aac_event_surface', '{provider.surface}'), EqualTo_string({get('aac_event_fingerprint')}, {FINGERPRINT}))))"


def focus(value: str) -> str:
    return f'EqualTo_string({get("aac_event_cursor")}, {value})'


def state_signature(name: str, description: str, enabled: str,
                    expanded: str = EXPANDED, preview: str = PREVIEW) -> str:
    return join([get('aac_generation'), "'/'", get('aac_event_cursor'), "'/'",
                 name, "'/'", description, "'/'", boolean(enabled),
                 boolean(expanded), boolean(preview)])


def option(index: str = INDEX) -> str:
    return f"Concatenate('option/', IntToString({index}))"


def tooltip(index: str = INDEX) -> str:
    return f"Concatenate('tooltip/', IntToString({index}))"


def tail(index: str = INDEX) -> str:
    return join(["'aac_event_tail/'", f'IntToString({index})'])


def tail_generation(index: str = INDEX) -> str:
    return join(["'aac_event_tail_generation/'", f'IntToString({index})'])


def tick(name: str, statements: str, *, duration: str = '0.05', resume: bool = False) -> str:
    # El ciclo existe en el motor, incluso pausado; no usa efectos de script.
    # resume: un widget cuyo visible propio se apaga detiene su cadena; _show la reanuda (0.6.22.1).
    show = f'\n        state = {{ name = _show duration = 0.01 next = {name}_step on_finish = "[NOP]" }}' if resume else ''
    return f'''state = {{ name = {name}_wait trigger_on_create = yes duration = {duration} next = {name}_step on_finish = "[NOP]" }}{show}
        state = {{ name = {name}_step duration = 0.01 next = {name}_wait {statements} }}'''


def guarded_set(name: str, value: str, condition: str, event: str = 'on_finish') -> str:
    return set_value(name, f'Select_CString({condition}, {value}, {get(name)})', event)


def navigate(name: str, shortcut: str, enabled: str, target: str) -> str:
    condition = f'And({enabled}, {PLAIN})'
    return f'''button = {{ name = aac_event_{name} size = {{ 1 1 }} alpha = 0
        shortcut = {shortcut} enabled = "[{condition}]"
        {guarded_set('aac_event_cursor', target, condition, 'onclick')}
        {guarded_set('aac_event_sig', "''", condition, 'onclick')}
    }}'''


def publish(session: str, surface: str, kind: str, name: str, description: str,
            enabled: str, condition: str, index: str = "'(int32)-1'",
            count: str = COUNT, expanded: str = EXPANDED, preview: str = PREVIEW, *,
            surface_expr: str | None = None, index_text: str | None = None) -> str:
    signature = state_signature(name, description, enabled, expanded, preview)
    dirty = f"And({condition}, Not(EqualTo_string({get('aac_event_sig')}, {signature})))"
    wire = join([f"'help help AACE1|{session}|'", get('aac_generation'), "'|'", get('aac_revision'),
        *(["'|'", surface_expr, f"'|{kind}|'"] if surface_expr else [f"'|{surface}|{kind}|'"]),
        index_text or f'IntToString({index})', "'|'", f'IntToString({count})',
        "'|'", boolean(expanded), "'|'", boolean(preview), "'|'", boolean(enabled),
        "'|AAC_TEXT|'", name, "'|AAC_DESCRIPTION|'", description, "'|AAC_END|'"])
    statements = '\n'.join((
        set_value('aac_event_publish', f"Select_CString({dirty}, 'yes', '')"),
        guarded_set('aac_generation', f"Select_CString(GetVariableSystem.HasValue('aac_revision', '{'r'*4095}'), Concatenate({get('aac_generation')}, 'g'), {get('aac_generation')})",
                    "GetVariableSystem.HasValue('aac_event_publish', 'yes')"),
        guarded_set('aac_revision', f"Select_CString(GetVariableSystem.HasValue('aac_revision', '{'r'*4095}'), 'r', Concatenate({get('aac_revision')}, 'r'))",
                    "GetVariableSystem.HasValue('aac_event_publish', 'yes')"),
        guarded_set('aac_event_sig', signature, "GetVariableSystem.HasValue('aac_event_publish', 'yes')"),
        guarded_set('aac_event_wire', wire, "GetVariableSystem.HasValue('aac_event_publish', 'yes')"),
        guarded_set('aac_event_pending', get('aac_event_wire'),
                    "GetVariableSystem.HasValue('aac_event_publish', 'yes')")))
    # Publicar en una cola; solo el emisor persistente del HUD llama a consola.
    # Un temporizador estable evita perder _show si dirty cambia al tomar la muestra.
    return f'''widget = {{ name = aac_event_publish_{surface}_{kind} size = {{ 1 1 }} alwaystransparent = yes
        {tick('aac_event_sample', statements)}
    }}'''



UNTITLED = {'letter_event': 'Carta', 'anonymous_letter_event': 'Carta anónima'}


def title(provider: Provider) -> str:
    """Título del evento o, si no tiene, un nombre fijo de su ventana.

    Run 671767af (0.3.9): la carta de aceptación de matrimonio (marriage_interaction.0010)
    no define título; la fila vacía se rechazaba («No se pudo leer este elemento del evento»).
    """
    fallback = UNTITLED.get(provider.surface, 'Evento sin título')
    return f"Select_CString(EqualTo_string(EventWindowData.GetTitle, ''), '{fallback}', EventWindowData.GetTitle)"


def narrative(provider: Provider) -> str:
    description = 'EventWindowData.GetDescription'
    if provider.letter:
        description = join(["Select_CString(EventWindowData.HasOpening, EventWindowData.GetOpening, '')",
                            "Localize('double_line_break')", description])
        if provider.surface == 'letter_event':
            description = join([description, "Localize('double_line_break')", 'EventWindowData.GetSigned',
                                "' '", 'EventWindowData.GetSignature'])
    if provider.surface == 'court_event':
        description = join([description, "Localize('double_line_break')",
            # Localize('COURT_EVENT_TIME_WARNING') no usa el contexto del widget (6288 errores en la prueba de la corte real):
            # se arma con la función de datos de la clave.
            "Select_CString(EventWindowData.ShouldShowTimeoutInfo, Concatenate('Se elegirá la última opción al cabo de ', "
            "Concatenate(IntToString(EventWindowData.GetDaysRemaining), ' días')), '')"])
    return join([description, "Localize('double_line_break')", get('aac_event_extra')])


def widgets(provider: Provider, session: str) -> str:
    live = active(provider)
    first_person = event_names.FIRST_PERSON if provider.portraits else "''"
    before_options = (event_names.BEFORE_OPTIONS if provider.portraits
                      else event_names.BEFORE_OPTIONS.replace(event_names.BEFORE_WIDGETS, "'description'"))
    claim = set_value('aac_event_claim_allowed', f"Select_CString({presence(provider)}, 'yes', '')") + '\n'
    claim += '\n'.join(guarded_set(k, v, "GetVariableSystem.HasValue('aac_event_claim_allowed', 'yes')") for k, v in (
        ('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"),
        ('aac_revision', "'r'"), ('aac_campaign_focus', "'event'"),
        ('aac_window', "'event'"), ('aac_stack', "'campaign>event'"),
        ('aac_event_surface', f"'{provider.surface}'"),
        ('aac_event_priority', f"'{priority(provider)}'"),
        ('aac_event_fingerprint', FINGERPRINT),
        # 0.7.7: al volver de la ficha de un protagonista, la misma fila.
        ('aac_event_cursor', f"Select_CString(EqualTo_string({get(event_names.INSPECT_FP)}, {FINGERPRINT}), {get(event_names.INSPECT_CURSOR)}, 'title')"),
        ('aac_event_sig', "''"), ('aac_event_busy', "''"), ('aac_event_extra', "''"),
        ('aac_event_pending', "''"), ('aac_nm_edit', "''"), ('aac_nm_fin', "''"), ('aac_event_last', "'description'"), ('aac_event_alive', "'yes'"),
        (event_names.INSPECT_FP, "''"), (event_names.INSPECT, "''")))
    transition = join([f"'help help AACW1|{session}|'", get('aac_generation'), "'|'",
                       get('aac_revision'), "'|campaign>event|AAC_END|'"])
    claim += '\n' + guarded_set('aac_event_pending_transition', transition,
                                 "GetVariableSystem.HasValue('aac_event_claim_allowed', 'yes')")
    transition_states = ''
    # 0.7.7: con la ficha de un protagonista abierta (u otra hoja abierta desde ella) el evento espera.
    inspecting = f"And({event_names.INSPECTING}, Not(Or({EVENT_FOCUS}, {INSPECT_RETURN})))"
    needs_claim = f"And({presence(provider)}, And(Not({inspecting}), Not(And({EVENT_FOCUS}, And(GetVariableSystem.HasValue('aac_event_surface', '{provider.surface}'), EqualTo_string({get('aac_event_fingerprint')}, {FINGERPRINT}))))))"
    # La primera creación, la reaparición y los cambios de contenido invalidan filas.
    claim_widget = f'''widget = {{ name = aac_event_claim size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{needs_claim}]"
        state = {{ name = _show duration = 0.03 {claim.replace(presence(provider), needs_claim)} }}
        state = {{ name = aac_claim_initial trigger_on_create = yes duration = 0.03 {claim.replace(presence(provider), needs_claim)} }}
        {transition_states}
    }}'''
    first = navigate('first', '_home', live, "'title'")
    last = navigate('last', '_end', live, get('aac_event_last'))
    repeat_gate = f'And({live}, And(IsAltDown, Not(Or(IsCtrlDown, IsShiftDown))))'
    repeat = f'''button = {{ name = aac_event_repeat size = {{ 1 1 }} alpha = 0
        shortcut = _alt_v enabled = "[{repeat_gate}]"
        {guarded_set('aac_event_sig', "''", repeat_gate, 'onclick')} }}'''
    title_gate = f'And({live}, {focus("'title'")})'
    desc_gate = f'And({live}, {focus("'description'")})'
    text_rows = (navigate('title_down', '_down', title_gate, "'description'") +
                 navigate('title_up', '_up', title_gate, "'title'") +
                 navigate('description_up', '_up', desc_gate, "'title'") +
                 navigate('description_down', '_down', desc_gate,
                          f"Select_CString(EqualTo_string({first_person}, ''), Select_CString({event_names.HAS}, Concatenate('nm/0/', {get('aac_nm_first')}), Select_CString(GreaterThan_int32({COUNT}, '(int32)0'), 'option/0', 'description')), {first_person})"))
    owned = f"And({presence(provider)}, And({EVENT_FOCUS}, GetVariableSystem.HasValue('aac_event_surface', '{provider.surface}')))"
    root_tick = guarded_set('aac_event_alive', "'yes'", owned)
    publications = publish(session, provider.surface, 'title', title(provider), "''",
                                 "'(bool)yes'", title_gate)
    publications += '\n' + publish(session, provider.surface, 'description',
        f"Select_CString(EqualTo_string({narrative(provider)}, ''), 'Sin descripción.', {narrative(provider)})",
        "''", "'(bool)yes'", desc_gate)
    # EventOption no existe en el contexto raíz.
    passive = f'''button = {{ name = aac_event_passive_enter size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[And({live}, Or({focus("'title'")}, {focus("'description'")}))]"
        onclick = "[NOP]" }}'''
    row_gate = f'And({live}, Not(GetVariableSystem.HasValue(\'aac_event_busy\', \'yes\')))'
    option_gate = f'And({row_gate}, {focus(option())})'
    tip_gate = f'And({row_gate}, And({TIP_VISIBLE}, {focus(tooltip())}))'
    prev_index = f"Subtract_int32({INDEX}, '(int32)1')"
    next_index = f"Add_int32({INDEX}, '(int32)1')"
    last_row = f"EqualTo_int32({next_index}, {COUNT})"
    previous_tail = f"Select_CString(EqualTo_string(GetVariableSystem.Get({tail_generation(prev_index)}), {get('aac_generation')}), GetVariableSystem.Get({tail(prev_index)}), {option(prev_index)})"
    previous = f"Select_CString(EqualTo_int32({INDEX}, '(int32)0'), {before_options}, {previous_tail})"
    following = f'Select_CString({last_row}, {option()}, {option(next_index)})'
    row_nav = (navigate('option_up', '_up', option_gate, previous) +
               navigate('option_down', '_down', option_gate, f'Select_CString({TIP_VISIBLE}, {tooltip()}, {following})') +
               navigate('tooltip_up', '_up', tip_gate, option()) +
               navigate('tooltip_down', '_down', tip_gate, following))
    row_tick = '\n'.join((
        f'on_finish = "[GetVariableSystem.Set({tail()}, Select_CString({live}, Select_CString({TIP_VISIBLE}, {tooltip()}, {option()}), GetVariableSystem.Get({tail()})))]"',
        f'on_finish = "[GetVariableSystem.Set({tail_generation()}, Select_CString({live}, {get("aac_generation")}, GetVariableSystem.Get({tail_generation()})))]"',
        guarded_set('aac_event_last', f'Select_CString({TIP_VISIBLE}, {tooltip()}, {option()})', f'And({live}, {last_row})'),
        guarded_set('aac_event_cursor', option(), f'And({live}, And({focus(tooltip())}, Not({TIP_VISIBLE})))'),
        ))
    row_publications = publish(session, provider.surface, 'option', 'EventOption.GetText', 'EventOption.GetTooltip',
                'EventOption.IsValid', option_gate, INDEX)
    row_publications += publish(session, provider.surface, 'tooltip',
                "Select_CString(EqualTo_string(EventOption.GetTooltip, ''), 'Sin información adicional.', EventOption.GetTooltip)",
                "''", "'(bool)yes'", tip_gate, INDEX)
    # Comparar datos publicados de la fila y de su instancia, además de IsValid.
    remembered = guarded_set('aac_event_option_text', 'EventOption.GetText', option_gate)
    remembered += '\n' + guarded_set('aac_event_option_tooltip', 'EventOption.GetTooltip', option_gate)
    remembered += '\n' + guarded_set('aac_event_option_generation', get('aac_generation'), option_gate)
    action_gate = f"And({option_gate}, And({PLAIN}, And(EventOption.IsValid, And(EqualTo_string({get('aac_event_option_generation')}, {get('aac_generation')}), And(EqualTo_string({get('aac_event_option_text')}, EventOption.GetText), EqualTo_string({get('aac_event_option_tooltip')}, EventOption.GetTooltip))))))"
    action_gate = f"And({action_gate}, EqualTo_string({get('aac_event_sig')}, {state_signature('EventOption.GetText', 'EventOption.GetTooltip', 'EventOption.IsValid')}))"
    activate = f'''button = {{ name = aac_event_activate size = {{ 1 1 }} alpha = 0
        shortcut = confirm shortcut = confirm_2 enabled = "[{action_gate}]"
        {set_value('aac_event_busy', "'yes'", 'onclick')}
        onclick = "[EventOption.Select]" clicksound = "[EventOption.GetClickSound]" }}
        button = {{ name = aac_event_invalid_enter size = {{ 1 1 }} alpha = 0
            shortcut = confirm shortcut = confirm_2 enabled = "[And({option_gate}, Not({action_gate}))]" onclick = "[NOP]" }}'''
    rows = f'''widget = {{ name = aac_event_option_rows size = {{ 1 1 }} alwaystransparent = yes
        datamodel = "[EventWindowData.GetOptions]"
        item = {{ widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            {row_nav} {activate} {row_publications}
            button = {{ name = aac_event_tooltip_enter size = {{ 1 1 }} alpha = 0
                shortcut = confirm shortcut = confirm_2 enabled = "[{tip_gate}]" onclick = "[NOP]" }}
            {tick('aac_event_row', row_tick + chr(10) + remembered)}
        }} }} }}'''
    actual_presence = f'And(Not(GameHasMultiplePlayers), And({provider.visible}, Not(IsPauseMenuShown)))'
    observer = f'''widget = {{ name = aac_event_presence_{provider.surface} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{actual_presence}]"
        {tick('aac_event_presence', guarded_set(f'aac_event_seen_{priority(provider)}', "'yes'", actual_presence))}
    }}'''
    # Diagnóstico (0.3.9, runs 387718d6 y ddd54237): la carta de aceptación de matrimonio tomó el
    # foco (AACW1) y nunca publicó nada. La sonda AACZ1 del HUD añade este estado: presencia,
    # transición, huella, superficie y foco activo de la ventana visible.
    bit = lambda condition: f"Select_CString({condition}, '1', '0')"
    fingerprint = f"EqualTo_string({get('aac_event_fingerprint')}, {FINGERPRINT})"
    diagnosis = join([f"'{provider.surface} p'", bit(presence(provider)), "' t'", bit('EventWindowData.IsShowingTransition'),
                      "' fp'", bit(fingerprint), "' s'", bit(f"GetVariableSystem.HasValue('aac_event_surface', '{provider.surface}')"),
                      "' a'", bit(active(provider)), "' k'", bit("GetVariableSystem.HasValue('aac_event_claim_allowed', 'yes')"),
                      "' f'", get('aac_campaign_focus')])
    observer += f'''widget = {{ name = aac_event_diagnosis_{provider.surface} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{actual_presence}]"
        {tick('aac_event_diagnosis', set_value(DIAGNOSIS, diagnosis), duration='0.25')}
    }}'''
    if provider.surface == 'court_event':
        # Corte real (0.6.23, prueba del 30 de octubre): con el evento de corte abierto desde antes de entrar en la corte, ni
        # trigger_on_create ni _show de aac_event_claim reclamaron el foco (sonda: «p1 … s0 … fcampaign» y luego froyal_court).
        # El latido del diagnóstico, con esta misma visibilidad, sí corría: el reclamo va en un latido propio. Sin huella en la
        # condición, para que una huella que no coincida no reclame en cada paso; los cambios de etapa siguen en aac_event_claim.
        unclaimed = f"And({presence(provider)}, Not(And({EVENT_FOCUS}, GetVariableSystem.HasValue('aac_event_surface', '{provider.surface}'))))"
        observer += f'''widget = {{ name = aac_event_claim_tick_{provider.surface} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{actual_presence}]"
        {tick('aac_event_claim_tick', claim.replace(presence(provider), unclaimed))}
    }}'''
    transitioning = f'And({presence(provider)}, EventWindowData.IsShowingTransition)'
    lifecycle = f'''widget = {{ name = aac_event_transition_generation size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{transitioning}]"
        state = {{ name = _show duration = 0.01 {claim.replace(presence(provider), transitioning)} }}
        {transition_states}
    }}'''
    return observer + f'''widget = {{ name = aac_event_reader_{provider.surface} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{presence(provider)}]"
        state = {{ name = _show duration = 0.01 {claim} }}
        state = {{ name = aac_event_initial trigger_on_create = yes duration = 0.02 {claim.replace(presence(provider), needs_claim)} }}
        {transition_states}
        {claim_widget} {lifecycle} {first} {last} {repeat} {text_rows} {passive} {rows} {publications} {event_names.persons(session, provider.surface, live) if provider.portraits else ''}
        {tick('aac_event_root', root_tick)}
    }}'''


def provider_blocks(tree: Block, provider: Provider, source: str) -> list[Block]:
    if provider.kind.startswith('type '):
        header = re.compile(r'\b' + re.escape(provider.kind) + r'\s*=\s*\w+\s*$')
        return [b for b in tree.descendants() if header.search(source[max(0, b.opening-150):b.opening])]
    return [b for b in tree.descendants() if b.kind == provider.kind and b.get('name') == provider.name]


FOLDOUT = 'Event_Window_Debug_EventTools'


def binds_foldout(block: Block) -> bool:
    return any(p.key == 'using' and p.value == FOLDOUT for p in block.properties)


def reader_host(block: Block, provider: Provider) -> Block:
    """Bloque donde va el lector: el que crea el contexto PdxGuiFoldOut (Alt+E) de la ventana.

    Run 15b7bdef (0.3.9): la carta de aceptación de matrimonio tomaba el foco y no publicaba
    nada. En letter_event y anonymous_letter_event la plantilla que enlaza el desplegable está
    en un bloque interior (letter_content, letter_paper), no en la raíz donde iba el lector:
    toda expresión con PdxGuiFoldOut (el estado desplegado de cada publicación) fallaba en
    silencio. En las demás ventanas la plantilla está en la raíz; los eventos de la corte la
    reciben del mod (foldout).
    """
    if provider.foldout or binds_foldout(block):
        return block
    inner = [b for b in block.descendants() if binds_foldout(b)]
    if len(inner) != 1:
        raise ValueError(f'Desplegable de evento no reconocido: {provider.surface}: {len(inner)}')
    return inner[0]


def adapt(source: str, provider: Provider, session: str) -> str:
    blocks = provider_blocks(parse(source), provider, source)
    if len(blocks) != 1:
        raise ValueError(f'Proveedor de evento no único: {provider.surface}: {len(blocks)}')
    host = reader_host(blocks[0], provider)
    extra = f'\nusing = {FOLDOUT}\n' if provider.foldout else ''
    return apply_edits(source, [(host.closing, host.closing, '\n' + extra + widgets(provider, session))])


def campaign(source: str, session: str) -> str:
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'meta_info')
    alive = "GetVariableSystem.HasValue('aac_event_alive', 'yes')"
    missing = "GetVariableSystem.HasValue('aac_event_missing', 'yes')"
    # TimelineWidget solo existe en el contexto de timeline_widget (data_types lo
    # registra como tipo, no como función global). En meta_info no se resolvía y
    # «Campaña» nunca se publicó en 0.2.1–0.2.4. El reloj publica un latido desde
    # ese contexto; el ciclo de foco lo convierte en aac_campaign_owner y lo consume.
    observed = "And(HasGameStartedForTheFirstTime, And(Not(GameHasMultiplePlayers), GetVariableSystem.HasValue('aac_campaign_owner', 'yes')))"
    owner = observed
    seen = [f"GetVariableSystem.HasValue('aac_event_seen_{level}', 'yes')" for level in (1, 2, 3)]
    any_seen = f'Or({seen[0]}, Or({seen[1]}, {seen[2]}))'
    initialize = f"And({owner}, And(Not(IsPauseMenuShown), And(Not({any_seen}), Or(EqualTo_string({get('aac_campaign_focus')}, ''), And({EVENT_FOCUS}, And(Not({alive}), {missing}))))))"
    handoff = f'And({owner}, And(Not(IsPauseMenuShown), And({EVENT_FOCUS}, And(Not({alive}), And({missing}, {any_seen})))))'
    next_priority = f"Select_CString({seen[2]}, '3', Select_CString({seen[1]}, '2', '1'))"
    changes = '\n'.join(guarded_set(k, v, initialize) for k, v in (
        ('aac_generation', f"Concatenate({get('aac_generation')}, 'g')"), ('aac_revision', "'r'"),
        ('aac_campaign_focus', f"Select_CString({event_names.INSPECTING}, 'native', 'campaign')"), ('aac_window', "'campaign'"),
        ('aac_stack', "'campaign'"), ('aac_event_priority', "'0'"),
        ('aac_event_cursor', "'campaign'"), ('aac_event_sig', "''")))
    # La bandera de transición se captura antes de mutar el foco.
    changes = set_value('aac_event_return', f"Select_CString({initialize}, 'yes', '')") + '\n' + changes.replace(initialize, "GetVariableSystem.HasValue('aac_event_return', 'yes')")
    publication = publish(session, 'campaign', 'campaign', "'Campaña'", "''", "'(bool)yes'",
        f"And({owner}, GetVariableSystem.HasValue('aac_campaign_focus', 'campaign'))", count="'(int32)0'",
        expanded="'(bool)no'", preview="'(bool)no'")
    changes += '\n' + guarded_set('aac_event_missing', f"Select_CString({alive}, '', 'yes')", f'And({owner}, Not(IsPauseMenuShown))')
    # Cambiar de proveedor conserva el modo evento mientras existe otra ventana.
    # Capturar el traspaso antes de actualizar el contador de ausencias.
    changes = set_value('aac_event_handoff', f"Select_CString({handoff}, 'yes', '')") + '\n' + changes
    changes += '\n' + guarded_set('aac_event_priority', next_priority, "GetVariableSystem.HasValue('aac_event_handoff', 'yes')")
    changes += '\n' + guarded_set('aac_event_alive', "''", f'And({owner}, Not(IsPauseMenuShown))')
    changes += '\n' + '\n'.join(guarded_set(f'aac_event_seen_{level}', "''",
        f'And({owner}, Not(IsPauseMenuShown))') for level in (1, 2, 3))
    changes = set_value('aac_campaign_owner', f"Select_CString(GetVariableSystem.HasValue('{TIMELINE}', 'yes'), 'yes', '')") + '\n' + changes
    changes += '\n' + f'on_finish = "[GetVariableSystem.Clear(\'{TIMELINE}\')]"'
    # Hijo de una raíz nativa: CK3 instancia meta_info, no raíces nuevas por nombre.
    # Sigue independiente del panel del reloj, que los eventos pueden ocultar.
    # El regreso a campaña aún exige el estado real TimelineWidget.ShouldBeVisible,
    # observado mediante el latido. El foco y el emisor viven en widgets separados.
    widget = f'''widget = {{ name = aac_campaign_focus_state size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))]"
        {tick('aac_campaign_focus', changes, duration='0.15', resume=True)} {publication}
    }}
    {campaign_emitter()}'''
    return apply_edits(source, [(root.closing, root.closing, '\n' + widget)])


# Buzones de la partida en orden de prioridad. Solo campaign_emitter llama a consola.
# Las hojas (F1, F2, Pistas…) y sus buzones extra salen de su registro.
# 0.3.10: los avisos del juego (toasts y feed) van detrás de la navegación y de los eventos.
OUTBOXES = (('transition', 'aac_event_pending_transition'), ('clock', 'aac_clock_outbox'),
            ('province', 'aac_province_outbox'), ('summary', SUMMARY_OUTBOX), *campaign_sheets.outboxes(),
            # 0.4.4: sonda de acantonamiento; el puntero espera su verificación (antes que los eventos).
            ('station_probe', 'aac_sp_outbox'),
            ('event', 'aac_event_pending'), ('notification', notifications.OUTBOX),
            ('window_probe', campaign_sheets.PROBE_OUTBOX))


CONSOLE_TICK = '0.05'
# Pasos del reloj del emisor: 5 × 0,05 s garantizan al menos 0,2 s entre dos comandos
# (el primer paso tras emitir llega entre 0 y 0,05 s después); 10 pasos, 0,5 s de silencio.
CONSOLE_READY = 'c' * 5
CONSOLE_QUIET = 'c' * 10
# 0.5.15: el relleno que fuerza el volcado de debug.log se añade solo al emitir. Antes cada
# productor lo concatenaba en cada latido (Select_CString no cortocircuita: unos 8 KB por
# productor y pulso aunque no hubiera nada que enviar).
CONSOLE_PAD = "' " + 'x' * 8192 + "'"
# Buzones de diagnóstico que no se oyen: solo salen tras 0,5 s de silencio. Sesión c3a2fd22
# (0.5.15): la sonda de ventanas veía el cursor nuevo antes que F1 y salía primero en casi
# cada pulsación; F1 esperaba detrás los 0,2 s de enfriamiento (mediana de 260 ms).
QUIET_OUTBOXES = ('window_probe',)


def campaign_emitter() -> str:
    """Emisor único de la partida: emite en cuanto hay mensaje, con enfriamiento y un reenvío.

    0.5.15: antes emitía solo dentro de un pulso fijo de 0,2 s (de 0 a 200 ms de espera por
    mensaje). Ahora un reloj libre de 0,05 s cuenta los pasos desde el último comando
    (aac_console_age, saturado en 10): con 5 pasos el emisor queda listo (al menos 0,2 s entre
    comandos, la separación que evita console.cpp:1245) y emite al instante. El juego no
    informa del rechazo de un comando: el último mensaje se reenvía una vez, pero solo tras
    0,5 s de silencio, para no ocupar el turno de la siguiente pulsación. La compañera
    descarta duplicados por generación y revisión. El reloj nunca se detiene, así que
    ningún estado del emisor puede quedarse bloqueado.
    """
    quiet = "GetVariableSystem.HasValue('aac_console_quiet', 'yes')"

    def waiting(name: str, box: str) -> str:
        filled = f"Not(EqualTo_string({get(box)}, ''))"
        return f'And({filled}, {quiet})' if name in QUIET_OUTBOXES else filled

    kind = "'retry'"
    for name, box in reversed(OUTBOXES):
        kind = f"Select_CString({waiting(name, box)}, '{name}', {kind})"
    wire = get('aac_console_last')
    for name, box in reversed(OUTBOXES):
        wire = f"Select_CString(GetVariableSystem.HasValue('aac_console_kind', '{name}'), {get(box)}, {wire})"
    retry = f"And(GetVariableSystem.HasValue('aac_console_retry', 'yes'), {quiet})"
    dirty = retry
    for name, box in reversed(OUTBOXES):
        dirty = f"Or({waiting(name, box)}, {dirty})"
    age = get('aac_console_age')
    clock = '\n'.join((
        set_value('aac_console_age', f"Select_CString(EqualTo_string({age}, '{CONSOLE_QUIET}'), {age}, Concatenate({age}, 'c'))"),
        set_value('aac_console_ready', f"Select_CString(EqualTo_string({age}, '{CONSOLE_READY}'), 'yes', {get('aac_console_ready')})"),
        set_value('aac_console_quiet', f"Select_CString(EqualTo_string({age}, '{CONSOLE_QUIET}'), 'yes', {get('aac_console_quiet')})")))
    statements = '\n'.join((
        set_value('aac_console_kind', kind), set_value('aac_console_wire', wire),
        *(set_value(box, f"Select_CString(GetVariableSystem.HasValue('aac_console_kind', '{name}'), '', {get(box)})")
          for name, box in OUTBOXES),
        set_value('aac_console_retry', "Select_CString(GetVariableSystem.HasValue('aac_console_kind', 'retry'), '', 'yes')"),
        set_value('aac_console_last', get('aac_console_wire')),
        # El enfriamiento empieza con el comando: el emisor deja de verse hasta 5 pasos después.
        set_value('aac_console_age', "''"), set_value('aac_console_ready', "''"), set_value('aac_console_quiet', "''"),
        # 0.9.2: el idioma del juego viaja tras |AAC_END|, delante del relleno (gui_text.language_pad).
        f'on_finish = "[ExecuteConsoleCommand(Concatenate(GetVariableSystem.Get(\'aac_console_wire\'), {language_pad(CONSOLE_PAD)}))]"'))
    return f'''widget = {{ name = aac_campaign_transport size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And(HasGameStartedForTheFirstTime, Not(GameHasMultiplePlayers))]"
        state = {{ name = aac_console_clock_wait trigger_on_create = yes duration = {float(CONSOLE_TICK) - 0.01:.2f} next = aac_console_clock_step on_finish = "[NOP]" }}
        # 0.6.22.1: fuera de la partida el emisor se oculta y su reloj se detiene; al empezar otra
        # partida en el mismo proceso el HUD no se recrea, así que _show lo reanuda. Salir de la
        # partida puede cortar el _show del emisor antes de vaciar su buzón: aac_console_ready se
        # quedaba en «yes» y el emisor, visible desde el principio, no volvía a dispararse. Se
        # reinicia el enfriamiento para que el emisor se oculte y su _show vuelva a correr.
        state = {{ name = _show duration = 0.01 next = aac_console_clock_step
            {set_value('aac_console_age', "''")} {set_value('aac_console_ready', "''")} {set_value('aac_console_quiet', "''")}
        }}
        state = {{ name = aac_console_clock_step duration = 0.01 next = aac_console_clock_wait
            {clock}
        }}
        widget = {{ name = aac_campaign_emitter size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And(GetVariableSystem.HasValue('aac_console_ready', 'yes'), {dirty})]"
            state = {{ name = _show duration = 0.01
                {statements}
            }}
        }}
    }}'''



def frontend(source: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'mainmenu_panel_bottom')
    show = next(b for b in root.children if b.get('name') == '_show')
    returning = f"Or(GetVariableSystem.Exists('aac_return_main'), Not(EqualTo_string({get('aac_campaign_focus')}, '')))"
    previous_condition = "GetVariableSystem.Exists('aac_return_main')"
    edits = [(p.start, p.end, f'{p.key} = "{p.value.replace(previous_condition, returning)}"')
             for p in show.properties if p.key == 'on_finish' and previous_condition in p.value]
    edits.append((show.closing, show.closing, '\n' + '\n'.join(
        f'on_finish = "[GetVariableSystem.Clear(\'{name}\')]"'
        for name in ('aac_campaign_active', 'aac_campaign_focus', 'aac_event_priority',
                     'aac_event_alive', 'aac_event_surface', 'aac_event_busy',
                     'aac_activity_window_active', 'aac_locale_window_active', 'aac_court_window_active',
                     'aac_event_seen_1', 'aac_event_seen_2', 'aac_event_seen_3',
                     'aac_event_pending', 'aac_event_pending_transition', 'aac_nm_edit', 'aac_nm_fin',
                     'aac_clock_pending', 'aac_clock_outbox', 'aac_console_last', 'aac_console_retry',
                     # 0.6.22.1: el emisor de la partida empieza la siguiente sin mensaje ni enfriamiento a medias.
                     'aac_console_ready', 'aac_console_age', 'aac_console_quiet', 'aac_console_kind', 'aac_console_wire',
                     *(box for _, box in OUTBOXES if box not in ('aac_clock_outbox', 'aac_province_outbox', 'aac_event_pending', 'aac_event_pending_transition')),
                     'aac_campaign_owner', 'aac_timeline_alive',
                     'aac_province_request', 'aac_province_armed', 'aac_province_target',
                     'aac_province_open', 'aac_province_view_id', 'aac_province_outbox',
                     'aac_province_focus', 'aac_province_latched',
                     'aac_province_slot', *SUMMARY_VARIABLES, *campaign_sheets.variables(),
                     *notifications.VARIABLES))))
    return apply_edits(source, edits)


def observe_parent(source: str, root_name: str, variable: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == root_name)
    edits: list[tuple[int, int, str]] = []
    for state in root.children:
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            value = "'yes'" if state.get('name') == '_show' else "''"
            edits.append((state.closing, state.closing, '\n' + set_value(variable, value, 'on_start')))
    if len(edits) != 2:
        raise ValueError(f'Ciclo de vida de ventana no reconocido: {root_name}')
    return apply_edits(source, edits)


# 0.9.0: CK3 1.21 da a dos modos de mapa nuevos teclas que el mod ya usaba; el modo de mapa cede mientras el receptor
# del mod puede recibirla (CLAUDE.md: ceder con enabled). Ctrl+Mayús+S acantona en la ventana del regimiento
# (station_probe, aac_sp_station) y Ctrl+Mayús+T abre la lección con un tutorial visible (lesson_sheet, aac_lc_open_key).
CEDED_SHORTCUTS = {
    'map_mode_settlement_size': "Not(Or(IsGameViewOpen('men_at_arms'), GetVariableSystem.HasValue('aac_rg_open', 'yes')))",
    'map_mode_trade_good_top_production': "Not(GetVariableSystem.HasValue('aac_lc_seen', 'yes'))",
}


def block_background(source: str, path: str) -> str:
    tree = parse(source)
    providers = [p for p in PROVIDERS if p.path == path]
    protected = {b.opening for p in providers for b in provider_blocks(tree, p, source)}
    edits: list[tuple[int, int, str]] = []
    for block in tree.descendants():
        inherited = any(p.key == 'using' and p.value == 'SubTabShortcut' for p in block.properties)
        if not inherited and not any(p.key == 'shortcut' for p in block.properties):
            continue
        ancestor: Block | None = block
        native_event = path == 'gui/shared/event_windows.gui'
        own = False
        while ancestor is not None:
            own |= (ancestor.get('name') or '').startswith('aac_event_')
            native_event |= ancestor.opening in protected
            ancestor = ancestor.parent
        if own:
            continue
        # Conservar Alt+E, vistas previas y selección nativa; no Escape que elige.
        shortcuts = [p.value for p in block.properties if p.key == 'shortcut']
        current_event = f"Or(Not({EVENT_FOCUS}), EqualTo_string({get('aac_event_fingerprint')}, {FINGERPRINT}))"
        preserve = native_event and (path == 'gui/shared/event_windows.gui' or all(s != 'close_window' for s in shortcuts))
        guard = current_event if preserve else BACKGROUND
        if path in (PAUSE_MENU, SETTINGS_WINDOW):
            # 0.6.1: el menú de pausa está delante del evento; sus teclas (Escape, 1, 2, 3, 0) no son de fondo.
            guard = f'Or(IsPauseMenuShown, {guard})'
        for shortcut in shortcuts:
            if shortcut.strip('"') in CEDED_SHORTCUTS:
                guard = f'And({guard}, {CEDED_SHORTCUTS[shortcut.strip(chr(34))]})'
        enabled = block.get('enabled')
        condition = guard if enabled is None else f'And({enabled[1:-1] if enabled.startswith("[") else chr(39) + "(bool)" + enabled + chr(39)}, {guard})'
        prop = next((p for p in block.properties if p.key == 'enabled'), None)
        if prop:
            edits.append((prop.start, prop.end, f'enabled = "[{condition}]"'))
        else:
            edits.append((block.closing, block.closing, f'\nenabled = "[{condition}]"\n'))
    return apply_edits(source, edits)


def struggle(source: str) -> str:
    root = parse(source).children[0]
    effects = join(["Localize('AAC_EVENT_STRUGGLE_START_EVENT_DESC')", "Localize('double_line_break')", "Localize('STRUGGLE_START_EVENT_PHASE_TITLE')",
                    "Localize('double_line_break')", 'Struggle.GetWarEffect(StrugglePhase.Self, Character.Self)',
                    "Localize('double_line_break')", 'Struggle.GetCultureEffect(StrugglePhase.Self, Character.Self)',
                    "Localize('double_line_break')", 'Struggle.GetFaithEffect(StrugglePhase.Self, Character.Self)',
                    "Localize('double_line_break')", 'Struggle.GetOtherEffect(StrugglePhase.Self, Character.Self)'])
    owned = f'And({EVENT_FOCUS}, EqualTo_string({get("aac_event_fingerprint")}, {FINGERPRINT}))'
    # Select_CString no cortocircuita. Despachar estados evita evaluar efectos de
    # una fase desde el widget de finalización, donde esa fase puede no existir.
    dispatch = f"Select_CString({owned}, Select_CString(EventWindowCustomWidgetStruggleInfo.IsStartEvent, 'aac_event_struggle_start', 'aac_event_struggle_end'), 'aac_event_struggle_noop')"
    context = '\n'.join(set_value(key, getter, 'on_start') for key, getter in (
        ('aac_struggle_name', 'Struggle.GetName'),
        ('aac_struggle_phase', 'StrugglePhase.GetName'),
        ('aac_struggle_involvement', 'GetPlayer.GetStruggleInvolvementType(Struggle.Self)')))
    widget = f'''widget = {{ name = aac_event_struggle_info size = {{ 1 1 }} alwaystransparent = yes
        {tick('aac_event_struggle', f'on_finish = "[PdxGuiWidget.TriggerAnimation({dispatch})]"')}
        state = {{ name = aac_event_struggle_start duration = 0.001
            {context}
            {set_value('aac_event_extra', effects, 'on_start')} }}
        state = {{ name = aac_event_struggle_end duration = 0.001
            {context}
            {set_value('aac_event_extra', "Localize('AAC_EVENT_STRUGGLE_END_EVENT_DESC')", 'on_start')} }}
        state = {{ name = aac_event_struggle_noop duration = 0.001 on_start = "[NOP]" }}
    }}'''
    return apply_edits(source, [(root.closing, root.closing, '\n' + widget)])


def observe_expansion(source: str) -> str:
    edits: list[tuple[int, int, str]] = []
    for block in parse(source).descendants():
        shortcuts = [p.value for p in block.properties if p.key == 'shortcut']
        if 'event_tooltips' in shortcuts:
            edits.append((block.closing, block.closing,
                '\n' + guarded_set('aac_event_sig', "''", EVENT_FOCUS, 'onclick') + '\n'))
    if len(edits) != 3:
        raise ValueError('Los tres receptores nativos de Alt+E cambiaron.')
    # SubTabShortcut es compartida con el HUD y cede en evento. Esta instancia
    # nativa de vista previa sobrescribe ese enabled con su propio contexto.
    preview = [b for b in parse(source).descendants()
               if re.search(r'\btype button_event_preview\s*=\s*button\s*$',
                            source[max(0, b.opening-150):b.opening])]
    if len(preview) != 1 or preview[0].get('enabled') is not None:
        raise ValueError('La vista previa nativa del evento cambió.')
    edits.append((preview[0].closing, preview[0].closing,
        f'''\nenabled = "[Or(Not({EVENT_FOCUS}), EqualTo_string({get('aac_event_fingerprint')}, {FINGERPRINT}))]"\n'''))
    return apply_edits(source, edits)



def generate_localization(game: Path, output: Path) -> None:
    """Reutiliza dos textos nativos; captura sus contextos antes de Localize."""
    replacements = {
        'GetPlayer.GetStruggleInvolvementType(Struggle.Self)': "GetVariableSystem.Get('aac_struggle_involvement')",
        'Struggle.GetName': "GetVariableSystem.Get('aac_struggle_name')",
        'StrugglePhase.GetName': "GetVariableSystem.Get('aac_struggle_phase')",
    }
    for relative in read_contract()['localization_outputs']:
        language = relative.split('/')[1]
        source = game / f'game/localization/{language}/struggles/struggles_l_{language}.yml'
        lines = [f'l_{language}:']
        for key in ('STRUGGLE_START_EVENT_DESC', 'STRUGGLE_END_EVENT_DESC'):
            matches = re.findall(r'^\s*' + key + r':(?:[0-9]+)?\s*(".*")\s*$', source.read_text(encoding='utf-8-sig'), re.MULTILINE)
            if len(matches) != 1:
                raise ValueError(f'Localización de contienda no única: {language}/{key}')
            value = matches[0]
            for expression, replacement in replacements.items():
                value = value.replace(expression, replacement)
            if 'Struggle.' in value or 'StrugglePhase.' in value:
                raise ValueError(f'Contexto de contienda no adaptado: {language}/{key}')
            lines.append(f' AAC_EVENT_{key}:0 {value}')
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('\n'.join(lines) + '\n', encoding='utf-8-sig')


def generate(game: Path, output: Path, session: str, enabled: bool,
             extra_overlays: tuple[str, ...] = ()) -> None:
    verify(game)
    generate_localization(game, output)
    # Solo estas GUI se acaban de generar en esta invocación de build_mod.
    overlays = {'gui/frontend_main.gui', 'gui/frontend_bookmarks.gui', 'gui/game_rules.gui',
                'gui/window_dlc_info.gui', 'gui/multiplayer_lobby.gui',
                'gui/multiplayer_types.gui', 'gui/hud.gui', *extra_overlays}
    for relative in read_contract()['outputs']:
        target = output / relative
        source = target.read_text(encoding='utf-8-sig') if relative in overlays else (game/'game'/relative).read_text(encoding='utf-8-sig')
        if enabled:
            parent = {
                'gui/window_activity.gui': ('activity_window', 'aac_activity_window_active'),
                'gui/window_activity_locale.gui': ('activity_locale_window', 'aac_locale_window_active'),
                'gui/window_royal_court.gui': ('royal_court_window', 'aac_court_window_active'),
            }.get(relative)
            if parent:
                source = observe_parent(source, *parent)
            for provider in PROVIDERS:
                if provider.path == relative:
                    source = adapt(source, provider, session)
            if relative == 'gui/hud.gui':
                source = campaign(source, session)
            if relative == 'gui/frontend_main.gui':
                source = frontend(source)
            if relative == 'gui/event_window_widgets/event_window_widget_struggle_info.gui':
                source = struggle(source)
            if relative in event_names.WIDGETS:
                source = event_names.adapt(source, relative, session)
            if relative == 'gui/shared/event_windows.gui':
                source = observe_expansion(source)
            source = block_background(source, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding='utf-8-sig')
