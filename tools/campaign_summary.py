"""Resumen de campaña (Alt+Z): valores de la barra superior y del reloj, uno por elemento.

El resumen es una capa del foco «campaign», no un foco propio: así no bloquea la
toma de foco de eventos, ficha o provincias, que solo parten de «campaign».
Alt+Z abre en el primer valor y vuelve a cerrar; Arriba/Abajo recorren los
valores visibles (en el borde se repite el actual), Alt+V repite, Mayús+V lee
el tooltip nativo del valor y Escape también cierra.

La barra superior vive en la raíz nativa ingame_topbar, cuyo contexto es
InGameTopbar (un tipo, no una función global: data_types). Los atajos y el
productor van ahí; el cierre automático va en meta_info, que late siempre.
El mensaje AACS1 queda en un buzón: solo el emisor único de la partida llama
a la consola.
"""
from __future__ import annotations

from dataclasses import dataclass

from gui_expr import ACTIVE, ALT_ONLY, PLAIN, SHIFT_ONLY, balance, chain, tenths, tick, whole
from gui_text import t
from gui_source import apply_edits, parse
from shortcut_diagnostics import get, join, set_value
from campaign_clock import SPEED

OUTBOX = 'aac_summary_outbox'
CAMPAIGN = "GetVariableSystem.HasValue('aac_campaign_focus', 'campaign')"
OPEN = "GetVariableSystem.HasValue('aac_summary_open', 'yes')"
LIVE = f'And({ACTIVE}, And({CAMPAIGN}, Not(IsPauseMenuShown)))'
TOGGLE = f'And({LIVE}, {ALT_ONLY})'
NAV = f'And({LIVE}, And({OPEN}, {PLAIN}))'
REPEAT = f'And({LIVE}, And({OPEN}, {ALT_ONLY}))'
DETAIL = f'And({LIVE}, And({OPEN}, {SHIFT_ONLY}))'
NO_DETAIL = t('no_info')
P = 'GetPlayer'
KINDS = ('open', 'move', 'detail', 'close')
VARIABLES = ('aac_summary_open', 'aac_summary_cursor', 'aac_summary_request', 'aac_summary_generation',
             'aac_summary_revision', 'aac_summary_alive', 'aac_summary_missing', OUTBOX,
             'aac_level_prestige', 'aac_level_piety')


def concept(key: str) -> str:
    """Nombre del juego para un recurso o su nivel (0.9.2): `game_concept_<clave>` en el idioma del juego."""
    return f"Localize('game_concept_{key}')"


def resource(label: str, value: str, monthly: str, level: tuple[str, str] | None = None) -> str:
    """«Oro: 378, +9,7 al mes»; `label` y el nombre del nivel son conceptos del juego (0.9.2)."""
    parts = [concept(label), "': '", whole(value), "', '", balance(monthly), t('per_month')]
    if level:
        parts += ["'. '", concept(level[0]), "': '", level[1]]
    return join(parts)


@dataclass(frozen=True)
class Entry:
    key: str
    text: str
    available: str = "'(bool)yes'"
    detail: str = NO_DETAIL       # Mayús+V: tooltip nativo de la casilla


def levels(item: str) -> str:
    """Parte de nivel del tooltip nativo widget_resource_value_tooltip (value_breakdown.gui).

    0.7.9: «Progreso a: Distinguido» solo nombra el nivel siguiente; la cifra es el tooltip de la barra de progreso
    (GetProgressTooltip, PRESTIGE_PROGRESS_TOOLTIP: «Progreso: X/Y para el siguiente nivel de fama»).
    """
    progress = f"Concatenate({item}.GetProgressTowardNextLevelLabel, Concatenate('. ', {item}.GetProgressTooltip))"
    return join([f"Select_CString({item}.HasNextLevel, Concatenate('. ', {progress}), '')",
                 f"Select_CString({item}.HasNonStandardLevel({P}), Concatenate('. ', {item}.GetMaxLevel({P})), '')"])


# 0.7.9: el progreso de fama y devoción solo existe en la barra superior (PlayerValueItem de InGameTopbar); F1 no tiene
# ese contexto. Mientras F1 está abierta, la barra lo deja en estas variables cada medio segundo y F1 las lee para ti.
LEVEL_RELAY = {'aac_level_prestige': 'InGameTopbar.GetPrestigeItem', 'aac_level_piety': 'InGameTopbar.GetPietyItem'}
F1_OPEN = "GetVariableSystem.HasValue('aac_cs_open', 'yes')"


