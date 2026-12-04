"""Mi señorío (F2, my_realm_window) navegable con el motor común de hojas.

0.6.15: pestañas Sucesión y Súbditos (tools/realm_succession.py, tools/realm_subjects.py,
docs/sucesion-subditos-mi-senorio-0.6.15.md). 0.6.14: pestaña Leyes (tools/realm_laws.py, docs/leyes-mi-senorio-0.6.14.md).
Las cuatro pestañas de F2 tienen lectura.

Sonda 0.3.0: Resumen (cabecera nativa), Dominio como lista anidada (ducado,
condado, posesiones y posesiones vacías) e Ingresos (pie nativo, solo en
Dominio y Súbditos con señorío). (histórico, 0.3.0) Súbditos, Leyes y Sucesión anunciaban que su
lectura llegará más adelante.

El foco «realm» se toma desde el HUD con IsGameViewOpen('my_realm'), la misma
condición del botón F2 nativo (hud.gui), sin depender de ningún _show de la
ventana. La pestaña visible la decide la variable nativa «bookmark» (sin ella,
Dominio), igual que el cuerpo de la ventana. AACR1 usa el analizador de AACF1.

Dominio: el cursor es una ruta «domain_tree/d/c/…». Solo el ducado y el
condado enfocados (aac_mr_d, aac_mr_c) muestran sus filas, así cada fila
conoce a sus padres sin leerlos. Los cruces de frontera que necesitan datos de
otro ducado o condado dejan una marca («/last», «/next») que resuelve en el
siguiente pulso el widget que sí los tiene.

0.6.11 (docs/mi-senorio-0.6.11.md): Intro hace lo que el clic nativo (escudos del título, ducado y condado, balanza
de la diarquía, domicilio, contratos del pie) y Mayús+V lee los tooltips de la ventana (ley del señorío, gobierno,
escudos, oro, levas y obra de cada posesión, límite de dominio). Desarrollo y control son filas propias cuyo
desglose se despliega con Intro, como en la vista de condado; también el de cada recurso del pie. Ingresos es una
sola categoría para Dominio y Súbditos.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
from gui_expr import ONE, ZERO, decimal, has_items, minus, more, plus, size, whole
from gui_source import apply_edits, parse
from breakdown_parts import TEXT as BREAKDOWN_TEXT, Breakdowns
import realm_laws
import realm_subjects
import realm_succession
from sheet_engine import (INDEX, PLAIN, Act, Category, Custom, Rows, Scalar, Sheet, Tab, num, resolver,
                          sheet_options, window_output)
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('realm')
OUTBOX = SPEC.outbox
SOURCE = 'game/gui/window_my_realm.gui'
P = 'MyRealmWindow.GetCharacter'
NOTICES = ('', 'open', 'category', 'tab', 'nativekey')
ADVENTURER = 'IsLandlessAdventurer(GetPlayer)'
NOMAD = f'IsNomad({P})'
BOOKMARK = "GetVariableSystem.HasValue('bookmark', '{}')"
DOMAIN_TAB = "Or(GetVariableSystem.HasValue('bookmark', 'domain'), Not(GetVariableSystem.Exists('bookmark')))"
TABS = (Tab('domain', DOMAIN_TAB, "Localize('MY_REALM_WINDOW_HEADER')"),
        Tab('subjects', BOOKMARK.format('subjects'), "Localize('MY_REALM_WINDOW_BODY_TITLE_SUBJECTS')"),
        Tab('laws', BOOKMARK.format('laws'), "Localize('MY_REALM_WINDOW_BODY_TITLE_LAWS')"),
        Tab('succession', BOOKMARK.format('succession'), "Localize('MY_REALM_WINDOW_BODY_TITLE_SUCCESSION')"))


# --- Resumen: cabecera nativa (widget_my_realm_header) ---
LIEGE_LABEL = f"Select_CString({P}.HasSuzerain, 'Soberano', 'Señor feudal')"
DIARCHY = (f"Select_CString({P}.GetDiarchy.IsValid, Concatenate('Compartiendo poder en ', Concatenate({P}.Custom('GetDiarchyArticle'), "
           f"Concatenate(' ', {P}.GetDiarchyTypeName))), 'No compartiendo poder')")
# 0.6.11: el escudo grande abre la vista del título (hoja «title», 0.6.7) y su tooltip es el del título.
OPEN_PRIMARY = Act(f'DefaultOnCoatOfArmsClick({P}.GetPrimaryTitle.GetID)', reread=False)
# Icono de autoridad: la ley del señorío con general_law_tooltip (nombre, subnombre y efectos).
LAW = f"{P}.GetActiveLawInGroupWithFlag('realm_law')"
LAW_DETAIL = join([f'{LAW}.GetNameNoTooltip', f"Select_CString({LAW}.HasSubName, Concatenate('. ', {LAW}.GetSubName), '')",
                   "'. '", f'{LAW}.GetEffectDescription'])
# «Feudal» va subrayado (concepto del gobierno) y el tamaño lleva REALM_WINDOW_SIZE_TT (con contexto: rearmado).
RANK_DETAIL = join([f'{P}.GetGovernment.GetName', "': '", f'{P}.GetGovernment.GetDescription', "'. Tamaño del señorío: '",
                    num(f'{P}.RealmSize'), "' condados. Condados en tu dominio: '", num(f'{P}.NumberOfDirectlyHeldCounties'),
                    "'. Condados en señoríos vasallos: '",
                    num(f'Subtract_int32({P}.RealmSize, {P}.NumberOfDirectlyHeldCounties)')])
# La balanza abre la ventana de diarquía, que tiene hoja desde 0.6.16 (diarchy_sheet) y se anuncia sola.
OPEN_DIARCHY = Act(f"ToggleGameViewData('diarchy', {P}.GetID)", reread=False)
DIARCHY_ON = f'{P}.GetDiarchy.IsValid'
SUMMARY = Category('summary', "'Resumen'", (
    Scalar('title', f'{P}.GetPrimaryTitle.GetNameNoTooltip', detail=f'{P}.GetPrimaryTitle.GetCOADefaultTooltip',
           action=OPEN_PRIMARY),
    Scalar('realm_law', join(["'Ley del señorío: '", f'{LAW}.GetNameNoTooltip']), f'And(Not({ADVENTURER}), {LAW}.IsValid)',
           LAW_DETAIL, lazy=True),
    # MY_REALM_WINDOW_TYPE y REALM_WINDOW_SIZE usan Character: se arman con sus getters.
    Scalar('rank', join([f'{P}.GetPrimaryTitle.GetRankConcept', "' '", f'{P}.GetGovernment.GetName',
                         "'. Tamaño del señorío: '", num(f'{P}.RealmSize')]), f'Not({ADVENTURER})', RANK_DETAIL),
    Scalar('adventurer', join(["Localize('you_are_an_adventurer_tt')", "'. Ubicación actual: '",
                               f'{P}.GetDomicile.GetLocation.GetBaronyNameExplicitly']), ADVENTURER),
    Scalar('overlord', join([LIEGE_LABEL, "': '", f'{P}.GetOverlord.GetShortUIName']), f'{P}.HasOverlord',
           f'{P}.GetOverlord.GetRelationToStringExtended(GetPlayer)', person=f'{P}.GetOverlord'),
    Scalar('diarchy', DIARCHY, f'And(Not({ADVENTURER}), Not({DIARCHY_ON}))',
           "'Diarquía: no compartes el poder. Intro abre la ventana de la diarquía.'", action=OPEN_DIARCHY),
    Scalar('diarchy_on', DIARCHY, f'And(Not({ADVENTURER}), {DIARCHY_ON})',
           join([f'{P}.GetDiarchyTypeName', "'. Nivel de la balanza de poder: '", num(f'{P}.GetDiarchy.GetPowerLevel'),
                 "'. Intro abre la ventana de la diarquía.'"]), action=OPEN_DIARCHY, lazy=True),
))


# --- Dominio: lista anidada ---
TREE = 'domain_tree'
# 0.9.0: CK3 1.21 agrupa el dominio por mercados (TradeMarketGroup) en vez de por ducados; cada mercado pliega y despliega
# sus condados. Los nombres DUCHIES/DUCHY se conservan para el primer nivel del árbol.
DUCHIES = 'MyRealmWindow.GetTradeMarketDomainItems'
COUNTIES = 'TradeMarketGroup.GetCounties'
MARKET_EXPANDED = 'TradeMarketGroup.IsExpanded'
HOLDINGS = 'CountyGroup.GetHoldings'
VACANT = 'CountyGroup.GetEmptyHoldings'
HOLDING = 'HoldingItem.GetHolding'
EXPANDED = 'CountyGroup.IsExpanded'
SUBVALUES = 'ValueBreakdown.GetSubValues'


def holding_text() -> str:
    """MY_REALM_WINDOW_HOLDING_NAME, _TAX, _BARTER_GOODS, _LEVY, estado y construcción."""
    return join([
        'HoldingItem.GetBarony.GetNameNoTierNoTooltip', "', '", f'{HOLDING}.GetType.GetName',
        "Select_CString(HoldingItem.IsRealmCapital, ', capital', '')",
        # 0.9.0: CK3 1.21 añade el tamaño del asentamiento (MY_REALM_WINDOW_HOLDING_PROVINCE_SIZE) antes del oro.
        "'. Tamaño '", num(f'{HOLDING}.GetProvince.GetProvinceSizeLevel'),
        "'. Oro '", decimal(f'{HOLDING}.GetIncome'),
        f"Select_CString({HOLDING}.GetHolder.HasBarterGoods, Concatenate(', trueque ', {decimal(f'{HOLDING}.GetBarterGoodsIncome')}), '')",
        "', levas '", num(f'{HOLDING}.GetMaxLevySize'),
        f"Select_CString({HOLDING}.IsHoldingConstructionInProgress, Concatenate('. ', HoldingItem.GetStatusText), '')",
        f"Select_CString({HOLDING}.CanConstructAnyDistrict(GetPlayer), '. Se puede construir edificio', '')"])


def vacant_text() -> str:
    return join([
        'HoldingItem.GetBarony.GetNameNoTierNoTooltip',
        f"Select_CString({HOLDING}.IsHoldingConstructionInProgress, Concatenate('. ', HoldingItem.GetStatusText), '')",
        f"Select_CString({HOLDING}.CanConstructAnyDistrict(GetPlayer), '. Se puede construir nueva posesión', '')"])


COUNTY = 'CountyGroup.GetCapitalProvince.GetCounty'
COUNTY_TITLE = 'CountyGroup.GetCounty'
MARKET = 'TradeMarketGroup.GetTradeMarket'
# button_trade_market_group_header y MY_REALM_WINDOW_MARKET_COUNTIES («Condados con mercado», con su flecha de plegar).
DUCHY_TEXT = join(["'Mercado '", f'{MARKET}.GetNameNoTooltip', "'. Condados con mercado: '", num(size(COUNTIES)),
                   f"Select_CString({MARKET_EXPANDED}, ', desplegados. Intro: plegar', ', plegados. Intro: desplegar')"])
DUCHY_DETAIL = join(["'Mercado '", f'{MARKET}.GetNameNoTooltip', "', en '", f'{MARKET}.GetLocationTitle.GetNameNoTooltip'])
# Intro pliega o despliega, como la flecha nativa (TradeMarketGroup.ToggleExpanded); la fila se relee con el nuevo estado.
OPEN_DUCHY = Act('TradeMarketGroup.ToggleExpanded')
OPEN_COUNTY = Act(f'DefaultOnCoatOfArmsClick({COUNTY_TITLE}.GetID)', reread=False)
# 0.9.0 (CK3 1.21): el desarrollo pasa a ser la prosperidad, y la ventana añade la opinión popular. Prosperidad, control y
# opinión popular son filas propias, en el orden de la ventana (MY_REALM_WINDOW_PROSPERITY, _CONTROL, _POPULAR_OPINION),
# con su tooltip en Mayús+V; Intro despliega su desglose (CountyGroup.AccessBreakdowns), como en la vista de condado.
STATS = ('dv', 'ct', 'op')
BREAKDOWNS = {'dv': f'CountyGroup.AccessBreakdowns.AccessProsperityChange({COUNTY}.Self)',
              'ct': f'CountyGroup.AccessBreakdowns.AccessControl({COUNTY}.Self)',
              'op': f'CountyGroup.AccessBreakdowns.AccessOpinion({COUNTY}.Self)'}
GOVERNMENT = f'{COUNTY}.GetCount.GetGovernment'
ROW_TEXT = {'dv': join(["'Prosperidad: '", num(f'{COUNTY}.GetProsperityLevel')]),
            'ct': 'CountyGroup.GetCountyControlColored',
            'op': join(["'Opinión popular: '", num(f'{COUNTY}.GetCurrentOpinion')])}
ROW_DETAIL = {
    # county_prosperity_tooltip_container: valor, motivo si el gobierno la ignora y progreso.
    'dv': join(["'Prosperidad actual: '", num(f'{COUNTY}.GetProsperityLevel'), "'/100. '",
                f"Select_CString({GOVERNMENT}.IsAffectedByProsperity, '', "
                f"Concatenate(Concatenate('Se ignora la prosperidad (salvo sus efectos sobre el límite de suministros y la "
                f"prosperidad del mercado) porque el propietario del condado tiene un gobierno ', {GOVERNMENT}.GetName), '. '))",
                f'{COUNTY}.GetProsperityProgressOutOfMax']),
    'ct': join(["'Control del condado: '", f'{COUNTY}.GetControlLevelOutOfMax']),
    # POPULAR_OPINION_MAP_MODE_TOOLTIP: nivel, valor, base y cambio mensual.
    'op': join(["'Opinión popular: '", f'GetPopularOpinionLevelNameNoTooltip({COUNTY}.GetOpinionLevel)', "' ('",
                num(f'{COUNTY}.GetCurrentOpinion'), "'). Base: '",
                f'GetPopularOpinionLevelNameNoTooltip({COUNTY}.GetBaseOpinionLevel)', "' ('", num(f'{COUNTY}.GetBaseOpinion'),
                "'). Cambio mensual: '", decimal(f'{COUNTY}.GetMonthlyOpinionChange')])}
# Al plegar o desplegar con Intro solo se anuncia el nuevo estado (petición del jugador).
TOGGLED = "GetVariableSystem.HasValue('aac_mr_toggled', 'yes')"
VACANT_SUMMARY = (f"Select_CString({TOGGLED}, Select_CString({EXPANDED}, 'Desplegadas', 'Plegadas'), "
                  f"{join([chr(39) + 'Posesiones vacías: ' + chr(39), num(size(VACANT)), f'Select_CString({EXPANDED}, {chr(39)}, desplegadas{chr(39)}, {chr(39)}, plegadas{chr(39)})'])})")
# Mayús+V sobre una posesión: los tooltips de la tarjeta en su orden (holding_tooltip: GetTooltip y terreno; capital;
# oro, trueque y levas; obra en curso, MY_REALM_WINDOW_BUILDING_CONSTRUCTION_TT rearmado).
HOLDING_DETAIL = join([
    f'{HOLDING}.GetTooltip', "'. Terreno: '", f'{HOLDING}.GetProvince.GetTerrain.GetNameNoTooltip',
    "Select_CString(HoldingItem.IsRealmCapital, Concatenate('. ', Localize('REALM_CAPITAL_TOOLTIP')), '')",
    # 0.9.0: CK3 1.21 cambió el tooltip del oro por un desglose (HoldingItem.GetTaxBreakdown) sin texto propio.
    f"Select_CString({HOLDING}.GetHolder.HasBarterGoods, Concatenate('. ', {HOLDING}.GetBarterGoodsIncomeTooltip), '')",
    "'. '", f'{HOLDING}.GetLeviesTooltip'])
BUILDING = 'HoldingItem.GetConstructionBuilding'
CONSTRUCTION_DETAIL = join(["'. Construyendo '", f'{BUILDING}.GetNameNoTooltip', "'. '", f'{BUILDING}.GetEffectDescription(GetPlayer)',
                            "'. '", f'{HOLDING}.GetConstructionTimeLeft', "'. '", f'{BUILDING}.GetDescription'])
# Mayús+V sobre una posesión vacía: tooltip nativo de la posesión (holding_tooltip) y terreno.
VACANT_DETAIL = join([f'{HOLDING}.GetTooltip', "'. Terreno: '", f'{HOLDING}.GetProvince.GetTerrain.GetNameNoTooltip'])


def lit(text: str) -> str:
    return "'" + text + "'"


class DomainTree(Custom):
    """Ducado, condado, desarrollo y control (con sus desgloses), posesiones y vacías.

    Cursor: «domain_tree/d», «…/d/c», «…/d/c/dv» y «…/d/c/ct» (desarrollo y control), «…/d/c/dv/i» y «…/d/c/dv/i/j»
    (desglose desplegado: aac_mr_bd guarda la fila desplegada, aac_mr_bi el elemento cuyos hijos se recorren y
    aac_mr_bn su número), «…/d/c/h/i», «…/d/c/v» y «…/d/c/e/i». Las filas del condado enfocado (aac_mr_c) cuelgan
    de su widget, así cada una conoce a sus padres sin leerlos.
    """
    key = TREE

    def present(self, sheet: Sheet) -> str:
        return has_items(DUCHIES)

    def first_entry(self, sheet: Sheet) -> str:
        return f"'{TREE}/0'"

    def last_entry(self, sheet: Sheet) -> str:
        return f"'{TREE}/last'"

    def widgets(self, s: Sheet, session: str) -> str:
        live = s.live
        d, c, origin = s.g('d'), s.g('c'), s.v('from')
        bd, bi, bn = s.g('bd'), s.g('bi'), s.g('bn')
        nav = lambda focused: f'And({focused}, {PLAIN})'
        quiet = s.quiet()

        def path(*parts: str) -> str:
            return join([f"'{TREE}/'", *parts])

        def mark(name: str, marker: str, changes: list[tuple[str, str]]) -> str:
            return resolver(s, name, marker, changes)

        # Mercado (contexto TradeMarketGroup; INDEX es el mercado).
        duchy = path(f'IntToString({INDEX})')
        focused = f'And({live}, {s.cursor_is(duchy)})'
        shown = f'And({MARKET_EXPANDED}, {has_items(COUNTIES)})'
        down = (f"Select_CString({shown}, Concatenate({duchy}, '/0'), "
                f"Select_CString({more(DUCHIES)}, {path(plus(INDEX))}, {s.after(self, duchy)}))")
        up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {path(minus(INDEX), lit('/last'))}, {s.before(self, duchy)})"
        last_county = f'Subtract_int32({size(COUNTIES)}, {ONE})'
        duchy_widgets = (
            s.button(f'{s.p}tree_duchy_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_duchy_down', '_down', nav(focused),
                     [(s.v('d'), f'IntToString({INDEX})'), (s.v('c'), "'0'"), (s.v('cursor'), down), *quiet]) +
            s.act_buttons(f'{s.p}tree_duchy_open', focused, (OPEN_DUCHY,)) +
            s.publisher(session, f'{s.p}tree_duchy_publish', focused, 'row', DUCHY_TEXT, DUCHY_DETAIL,
                        INDEX, size(DUCHIES)) +
            mark(f'{s.p}tree_duchy_last', f"Concatenate({duchy}, '/last')", [
                (s.v('d'), f'IntToString({INDEX})'),
                (s.v('c'), f"Select_CString({shown}, IntToString({last_county}), {c})"),
                (s.v('cursor'), f"Select_CString({shown}, {join([duchy, lit('/'), f'IntToString({last_county})', lit('/last')])}, {duchy})")]) +
            mark(f'{s.p}tree_duchy_next', f"Concatenate({duchy}, '/next')", [
                (s.v('cursor'), f"Select_CString({more(DUCHIES)}, {path(plus(INDEX))}, {s.after(self, get(origin))})")]))

        # Expresiones del condado enfocado: valen en su widget y en todos sus hijos (base usa aac_mr_d y aac_mr_c).
        base = path(d, lit('/'), c)

        def row(k: str, at: str = base) -> str:
            return f"Concatenate({at}, '/{k}')"

        def opened(k: str, at: str = base) -> str:
            return f'And(EqualTo_string({bd}, {row(k, at)}), {has_items(BREAKDOWNS[k] + ".GetSubValues")})'

        def last_of(k: str, at: str = base) -> str:
            """Última fila visible de prosperidad, control u opinión: la fila o el final de su desglose."""
            n = minus(size(BREAKDOWNS[k] + '.GetSubValues'))
            return f"Select_CString({opened(k, at)}, {join([row(k, at), lit('/'), n, lit('/last')])}, {row(k, at)})"

        after_ct = (f"Select_CString({has_items(HOLDINGS)}, Concatenate({base}, '/h/0'), "
                    f"Select_CString({has_items(VACANT)}, Concatenate({base}, '/v'), Concatenate({base}, '/next')))")
        after = {'dv': row('ct'), 'ct': row('op'), 'op': after_ct}

        # Condado (contexto CountyGroup; INDEX es el condado; aac_mr_d es su ducado).
        county = path(d, lit('/'), f'IntToString({INDEX})')
        focused = f'And({live}, {s.cursor_is(county)})'
        up = (f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {path(d, lit('/'), minus(INDEX), lit('/last'))}, "
              f"{path(d)})")
        last_row = (f"Select_CString(And({EXPANDED}, {has_items(VACANT)}), {join([county, lit('/e/'), minus(size(VACANT))])}, "
                    f"Select_CString({has_items(VACANT)}, Concatenate({county}, '/v'), "
                    f"Select_CString({has_items(HOLDINGS)}, {join([county, lit('/h/'), minus(size(HOLDINGS))])}, {last_of('op', county)})))")
        here = (s.v('c'), f'IntToString({INDEX})')
        after_county = f"Select_CString({more(COUNTIES)}, {path(d, lit('/'), plus(INDEX))}, {path(d, lit('/next'))})"
        county_widgets = (
            s.button(f'{s.p}tree_county_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_county_down', '_down', nav(focused), [(origin, county), here, (s.v('cursor'), row('dv', county)), *quiet]) +
            s.act_buttons(f'{s.p}tree_county_open', focused, (OPEN_COUNTY,)) +
            s.publisher(session, f'{s.p}tree_county_publish', focused, 'row', f'{COUNTY_TITLE}.GetNameNoTooltip',
                        f'{COUNTY_TITLE}.GetCOADefaultTooltip', INDEX, size(COUNTIES)) +
            mark(f'{s.p}tree_county_last', f"Concatenate({county}, '/last')", [here, (s.v('cursor'), last_row)]) +
            mark(f'{s.p}tree_county_next', f"Concatenate({county}, '/next')", [(s.v('cursor'), after_county)]))

        # Prosperidad, control y opinión popular del condado enfocado, con su desglose (dos niveles de ValueBreakdown).
        stats = ''
        for i, k in enumerate(STATS):
            source = BREAKDOWNS[k] + '.GetSubValues'
            focused = f'And({live}, {s.cursor_is(row(k))})'
            expanded = f'EqualTo_string({bd}, {row(k)})'
            down = f"Select_CString({opened(k)}, Concatenate({row(k)}, '/0'), {after[k]})"
            up = base if i == 0 else last_of(STATS[i - 1])
            toggle = Act(f"GetVariableSystem.Set('{s.v('bd')}', Select_CString({expanded}, '', {row(k)}))", reread=False,
                         said=f"Select_CString({expanded}, 'Desglose plegado', 'Desglose desplegado')")
            hint = f"Select_CString({expanded}, '. Intro: plegar el desglose', '. Intro: desplegar el desglose')"
            stats += (
                s.button(f'{s.p}tree_{k}_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
                s.button(f'{s.p}tree_{k}_down', '_down', nav(focused), [(origin, row(k)), (s.v('cursor'), down), *quiet]) +
                s.act_buttons(f'{s.p}tree_{k}_open', focused, (toggle,)) +
                s.publisher(session, f'{s.p}tree_{k}_publish', focused, 'scalar', join([ROW_TEXT[k], hint]), ROW_DETAIL[k]))
            # Elemento i del desglose (contexto ValueBreakdown; INDEX es i).
            entry = join([row(k), lit('/'), f'IntToString({INDEX})'])
            focused = f'And({live}, {s.cursor_is(entry)})'
            onward = f"Select_CString({more(source)}, {join([row(k), lit('/'), plus(INDEX)])}, {after[k]})"
            down = f"Select_CString({has_items(SUBVALUES)}, Concatenate({entry}, '/0'), {onward})"
            up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {join([row(k), lit('/'), minus(INDEX), lit('/last')])}, {row(k)})"
            enter = [(s.v('bi'), f'IntToString({INDEX})'), (s.v('bn'), f'IntToString({size(SUBVALUES)})')]
            items = (
                s.button(f'{s.p}tree_{k}_item_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
                s.button(f'{s.p}tree_{k}_item_down', '_down', nav(focused), [*enter, (origin, entry), (s.v('cursor'), down), *quiet]) +
                s.publisher(session, f'{s.p}tree_{k}_item_publish', focused, 'scalar', BREAKDOWN_TEXT, "''") +
                mark(f'{s.p}tree_{k}_item_last', f"Concatenate({entry}, '/last')", [
                    *enter, (s.v('cursor'), f"Select_CString({has_items(SUBVALUES)}, {join([entry, lit('/'), minus(size(SUBVALUES))])}, {entry})")]) +
                mark(f'{s.p}tree_{k}_item_next', f"Concatenate({entry}, '/next')", [(s.v('cursor'), onward)]))
            # Hijo j del elemento aac_mr_bi (contexto ValueBreakdown del hijo; aac_mr_bn es el número de hermanos).
            parent = join([row(k), lit('/'), bi])
            child = join([parent, lit('/'), f'IntToString({INDEX})'])
            focused = f'And({live}, {s.cursor_is(child)})'
            down = f"Select_CString(EqualTo_string({plus(INDEX)}, {bn}), Concatenate({parent}, '/next'), {join([parent, lit('/'), plus(INDEX)])})"
            up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {join([parent, lit('/'), minus(INDEX)])}, {parent})"
            children = (
                s.button(f'{s.p}tree_{k}_child_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
                s.button(f'{s.p}tree_{k}_child_down', '_down', nav(focused), [(origin, child), (s.v('cursor'), down), *quiet]) +
                s.publisher(session, f'{s.p}tree_{k}_child_publish', focused, 'scalar', BREAKDOWN_TEXT, "''"))
            stats += f'''widget = {{ name = {s.p}tree_{k}_breakdown size = {{ 1 1 }} alwaystransparent = yes
                visible = "[{expanded}]"
                datamodel = "[{source}]"
                item = {{ widget = {{ name = {s.p}tree_{k}_item size = {{ 1 1 }} alwaystransparent = yes
                    {items}
                    widget = {{ name = {s.p}tree_{k}_children size = {{ 1 1 }} alwaystransparent = yes
                        visible = "[EqualTo_string({bi}, IntToString({INDEX}))]"
                        datamodel = "[{SUBVALUES}]"
                        item = {{ widget = {{ name = {s.p}tree_{k}_child size = {{ 1 1 }} alwaystransparent = yes
                            {children}
                        }} }}
                    }}
                }} }}
            }}'''

        # Posesiones vacías: plegadas como en el juego; Intro las despliega (CountyGroup.ToggleExpanded).
        vacant = f"Concatenate({base}, '/v')"
        vacant_focused = f'And({live}, And({s.cursor_is(vacant)}, {has_items(VACANT)}))'
        holdings_end = f"Select_CString({has_items(HOLDINGS)}, {join([base, lit('/h/'), minus(size(HOLDINGS))])}, {last_of('op')})"
        vacant_widgets = (
            s.button(f'{s.p}tree_vacant_up', '_up', nav(vacant_focused), [(s.v('cursor'), holdings_end), *quiet]) +
            s.button(f'{s.p}tree_vacant_down', '_down', nav(vacant_focused), [(origin, vacant), (s.v('cursor'), (
                f"Select_CString(And({EXPANDED}, {has_items(VACANT)}), Concatenate({base}, '/e/0'), Concatenate({base}, '/next'))")), *quiet]) +
            s.action_button(f'{s.p}tree_vacant_open', vacant_focused, 'CountyGroup.ToggleExpanded',
                            set_value(s.v('sig'), "''", 'onclick') + '\n' + set_value(s.v('toggled'), "'yes'", 'onclick')) +
            s.publisher(session, f'{s.p}tree_vacant_publish', vacant_focused, 'scalar', VACANT_SUMMARY, "''"))

        # Posesiones y vacías (contexto HoldingItem; aac_mr_d y aac_mr_c son sus padres).
        holding = join([base, lit('/h/'), f'IntToString({INDEX})'])
        focused = f'And({live}, {s.cursor_is(holding)})'
        down = (f"Select_CString({more(HOLDINGS)}, {join([base, lit('/h/'), plus(INDEX)])}, "
                f"Select_CString({has_items(VACANT)}, Concatenate({base}, '/v'), Concatenate({base}, '/next')))")
        up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {join([base, lit('/h/'), minus(INDEX)])}, {last_of('op')})"
        building = f'{HOLDING}.IsHoldingConstructionInProgress'
        # Con obra en curso el detalle añade su tooltip: su productor cuelga de un widget que solo existe con la obra
        # (Select_CString no cortocircuita y el edificio en construcción sería nulo).
        build_publisher = s.publisher(session, f'{s.p}tree_holding_build_publish', f'And({focused}, {building})', 'row',
                                      holding_text(), join([HOLDING_DETAIL, CONSTRUCTION_DETAIL]), INDEX, size(HOLDINGS))
        holding_widgets = (
            s.button(f'{s.p}tree_holding_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_holding_down', '_down', nav(focused), [(origin, holding), (s.v('cursor'), down), *quiet]) +
            s.action_button(f'{s.p}tree_holding_open', focused, 'HoldingItem.OnClick') +
            s.publisher(session, f'{s.p}tree_holding_publish', f'And({focused}, Not({building}))', 'row', holding_text(),
                        HOLDING_DETAIL, INDEX, size(HOLDINGS)) +
            f'''widget = {{ name = {s.p}tree_holding_building size = {{ 1 1 }} alwaystransparent = yes
                visible = "[{building}]"
                {build_publisher}
            }}''')
        empty = join([base, lit('/e/'), f'IntToString({INDEX})'])
        focused = f'And({live}, {s.cursor_is(empty)})'
        down = f"Select_CString({more(VACANT)}, {join([base, lit('/e/'), plus(INDEX)])}, Concatenate({base}, '/next'))"
        up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {join([base, lit('/e/'), minus(INDEX)])}, Concatenate({base}, '/v'))"
        empty_widgets = (
            s.button(f'{s.p}tree_empty_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_empty_down', '_down', nav(focused), [(origin, empty), (s.v('cursor'), down), *quiet]) +
            s.action_button(f'{s.p}tree_empty_open', focused, 'HoldingItem.OnClick') +
            s.publisher(session, f'{s.p}tree_empty_publish', focused, 'row', vacant_text(), VACANT_DETAIL, INDEX, size(VACANT)))

        category = s.category_of(self.key)
        root = mark(f'{s.p}tree_last', f"'{TREE}/last'", [
            (s.v('cursor'), path(minus(size(DUCHIES)), lit('/last')))])
        # La visibilidad que poda va en un widget propio, sin datamodel: así INDEX es
        # el del elemento padre y no el de la lista anidada.
        return root + f'''widget = {{ name = {s.p}{TREE} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({live}, {s.cat_is(category)})]"
        datamodel = "[{DUCHIES}]"
        item = {{ widget = {{ name = {s.p}tree_duchy size = {{ 1 1 }} alwaystransparent = yes
            {duchy_widgets}
            widget = {{ name = {s.p}tree_duchy_open size = {{ 1 1 }} alwaystransparent = yes
                visible = "[EqualTo_string({d}, IntToString({INDEX}))]"
                widget = {{ name = {s.p}tree_counties size = {{ 1 1 }} alwaystransparent = yes
                    datamodel = "[{COUNTIES}]"
                    item = {{ widget = {{ name = {s.p}tree_county size = {{ 1 1 }} alwaystransparent = yes
                        {county_widgets}
                        widget = {{ name = {s.p}tree_county_open size = {{ 1 1 }} alwaystransparent = yes
                            visible = "[EqualTo_string({c}, IntToString({INDEX}))]"
                            {stats}
                            {vacant_widgets}
                            widget = {{ name = {s.p}tree_holdings size = {{ 1 1 }} alwaystransparent = yes
                                datamodel = "[{HOLDINGS}]"
                                item = {{ widget = {{ name = {s.p}tree_holding size = {{ 1 1 }} alwaystransparent = yes
                                    {holding_widgets}
                                }} }}
                            }}
                            widget = {{ name = {s.p}tree_vacants size = {{ 1 1 }} alwaystransparent = yes
                                visible = "[{EXPANDED}]"
                                datamodel = "[{VACANT}]"
                                item = {{ widget = {{ name = {s.p}tree_empty size = {{ 1 1 }} alwaystransparent = yes
                                    {empty_widgets}
                                }} }}
                            }}
                        }}
                    }} }}
                }}
            }}
        }} }}
    }}'''


DOMAIN = Category('domain', "Localize('MY_REALM_WINDOW_HEADER')", (
    Scalar('domicile', f'{P}.GetDomicile.GetYourDomicileText', f'{P}.HasDomicile',
           action=Act(f"ToggleGameViewData('domicile', {P}.GetDomicile.Self)", reread=False), lazy=True),
    DomainTree(),
), empty="'Sin dominio.'", tab='domain')


# --- Ingresos: pie nativo (hbox_my_realm_footer_stats) ---
# Run ad098774: GetValue sale con punto («14.5») y con decimal en levas
# («0.0»); además el jugador tenía que sumar. Se lee el total y después cada
# origen distinto de cero, con el formato propio (coma; levas enteras).
def amount(value: str, integer: bool) -> str:
    return whole(value) if integer else decimal(value)


def cells(resource: str, getters: tuple[str, str, str], integer: bool = False) -> str:
    vassals, tributaries, domain = (f'MyRealmWindow.{g}.GetFixedPointValue' for g in getters)
    total = f'Add_CFixedPoint(Add_CFixedPoint({vassals}, {tributaries}), {domain})'
    parts = [f"Select_CString(NotZero_CFixedPoint({value}), Concatenate('. {label} ', {amount(value, integer)}), '')"
             for label, value in (('Vasallos', vassals), ('Tributarios', tributaries), ('Dominio', domain))]
    return join([f"'{resource}: '", amount(total, integer), *parts])


def tax(label: str, getter: str, integer: bool = False) -> str:
    return f"Concatenate('{label}', {amount(f'MyRealmWindow.{getter}.GetFixedPointValue', integer)})"


TO_OVERLORD = join([
    f"Select_CString({P}.HasSuzerain, 'Al soberano, ', 'Al señor feudal, ')", f'{P}.GetOverlord.GetShortUIName',
    "': '", tax('oro ', 'GetIncomeTax'),
    f"Select_CString({NOMAD}, '', {tax(', levas ', 'GetLevyTax', True)})",
    f"Select_CString({NOMAD}, {tax(', rebaño ', 'GetHerdTax', True)}, '')",
    f"Select_CString({P}.HasBarterGoods, {tax(', trueque ', 'GetBarterGoodsTax')}, '')"])

# 0.6.11: el tooltip de cada celda del pie (widget_gold_breakdown_tooltip, tooltip_my_realm_to_liege) es un desglose:
# Intro sobre su fila lo despliega, con una cabecera por origen distinto de cero seguida de sus elementos (un nivel, como
# vbox_gold_breakdown: cada elemento tiene a su vez un tooltip que no se lee).
FLAGS = Breakdowns('aac_mr_ex_', ('gold', 'levies', 'liege'))
ORIGINS = {'gold': (('Vasallos', 'GetVassalsIncome'), ('Tributarios', 'GetTributariesIncome'), ('Dominio', 'GetDomainIncome')),
           'levies': (('Vasallos', 'GetVassalsLevy'), ('Tributarios', 'GetTributariesLevy'), ('Dominio', 'GetDomainLevy')),
           'liege': (('Oro', 'GetIncomeTax'), ('Levas', 'GetLevyTax'), ('Rebaño', 'GetHerdTax'))}
INTEGER = {'GetVassalsLevy', 'GetTributariesLevy', 'GetDomainLevy', 'GetLevyTax', 'GetHerdTax'}
ONLY = {'GetLevyTax': f'Not({NOMAD})', 'GetHerdTax': NOMAD}


def breakdown(key: str) -> tuple[object, ...]:
    result: list[object] = []
    for label, getter in ORIGINS[key]:
        value = f'MyRealmWindow.{getter}'
        shown = f'And({FLAGS.open(key)}, NotZero_CFixedPoint({value}.GetFixedPointValue))'
        if getter in ONLY:
            shown = f'And({shown}, {ONLY[getter]})'
        name = f'{key}_{getter.removeprefix("Get").lower()}'
        result += [Scalar(name, join([f"'{label}: '", amount(f'{value}.GetFixedPointValue', getter in INTEGER)]), shown),
                   Rows(name + '_rows', f'{value}.GetSubValues', BREAKDOWN_TEXT, available=shown)]
    return tuple(result)


def expandable(text: str, key: str) -> str:
    return join([text, FLAGS.hint(key)])


# Botones del pie con señor: modificar el contrato (feudal o administrativo) y el contrato de tributario
# (el de dejar de pagar tributo tiene visible = no en el juego).
CONTRACT = 'vassal_modify_vassal_contract_interaction'
ADMIN_CONTRACT = 'admin_vassal_modify_vassal_contract_interaction'
TRIBUTARY = 'subject_modify_tributary_contract_interaction'


def interaction_shown(interaction: str) -> str:
    return f"Character.IsPlayerInteractionShown('{interaction}')"


CONTRACT_TEXT = join([f"Select_CString({interaction_shown(CONTRACT)}, 'Modificar tu contrato de vasallaje', "
                      f"Select_CString({interaction_shown(ADMIN_CONTRACT)}, 'Modificar tu contrato administrativo', 'Contrato de vasallaje'))",
                      f"Select_CString(Or({interaction_shown(CONTRACT)}, {interaction_shown(ADMIN_CONTRACT)}), '. Intro: abrir', '. No disponible')"])
CONTRACT_DETAIL = (f"Select_CString({interaction_shown(CONTRACT)}, Character.GetPlayerInteractionTooltip('{CONTRACT}'), "
                   f"Character.GetPlayerInteractionTooltip('{ADMIN_CONTRACT}'))")
CONTRACT_ACTS = (Act(f"Character.OpenPlayerInteraction('{CONTRACT}')", interaction_shown(CONTRACT),
                     "'No puedes modificar tu contrato ahora'", reread=False),
                 Act(f"Character.OpenPlayerInteraction('{ADMIN_CONTRACT}')", interaction_shown(ADMIN_CONTRACT), reread=False))


# 0.6.11: una sola categoría para Dominio y Súbditos (el pie nativo es el mismo en las dos pestañas): la hoja no
# duplica sus desgloses.
INCOME_TABS = f"Or({DOMAIN_TAB}, {BOOKMARK.format('subjects')})"
INCOME = Category('income', "'Ingresos'", (
    Scalar('gold', expandable(cells('Oro', ('GetVassalsIncome', 'GetTributariesIncome', 'GetDomainIncome')), 'gold'),
           detail=f'{P}.GetGoldTooltipWithBalance', action=FLAGS.act('gold')),
    *breakdown('gold'),
    Scalar('levies', expandable(cells('Levas', ('GetVassalsLevy', 'GetTributariesLevy', 'GetDomainLevy'), True), 'levies'),
           action=FLAGS.act('levies')),
    *breakdown('levies'),
    Scalar('herd', cells('Rebaño', ('GetVassalsHerd', 'GetTributariesHerd', 'GetDomainHerd'), True), NOMAD),
    Scalar('barter', cells('Bienes de trueque', ('GetVassalsBarterGoods', 'GetTributariesBarterGoods',
                                                        'GetDomainBarterGoods')), f'{P}.HasBarterGoods'),
    # Cabecera «Dominio» del pie: su tooltip es el del límite de dominio (decisión del jugador: fila propia).
    Scalar('limit', join(["'Límite de dominio: '", num(f'{P}.GetDomainSize'), "' de '", num(f'{P}.GetDomainLimit'),
                                 "' posesiones'", "Select_CString(MyRealmWindow.IsOverDomainLimit, '. Superado', '')"]),
           detail=f'{P}.GetDomainLimitTooltip'),
    Scalar('to_overlord', expandable(TO_OVERLORD, 'liege'), f'{P}.HasOverlord', action=FLAGS.act('liege')),
    *breakdown('liege'),
    Scalar('contract', CONTRACT_TEXT, f'{P}.HasLiege', CONTRACT_DETAIL, context=f'{P}.GetLiege', lazy=True,
           action=CONTRACT_ACTS),
    Scalar('tributary', "'Modificar tu contrato de tributario. Intro: abrir'", f'{P}.HasSuzerain',
           f"Character.GetPlayerInteractionTooltip('{TRIBUTARY}')", context=f'{P}.GetSuzerain', lazy=True,
           action=Act(f"Character.OpenPlayerInteraction('{TRIBUTARY}')", reread=False)),
), f"And(GreaterThan_int32({P}.RealmSize, {ZERO}), {INCOME_TABS})")


# Intro sobre una persona abre F1: si Mi señorío sigue abierto, cede el foco a la
# ficha (aac_cs_open) y lo recupera al cerrarla, sin pasar por «Campaña».
OPENED = campaign_sheets.opened(SPEC)
CATEGORIES = (SUMMARY, DOMAIN, *realm_subjects.CATEGORIES, INCOME, *realm_laws.CATEGORIES, *realm_succession.CATEGORIES)

class RealmSheet(Sheet):
    def quiet(self) -> list[tuple[str, str]]:
        # Cualquier movimiento o repetición vuelve a leer «Posesiones vacías: N».
        return super().quiet() + [(self.v('toggled'), "''")]


SHEET = RealmSheet(
    **sheet_options(SPEC), root=P, root_widget='aac_realm_sheet', identity=f'UIntToString({P}.GetID)',
    categories=CATEGORIES, tabs=TABS, fixed_count=1, notices=NOTICES)
VARIABLES = SHEET.variables() + ('aac_mr_d', 'aac_mr_c', 'aac_mr_from', 'aac_mr_toggled', 'aac_mr_bd', 'aac_mr_bi',
                                   'aac_mr_bn') + FLAGS.variables + realm_laws.VARIABLES + realm_succession.VARIABLES + realm_subjects.VARIABLES


def window_widgets(session: str) -> str:
    return SHEET.window_widgets(session)


def hud_widgets(session: str) -> str:
    # 0.6.11: con acciones anunciadas (desgloses, diarquía) el HUD lleva el aviso nativekey, que necesita la sesión.
    return SHEET.hud_widgets(session)


def adapt_window(source: str, session: str) -> str:
    tree = parse(source)
    roots = [b for b in tree.children if b.kind == 'window' and b.get('name') == 'my_realm_window']
    if len(roots) != 1:
        raise ValueError('Ventana nativa my_realm_window no reconocida.')
    for marker in ("MyRealmWindow.SetActiveTab( 'bookmark_domain' )", "visible = \"[Or(GetVariableSystem.HasValue( 'bookmark', 'domain' ), Not(GetVariableSystem.Exists( 'bookmark' )))]\"",
                   f'datamodel = "[{DUCHIES}]"', f'datamodel = "[{COUNTIES}]"', f'datamodel = "[{HOLDINGS}]"',
                   f'datamodel = "[{VACANT}]"', 'onclick = "[HoldingItem.OnClick]"', 'onclick = "[CountyGroup.ToggleExpanded]"',
                   'datacontext = "[MyRealmWindow.GetVassalsIncome]"'):
        if marker not in source:
            raise ValueError(f'Estructura nativa de Mi señorío no reconocida: {marker}')
    SHEET.check_shortcuts(tree)
    root = roots[0]
    return apply_edits(source, [(root.closing, root.closing, '\n' + window_widgets(session))])


def adapt_hud(source: str, session: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + hud_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Generación de la hoja para build_mod: HUD y ventana adaptada y auditada."""
    return adapt_hud(hud, session), window_output(SHEET, game, SOURCE, adapt_window, session, bindings)


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACR1', window='my_realm_window', focus='realm',
                categories={c.key: c.tab or 'fixed' for c in CATEGORIES}, notices=list(NOTICES), opened=OPENED,
                tab_source='bookmark',
                shortcuts={'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág', 'tabs': 'Ctrl+1…4 (nativo)',
                           'open': 'Intro (título, ducado y condado: su vista; señor: F1; posesiones; vacías; diarquía; contratos; '
                                   'niveles de ley; cambiar ley de sucesión; elección de título; presupuesto; heredero, títulos y línea de '
                                   'sucesión; súbditos: su ficha)',
                           'breakdown': 'Intro (desarrollo, control, oro, levas, pago al señor, niveles de un grupo de leyes)',
                           'enact': 'Ctrl+Intro (promulgar la ley de un nivel; la confirmación la lee la hoja de diálogos; en Súbditos, '
                                    'dar directiva, modificar el contrato o liberar a un tributario)',
                           'repeat': 'Alt+V',
                           'detail': 'Shift+V', 'close': 'Escape (nativo)'},
                script_effects=False, human_validation=False)
