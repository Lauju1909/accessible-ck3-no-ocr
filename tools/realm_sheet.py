"""Mi señorío (F2, my_realm_window) navegable con el motor común de hojas.

Sonda 0.3.0: Resumen (cabecera nativa), Dominio como lista anidada (ducado,
condado, posesiones y posesiones vacías) e Ingresos (pie nativo, solo en
Dominio y Súbditos con señorío). Súbditos, Leyes y Sucesión anuncian que su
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
"""
from __future__ import annotations

from campaign_summary import whole
from gui_source import apply_edits, parse
from sheet_engine import (CHARACTER_OPENED, INDEX, PLAIN, REALM_OPENED, SUGGESTIONS_OPENED, Category, Custom, Scalar, Sheet, Tab,
                          num, tick)
from shortcut_diagnostics import get, join, set_value

OUTBOX = 'aac_realm_outbox'
SOURCE = 'game/gui/window_my_realm.gui'
P = 'MyRealmWindow.GetCharacter'
NOTICES = ('', 'open', 'category', 'tab')
ADVENTURER = 'IsLandlessAdventurer(GetPlayer)'
NOMAD = f'IsNomad({P})'
BOOKMARK = "GetVariableSystem.HasValue('bookmark', '{}')"
DOMAIN_TAB = "Or(GetVariableSystem.HasValue('bookmark', 'domain'), Not(GetVariableSystem.Exists('bookmark')))"
TABS = (Tab('domain', DOMAIN_TAB, "Localize('MY_REALM_WINDOW_HEADER')"),
        Tab('subjects', BOOKMARK.format('subjects'), "Localize('MY_REALM_WINDOW_BODY_TITLE_SUBJECTS')"),
        Tab('laws', BOOKMARK.format('laws'), "Localize('MY_REALM_WINDOW_BODY_TITLE_LAWS')"),
        Tab('succession', BOOKMARK.format('succession'), "Localize('MY_REALM_WINDOW_BODY_TITLE_SUCCESSION')"))
ZERO = "'(int32)0'"
ONE = "'(int32)1'"


def decimal(value: str) -> str:
    """Un decimal redondeado, como el formato nativo |1 («2,7»), sin «-0,0»."""
    hundredths = f"FixedPointToInt(Multiply_CFixedPoint({value}, '(CFixedPoint)100'))"
    t = f"Divide_int32(Add_int32(Abs_int32({hundredths}), '(int32)5'), '(int32)10')"
    return join([f"Select_CString(LessThan_int32({hundredths}, '(int32)-4'), '-', '')",
                 f"IntToString(Divide_int32({t}, '(int32)10'))", "','",
                 f"IntToString(Modulo_int32({t}, '(int32)10'))"])


def size(model: str) -> str:
    return f'GetDataModelSize({model})'


def more(model: str, index: str = INDEX) -> str:
    """Hay otro elemento tras «index» en el modelo."""
    return f'GreaterThan_int32({size(model)}, Add_int32({index}, {ONE}))'


def has_items(model: str) -> str:
    return f'GreaterThan_int32({size(model)}, {ZERO})'


def plus(value: str) -> str:
    return f'IntToString(Add_int32({value}, {ONE}))'


def minus(value: str) -> str:
    return f'IntToString(Subtract_int32({value}, {ONE}))'


# --- Resumen: cabecera nativa (widget_my_realm_header) ---
LIEGE_LABEL = f"Select_CString({P}.HasSuzerain, 'Soberano', 'Señor feudal')"
DIARCHY = (f"Select_CString({P}.GetDiarchy.IsValid, Concatenate('Compartiendo poder en ', Concatenate({P}.Custom('GetDiarchyArticle'), "
           f"Concatenate(' ', {P}.GetDiarchyTypeName))), 'No compartiendo poder')")
