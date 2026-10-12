"""Mi señorío F2 (0.3.0): foco desde el HUD, Resumen, Dominio anidado, Ingresos, pestañas y AACR1."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import realm_sheet as rs
from sheet_engine import Category, Scalar, Sheet, Tab
from character_sheet_model import CharacterSheetMessage
from event_accessibility import OUTBOXES, campaign_emitter, frontend
from gui_source import parse
from protocol import Decoder
from test_gui_diagnostics import GuiEvaluator
from window_navigation import PARENTS

SESSION = 'realm-test'
CATEGORIES = rs.contract()['categories']
CONTEXTS = {'MyRealmWindow.GetDomainItems': 'DuchyGroup', 'DuchyGroup.GetCounties': 'CountyGroup',
            'CountyGroup.GetHoldings': 'HoldingItem', 'CountyGroup.GetEmptyHoldings': 'HoldingItem'}


def number(value):
    if isinstance(value, str):
        match = re.fullmatch(r'\((?:int32|CFixedPoint)\)(-?\d+)', value)
        return int(match.group(1)) if match else value
    return value


class Obj:
    """Objeto del motor con atributos explícitos; un nombre ausente es un error de la prueba."""
    def __init__(self, **values):
        self.__dict__.update(values)
        self.__dict__.setdefault('Self', self)

    def __getattr__(self, name):
        raise AttributeError(f'Atributo no simulado: {name}')


class County(Obj):
    def __init__(self, name, development, holdings, vacant=()):
        super().__init__(GetCounty=Obj(GetNameNoTooltip=name),
                         GetCapitalProvince=Obj(GetCounty=Obj(
                             GetDevelopmentLevel=development, GetControlLevelOutOfMax='100/100',
                             GetCountyControlEffectsDesc='Sin penalización', GetDevelopmentProgressOutOfMax='40/100',
                             GetCountyDevelopmentEffectsDesc='+10 % de impuestos')),
                         GetCountyControlColored='Control: absoluto', GetHoldings=list(holdings), GetEmptyHoldings=list(vacant),
                         IsExpanded=False)

    @property
    def ToggleExpanded(self):
        # En la GUI «[CountyGroup.ToggleExpanded]» es una llamada.
        self.IsExpanded = not self.IsExpanded


class Holding(Obj):
    def __init__(self, clicks, **values):
        super().__init__(**values)
        self.__dict__['clicks'] = clicks

    @property
    def OnClick(self):
        # «[HoldingItem.OnClick]» abre la vista nativa de la posesión.
        self.clicks.append(self.GetBarony.GetNameNoTierNoTooltip)


def holding(clicks, name, kind='Castillo', income=2.7, levies=399, capital=False, building=False):
    return Holding(clicks, GetBarony=Obj(GetNameNoTierNoTooltip=name), IsRealmCapital=capital,
               GetStatusText='Construyendo: 40 %',
               GetHolding=Obj(GetType=Obj(GetName=kind), GetIncome=income, GetTooltip=f'Posesión de {name}',
                              GetProvince=Obj(GetTerrain=Obj(GetNameNoTooltip='Colinas')), GetHolder=Obj(HasBarterGoods=False),
                              GetBarterGoodsIncome=0, GetMaxLevySize=levies, IsConstructionInProgress=building,
                              CanConstructAnyBuilding=lambda player: building is False and kind == 'Castillo'))


class RealmSheetTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.clicks = []
        self.opened = []
        self.view_open = True
        c = self.clicks
        self.duchies = [
            Obj(GetDuchy=Obj(GetNameNoTooltip='Ducado de Trøndelag'), GetCounties=[
                County('Condado de Þrándheimr', 7, [holding(c, 'Niðaróss', capital=True), holding(c, 'Steinkjer', 'Ciudad', 1.5, 120)],
                       [holding(c, 'Orkdal', building=True)]),
                County('Condado de Naumdœla', 3, [holding(c, 'Namsos', 'Templo', 0.8, 60)])]),
            Obj(GetDuchy=Obj(GetNameNoTooltip='Ducado de Vestlandet'), GetCounties=[
                County('Condado de Bjǫrgvin', 5, [holding(c, 'Bjǫrgvin', 'Ciudad', 3.1, 210)])]),
        ]
        self.player = Obj(GetID=7, IsValid=True, GetPrimaryTitle=Obj(GetNameNoTooltip='Reino de Noruega', GetRankConcept='Reino'),
                          GetGovernment=Obj(GetName='Feudal'), RealmSize=12, NumberOfDirectlyHeldCounties=4,
                          HasOverlord=False, HasSuzerain=False, GetOverlord=Obj(IsValid=False, GetShortUIName='', GetID=0,
                                          GetRelationToStringExtended=lambda other: ''),
                          GetGoldTooltipWithBalance='Oro: 378. Balance mensual: +24,1',
                          GetDiarchy=Obj(IsValid=False), Custom=lambda key: 'una', GetDiarchyTypeName='regencia',
                          HasDomicile=False, GetDomicile=Obj(GetYourDomicileText='', GetLocation=Obj(GetBaronyNameExplicitly='')),
                          HasBarterGoods=False)
        breakdown = lambda value: Obj(GetFixedPointValue=value)
        self.window = Obj(GetCharacter=self.player, GetDomainItems=self.duchies, IsOverDomainLimit=False,
                          **{name: breakdown(value) for name, value in (
                              ('GetVassalsIncome', 14.5), ('GetTributariesIncome', 0), ('GetDomainIncome', 9.64),
                              ('GetVassalsLevy', 1681), ('GetTributariesLevy', 0), ('GetDomainLevy', 1044.4),
                              ('GetVassalsHerd', 0), ('GetTributariesHerd', 0), ('GetDomainHerd', 0),
                              ('GetVassalsBarterGoods', 0), ('GetTributariesBarterGoods', 0), ('GetDomainBarterGoods', 0),
                              ('GetIncomeTax', 1.25), ('GetLevyTax', 300), ('GetHerdTax', 0), ('GetBarterGoodsTax', 0))})
        self.e.environment.update(
            HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
            IsCenterWindowOpen=False, IsInteractionConfirmationWindowOpen=False, IsMapInteractionConfirmationWindowOpen=False,
            IsRightWindowOpen=False, IsRightSubwindowOpen=False, IsRightWindowNoSidebarOpen=False,
            IsFullScreenWindowOpen=False, IsLeftWindowOpen=False,
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False, IsGameViewOpen=lambda view: view == 'my_realm' and self.view_open,
            IntToString=lambda v: str(number(v)), UIntToString=str, FixedPointToInt=lambda v: int(round(number(v), 6)),
            Multiply_CFixedPoint=lambda a, b: number(a) * number(b), Abs_int32=lambda v: abs(number(v)),
            Add_CFixedPoint=lambda a, b: number(a) + number(b), NotZero_CFixedPoint=lambda v: number(v) != 0,
            Divide_int32=lambda a, b: number(a) // number(b), Modulo_int32=lambda a, b: number(a) % number(b),
            LessThan_int32=lambda a, b: number(a) < number(b),
            GreaterThan_int32=lambda a, b: number(a) > number(b), EqualTo_int32=lambda a, b: number(a) == number(b),
            Add_int32=lambda a, b: number(a) + number(b), Subtract_int32=lambda a, b: number(a) - number(b),
            GreaterThan_CFixedPoint=lambda a, b: number(a) > number(b),
            GetDataModelSize=len, Localize=lambda key: {'MY_REALM_WINDOW_HEADER': 'Dominio',
                                                       'MY_REALM_WINDOW_BODY_TITLE_SUBJECTS': 'Súbditos',
                                                       'MY_REALM_WINDOW_BODY_TITLE_LAWS': 'Leyes',
                                                       'MY_REALM_WINDOW_BODY_TITLE_SUCCESSION': 'Sucesión'}.get(key, key),
            IsLandlessAdventurer=lambda c: False, IsNomad=lambda c: False,
            GetPlayer=Obj(MakeScope=Obj(Var=lambda key: Obj(GetValue=0))),
            DefaultOnCharacterClick=self.opened.append, MyRealmWindow=self.window)
        self.sheet = parse(rs.window_widgets(SESSION))
        self.hud = parse(rs.hud_widgets())

    # --- simulador de modelos anidados ---
    def evaluate(self, expression, **context):
        environment = {**self.e.environment, **context}
        return eval(expression[1:-1] if expression.startswith('[') else expression, {'__builtins__': {}}, environment)

    def execute(self, block, event='on_finish', **context):
        saved = dict(self.e.environment)
        self.e.environment.update(context)
        try:
            self.e.run(block, event)
        finally:
            self.e.environment.clear()
            self.e.environment.update(saved)

    def walk(self, block, context):
        visible = block.get('visible')
        if visible is not None and not self.evaluate(visible, **context):
            return
        yield block, context
        model = block.get('datamodel')
        for child in block.children:
            if child.kind == 'item':
                for index, value in enumerate(self.evaluate(model, **context)):
                    inner = {**context, CONTEXTS[model[1:-1]]: value, 'PdxGuiWidget': Obj(GetIndexInDataModel=index)}
                    for grandchild in child.children:
                        yield from self.walk(grandchild, inner)
            elif child.kind in ('widget', 'button'):
                yield from self.walk(child, context)

    def live(self, tree=None):
        return [pair for top in (tree or self.sheet).children if top.kind in ('widget', 'button')
                for pair in self.walk(top, {})]

    def step(self, block, context):
        state = next(b for b in block.children if (b.get('name') or '').endswith('_step'))
        self.execute(state, **context)

    def named(self, name):
        return [(b, c) for b, c in self.live() if b.get('name') == name]

    def settle(self):
        """Un pulso del observador, del ciclo de 0,2 s y de los resolutores de marcas."""
        for name in ('aac_realm_sheet', 'aac_mr_work'):
            for block, context in self.named(name):
                self.step(block, context)
        for _ in range(4):
            markers = [(b, c) for b, c in self.live() if re.search(r'_(last|next)$', b.get('name') or '') and b.kind == 'widget']
            if not markers:
                return
            self.assertEqual(len(markers), 1, [b.get('name') for b, _ in markers])
            self.step(*markers[0])
        self.fail('Marca sin resolver.')

    def claim(self):
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.step(self.hud.children[0], {})
        self.settle()

    def press(self, shortcut, **modifiers):
        keys = {'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False, **modifiers}
        buttons = [(b, c) for b, c in self.live() if b.kind == 'button'
                   and any(p.key == 'shortcut' and p.value == shortcut for p in b.properties)
                   and self.evaluate(b.get('enabled'), **c, **keys)]
        self.assertEqual(len(buttons), 1, [b.get('name') for b, _ in buttons])
        block, context = buttons[0]
        self.execute(block, 'onclick', **context, **keys)
        self.settle()

    def publish(self):
        live = [(b, c) for b, c in self.live() if b.kind == 'widget' and
                ((b.get('name') or '').endswith('_publish') or (b.get('name') or '').startswith('aac_mr_empty_'))]
        self.assertLessEqual(len(live), 1, [b.get('name') for b, _ in live])
        if not live:
            return None
        before = self.e.values.get(rs.OUTBOX)
        self.step(*live[0])
        wire = self.e.values.get(rs.OUTBOX)
        if wire == before:
            return None
        decoder = Decoder(SESSION, {}, realm_sheet=CATEGORIES)
        items = decoder.feed(('Running console command: ' + wire).encode())
        self.assertEqual(decoder.errors, [])
        return items[0]

    def speak(self, shortcut=None, **modifiers):
        if shortcut:
            self.press(shortcut, **modifiers)
        item = self.publish()
        return item.speech if item else None

    # --- pruebas ---
    def test_claim_announces_only_the_title(self):
        self.claim()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>realm_sheet')
        item = self.publish()
        self.assertIsInstance(item, CharacterSheetMessage)
        self.assertEqual(item.surface, 'realm_sheet')
        self.assertEqual(item.path, ('campaign', 'realm_sheet'))
        self.assertEqual(item.speech, 'Reino de Noruega.')
        self.assertIsNone(self.publish())

    def test_summary_skips_absent_overlord(self):
        self.claim()
        self.publish()
        self.assertEqual(self.speak('_down'), 'Reino Feudal. Tamaño del señorío: 12.')
        self.assertEqual(self.speak('_down'), 'No compartiendo poder.')
        self.assertEqual(self.speak('_down'), 'No compartiendo poder.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Sin información adicional.')

    def test_domain_is_linear_down_and_up_across_counties_and_duchies(self):
        self.claim()
        self.publish()
        self.assertEqual(self.speak('zoom_in'), 'Dominio. Ducado de Trøndelag. 1 de 2.')
        down = [self.speak('_down') for _ in range(8)]
        self.assertEqual(down, [
            'Condado de Þrándheimr: desarrollo 7, Control: absoluto.',
            'Niðaróss, Castillo, capital. Oro 2,7, levas 399. Se puede construir edificio.',
            'Steinkjer, Ciudad. Oro 1,5, levas 120.',
            'Posesiones vacías: 1, plegadas.',
            'Condado de Naumdœla: desarrollo 3, Control: absoluto.',
            'Namsos, Templo. Oro 0,8, levas 60.',
            'Ducado de Vestlandet.',
            'Condado de Bjǫrgvin: desarrollo 5, Control: absoluto.'])
        self.assertEqual(self.speak('_down'), 'Bjǫrgvin, Ciudad. Oro 3,1, levas 210.')
        # Último elemento: se queda y repite.
        self.assertEqual(self.speak('_down'), 'Bjǫrgvin, Ciudad. Oro 3,1, levas 210.')
        # Al subir, las marcas «/last» llevan a la última fila del condado o ducado anterior.
        up = [self.speak('_up') for _ in range(10)]
        self.assertEqual(up, list(reversed(down)) + ['Ducado de Trøndelag.', 'Ducado de Trøndelag.'])
        self.assertEqual(self.e.values['aac_mr_cursor'], 'domain_tree/0')

    def test_vacant_holdings_unfold_with_intro_and_holdings_open_natively(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        for _ in range(2):
            self.speak('_down')
        self.press('confirm')
        self.assertEqual(self.clicks, ['Niðaróss'])
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Posesiones vacías: 1, plegadas.')
        self.assertEqual(self.speak('confirm'), 'Desplegadas.')
        self.assertEqual(self.speak('_down'), 'Orkdal. Construyendo: 40 %.')
        self.press('confirm')
        self.assertEqual(self.clicks, ['Niðaróss', 'Orkdal'])
        self.assertEqual(self.speak('_down'), 'Condado de Naumdœla: desarrollo 3, Control: absoluto.')
        # Al subir, la marca «/last» del condado anterior acaba en la vacía desplegada.
        self.assertEqual(self.speak('_up'), 'Orkdal. Construyendo: 40 %.')
        self.assertEqual(self.speak('_up'), 'Posesiones vacías: 1, desplegadas.')
        self.assertEqual(self.speak('confirm'), 'Plegadas.')
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Posesiones vacías: 1, plegadas.')
        self.assertEqual(self.speak('_up'), 'Steinkjer, Ciudad. Oro 1,5, levas 120.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Posesión de Steinkjer. Terreno: Colinas')
        self.assertEqual(self.speak('_up'), 'Niðaróss, Castillo, capital. Oro 2,7, levas 399. Se puede construir edificio.')
        self.assertEqual(self.speak('_up'), 'Condado de Þrándheimr: desarrollo 7, Control: absoluto.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Control del condado: 100/100. Sin penalización. Desarrollo: 7/100. 40/100. +10 % de impuestos')

    def test_income_rows_and_pending_tabs(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        # Run ad098774: total primero y solo los orígenes distintos de cero.
        self.assertEqual(self.speak('zoom_in'), 'Ingresos. Oro: 24,1. Vasallos 14,5. Dominio 9,6.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Oro: 378. Balance mensual: +24,1')
        self.assertEqual(self.speak('_down'), 'Levas: 2725. Vasallos 1681. Dominio 1044.')
        self.window.IsOverDomainLimit = True
        self.assertEqual(self.speak('_up'), 'Oro: 24,1. Vasallos 14,5. Dominio 9,6. Límite de dominio superado.')
        # Ctrl+3 es nativo: el mod observa «bookmark» y anuncia la pestaña sin repetir su nombre.
        self.e.values['bookmark'] = 'laws'
        self.settle()
        self.assertEqual(self.publish().speech, 'Pestaña Leyes. Lectura pendiente.')
        self.e.values['bookmark'] = 'subjects'
        self.settle()
        self.assertEqual(self.publish().speech, 'Pestaña Súbditos. Lectura pendiente.')
        self.assertEqual(self.speak('zoom_in'), 'Ingresos. Oro: 24,1. Vasallos 14,5. Dominio 9,6. Límite de dominio superado.')

    def test_overlord_opens_character_sheet(self):
        self.player.HasOverlord = True
        self.player.HasSuzerain = True
        self.player.GetOverlord = Obj(IsValid=True, GetShortUIName='Sveinn', GetID=42,
                                      GetRelationToStringExtended=lambda other: 'Soberano')
        self.claim()
        self.publish()
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Soberano: Sveinn.')
        self.press('confirm')
        self.assertEqual(self.opened, [42])
        self.speak('zoom_in')
        self.assertEqual(self.speak('zoom_in'), 'Ingresos. Oro: 24,1. Vasallos 14,5. Dominio 9,6.')
        self.speak('_down')
        self.assertEqual(self.speak('_down'), 'Al soberano, Sveinn: oro 1,3, levas 300.')

    def test_release_when_view_closes_and_reset_on_reopen(self):
        self.claim()
        self.publish()
        self.speak('zoom_in')
        self.view_open = False
        self.step(self.hud.children[0], {})
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.assertFalse([b for b, _ in self.live() if b.get('name') == 'aac_realm_sheet'])
        self.view_open = True
        self.claim()
        self.assertEqual(self.publish().speech, 'Reino de Noruega.')

    def test_character_sheet_takes_over_and_gives_focus_back(self):
        # Con F1 abierta, F2 no le quita el foco.
        self.e.values['aac_campaign_focus'] = 'character'
        self.e.values['aac_cs_open'] = 'yes'
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.e.values['aac_cs_open'] = ''
        # F1 abierta sobre F2 (Intro sobre el señor): F2 no vuelve a Campaña; F1 toma el foco desde «realm».
        import character_sheet as cs
        f1 = parse(cs.hud_widgets(SESSION)).children[0]
        self.claim()
        self.e.values['aac_cs_open'] = 'yes'
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.step(f1, {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>character_sheet')
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        # Run ad098774: al cerrar F1 con F2 abierta, F2 la toma directamente, sin «Campaña».
        # Run 9394d473: F1 se cierra un pulso antes de que Mi señorío conste abierto.
        self.e.values['aac_cs_alive'] = 'yes'
        self.e.values['aac_cs_open'] = ''
        self.view_open = False
        self.step(f1, {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.view_open = True
        self.e.values['aac_cs_alive'] = 'yes'
        # 0.3.6: cada hoja lee la apertura de las demás de su último pulso (open_now). F2 late
        # entre dos pulsos de F1: la toma antes de que F1 complete su segundo pulso de cierre.
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.step(f1, {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>realm_sheet')
        self.settle()
        self.assertEqual(self.publish().speech, 'Reino de Noruega.')
        # Sin otra hoja abierta, cerrar vuelve a Campaña.
        self.view_open = False
        self.step(self.hud.children[0], {})
        self.step(self.hud.children[0], {})
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')

    def test_decoder_contract_and_emitter(self):
        self.assertEqual(PARENTS['realm_sheet'], ['campaign'])
        self.assertIn(('realm', rs.OUTBOX), OUTBOXES)
        self.assertIn(rs.OUTBOX, campaign_emitter())
        self.assertIn('aac_mr_cursor', frontend((GAME/'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig')))
        base = f'{SESSION}|g|r|open|0|summary|scalar|-1|0|AAC_CATEGORY|Resumen|AAC_TAB|Dominio|AAC_TEXT|Hola'
        decoder = Decoder(SESSION, {}, realm_sheet=CATEGORIES)
        decoder.feed(f'Running console command: help help AACR1|{base.replace("summary", "otra")}|AAC_END| x'.encode())
        self.assertTrue(decoder.errors[0].startswith('AACR1: Categoría AACR1'))
        decoder = Decoder(SESSION, {}, character_sheet={'identity': 'fixed'})
        decoder.feed(f'Running console command: help help AACR1|{base}|AAC_END| x'.encode())
        self.assertEqual(decoder.errors, ['AACR1: AACR1 fuera del contrato instalado.'])

    def test_adapts_real_window_and_hud(self):
        source = (GAME/rs.SOURCE).read_text(encoding='utf-8-sig')
        adapted = rs.adapt_window(source, SESSION)
        self.assertTrue(adapted.startswith(source[:source.index('window_mass_directives')]))
        names = {b.get('name') for b in parse(adapted).descendants()}
        self.assertTrue({'aac_realm_sheet', 'aac_mr_work', 'aac_mr_domain_tree', 'aac_mr_tree_last'} <= names)
        hud = rs.adapt_hud((GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig'))
        self.assertIn("IsGameViewOpen('my_realm')", hud)
        with self.assertRaises(ValueError):
            rs.adapt_window(source.replace('[HoldingItem.OnClick]', '[NOP]'), SESSION)

    def test_engine_rejects_tabs_without_categories(self):
        with self.assertRaises(ValueError):
            Sheet(prefix='x_', root='R', focus='f', window='w', protocol='P', outbox='o', root_widget='r', identity="''",
                  opened='yes', categories=(Category('a', "'A'", (Scalar('s', "''"),)),),
                  tabs=(Tab('t', 'yes', "'T'"),), fixed_count=1, notices=())


if __name__ == '__main__':
    unittest.main()