def relay_widgets() -> str:
    statements = '\n'.join(set_value(variable, levels(item)) for variable, item in LEVEL_RELAY.items())
    return f'''widget = {{ name = aac_level_relay size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({ACTIVE}, {F1_OPEN})]"
        {tick('aac_level_relay', statements, '0.5')}
    }}'''


def value_tooltip(breakdown: str, item: str) -> str:
    return join([breakdown, levels(item)])


# Mismo orden que la pantalla: la barra superior de izquierda a derecha y después el reloj.
ARMY = 'GetPlayerArmyComposition'
DOMICILE = f'{P}.GetDomicile'
PAUSE = (f"Select_CString(IsPausedBySuccession, {t('paused_succ')}, "
         f"Select_CString(IsPausedByEvent, Concatenate({t('paused_event')}, GetPausedByEventReason), "
         f"Select_CString(IsManuallyPaused, {t('paused')}, {t('running')})))")
ENTRIES = (
    # Oro, tesoro y trueque usan en la barra un desglose de ingresos y gastos
    # (widget_gold_breakdown_tooltip); su texto equivalente es el tooltip de la ficha.
    Entry('gold', resource('gold', f'{P}.GetGold', 'InGameTopbar.GetGoldBalance'), detail=f'{P}.GetGoldTooltipWithBalance'),
    Entry('treasury', resource('treasury', f'{P}.GetTreasury', 'InGameTopbar.GetTreasuryBalance'), f'{P}.HasTreasury',
          f'{P}.GetTreasuryTooltipWithBalance'),
    Entry('barter', resource('barter_goods', f"{P}.GetCurrency('barter_goods')", 'InGameTopbar.GetBarterGoodsBalance'),
          f'{P}.HasBarterGoods', f'{P}.GetBarterGoodsTooltipWithBalance'),
    Entry('prestige', resource('prestige', f'{P}.GetPrestige', 'InGameTopbar.GetPrestigeItem.GetBalance',
                               ('prestige_level', 'InGameTopbar.GetPrestigeItem.GetCurrentLevelName')),
          detail=value_tooltip(f'{P}.GetPrestigeTooltipWithBalance', 'InGameTopbar.GetPrestigeItem')),
    Entry('piety', resource('piety', f'{P}.GetPiety', 'InGameTopbar.GetPietyItem.GetBalance',
                            ('piety_level', 'InGameTopbar.GetPietyItem.GetCurrentLevelName')),
          detail=value_tooltip(f'{P}.GetPietyTooltipWithBalance', 'InGameTopbar.GetPietyItem')),
    Entry('provisions', join([concept('provisions'), "': '", whole(f'{DOMICILE}.GetProvisions'), t('of'), f'{DOMICILE}.GetProvisionsMax',
                              f"Select_CString({DOMICILE}.IsProvisionsCritical, {t('level_critical')}, Select_CString({DOMICILE}.IsProvisionsLow, {t('level_low')}, ''))"]),
          f'IsLandlessAdventurer({P})', f'{DOMICILE}.GetProvisionsBreakdown'),
    Entry('influence', resource('influence', f'{P}.GetInfluence', 'InGameTopbar.GetInfluenceItem.GetBalance',
                                ('influence_level', 'InGameTopbar.GetInfluenceItem.GetCurrentLevelName')),
          f"{P}.GetGovernment.HasMechanic('administrative')",
          value_tooltip(f'{P}.GetInfluenceTooltipWithBalance', 'InGameTopbar.GetInfluenceItem')),
    Entry('renown', resource('dynasty_prestige', f'{P}.GetDynasty.GetPrestige', 'InGameTopbar.GetDynastyPrestigeItem.GetBalance',
                             ('dynasty_prestige_level', 'InGameTopbar.GetDynastyPrestigeItem.GetCurrentLevelName')),
          detail=value_tooltip(f'{P}.GetDynasty.GetPrestigeBreakdown', 'InGameTopbar.GetDynastyPrestigeItem')),
    Entry('herd', join([concept('herd'), "': '", whole(f'{DOMICILE}.GetHerd'),
                        f"Select_CString({DOMICILE}.IsAboveHerdLimit, {t('above_limit')}, '')"]),
          f'IsNomad({P})', f'{DOMICILE}.GetHerdBreakdown'),
    # Barra nativa: tropas actuales, máximo (barra de progreso) y calidad (icono de rombos).
    Entry('soldiers', join([concept('soldiers'), "': '", 'IntToString(InGameTopbar.GetCurrentTroopsCount)',
                            f"Select_CString(NotEqualTo_int32({ARMY}.GetMaxNumberOfSoldiers, '(int32)0'), Concatenate({t('of')}, IntToString({ARMY}.GetMaxNumberOfSoldiers)), '')",
                            t('army_quality'), f'{ARMY}.GetArmyQualityName',
                            t('quality_level'), f'IntToString({ARMY}.CalcQualityLevel)']),
          detail='InGameTopbar.GetMilitaryTooltip'),
    Entry('domain', join([concept('domain_limit'), "': '", f'IntToString({P}.GetDomainSize)', t('of'), f'IntToString({P}.GetDomainLimit)',
                          f"Select_CString(GreaterThan_int32({P}.GetDomainSize, {P}.GetDomainLimit), {t('exceeded')}, '')"]),
          f'Not(IsLandlessAdventurer({P}))', f'{P}.GetDomainLimitTooltip'),
    Entry('date', join([t('date'), 'GetCurrentDate.GetStringLong'])),
    Entry('speed', join([t('speed'), SPEED])),
    Entry('pause', PAUSE),
)
FIRST = ENTRIES[0].key
if ENTRIES[0].available != "'(bool)yes'":
    raise ValueError('El primer valor del resumen debe estar siempre disponible.')