SUMMARY = Category('summary', "'Resumen'", (
    Scalar('title', f'{P}.GetPrimaryTitle.GetNameNoTooltip'),
    # MY_REALM_WINDOW_TYPE y REALM_WINDOW_SIZE usan Character: se arman con sus getters.
    Scalar('rank', join([f'{P}.GetPrimaryTitle.GetRankConcept', "' '", f'{P}.GetGovernment.GetName',
                         "'. Tamaño del señorío: '", num(f'{P}.RealmSize')]), f'Not({ADVENTURER})',
           join(["'Condados en tu dominio: '", num(f'{P}.NumberOfDirectlyHeldCounties'), "'. En señoríos vasallos: '",
                 num(f'Subtract_int32({P}.RealmSize, {P}.NumberOfDirectlyHeldCounties)')])),
    Scalar('adventurer', join(["Localize('you_are_an_adventurer_tt')", "'. Ubicación actual: '",
                               f'{P}.GetDomicile.GetLocation.GetBaronyNameExplicitly']), ADVENTURER),
    Scalar('overlord', join([LIEGE_LABEL, "': '", f'{P}.GetOverlord.GetShortUIName']), f'{P}.HasOverlord',
           f'{P}.GetOverlord.GetRelationToStringExtended(GetPlayer)', person=f'{P}.GetOverlord'),
    Scalar('diarchy', DIARCHY, f'Not({ADVENTURER})'),
))


# --- Dominio: lista anidada ---
TREE = 'domain_tree'
DUCHIES = 'MyRealmWindow.GetDomainItems'
COUNTIES = 'DuchyGroup.GetCounties'
HOLDINGS = 'CountyGroup.GetHoldings'
VACANT = 'CountyGroup.GetEmptyHoldings'
HOLDING = 'HoldingItem.GetHolding'
EXPANDED = 'CountyGroup.IsExpanded'


def holding_text() -> str:
    """MY_REALM_WINDOW_HOLDING_NAME, _TAX, _BARTER_GOODS, _LEVY, estado y construcción."""
    return join([
        'HoldingItem.GetBarony.GetNameNoTierNoTooltip', "', '", f'{HOLDING}.GetType.GetName',
        "Select_CString(HoldingItem.IsRealmCapital, ', capital', '')",
        "'. Oro '", decimal(f'{HOLDING}.GetIncome'),
        f"Select_CString({HOLDING}.GetHolder.HasBarterGoods, Concatenate(', trueque ', {decimal(f'{HOLDING}.GetBarterGoodsIncome')}), '')",
        "', levas '", num(f'{HOLDING}.GetMaxLevySize'),
        f"Select_CString({HOLDING}.IsConstructionInProgress, Concatenate('. ', HoldingItem.GetStatusText), '')",
        f"Select_CString({HOLDING}.CanConstructAnyBuilding(GetPlayer), '. Se puede construir edificio', '')"])


def vacant_text() -> str:
    return join([
        'HoldingItem.GetBarony.GetNameNoTierNoTooltip',
        f"Select_CString({HOLDING}.IsConstructionInProgress, Concatenate('. ', HoldingItem.GetStatusText), '')",
        f"Select_CString({HOLDING}.CanConstructAnyBuilding(GetPlayer), '. Se puede construir nueva posesión', '')"])


COUNTY = 'CountyGroup.GetCapitalProvince.GetCounty'
# GetCountyControlColored ya trae «Control: …» (run ad098774: «control Control: absoluto»).
COUNTY_TEXT = join(['CountyGroup.GetCounty.GetNameNoTooltip', "': desarrollo '", num(f'{COUNTY}.GetDevelopmentLevel'),
                    "', '", 'CountyGroup.GetCountyControlColored'])
# Mayús+V: tooltips nativos de control y desarrollo (county_control/development_tooltip_container).
COUNTY_DETAIL = join(["'Control del condado: '", f'{COUNTY}.GetControlLevelOutOfMax', "'. '",
                      f'{COUNTY}.GetCountyControlEffectsDesc', "'. Desarrollo: '", num(f'{COUNTY}.GetDevelopmentLevel'),
                      "'/100. '", f'{COUNTY}.GetDevelopmentProgressOutOfMax', "'. '",
                      f'{COUNTY}.GetCountyDevelopmentEffectsDesc'])
# Al plegar o desplegar con Intro solo se anuncia el nuevo estado (petición del jugador).
TOGGLED = "GetVariableSystem.HasValue('aac_mr_toggled', 'yes')"
VACANT_SUMMARY = (f"Select_CString({TOGGLED}, Select_CString({EXPANDED}, 'Desplegadas', 'Plegadas'), "
                  f"{join([chr(39) + 'Posesiones vacías: ' + chr(39), num(size(VACANT)), f'Select_CString({EXPANDED}, {chr(39)}, desplegadas{chr(39)}, {chr(39)}, plegadas{chr(39)})'])})")
