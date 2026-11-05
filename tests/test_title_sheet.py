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
from test_courtier_item import courtier  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


def character(name: str, ident: int, **values) -> Loose:
    return Loose(**{**dict(GetUINameNoTooltip=name, GetID=ident, IsValid=True, IsPlayer=False, GetRelationToString=lambda who: 'Vasallo',
                           GetRelationToStringExtended=lambda who: 'Vasallo tuyo',
                           GetPlayerDynastyRelationTooltip='Miembro de tu dinastía',
                           GetGovernment=Loose(IsType=lambda kind: False, HasRule=lambda rule: False),
                           # 0.6.12: el retrato (opinión e iconos de estado) y los datos del titular.
                           GetOpinionOf=lambda who: -14, IsPuppetOf=lambda who: False, IsTributaryOf=lambda who: False,
                           IsVassalOf=lambda who: False, GetDynastyHeadRelationFrame=lambda flag: 9, GetPlayerDynastyRelationFrame=9,
                           GetOpinionHeadingText=lambda who: 'Opinión sobre ti:', GetOpinionBreakdownText=lambda who: 'Rival -14',
                           GetHouse=Loose(), GetImprisonedBy=Loose(), GetPrimaryTitle=Loose(), IsLocalPlayer=False, IsAlive=True, PlayerHasHooksOrHookableSecrets=False, HookTooltip='',
                           ShouldShowDreadEffectIcon=False,
                           GetTopLiege=Loose(HasRealmLaw=lambda law: law == 'top_liege_redirected_to_border_wars_law',
                                             GetPrimaryTitle=Loose(GetTierAsNameNoTooltip='gran ducado')),
                           IsPlayerInteractionShown=lambda key: key == 'ecclesiastical_bestow_title_interaction',
                           IsPlayerInteractionValid=lambda key: False, GetPlayerInteractionTooltip=lambda key: 'No eres obispo',
                           IsPlayerInteractionShownAndCanPickTitle=lambda key, t: False), **values})


NOBODY = character('', 0, IsValid=False, GetRelationToString=lambda who: '')