def cursor_is(key: str) -> str:
    return f"GetVariableSystem.HasValue('aac_summary_cursor', '{key}')"


def moved(direction: str) -> str:
    """Valor visible vecino; en el borde se queda y se repite."""
    options = []
    for index, entry in enumerate(ENTRIES):
        others = ENTRIES[index + 1:] if direction == 'down' else tuple(reversed(ENTRIES[:index]))
        options.append((cursor_is(entry.key), chain([(e.available, f"'{e.key}'") for e in others], f"'{entry.key}'")))
    return chain(options, f"'{FIRST}'")


def wire(session: str, body: str) -> str:
    request = get('aac_summary_request')
    return join([f"'help help AACS1|{session}|'", get('aac_summary_generation'), "'|'",
                 get('aac_summary_revision'), "'|'", request, "'|'", get('aac_summary_cursor'),
                 "'|AAC_TEXT|'", body, "'|AAC_END|'"])


def _stamp() -> str:
    gen, rev = get('aac_summary_generation'), get('aac_summary_revision')
    rollover = "GetVariableSystem.HasValue('aac_summary_revision', '" + 'r' * 1024 + "')"
    return '\n'.join((
        set_value('aac_summary_generation', f"Select_CString(EqualTo_string({gen}, ''), 'g', Select_CString({rollover}, Concatenate({gen}, 'g'), {gen}))"),
        set_value('aac_summary_revision', f"Select_CString({rollover}, 'r', Concatenate({rev}, 'r'))")))


def button(name: str, shortcut: str, enabled: str, statements: list[tuple[str, str]]) -> str:
    actions = '\n'.join(set_value(variable, value, 'onclick') for variable, value in statements)
    return f'''button = {{ name = {name} size = {{ 1 1 }} alpha = 0
            shortcut = {shortcut} enabled = "[{enabled}]"
            {actions}
        }}'''


