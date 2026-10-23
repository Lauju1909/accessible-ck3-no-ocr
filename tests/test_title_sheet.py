"""0.6.7: vista de un título (title_view_window, AACTI1) y la apertura desde la jerarquía de iure de la vista de condado."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import claimants_sheet as cl  # noqa: E402
import title_sheet as ti  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_county_sheet import Loose  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


def character(name: str, ident: int, **values) -> Loose:
    return Loose(**{**dict(GetUINameNoTooltip=name, GetID=ident, IsValid=True, IsPlayer=False, GetRelationToString=lambda who: 'Vasallo',
                           GetRelationToStringExtended=lambda who: 'Vasallo tuyo',
                           GetPlayerDynastyRelationTooltip='Miembro de tu dinastía',
                           GetGovernment=Loose(IsType=lambda kind: False, HasRule=lambda rule: False)), **values})


NOBODY = character('', 0, IsValid=False, GetRelationToString=lambda who: '')


def title(name: str, key: str, **values) -> Loose:
    base = dict(IsValid=True, GetNameNoTooltip=name, GetKey=key, GetID=hash(key) % 1000, HasHolder=True, IsPinned=False, GetCOADefaultTooltip=f'Tooltip de {name}',
                CanHaveClaim=True, IsLanded=False, IsLeasedOut=False, HasLaws=False, GetTierFrame=3, IsDestroyedOnSuccession=False,
                HasSuccessionOrder=lambda order: False, GetSuccessionDescription='Primogenitura. ', GetClaimStateFor=lambda who: 'Reclamación fuerte. ',
                GetHolder=character('Murchad', 2), CanPlayerCustomizeTitle=False, CanUseFindVassal=lambda who: False)
    return Loose(**{**base, **values})


class World:
    def __init__(self):
        self.log = []
        self.claims = {'k_ireland'}
        self.player = character('Alfred', 1, IsPlayer=True, MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), GetPrimaryTitle=Loose(GetTierFrame=2, GetDeJureLiege=None),
                                HasClaimOnTitle=lambda t: t.GetKey in self.claims)
        self.empire = title('Imperio de Britania', 'e_britannia')
        self.capital = title('Condado de Dublín', 'c_dubhlinn')
        self.duchy = title('Ducado de Leinster', 'd_leinster')
        self.kingdom = title('Reino de Irlanda', 'k_ireland', GetPreferredCapital=self.capital,
                             HasSuccessionOrder=lambda order: order == 'election')
        self.kingdom.GetHolder = character('Brian', 3, GetRelationToString=lambda who: 'Vasallo de tu liege')
        self.view = View(self)
        self.view.GetTitle = self.kingdom


def action(name):
    return property(lambda self: self.world.log.append(name))


class View(Loose):
    ToggleClaimants = action('claimants')
    ToggleHistory = action('history')
    OpenElection = action('election')
    GoToHolding = action('holding')
    Close = action('close')

    def __init__(self, world):
        super().__init__(world=world)


class TitleTests(unittest.TestCase):
    CONTEXTS = {'TitleViewWindow.GetLiegeItems': 'TitleItem', 'TitleViewWindow.GetVassalGroupItems': 'DeJureVassalGroupItem',
                'DeJureVassalGroupItem.GetTitleItems': 'TitleItem', 'TitleViewWindow.GetTitleAllegianceVassals': 'Character',
                'TitleViewWindow.GetLineOfSuccession': 'Character'}
    DATACONTEXTS = {'TitleViewWindow.GetTitle': 'Title', 'TitleViewWindow.GetTitle.GetPreferredCapital': 'Title',
                    'TitleViewWindow.GetHolding': 'Holding', "GetDecisionWithKey('nomad_higher_tier_title_decision')": 'Decision',
                    'TitleItem.GetTitle': 'Title'}

    def setUp(self):
        self.w = World()
        w, view = self.w, self.w.view
        view.GetLiegeItems = [Obj(GetTitle=w.empire)]
        view.GetVassalGroupItems = [Obj(GetOwnedBy='Duque Eadwin', GetTitleItems=[Obj(GetTitle=w.duchy)]),
                                    Obj(GetOwnedBy='Sin dueño', GetTitleItems=[Obj(GetTitle=w.capital)])]
        view.GetTitleAllegianceVassals = [character('Conde Cú', 5)]
        view.GetLineOfSuccession = [character('Donnchad', 6), character('Tadg', 7)]
        view.ShowAppointment = False
        view.GetDeJureDescription = 'Vasallos de iure del título.'
        view.GetNumberOfClaimants = 2
        view.GetTypeOfLanded = 'Condado'
        view.CanMakePrimary = view.CanAddLaws = view.ShowDestroy = view.ShowUsurp = False
        view.GetUsurpTitle = 'usurpar'
        view.GetUsurpTitleButtonTooltip = 'Sin casus belli'
        view.GetMinimumDeJureText = 'Mínimo de iure: 3 condados'
        self.opened = []
        self.valid = True
        env = environment((), self.opened, TitleViewWindow=view, StringIsEmpty=lambda text: text == '',
                          ObjectsEqual=lambda a, b: a is b, IsValidCommand=lambda c: self.valid, GetCommandDesc=lambda c: 'Sin oro',
                          CreateCommandPopup=lambda c: w.log.append(('popup', c)), Nor4=lambda *a: not any(a),
                          DataModelHasItems=lambda model: bool(model), IsNomad=lambda who: False,
                          GreaterThanOrEqualTo_int32=lambda a, b: number(a) >= number(b), HasViewHistory=True,
                          GetViewHistoryTooltip='Anterior', OpenFromViewHistory=lambda: w.log.append('back'),
                          DefaultOnCoatOfArmsClick=lambda ident: w.log.append(('title', ident)),
                          OpenTitleCustomizationWindow=lambda t: w.log.append('customize'),
                          OpenGameViewData=lambda *a: w.log.append(('view',) + a))
        env['GetPlayer'] = w.player
        self.h = harness(self, ti, self.CONTEXTS, self.DATACONTEXTS, **env)
        self.h.e.values['aac_ti_open'] = 'yes'

    def read(self, count):
        return [self.h.speak('_down') for _ in range(count)]

    def test_opening_reads_the_title_its_holder_and_the_claim(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'title')
        self.assertEqual(h.speak(), 'Reino de Irlanda.')
        lines = self.read(4)
        self.assertEqual(lines[0], 'Titular: Brian, Vasallo de tu liege.')
        self.assertIn('Reclamación fuerte', lines[1])
        self.assertIn('Parte de iure de Imperio de Britania. Intro: abrir el título', lines[2])
        self.assertIn('Capital de iure: Condado de Dublín. Intro: abrir el título', lines[3])

    def test_enter_on_a_dejure_title_and_on_the_capital_opens_its_view(self):
        h = self.h
        h.claim()
        self.read(3)
        h.press('confirm')
        self.assertEqual(self.w.log, [('title', hash('e_britannia') % 1000)])
        self.read(1)
        h.press('confirm')
        self.assertEqual(self.w.log[-1], ('title', hash('c_dubhlinn') % 1000))

    def test_enter_on_the_holder_opens_the_character_sheet_and_closes_the_window(self):
        """La hoja es un diálogo sobre F1: sin cerrar la ventana del título conservaría el foco (0.6.8)."""
        h = self.h
        h.claim()
        self.assertTrue(h.speak('_down').startswith('Titular: Brian'))
        h.press('confirm')
        self.assertEqual(self.opened, [3])
        self.assertIn('close', self.w.log)

    def test_vassals_category_lists_groups_and_opens_a_title(self):
        h = self.h
        h.claim()
        opening = h.speak('zoom_in')
        said = [h.speak('_down') for _ in range(5)]
        text = '\n'.join(s for s in [opening, *said] if s)
        for expected in ('Vasallos de iure del título', 'Duque Eadwin', 'Intro: abrir Ducado de Leinster', 'Jura lealtad al título: Conde Cú'):
            self.assertIn(expected, text)
        h.speak('zoom_out')
        h.speak('zoom_in')
        self.assertIn('Duque Eadwin', h.speak('_down'))
        self.assertIn('Intro: abrir Ducado de Leinster', h.speak('_down'))
        h.press('confirm')
        self.assertEqual(self.w.log[-1], ('title', hash('d_leinster') % 1000))

    def test_succession_reads_the_rule_the_election_and_the_line(self):
        h = self.h
        h.claim()
        h.speak('zoom_in')
        opening = h.speak('zoom_in')
        said = [h.speak('_down') for _ in range(4)]
        text = '\n'.join(s for s in [opening, *said] if s)
        for expected in ('Primogenitura', 'Elección del heredero', 'Donnchad', 'Tadg'):
            self.assertIn(expected, text)
        self.assertNotIn('se destruye', text)

    def test_title_without_holder_reads_without_touching_holder_data(self):
        w = self.w
        duchy = title('Ducado de Leinster', 'd_leinster', HasHolder=False, GetHolder=NOBODY, GetPreferredCapital=w.capital,
                      GetNameNoTooltip='Ducado de Leinster', IsBarony=False, IsNobleFamilyTitle=False, HasClericalRegion=False)
        w.view.GetTitle = duchy
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Ducado de Leinster.')
        self.assertEqual(h.speak('_down'), 'Aún no creado, sin titular.')
        text = '\n'.join(s for s in (h.speak('_down') for _ in range(3)) if s)
        self.assertNotIn('Titular:', text)
        self.assertNotIn('Arrendado', text)

    def test_create_the_title_needs_ctrl_enter_and_native_enter_is_ceded(self):
        w = self.w
        w.view.GetTitle = title('Ducado de Leinster', 'd_leinster', HasHolder=False, GetHolder=NOBODY, GetPreferredCapital=w.capital,
                                IsBarony=False, IsNobleFamilyTitle=False, HasClericalRegion=False)
        w.view.GetCreateTitle = 'crear'
        w.view.GetCreateTitleButtonTooltip = 'Te faltan condados'
        w.view.GetGainText = 'Ganas prestigio'
        w.view.HasEnoughCounties = True
        w.view.HasEnoughGold = False
        w.view.GetMinimumGoldText = 'Oro mínimo: 300'
        w.view.HasTitlesOfTier = True
        w.view.GetTitlesOfTierText = 'Sin otro ducado'
        h = self.h
        h.claim()
        h.speak('zoom_in')
        h.speak('zoom_in')
        h.speak('zoom_in')
        said = [h.speak('_down') for _ in range(8)]
        text = '\n'.join(s for s in said if s)
        self.assertIn('Mínimo de iure: 3 condados, cumplido', text)
        self.assertIn('Oro mínimo: 300, sin cumplir', text)
        self.assertIn('Crear el título: Ganas prestigio. Ctrl+Intro: pedir la confirmación', text)
        self.assertTrue(text.index('Crear el título') > 0)
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertIn(('popup', 'crear'), w.log)
        # Intro con la hoja con el foco no llega al botón nativo: lo desactiva la cesión.
        source = ti.SHEET.announce_native((GAME / ti.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertIn("aac_campaign_focus', 'title'", source)

    def test_changing_the_title_rereads_the_sheet(self):
        """Clic en un título de iure: la ventana cambia de título sin cerrarse y la hoja empieza de nuevo."""
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Reino de Irlanda.')
        empire = self.w.empire
        empire.HasHolder, empire.GetHolder, empire.GetPreferredCapital = False, NOBODY, self.w.capital
        self.w.view.GetTitle = empire
        h.hud_pulse()
        h.settle()
        item = h.publish()
        self.assertIsNotNone(item)
        self.assertEqual((item.notice, item.text, item.category), ('open', 'Imperio de Britania', 'summary'))

    def test_unavailable_commands_keep_the_line_short_and_the_reason_in_the_detail(self):
        self.w.view.ShowUsurp = True
        self.w.view.GetUsurpTitleButtonTooltip = 'Usurpar el ducado. Advertencia. Faltan condados'
        self.valid = False
        h = self.h
        h.claim()
        for _ in range(3):
            h.speak('zoom_in')
        said = [h.speak('_down') for _ in range(4)]
        line = next(s for s in said if s and s.startswith('Usurpar'))
        self.assertEqual(line, 'Usurpar el título. No disponible, Mayús+V lee el motivo.')
        self.assertIn('Faltan condados', h.speak('_shift_v', IsShiftDown=True))

    def test_registration_audit_and_layer(self):
        self.assertEqual(ti.SPEC.protocol, 'AACTI1')
        source = ti.SHEET.announce_native((GAME / ti.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(ti.SHEET.audit(source, GUI, BINDINGS), [])
        order = [s.focus for s in campaign_sheets.layer('dialog')]
        self.assertLess(order.index('title_election'), order.index('title'))
        self.assertLess(order.index('title'), order.index('house'))
        self.assertFalse(campaign_sheets.spec('title').gui_mode)


class ClaimantsTests(unittest.TestCase):
    CONTEXTS = {'ClaimantsWindow.GetClaimants': 'GuiClaimant'}
    DATACONTEXTS = {'GuiClaimant.GetCharacter': 'Character'}

    def setUp(self):
        self.log = []
        strength = Loose(GetRatioName='Más fuerte que tú', GetTargetTotal=1200, GetTargetAlliesCount=2, GetViewerTotal=800,
                         GetViewerAlliesCount=0, GetRatioDescription='Te superan.')
        self.claimants = [Obj(GetCharacter=character('Bébinn', 21, GetUINameNotMeNoTooltip='Bébinn'), IsPressed=True, IsImplicit=False,
                              IsAlly=False, GetMilitaryStrengthInfo=strength),
                          Obj(GetCharacter=character('Tadg', 22, GetUINameNotMeNoTooltip='Tadg'), IsPressed=False, IsImplicit=False,
                              IsAlly=True, GetMilitaryStrengthInfo=strength),
                          Obj(GetCharacter=character('Brian', 23, GetUINameNotMeNoTooltip='Brian'), IsPressed=False, IsImplicit=True,
                              IsAlly=False, GetMilitaryStrengthInfo=strength)]
        parent = Loose(GetTitle=title('Gran ducado de Munster', 'd_munster'))
        window = Loose(GetClaimants=self.claimants, GetParent=parent)
        window.Close = None
        self.opened = []
        env = environment((), self.opened, ClaimantsWindow=window, GetDataModelSize=len,
                          CloseGameView=lambda view: self.log.append(('closed', view)))
        self.h = harness(self, cl, self.CONTEXTS, self.DATACONTEXTS, **env)
        self.h.e.values['aac_cl_open'] = 'yes'

    def test_lists_the_claimants_with_their_kind_and_strength(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'claimants')
        self.assertEqual(h.speak(), 'Pretendientes al título Gran ducado de Munster: 3.')
        self.assertEqual(h.speak('_down'), 'Bébinn, derecho reivindicado.')
        detail = h.speak('_shift_v', IsShiftDown=True)
        self.assertIn('Fuerza del pretendiente: 1200', detail)
        self.assertIn('Tu fuerza: 800', detail)
        self.assertEqual(h.speak('_down'), 'Tadg, derecho no reivindicado, aliado tuyo, no es una amenaza.')
        self.assertEqual(h.speak('_down'), 'Brian, derecho implícito.')

    def test_enter_opens_the_character_sheet_and_closes_both_windows(self):
        h = self.h
        h.claim()
        h.speak('_down')
        h.press('confirm')
        self.assertEqual(self.opened, [21])
        self.assertIn(('closed', 'title_view_window'), self.log)

    def test_fixed_point_strength_is_converted_before_text(self):
        """GetTargetTotal y GetViewerTotal son CFixedPoint: IntToString directo no publicaba el detalle (Mayús+V mudo)."""
        text = cl.SHEET.window_widgets('0' * 8)
        for getter in ('GetTargetTotal', 'GetViewerTotal'):
            self.assertNotIn(f'IntToString(GuiClaimant.GetMilitaryStrengthInfo.{getter})', text)
            self.assertIn(f'IntToString(FixedPointToInt(GuiClaimant.GetMilitaryStrengthInfo.{getter}))', text)

    def test_no_expression_calls_a_function_on_a_promote(self):
        """0.6.8: ClaimantsWindow.GetParent.Close no cargaba («requires non const promote», crash al iniciar)."""
        import re
        text = cl.SHEET.window_widgets('0' * 8)
        self.assertNotIn('GetParent.Close', text)
        self.assertNotIn('GetParent]', text.replace('GetParent.GetTitle', ''))
        self.assertIsNone(re.search(r'onclick = "\[[A-Za-z]+\.Get[A-Za-z]+\.Close\]"', text))

    def test_registration_audit_and_layer(self):
        self.assertEqual(cl.SPEC.protocol, 'AACCL1')
        source = cl.SHEET.announce_native((GAME / cl.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(cl.SHEET.audit(source, GUI, BINDINGS), [])
        order = [s.focus for s in campaign_sheets.layer('dialog')]
        self.assertLess(order.index('claimants'), order.index('title'))
        self.assertIn('window_title_claimants.gui', (ROOT / 'tools/build_mod.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