def title(name: str, key: str, **values) -> Loose:
    base = dict(IsValid=True, GetNameNoTooltip=name, GetKey=key, GetRankConcept=name.split()[0], GetSpecialDescription='', GetID=hash(key) % 1000, HasHolder=True, IsPinned=False, GetCOADefaultTooltip=f'Tooltip de {name}',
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
                    'TitleItem.GetTitle': 'Title', 'TitleViewWindow.GetTitle.GetHolder': 'Character'}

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
                          OpenGameViewData=lambda *a: w.log.append(('view',) + a),
                          Localize=lambda key: {'TV_MY_TITLE': 'Tu título', 'TV_NO_CLAIM': 'No tienes derechos sobre este título',
                                                'CV_TOOLTIP_ME_BUTTON': 'Ver tu personaje',
                                                'ecclesiastical_bestow_title_interaction': 'Conceder título'}.get(key, key),
                          GetLawGroup=lambda key: Loose(GetName='Política de guerras fronterizas'),
                          GetLaw=lambda key: Loose(GetName='protección garantizada'))
        env['GetPlayer'] = w.player
        self.h = harness(self, ti, self.CONTEXTS, self.DATACONTEXTS, **env)
        self.h.e.values['aac_ti_open'] = 'yes'

    def read(self, count):
        return [self.h.speak('_down') for _ in range(count)]

    def test_opening_reads_the_title_its_holder_and_the_claim(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'title')
        self.assertEqual(h.speak(), 'Reino de Irlanda. Reino título.')
        lines = self.read(4)
        self.assertEqual(lines[0], 'Titular: Brian, Vasallo de tu liege, opinión -14.')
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
        for expected in ('Vasallos de iure del título', 'Duque Eadwin', 'Ducado de Leinster. Intro: abrir', 'Jura lealtad al título: Conde Cú'):
            self.assertIn(expected, text)
        h.speak('zoom_out')
        h.speak('zoom_in')
        self.assertIn('Duque Eadwin', h.speak('_down'))
        self.assertIn('Ducado de Leinster. Intro: abrir', h.speak('_down'))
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
        self.assertEqual(h.speak(), 'Ducado de Leinster. Ducado título.')
        self.assertEqual(h.speak('_down'), 'Aún no creado, sin titular.')
        text = '\n'.join(s for s in (h.speak('_down') for _ in range(3)) if s)
        self.assertNotIn('Titular:', text)
        self.assertNotIn('Arrendado', text)
        # Run cc6994f8: sin descripción de sucesión se oía «Sin texto».
        duchy.GetSuccessionDescription = ''
        h.settle()
        h.speak('zoom_in')
        self.assertTrue(h.speak('zoom_in').startswith('Sucesión. Donnchad'))
        w.view.GetLineOfSuccession = []
        h.settle()
        self.assertEqual(h.speak('zoom_out'), 'Vasallos y títulos de iure por debajo. Vasallos de iure del título.')
        self.assertEqual(h.speak('zoom_in'), 'Sucesión. Sin sucesión que mostrar.')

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
        # Run cc6994f8: el requisito de títulos de su nivel, cumplido, no se muestra (como en el juego).
        self.assertNotIn('Sin otro ducado', text)
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertIn(('popup', 'crear'), w.log)
        # Intro con la hoja con el foco no llega al botón nativo: lo desactiva la cesión.
        source = ti.SHEET.announce_native((GAME / ti.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertIn("aac_campaign_focus', 'title'", source)

    def test_changing_the_title_rereads_the_sheet(self):
        """Clic en un título de iure: la ventana cambia de título sin cerrarse y la hoja empieza de nuevo."""
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Reino de Irlanda. Reino título.')
        empire = self.w.empire
        empire.HasHolder, empire.GetHolder, empire.GetPreferredCapital = False, NOBODY, self.w.capital
        self.w.view.GetTitle = empire
        h.hud_pulse()
        h.settle()
        item = h.publish()
        self.assertIsNotNone(item)
        self.assertEqual((item.notice, item.text, item.category), ('open', 'Imperio de Britania. Imperio título', 'summary'))

    def test_unavailable_commands_keep_the_line_short_and_the_reason_in_the_detail(self):
        self.w.view.ShowUsurp = True
        self.w.view.GetUsurpTitleButtonTooltip = 'Usurpar el ducado. Advertencia. Faltan condados'
        self.valid = False
        h = self.h
        h.claim()
        for _ in range(3):
            h.speak('zoom_in')
        said = [h.speak('_down') for _ in range(6)]
        line = next(s for s in said if s and s.startswith('Usurpar'))
        self.assertEqual(line, 'Usurpar el título. No disponible, Mayús+V lee el motivo.')
        self.assertIn('Faltan condados', h.speak('_shift_v', IsShiftDown=True))

    def test_holder_data_border_wars_interactions_and_portraits(self):
        """0.6.12: lo que faltaba de la ventana (prueba del 24 de octubre de 2026, vistas de Munster y Desmond)."""
        h = self.h
        h.claim()
        for block, context in h.named('aac_ti_holder_guard'):
            h.step(block, context)
        h.settle()
        said = [h.speak('_down') for _ in range(3)]
        self.assertEqual(said[2], 'Política de guerras fronterizas de gran ducado: protección garantizada.')
        self.assertEqual(h.speak('_up'), said[1])
        self.assertEqual(h.speak('_up'), 'Titular: Brian, Vasallo de tu liege, opinión -14.')
        self.assertIn('Rival -14', h.speak('_shift_v', IsShiftDown=True))
        h.speak('zoom_in')
        line = h.speak('zoom_in')
        line += h.speak('_down') or ''
        self.assertIn('opinión -14', h.speak('_down') or line)
        h.speak('zoom_in')
        actions = [h.speak('_down') for _ in range(5)]
        self.assertIn('Tu personaje. Intro: abrir tu ficha.', actions)
        self.assertIn('Conceder título. No disponible, Mayús+V lee el motivo.', actions)
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'No eres obispo')
        h.press('confirm')
        self.assertEqual(h.e.values['aac_ti_said'], 'No eres obispo')

    def test_group_without_owner_says_how_many_titles(self):
        """0.6.11 (prueba del 24 de octubre de 2026): un grupo con «propiedad de» vacío se leía «Sin texto»."""
        self.w.view.GetVassalGroupItems[0].GetOwnedBy = ''
        h = self.h
        h.claim()
        h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), '1 título.')

    def test_title_close_yields_escape_to_the_claimants(self):
        """0.6.11: con los pretendientes abiertos, Escape cierra solo los pretendientes y el foco vuelve a la vista del título."""
        source = (GAME / ti.SOURCE).read_text(encoding='utf-8-sig')
        adapted = ti.adapt_window(source, '0' * 8)
        close = 'onclick = "[TitleViewWindow.CloseClaimants]"'
        at = adapted.index(close) + len(close)
        self.assertTrue(adapted[at:at + 80].startswith(" enabled = \"[Not(GetVariableSystem.HasValue('aac_cl_open', 'yes'))]\""))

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
        def claimant(name, ident, **values):
            return courtier(name, ident, **{**dict(GetUINameNotMeNoTooltip=name, GetDynastyHouseNameNoTooltip='Carthaigh',
                                                   GetOpinionOf=lambda other: 65, IsLocalPlayer=False), **values})
        self.claimants = [Obj(GetCharacter=claimant('Bébinn', 21, GetRelationToString=lambda who: 'Tu hija',
                                                    GetRelationToStringExtended=lambda who: 'Tu hija mayor'),
                              IsPressed=True, IsImplicit=False, IsAlly=False, IsAllyDesc='', GetMilitaryStrengthInfo=strength),
                          Obj(GetCharacter=claimant('Tadg', 22, IsTraveling=True, HasDynasty=False), IsPressed=False, IsImplicit=False,
                              IsAlly=True, IsAllyDesc='Es tu aliado', GetMilitaryStrengthInfo=strength),
                          Obj(GetCharacter=claimant('Brian', 23, GetOpinionOf=lambda other: -5), IsPressed=False, IsImplicit=True, IsAllyDesc='',
                              IsAlly=False, GetMilitaryStrengthInfo=strength)]
        parent = Loose(GetTitle=title('Gran ducado de Munster', 'd_munster'))
        window = Loose(GetClaimants=self.claimants, GetParent=parent)
        window.Close = None
        self.opened = []
        concepts = {'game_concept_pressed_claim_desc': 'Un derecho reivindicado se considera con fundamento jurídico.',
                    'game_concept_unpressed_claim_desc': 'Un derecho no reivindicado es legalmente endeble.',
                    'game_concept_implicit_claim_desc': 'Los derechos implícitos los dan los progenitores.'}
        env = environment((), self.opened, ClaimantsWindow=window, GetDataModelSize=len,
                          CloseGameView=lambda view: self.log.append(('closed', view)), Localize=lambda key: concepts.get(key, key),
                          ObjectsEqual=lambda a, b: a is b)
        env['GetPlayer'] = Loose(IsValid=True, GetID=1, MakeScope=Obj(Var=lambda key: Obj(GetValue=0)))
        self.h = harness(self, cl, self.CONTEXTS, self.DATACONTEXTS, **env)
        self.h.e.values['aac_cl_open'] = 'yes'

    def test_lists_the_claimants_with_their_kind_and_strength(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'claimants')
        self.assertEqual(h.speak(), 'Pretendientes al título Gran ducado de Munster: 3.')
        # 0.6.11: la tarjeta de la ventana: nombre, retrato (edad, parentesco, opinión, iconos), derecho y casa.
        self.assertEqual(h.speak('_down'), 'Bébinn, 28 años, Tu hija, opinión +65. Derecho reivindicado. Casa Carthaigh.')
        detail = h.speak('_shift_v', IsShiftDown=True)
        for expected in ('Tu hija mayor', 'Opinión sobre ti: Amistad +10', 'reivindicado se considera',
                         'Fuerza del pretendiente: 1200', 'Tu fuerza: 800'):
            self.assertIn(expected, detail)
        self.assertEqual(h.speak('_down'), 'Tadg, 28 años, Cortesano, opinión +65, viajando. Derecho no reivindicado, aliado tuyo, '
                                           'no es una amenaza.')
        self.assertIn('Es tu aliado', h.speak('_shift_v', IsShiftDown=True))
        self.assertEqual(h.speak('_down'), 'Brian, 28 años, Cortesano, opinión -5. Derecho implícito. Casa Carthaigh.')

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