def topbar_widgets(session: str) -> str:
    request = get('aac_summary_request')
    # Alt+Z decide con el estado previo: abrir en el primer valor o cerrar.
    toggle = [('aac_summary_request', f"Select_CString({OPEN}, 'close', 'open')"),
              ('aac_summary_cursor', f"Select_CString({OPEN}, {get('aac_summary_cursor')}, '{FIRST}')"),
              ('aac_summary_open', "Select_CString(GetVariableSystem.HasValue('aac_summary_request', 'open'), 'yes', '')")]
    def producer(name: str, condition: str, body: str) -> str:
        # Un productor por valor: Select_CString evalúa todas sus ramas y así solo se
        # evalúa el valor enfocado (GetDomicile no existe fuera de nómadas y aventureros).
        publish = '\n'.join((_stamp(), set_value(OUTBOX, wire(session, body)), set_value('aac_summary_request', "''")))
        return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
            visible = "[And({ACTIVE}, {condition})]"
            state = {{ name = _show duration = 0.01
                {publish}
            }}
        }}'''
    showing = f"Or(EqualTo_string({request}, 'open'), EqualTo_string({request}, 'move'))"
    detail = f"EqualTo_string({request}, 'detail')"
    producers = ''.join(producer(f'aac_summary_publish_{e.key}', f'And({showing}, {cursor_is(e.key)})', e.text)
                        for e in ENTRIES)
    # El tooltip se evalúa solo al pedirlo: algunos desgloses son largos.
    producers += ''.join(producer(f'aac_summary_publish_detail_{e.key}', f'And({detail}, {cursor_is(e.key)})',
                                  f"Select_CString(EqualTo_string({e.detail}, ''), {NO_DETAIL}, {e.detail})")
                         for e in ENTRIES)
    producers += producer('aac_summary_publish_close', f"EqualTo_string({request}, 'close')", "''")
    return f'''widget = {{ name = aac_campaign_summary size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        state = {{ name = aac_summary_wait trigger_on_create = yes duration = 0.05 next = aac_summary_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = aac_summary_step on_finish = "[NOP]" }}
        state = {{ name = aac_summary_step duration = 0.01 next = aac_summary_wait {set_value('aac_summary_alive', "'yes'")} }}
        {button('aac_summary_toggle', '_alt_z', TOGGLE, toggle)}
        {button('aac_summary_up', '_up', NAV, [('aac_summary_cursor', moved('up')), ('aac_summary_request', "'move'")])}
        {button('aac_summary_down', '_down', NAV, [('aac_summary_cursor', moved('down')), ('aac_summary_request', "'move'")])}
        {button('aac_summary_repeat', '_alt_v', REPEAT, [('aac_summary_request', "'move'")])}
        {button('aac_summary_detail', '_shift_v', DETAIL, [('aac_summary_request', "'detail'")])}
        {button('aac_summary_close', 'close_window', NAV, [('aac_summary_request', "'close'"), ('aac_summary_open', "''")])}
        {producers}
    }}
    {relay_widgets()}'''


def meta_widgets() -> str:
    """Cierre silencioso cuando otro foco toma el teclado, el menú de pausa o la barra se oculta.

    La barra late cada ~0,06 s; dos comprobaciones seguidas sin latido la dan por oculta.
    """
    alive = "GetVariableSystem.HasValue('aac_summary_alive', 'yes')"
    stalled = f"And(Not({alive}), GetVariableSystem.HasValue('aac_summary_missing', 'yes'))"
    close = f'And({OPEN}, Or(Not({CAMPAIGN}), Or(IsPauseMenuShown, {stalled})))'
    statements = '\n'.join((
        set_value('aac_summary_open', f"Select_CString({close}, '', {get('aac_summary_open')})"),
        set_value('aac_summary_missing', f"Select_CString({alive}, '', 'yes')"),
        set_value('aac_summary_alive', "''")))
    return f'''widget = {{ name = aac_campaign_summary_watch size = {{ 1 1 }} alwaystransparent = yes
        visible = "[{ACTIVE}]"
        state = {{ name = aac_summary_watch_wait trigger_on_create = yes duration = 0.15 next = aac_summary_watch_step on_finish = "[NOP]" }}
        state = {{ name = _show duration = 0.01 next = aac_summary_watch_step on_finish = "[NOP]" }}
        state = {{ name = aac_summary_watch_step duration = 0.01 next = aac_summary_watch_wait {statements} }}
    }}'''


def adapt_hud(source: str, session: str) -> str:
    tree = parse(source)
    roots = {b.get('name'): b for b in tree.children if b.get('name') in ('meta_info', 'ingame_topbar')}
    if set(roots) != {'meta_info', 'ingame_topbar'}:
        raise ValueError('Raíces nativas meta_info/ingame_topbar no reconocidas.')
    for getter in ('InGameTopbar.GetGoldBalance', 'InGameTopbar.GetCurrentTroopsCount', 'InGameTopbar.GetPrestigeItem',
                   'Character.GetDomainLimit', 'GetPlayerArmyComposition'):
        if getter not in source:
            raise ValueError(f'Barra superior nativa no reconocida: falta {getter}.')
    for shortcut in ('_alt_z', '_up', '_down', '_alt_v', '_shift_v'):
        if any(p.key == 'shortcut' and p.value.strip('"') == shortcut for b in tree.descendants() for p in b.properties):
            raise ValueError(f'El HUD nativo ya usa el atajo {shortcut}.')
    return apply_edits(source, [(roots['ingame_topbar'].closing, roots['ingame_topbar'].closing, '\n' + topbar_widgets(session)),
                                (roots['meta_info'].closing, roots['meta_info'].closing, '\n' + meta_widgets())])


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACS1', root='ingame_topbar', focus='campaign', moves_focus=False,
                entries=[e.key for e in ENTRIES],
                # 0.9.2: nombres de teclas en inglés, como KEYS.md.
                shortcuts={'toggle': 'Alt+Z', 'items': 'Up/Down', 'repeat': 'Alt+V', 'detail': 'Shift+V',
                           'close': 'Alt+Z or Escape'},
                script_effects=False, human_validation=False)