# Mayús+V sobre una posesión: tooltip nativo de la posesión (holding_tooltip) y terreno.
HOLDING_DETAIL = join([f'{HOLDING}.GetTooltip', "'. Terreno: '", f'{HOLDING}.GetProvince.GetTerrain.GetNameNoTooltip'])


class DomainTree(Custom):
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
        nav = lambda focused: f'And({focused}, {PLAIN})'
        quiet = s.quiet()

        def path(*parts: str) -> str:
            return join([f"'{TREE}/'", *parts])

        def resolver(name: str, marker: str, changes: list[tuple[str, str]]) -> str:
            statements = '\n'.join(set_value(var, value) for var, value in changes)
            return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes
        visible = "[And({live}, {s.cursor_is(marker)})]"
        {tick(name, statements)}
    }}'''

        # Ducado (contexto DuchyGroup; INDEX es el ducado).
        duchy = path(f'IntToString({INDEX})')
        focused = f'And({live}, {s.cursor_is(duchy)})'
        down = (f"Select_CString({has_items(COUNTIES)}, Concatenate({duchy}, '/0'), "
                f"Select_CString({more(DUCHIES)}, {path(plus(INDEX))}, {s.after(self, duchy)}))")
        up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {path(minus(INDEX), chr(39) + '/last' + chr(39))}, {s.before(self, duchy)})"
        last_county = f'Subtract_int32({size(COUNTIES)}, {ONE})'
        duchy_widgets = (
            s.button(f'{s.p}tree_duchy_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_duchy_down', '_down', nav(focused),
                     [(s.v('d'), f'IntToString({INDEX})'), (s.v('c'), "'0'"), (s.v('cursor'), down), *quiet]) +
            s.publisher(session, f'{s.p}tree_duchy_publish', focused, 'row', 'DuchyGroup.GetDuchy.GetNameNoTooltip', "''",
                        INDEX, size(DUCHIES)) +
            resolver(f'{s.p}tree_duchy_last', f"Concatenate({duchy}, '/last')", [
                (s.v('d'), f'IntToString({INDEX})'),
                (s.v('c'), f"Select_CString({has_items(COUNTIES)}, IntToString({last_county}), {c})"),
                (s.v('cursor'), f"Select_CString({has_items(COUNTIES)}, {join([duchy, chr(39) + '/' + chr(39), f'IntToString({last_county})', chr(39) + '/last' + chr(39)])}, {duchy})")]) +
            resolver(f'{s.p}tree_duchy_next', f"Concatenate({duchy}, '/next')", [
                (s.v('cursor'), f"Select_CString({more(DUCHIES)}, {path(plus(INDEX))}, {s.after(self, get(origin))})")]))

        # Condado (contexto CountyGroup; INDEX es el condado; aac_mr_d es su ducado).
        county = path(d, "'/'", f'IntToString({INDEX})')
        focused = f'And({live}, {s.cursor_is(county)})'
        after_county = f"Select_CString({more(COUNTIES)}, {path(d, chr(39) + '/' + chr(39), plus(INDEX))}, {path(d, chr(39) + '/next' + chr(39))})"
        down = (f"Select_CString({has_items(HOLDINGS)}, Concatenate({county}, '/h/0'), "
                f"Select_CString({has_items(VACANT)}, Concatenate({county}, '/v'), {after_county}))")
        up = (f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {path(d, chr(39) + '/' + chr(39), minus(INDEX), chr(39) + '/last' + chr(39))}, "
              f"{path(d)})")
        last_row = (f"Select_CString(And({EXPANDED}, {has_items(VACANT)}), {join([county, chr(39) + '/e/' + chr(39), minus(size(VACANT))])}, "
                    f"Select_CString({has_items(VACANT)}, Concatenate({county}, '/v'), "
                    f"Select_CString({has_items(HOLDINGS)}, {join([county, chr(39) + '/h/' + chr(39), minus(size(HOLDINGS))])}, {county})))")
        vacant = f"Concatenate({county}, '/v')"
        vacant_focused = f'And({live}, And({s.cursor_is(vacant)}, {has_items(VACANT)}))'
        here = (s.v('c'), f'IntToString({INDEX})')
        county_widgets = (
            s.button(f'{s.p}tree_county_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_county_down', '_down', nav(focused), [(origin, county), here, (s.v('cursor'), down), *quiet]) +
            s.publisher(session, f'{s.p}tree_county_publish', focused, 'row', COUNTY_TEXT, COUNTY_DETAIL, INDEX, size(COUNTIES)) +
            resolver(f'{s.p}tree_county_last', f"Concatenate({county}, '/last')", [here, (s.v('cursor'), last_row)]) +
            resolver(f'{s.p}tree_county_next', f"Concatenate({county}, '/next')", [(s.v('cursor'), after_county)]) +
            # Posesiones vacías: plegadas como en el juego; Intro las despliega (CountyGroup.ToggleExpanded).
            s.button(f'{s.p}tree_vacant_up', '_up', nav(vacant_focused), [here, (s.v('cursor'), (
                f"Select_CString({has_items(HOLDINGS)}, {join([county, chr(39) + '/h/' + chr(39), minus(size(HOLDINGS))])}, {county})")), *quiet]) +
            s.button(f'{s.p}tree_vacant_down', '_down', nav(vacant_focused), [(origin, vacant), here, (s.v('cursor'), (
                f"Select_CString(And({EXPANDED}, {has_items(VACANT)}), Concatenate({county}, '/e/0'), Concatenate({county}, '/next'))")), *quiet]) +
            s.action_button(f'{s.p}tree_vacant_open', vacant_focused, 'CountyGroup.ToggleExpanded',
                            set_value(s.v('sig'), "''", 'onclick') + '\n' + set_value(s.v('toggled'), "'yes'", 'onclick')) +
            s.publisher(session, f'{s.p}tree_vacant_publish', vacant_focused, 'scalar', VACANT_SUMMARY, "''"))

        # Posesiones y vacías (contexto HoldingItem; aac_mr_d y aac_mr_c son sus padres).
        base = path(d, "'/'", c)
        holding = join([base, "'/h/'", f'IntToString({INDEX})'])
        focused = f'And({live}, {s.cursor_is(holding)})'
        down = (f"Select_CString({more(HOLDINGS)}, {join([base, chr(39) + '/h/' + chr(39), plus(INDEX)])}, "
                f"Select_CString({has_items(VACANT)}, Concatenate({base}, '/v'), Concatenate({base}, '/next')))")
        up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {join([base, chr(39) + '/h/' + chr(39), minus(INDEX)])}, {base})"
        holding_widgets = (
            s.button(f'{s.p}tree_holding_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_holding_down', '_down', nav(focused), [(origin, holding), (s.v('cursor'), down), *quiet]) +
            s.action_button(f'{s.p}tree_holding_open', focused, 'HoldingItem.OnClick') +
            s.publisher(session, f'{s.p}tree_holding_publish', focused, 'row', holding_text(), HOLDING_DETAIL, INDEX, size(HOLDINGS)))
        empty = join([base, "'/e/'", f'IntToString({INDEX})'])
        focused = f'And({live}, {s.cursor_is(empty)})'
        down = f"Select_CString({more(VACANT)}, {join([base, chr(39) + '/e/' + chr(39), plus(INDEX)])}, Concatenate({base}, '/next'))"
        up = f"Select_CString(GreaterThan_int32({INDEX}, {ZERO}), {join([base, chr(39) + '/e/' + chr(39), minus(INDEX)])}, Concatenate({base}, '/v'))"
        empty_widgets = (
            s.button(f'{s.p}tree_empty_up', '_up', nav(focused), [(s.v('cursor'), up), *quiet]) +
            s.button(f'{s.p}tree_empty_down', '_down', nav(focused), [(origin, empty), (s.v('cursor'), down), *quiet]) +
            s.action_button(f'{s.p}tree_empty_open', focused, 'HoldingItem.OnClick') +
            s.publisher(session, f'{s.p}tree_empty_publish', focused, 'row', vacant_text(), HOLDING_DETAIL, INDEX, size(VACANT)))

        category = s.category_of(self.key)
        root = resolver(f'{s.p}tree_last', f"'{TREE}/last'", [
            (s.v('cursor'), path(minus(size(DUCHIES)), "'/last'"))])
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
    Scalar('domicile', f'{P}.GetDomicile.GetYourDomicileText', f'{P}.HasDomicile'),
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
    over = "Select_CString(MyRealmWindow.IsOverDomainLimit, '. Límite de dominio superado', '')"
    return join([f"'{resource}: '", amount(total, integer), *parts, over])


def tax(label: str, getter: str, integer: bool = False) -> str:
    return f"Concatenate('{label}', {amount(f'MyRealmWindow.{getter}.GetFixedPointValue', integer)})"


TO_OVERLORD = join([
    f"Select_CString({P}.HasSuzerain, 'Al soberano, ', 'Al señor feudal, ')", f'{P}.GetOverlord.GetShortUIName',
    "': '", tax('oro ', 'GetIncomeTax'),
    f"Select_CString({NOMAD}, '', {tax(', levas ', 'GetLevyTax', True)})",
    f"Select_CString({NOMAD}, {tax(', rebaño ', 'GetHerdTax', True)}, '')",
    f"Select_CString({P}.HasBarterGoods, {tax(', trueque ', 'GetBarterGoodsTax')}, '')"])


def income(tab: str) -> Category:
    return Category('income_' + tab, "'Ingresos'", (
        Scalar(f'{tab}_gold', cells('Oro', ('GetVassalsIncome', 'GetTributariesIncome', 'GetDomainIncome')),
               detail=f'{P}.GetGoldTooltipWithBalance'),
        Scalar(f'{tab}_levies', cells('Levas', ('GetVassalsLevy', 'GetTributariesLevy', 'GetDomainLevy'), True)),
        Scalar(f'{tab}_herd', cells('Rebaño', ('GetVassalsHerd', 'GetTributariesHerd', 'GetDomainHerd'), True), NOMAD),
        Scalar(f'{tab}_barter', cells('Bienes de trueque', ('GetVassalsBarterGoods', 'GetTributariesBarterGoods',
                                                            'GetDomainBarterGoods')), f'{P}.HasBarterGoods'),
        Scalar(f'{tab}_overlord', TO_OVERLORD, f'{P}.HasOverlord'),
    ), f"GreaterThan_int32({P}.RealmSize, {ZERO})", tab=tab)


def pending(tab: Tab) -> Category:
    return Category(tab.key + '_pending', tab.label, (), empty="'Lectura pendiente.'", tab=tab.key)


# Intro sobre una persona abre F1: si Mi señorío sigue abierto, cede el foco a la
# ficha (aac_cs_open) y lo recupera al cerrarla, sin pasar por «Campaña».
OPENED = REALM_OPENED
CATEGORIES = (SUMMARY, DOMAIN, income('domain'), pending(TABS[1]), income('subjects'), pending(TABS[2]),
              pending(TABS[3]))

class RealmSheet(Sheet):
    def quiet(self) -> list[tuple[str, str]]:
        # Cualquier movimiento o repetición vuelve a leer «Posesiones vacías: N».
        return super().quiet() + [(self.v('toggled'), "''")]


SHEET = RealmSheet(
    prefix='aac_mr_', root=P, focus='realm', window='realm_sheet', protocol='AACR1', outbox=OUTBOX,
    root_widget='aac_realm_sheet', identity=f'UIntToString({P}.GetID)',
    opened=OPENED, categories=CATEGORIES, tabs=TABS, fixed_count=1, notices=NOTICES,
    peers=(('character', CHARACTER_OPENED), ('suggestions', SUGGESTIONS_OPENED)))
VARIABLES = SHEET.variables() + ('aac_mr_d', 'aac_mr_c', 'aac_mr_from', 'aac_mr_toggled')


def window_widgets(session: str) -> str:
    return SHEET.window_widgets(session)


def hud_widgets() -> str:
    return SHEET.hud_widgets()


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


def adapt_hud(source: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + hud_widgets())])


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACR1', window='my_realm_window', focus='realm',
                categories={c.key: c.tab or 'fixed' for c in CATEGORIES}, opened=OPENED,
                tab_source='bookmark',
                shortcuts={'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág', 'tabs': 'Ctrl+1…4 (nativo)',
                           'open': 'Intro (señor, posesiones, posesiones vacías)', 'repeat': 'Alt+V',
                           'detail': 'Shift+V', 'close': 'Escape (nativo)'},
                script_effects=False, human_validation=False)
