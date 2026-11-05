"""0.6.17: cultura (culture, AACCU1) y fe (faith, AACFH1)."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import character_sheet as cs  # noqa: E402
import culture_sheet as cu  # noqa: E402
import diverge_culture_sheet as dv  # noqa: E402
import faith_sheet as fh  # noqa: E402
import rite_creation_sheet as rc  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class Blank(str):
    """Dato que la prueba no simula: texto vacío que admite llamadas y atributos (Select_CString evalúa las dos ramas)."""

    def __new__(cls):
        return str.__new__(cls, '')

    def __call__(self, *arguments):
        return Blank()

    def __getattr__(self, name):
        return Blank()


class Loose(Obj):
    def __getattr__(self, name):
        return Blank()


def person(name: str, ident: int, **values) -> Loose:
    base = dict(GetUINameNoTooltip=name, GetID=ident, IsValid=True, IsAlive=True, IsFemale=False, GetAge=50, IsLocalPlayer=False,
                GetRelationToString=lambda other: '', GetRelationToStringExtended=lambda other: 'Tu vasallo')
    return Loose(**{**base, **values})


NOBODY = Loose(IsValid=False)


def pillar(name: str, **values) -> Loose:
    return Loose(GetNameNoTooltip=name, GetEffectDescription=lambda c: f'Efecto de {name}', HasEffectDescription=lambda c: True,
                 GetDescription=lambda c: f'Descripción de {name}', **values)


class CultureTests(unittest.TestCase):
    CONTEXTS = {'CultureWindow.GetCultureTraditions': 'GuiCultureTradition', 'CultureWindow.GetCultureEras': 'GuiCultureEra',
                'CultureWindow.GetSelectedCultureEra.GetCultureEraGroups': 'GuiCultureEraGroup',
                'GuiCultureEraGroup.GetInnovations': 'GuiCultureInnovation'}
    DATACONTEXTS = {'GuiCultureTradition.GetTradition': 'CultureTradition', 'GuiCultureEra.GetCultureEra': 'CultureEra',
                    'GuiCultureInnovation.GetCultureInnovation': 'CultureInnovation', 'Culture.GetEthos': 'CulturePillar',
                    'Culture.GetHeritage': 'CulturePillar', 'Culture.GetMartial': 'CulturePillar', 'Culture.GetLanguage': 'CulturePillar',
                    'Culture.GetCultureHead': 'Character', 'Culture.GetFascination': 'CultureInnovation',
                    'Culture.GetSpread': 'CultureInnovation', 'CultureWindow.GetNextSpreadInnovation': 'CultureInnovation',
                    'Culture.GetReformation': 'CultureReformation', 'CultureWindow.GetSelectedCultureEra.GetCultureEra': 'CultureEra'}

    def setUp(self):
        self.opened, self.log = [], []
        log = self.log
        self.head = person('Muiredach', 7, GetAge=44)
        self.player_culture = Loose(GetHeritage=pillar('Gaélica'), GetLanguage=pillar('Irlandés'))
        self.culture = Loose(
            GetNameNoTooltip='Irlandesa', GetPlayerRelationString='Cultura de tus vasallos', GetCreationString='Creada en 700',
            GetNumberOfCharacters=120, GetNumberOfCounties=9, GetNumberOfRulers=12, HasCultureHead=True, GetCultureHead=self.head,
            GetAcceptance=lambda other: 50, GetAcceptanceDiff=lambda other: 0.25, GetYearlyAcceptanceChangeDesc=lambda other: 'Sube',
            GetAcceptanceBaselineDesc=lambda other: 'Base', GetAcceptanceChangelog=lambda other: 'Historia', GetNoHeadReason='',
            IsReforming=False, GetEthos=pillar('Comunitario'), GetHeritage=pillar('Gaélica'), GetLanguage=pillar('Irlandés'),
            GetMartial=pillar('Hombres de armas'), GetTraditions=[1, 2, 3], GetMaxNumberOfTraditions=4,
            GetMaxNumberOfTraditionsBreakdown='Base 4', HasFascination=False, HasSpread=False,
            GetCultureEra=Loose(GetNameNoTooltip='Tribal'), GetID=5)
        self.culture.__dict__['Self'] = self.culture
        self.player_culture.__dict__['Self'] = self.player_culture
        self.culture.GetHeritage.Self = self.player_culture.GetHeritage.Self = self.culture.GetHeritage
        self.player = Loose(GetCulture=self.player_culture, GetID=1, GetRite=Loose(), GetFaith=Loose(),
                            MakeScope=Obj(Var=lambda key: Obj(GetValue=0)))
        self.player.__dict__['Self'] = self.player
        self.traditions = [Loose(IsEmpty=False, GetTradition=Loose(GetNameNoTooltip='Hospitalidad',
                                                                   GetEffectDescription=lambda c: 'Más opinión',
                                                                   GetDescription=lambda c: 'Cálido')),
                           Loose(IsEmpty=True, GetTradition=Loose(GetNameNoTooltip='')),
                           Loose(IsEmpty=False, GetTradition=Loose(GetNameNoTooltip='Hermandad', GetEffectDescription=lambda c: 'Más clanes',
                                                                   GetDescription=lambda c: 'Fuertes'))]
        self.eras = [Loose(GetCultureEra=Loose(GetNameNoTooltip='Tribal', IsActive=True, GetNumberOfActiveInnovations=3,
                                               GetNumberOfInnovations=5), IsSelected=True),
                     Loose(GetCultureEra=Loose(GetNameNoTooltip='Alto medieval', IsActive=False, GetNumberOfActiveInnovations=0,
                                               GetNumberOfInnovations=6), IsSelected=False)]
        self.selected = Loose(GetCultureEra=self.eras[0].GetCultureEra, GetCultureEraGroups=[])
        window = Loose(GetCultureEras=self.eras, GetCultureTraditions=self.traditions, GetSelectedCultureEra=self.selected,
                       IsInReformationMode=False, CanPredictNextSpread=False, ShouldShowMyCultureInfo=False,
                       GetCultureHeadInfo=lambda who: 'Tu influencia sobre la cultura es alta',
                       GetMyCultureInfo=lambda who: 'Tu cultura', GetCulture=self.culture,
                       Close=lambda: None)
        window.__dict__['Close'] = None
        self.window = window
        for era in self.eras:
            era.__dict__['Select'] = None
        self.h = harness(
            self, cu, self.CONTEXTS, self.DATACONTEXTS, **environment(
                (), self.opened, CultureWindow=window, Culture=self.culture, GetPlayer=self.player,
                HasDlcFeature=lambda name: True, ObjectsEqual=lambda a, b: a is b, StringIsEmpty=lambda v: v == '', HasViewHistory=False,
                NotEqualTo_CFixedPoint=lambda a, b: number(a) != 0, GreaterThan_CFixedPoint=lambda a, b: number(a) > 0,
                Multiply_CFixedPoint=lambda a, b: number(a) * number(b), FixedPointToInt=lambda v: int(round(number(v)))))
        self.h.e.values['aac_cu_open'] = 'yes'

    def test_reads_the_culture_with_its_acceptance_and_head(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'culture')
        self.assertEqual(h.speak(), 'Cultura Irlandesa. Cultura de tus vasallos. Creada en 700.')

    def test_reads_in_the_order_of_the_window_with_the_head_at_the_bottom(self):
        h = self.h
        h.claim()
        h.speak()
        self.assertEqual(h.speak('_down'), 'Aceptación: 50%, variación +0,25.')
        self.assertEqual(h.speak('_down'), 'Etos: Comunitario.')
        self.assertEqual(h.speak('_down'), 'Pilares culturales.')
        self.assertEqual(h.speak('_down'), 'Herencia Gaélica, distinta de la tuya.')
        self.assertTrue(h.speak('_shift_v', IsShiftDown=True).startswith('CULTURE_PILLAR_TOOLTIP_HERITAGE_DIFF'))
        self.assertTrue(h.speak('_down').startswith('Idioma de la cultura Irlandés'))
        self.assertEqual(h.speak('_down'), 'Marcialidad: Hombres de armas.')
        self.assertEqual(h.speak('_down'), 'Estética Irlandesa.')
        self.assertEqual(h.speak('_down'), 'Tradiciones: 3/4.')
        self.assertEqual(h.speak('_down'), 'Hospitalidad.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Más opinión. Cálido')
        # La tradición vacía no se lee: la siguiente es la tercera.
        self.assertEqual(h.speak('_down'), 'Hermandad.')
        # Debajo de las tradiciones y los botones, el líder cultural; no es tu cultura: solo recuerda quién puede cambiar la fascinación.
        said = h.speak('_down')
        self.assertEqual(said, 'Líder cultural: Muiredach, 44 años. CULTURE_WINDOW_NOT_CULTURE_HEAD_INFO. Intro: abrir su ficha.')
        h.press('confirm')
        self.assertEqual(self.opened, [7])

    def test_own_culture_shows_the_head_info_and_the_buttons(self):
        self.culture.__dict__['CanDiverge'] = True
        self.player.__dict__['GetCulture'] = self.culture
        self.window.__dict__['GetCultureHeadInfo'] = lambda who: 'Tiene el mayor número de condados irlandeses en su señorío (4)'
        self.window.__dict__['ShouldShowMyCultureInfo'] = True
        self.window.__dict__['GetMyCultureInfo'] = lambda who: 'Tienes 1 condados irlandeses en tu señorío'
        h = self.h
        h.claim()
        h.speak()
        said = []
        for _ in range(12):
            said.append(h.speak('_down'))
        self.assertIn('Divergir cultura. Intro: abrir.', said)
        self.assertEqual(said[-1], 'Líder cultural: Muiredach, 44 años. Tiene el mayor número de condados irlandeses en su señorío (4). '
                                   'Tienes 1 condados irlandeses en tu señorío. Intro: abrir su ficha.')

    def test_eras_select_with_enter_and_innovations_choose_with_control_enter(self):
        log = self.log
        era_one = self.eras[1]
        era_one.__dict__['Select'] = None
        self.h.e.environment['GuiCultureEra'] = Loose(Select=lambda: log.append('select'))
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        said = h.speak('zoom_in')
        self.assertEqual(said, 'Innovaciones (Tribal). Innovaciones de la cultura Irlandesa por era.')
        self.assertEqual(h.speak('_down'), 'Tribal, alcanzada, 3 de 5 innovaciones. Seleccionada.')
        self.assertEqual(h.speak('_down'), 'Alto medieval, aún no alcanzada, 0 de 6 innovaciones. Intro: ver sus innovaciones.')
        self.assertEqual(h.speak('_down'), 'Sin fascinación actual.')
        self.assertEqual(h.speak('_down'), 'Sin difusión cultural actual.')

    def test_innovations_of_the_selected_era_are_grouped_and_chosen_with_control_enter(self):
        log = self.log

        class Innovation(Loose):
            @property
            def SelectAsFascination(self):
                log.append('fascination')

        innovation = Innovation(GetNameNoTooltip='Hombres de armas', IsActive=False, CanPlayerSetAsFascination=True, IsFascination=False,
                                GetInnovationState='En progreso', GetProgress=40, HasSpreadMarker=False,
                                GetType=Loose(GetName='Hombres de armas', GetDescription='Soldados profesionales',
                                              GetEffectsDesc=lambda culture, player: 'Más soldados'),
                                GetBonusProgressDescription='', CanGainProgress=True, GetCantGainProgressReason='')
        blocked = Innovation(GetNameNoTooltip='Castillos', IsActive=True, CanPlayerSetAsFascination=False, IsFascination=False,
                             GetInnovationState='Desbloqueada', GetProgress=100, HasSpreadMarker=False,
                             GetType=Loose(GetName='Castillos', GetDescription='Piedra', GetEffectsDesc=lambda culture, player: ''),
                             GetBonusProgressDescription='', CanGainProgress=True, GetCantGainProgressReason='')
        self.selected.__dict__['GetCultureEraGroups'] = [
            Loose(GetName='Cultura marcial', HasInnovations=True,
                  GetInnovations=[Loose(GetCultureInnovation=innovation), Loose(GetCultureInnovation=blocked)]),
            Loose(GetName='Cultura vacía', HasInnovations=False, GetInnovations=[])]
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        for _ in range(8):
            said = h.speak('_down')
            if said.startswith('Cultura marcial'):
                break
        self.assertEqual(said, 'Cultura marcial (2 innovaciones).')
        self.assertEqual(h.speak('_down'), 'Hombres de armas, En progreso, progreso 40%. Ctrl+Intro: elegir como fascinación.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Soldados profesionales. Más soldados')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(log, ['fascination'])
        self.assertEqual(h.announce(), 'Fascinación: Hombres de armas.')
        # Una innovación ya desbloqueada no se puede elegir: Ctrl+Intro dice por qué.
        self.assertEqual(h.speak('_down'), 'Castillos, desbloqueada, progreso 100%.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(log, ['fascination'])
        self.assertEqual(h.announce(), 'Ya está desbloqueada.')

    def test_control_home_and_end_jump_to_the_edges_of_the_section(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('_down')
        h.press('_ctrl_end', IsCtrlDown=True)
        self.assertTrue(h.speak().startswith('Líder cultural: Muiredach'))
        h.press('_ctrl_home', IsCtrlDown=True)
        self.assertEqual(h.speak(), 'Cultura Irlandesa. Cultura de tus vasallos. Creada en 700.')
        h.speak('zoom_in')
        h.press('_ctrl_end', IsCtrlDown=True)
        self.assertTrue(h.speak().startswith('Líder cultural: Muiredach'))
        h.press('_ctrl_home', IsCtrlDown=True)
        self.assertEqual(h.speak(), 'Innovaciones de la cultura Irlandesa por era.')

    def test_registry_and_contract(self):
        spec = campaign_sheets.spec('culture')
        self.assertEqual((spec.protocol, spec.prefix, spec.layer), ('AACCU1', 'aac_cu_', 'dialog'))
        self.assertEqual(cu.contract()['categories'], {'overview': 'fixed', 'innovations': 'fixed'})
        spec = campaign_sheets.spec('faith')
        self.assertEqual((spec.protocol, spec.prefix, spec.layer), ('AACFH1', 'aac_fh_', 'dialog'))
        self.assertEqual(list(fh.contract()['categories']), ['rite', 'people', 'tenets', 'virtues', 'doctrines', 'actions', 'sites', 'orders'])
        # Desde la fe se abre la vista de un título (órdenes sagradas): el título va antes y gana el foco.
        order = [s.focus for s in campaign_sheets.layer('dialog')]
        self.assertLess(order.index('title'), order.index('faith'))
        self.assertLess(order.index('title'), order.index('culture'))

    def test_f1_opens_the_rite_and_the_culture_with_enter(self):
        rows = {s.key: s for s in cs.SHEET.segments}
        self.assertEqual(rows['faith'].action.action, "OpenGameViewData('faith', Rite.Self)")
        self.assertEqual(rows['faith'].context, 'CharacterWindow.GetCharacter.GetRite')
        self.assertEqual(rows['culture'].action.action, "OpenGameViewData('culture_window', Culture.GetID)")
        self.assertEqual(rows['culture'].context, 'CharacterWindow.GetCharacter.GetCulture')
        self.assertIn('Intro para abrir', rows['faith'].text)
        self.assertIn('Intro para abrir', rows['culture'].text)


class FaithTests(unittest.TestCase):
    CONTEXTS = {'Faith.GetChallengers': 'Challenger', 'FaithWindow.GetCoreTenetItems': 'TenetItem',
                'FaithWindow.GetDoctrineCategoryItems': 'DoctrineCategoryItem',
                'DoctrineCategoryItem.GetDoctrineGroupItems': 'DoctrineGroupItem', 'FaithWindow.GetVirtues': 'VirtueOrSinItem',
                'FaithWindow.GetSins': 'VirtueOrSinItem', 'FaithWindow.GetSelectedRiteHolySiteItems': 'HolySiteItem',
                'FaithWindow.GetOtherRiteHolySiteItems': 'HolySiteItem', 'FaithWindow.GetOtherFaithHolySiteItems': 'HolySiteItem',
                'FaithWindow.GetHolyOrders': 'HiredTroopItem'}
    DATACONTEXTS = {'Faith.GetReligiousHead': 'Character', 'Rite.GetHeadOfRite': 'Character', 'Challenger.GetChallengerTitle.GetHolder': 'Character',
                    'TenetItem.GetTenet': 'TenetType', 'TenetItem.GetFaith': 'Faith', 'TenetItem.GetRite': 'Rite',
                    'DoctrineGroupItem.GetSelectedDoctrineItem.GetDoctrine': 'DoctrineType', 'VirtueOrSinItem.GetTrait': 'Trait',
                    'HolySiteItem.GetHolySite': 'HolySite', 'GetPlayer': 'Character',
                    'HiredTroopItem.GetHolyOrder': 'HolyOrder'}

    def setUp(self):
        self.opened, self.log = [], []
        self.pope = person('Papa Nicolás', 11, GetAge=70)
        self.rite = Loose(GetNameNoTooltip='Rito romano', IsMain=True, GetDescription='El rito de Roma.', IsVisibleInGui=True,
                          GetHeadOfRite=NOBODY, HasDoctrine=lambda doctrine: True, GetFaith=Loose(GetHeresyThreshold=0.7, GetAdjectiveNoTooltip='católica'),
                          GetRelationNameTo=lambda other: 'fieles', GetAdherentNamePluralNoTooltip='romanos')
        self.faith = Loose(GetNameNoTooltip='Católica', GetAdjectiveNoTooltip='católica', IsUnreformed=False, GetFervor=62,
                           GetYearlyFervorChange=0.4, GetYearlyFervorChangeDesc='Más prestigio', GetFervorChangelog='Cruzada',
                           GetNumberOfFollowers=900, GetNumberOfCountiesOfFaith=44, GetRites=[1], GetChallengers=[],
                           GetReligion=Loose(GetAdjectiveNoTooltip='cristiana'), GetReligiousHead=self.pope,
                           HasDoctrineByKey=lambda key: False, HasTenetStatus=lambda tenet, status: False)
        self.player = Loose(GetRite=self.rite, GetFaith=self.faith, GetSpiritualFulfillment=1.5, GetID=1,
                            GetSpiritualFulfillmentLevelWithTooltip='Devoto', MakeScope=Obj(Var=lambda key: Obj(GetValue=0)))
        self.player.__dict__['Self'] = self.player
        self.tenet = Loose(IsValid=True, GetBaseNameNoTooltip='Comunión', GetFaithEffectsDescription=lambda rite: 'Efectos de la comunión',
                           GetDescription=lambda rite: 'Se comparte el pan')
        self.doctrine = Loose(GetNameNoTooltip=lambda faith: 'Primogenitura', GetEffectsDescription=lambda rite: 'Sin ley',
                              GetDescription=lambda faith: 'Hereda el mayor', HasDoctrine=None)
        self.doctrine.__dict__['GetNameNoTooltip'] = lambda faith: 'Clero casado'
        group = Loose(GetGroupType=Loose(GetName=lambda faith: 'Clero'), GetSelectedDoctrineItem=Loose(GetDoctrine=self.doctrine,
                                                                                                          GetDivergence=0.1))
        self.window = Loose(
            GetCoreTenetItems=[Loose(GetTenet=self.tenet, GetFaith=self.faith, GetRite=self.rite, GetDivergence=0.0),
                               Loose(GetTenet=Loose(IsValid=False), GetFaith=self.faith, GetRite=self.rite, GetDivergence=0.0)],
            GetDoctrineCategoryItems=[Loose(GetCategoryType=Loose(GetName='Doctrinas principales', IsVisible=True),
                                            GetDoctrineGroupItems=[group]),
                                      Loose(GetCategoryType=Loose(GetName='Oculta', IsVisible=False), GetDoctrineGroupItems=[])],
            GetVirtues=[Loose(GetTrait=Loose(GetNameNoTooltipWithDefault=lambda who: 'Casto'), GetFullDescription='Vive en castidad')],
            GetSins=[Loose(GetTrait=Loose(GetNameNoTooltipWithDefault=lambda who: 'Lujurioso'), GetFullDescription='Peca de lujuria')],
            GetSelectedRiteHolySiteItems=[Loose(GetHolySite=Loose(GetNameNoTooltip='Roma', IsActive=True, GetEffectDesc=lambda faith: '+1 piedad',
                                                                   GetCounty=Loose(HasHolder=True),
                                                                   GetController=Loose(GetRite=self.rite)),
                                                IsEminent=True, IsHeldByFaith=True)],
            GetOtherRiteHolySiteItems=[], GetOtherFaithHolySiteItems=[], HasAnyHolySites=True,
            GetHolyOrders=[Loose(GetHolyOrder=Loose(GetNameNoTooltip='Hospitalarios', IsMilitary=False, GetLeasedTitles=[1, 2], GetDivergence=0,
                                                GetRite=Loose(GetNameNoTooltip='Rito romano')))])
        self.h = harness(
            self, fh, self.CONTEXTS, self.DATACONTEXTS, **environment(
                (), self.opened, FaithWindow=self.window, Faith=self.faith, Rite=self.rite, GetPlayer=self.player,
                ObjectsEqual=lambda a, b: a is b, StringIsEmpty=lambda v: v == '', IsDataModelEmpty=lambda model: not model,
                CalcDivergenceScore=lambda rite: 0.2, CalcDivergencePercent=lambda rite: 0.2,
                GreaterThanOrEqualTo_CFixedPoint=lambda a, b: number(a) >= number(b), HasViewHistory=False,
                GreaterThan_CFixedPoint=lambda a, b: number(a) > number(b), LessThan_CFixedPoint=lambda a, b: number(a) < number(b),
                Multiply_CFixedPoint=lambda a, b: number(a) * number(b), FixedPointToInt=lambda v: int(round(number(v))),
                DataModelHasItems=lambda model: bool(model),
                ToggleGameViewData=lambda view, what: self.log.append((view, what.GetNameNoTooltip)),
                OpenGameViewData=lambda view, what: self.log.append((view, 'selected'))))
        self.h.e.values['aac_fh_open'] = 'yes'

    def test_reads_the_rite_and_its_faith(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'faith')
        self.assertEqual(h.speak(), 'Rito romano. Rito principal. Tu rito.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'El rito de Roma.')
        self.assertEqual(h.speak('_down'), 'Fe católica.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Familia cristiana. Organizada. 900 practicantes en 44 condados')
        self.assertEqual(h.speak('_down'), 'Fervor: 62 %, en aumento.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Más prestigio. Cruzada')
        self.assertEqual(h.speak('_down'), 'No hay ritos separados.')
        self.assertEqual(h.speak('_down'), 'Realización espiritual: Devoto. Intro: ver tus creencias personales.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Puntos: 1,5')
        # 0.7.2: Intro pulsa el botón de las creencias personales (button_personal_beliefs).
        h.press('confirm')
        self.assertEqual(self.log[-1][0], 'personal_beliefs_window')

    def test_a_separate_heretical_rite_shows_its_divergence_and_how_it_is_seen(self):
        self.rite.__dict__.update(IsMain=False, GetNameNoTooltip='Rito galo', GetHeadOfRite=person('Obispo Galo', 12))
        self.faith.__dict__['GetRites'] = [1, 2, 3]
        self.player.__dict__['GetFaith'] = Loose()
        self.h.e.environment['GreaterThanOrEqualTo_CFixedPoint'] = lambda a, b: True
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Rito galo. Rito separado. Rito herético. Tu rito.')
        self.assertEqual(h.speak('_down'), 'Fe católica.')
        self.assertEqual(h.speak('_down'), 'Fervor: 62 %, en aumento.')
        self.assertEqual(h.speak('_down'), 'Divergencia de rito: 20%.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Divergencia: 0,2. Umbral de herejía: 0,7. El rito es herético')
        self.assertEqual(h.speak('zoom_in').split('. ')[0], 'Cabezas y aspirantes')

    def test_control_home_and_end_jump_to_the_edges_of_the_section(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        h.speak('zoom_in')
        h.speak('zoom_in')
        h.speak('zoom_in')
        h.press('_ctrl_end', IsCtrlDown=True)
        self.assertEqual(h.speak(), 'Clero: Clero casado.')
        h.press('_ctrl_home', IsCtrlDown=True)
        self.assertEqual(h.speak(), 'Doctrinas principales.')

    def test_actions_open_the_rite_creation_view(self):
        self.window.__dict__.update(CanEditRite=True, CanCreateRite=True)
        self.player.__dict__['IsValid'] = True
        h = self.h
        h.claim()
        h.speak()
        for _ in range(5):
            said = h.speak('zoom_in')
        self.assertEqual(said, 'Acciones. Modificar rito. Intro: abrir.')
        self.assertEqual(h.speak('_down'), 'Crear rito separado de la fe católica. Intro: abrir.')
        h.press('confirm')
        self.assertEqual(self.log, [('rite_creation', 'selected')])

    def test_f1_has_control_home_and_end(self):
        self.assertIn('_ctrl_home', cs.SHEET.window_widgets('x'))
        self.assertIn('_ctrl_end', cs.SHEET.window_widgets('x'))

    def test_people_open_their_sheet_and_close_the_window(self):
        closed = []
        self.window.__dict__['Close'] = None
        self.h.e.environment['FaithWindow'] = type('Window', (Loose,), {'Close': property(lambda self: closed.append('close'))})(
            **{k: v for k, v in self.window.__dict__.items() if k not in ('Close', 'Self')})
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        h.press('confirm')
        self.assertEqual(self.opened, [11])
        self.assertEqual(closed, ['close'])

    def test_challengers_open_their_sheet_and_close_the_window(self):
        closed = []
        challenger = person('Antipapa Clemente', 13, GetRite=self.rite)
        self.faith.__dict__['GetChallengers'] = [Loose(GetChallengerTitle=Loose(GetHolder=challenger))]
        window_values = {k: v for k, v in self.window.__dict__.items() if k not in ('Close', 'Self')}
        self.h.e.environment['FaithWindow'] = type('Window', (Loose,), {'Close': property(lambda self: closed.append('close'))})(**window_values)
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        h.speak('_down')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Aspirante a cabeza de la fe: Antipapa Clemente, 50 años. Intro: abrir su ficha.')
        h.press('confirm')
        self.assertEqual(self.opened, [13])
        self.assertEqual(closed, ['close'])

    def test_tenets_virtues_doctrines_sites_and_orders(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        self.assertEqual(h.speak('zoom_in'), 'Preceptos centrales. Comunión.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efectos de la comunión. Se comparte el pan')
        # El hueco sin precepto no se lee.
        self.assertEqual(h.speak('_down'), 'Comunión.')
        # Como en la ventana: pecados a la izquierda, virtudes a la derecha, y después las doctrinas.
        self.assertEqual(h.speak('zoom_in'), 'Pecados y virtudes. Pecado: Lujurioso. 1 de 1.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Peca de lujuria')
        self.assertEqual(h.speak('_down'), 'Virtud: Casto.')
        self.assertEqual(h.speak('zoom_in'), 'Doctrinas. Doctrinas principales.')
        self.assertEqual(h.speak('_down'), 'Clero: Clero casado.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Sin ley. Hereda el mayor')
        self.assertEqual(h.speak('zoom_in'), 'Acciones. Sin acciones disponibles.')
        said = h.speak('zoom_in')
        self.assertEqual(said, 'Lugares sagrados. Lugares sagrados de la fe católica en manos de los romanos.')
        site = h.speak('_down')
        self.assertEqual(site, 'Roma. Lugar sagrado eminente. En posesión del Rito romano. Intro: ver el lugar sagrado.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), '+1 piedad')
        h.press('confirm')
        self.assertEqual(self.log, [('holy_site', 'Roma')])
        self.assertEqual(h.speak('zoom_in'), 'Órdenes militares. Hospitalarios, orden monástica, rito Rito romano, divergencia 0, 2 posesiones. Intro: ver su título. 1 de 1.')


class DivergeTests(unittest.TestCase):
    CONTEXTS = {'DivergenceWindow.GetPossibleEthos': 'CulturePillar', 'DivergenceWindow.GetPossibleLanguage': 'CulturePillar',
                'DivergenceWindow.GetPossibleHeritage': 'CulturePillar', 'DivergenceWindow.GetPossibleMartial': 'CulturePillar',
                'DivergenceWindow.GetPossibleAesthetics': 'CultureAesthetics', 'DivergenceWindow.GetTraditions': 'CultureTradition',
                **{f"DivergenceWindow.GetTraditionGrouping('{n}').GetPossibleTraditions": 'CultureTradition'
                   for n in ('realm', 'combat', 'societal', 'ritual', 'regional')}}

    def setUp(self):
        self.log = []
        log = self.log

        class Window(Loose):
            @property
            def DivergeCulture(self):
                log.append('diverge')

            @property
            def Close(self):
                log.append('close')

            @property
            def ClearSelectedTradition(self):
                log.append('clear')

        def pil(name, ok=True, chosen=False):
            return Loose(GetNameNoTooltip=name, ok=ok, chosen=chosen, GetEffectDescription=lambda c: 'Efecto ' + name,
                         HasEffectDescription=lambda c: True, GetDescription=lambda c: 'Descripción ' + name)

        def tradition(name, cost, ok=True):
            return Loose(GetNameNoTooltip=name, cost=cost, ok=ok, GetEffectDescription=lambda c: 'Efecto ' + name,
                         GetDescription=lambda c: 'Descripción ' + name)

        self.ceremonial, self.warlike = pil('Ceremoniosa', chosen=True), pil('Belicosa', ok=False)
        self.pastores, self.poesia = tradition('Pastores', '10 de oro'), tradition('Poesía refinada', '20 de oro')
        self.hospitalidad = tradition('Hospitalidad', '5 de oro', ok=False)
        categories = {'realm': 'cat_realm', 'combat': 'cat_combat', 'societal': 'cat_societal', 'ritual': 'cat_ritual',
                      'regional': 'cat_regional'}
        self.current = ['cat_realm']
        groupings = {key: Loose(GetGroupingName=key.capitalize(), GetCategory=cat,
                                GetPossibleTraditions=[self.hospitalidad, self.poesia] if key == 'realm' else [])
                     for key, cat in categories.items()}
        window = Window(
            GetNewCultureName='desmondiano', GetPossibleEthos=[self.ceremonial, self.warlike], GetPossibleLanguage=[pil('goidélico')],
            GetPossibleHeritage=[pil('goidélica')], GetPossibleMartial=[pil('Solo hombres')],
            GetPossibleAesthetics=[Loose(GetName='irlandesa', GetDesc='Estética irlandesa')], GetTraditions=[self.pastores, self.poesia],
            HasPillar=lambda p: p.chosen, CanPickPillar=lambda p: p.ok, GetPickPillarBlockers=lambda p: '' if p.ok else 'Ya hay una ética',
            SetPillar=lambda p: log.append(('pillar', p.GetNameNoTooltip)), HasAesthetic=lambda a: False,
            SetAesthetic=lambda a: log.append(('aesthetic', a.GetName)),
            CanPickTradition=lambda t: t.ok, GetPickTraditionBlockers=lambda t: '' if t.ok else 'Incompatible', GetTraditionCost=lambda t: t.cost,
            GetTraditionCostBreakdown=lambda t: 'Base ' + t.cost, SetSelectedTradition=lambda t: log.append(('select', t.GetNameNoTooltip)),
            GetSelectedTradition=self.pastores, GetTraditionGrouping=lambda key: groupings[key],
            HasTraditionCategory=lambda cat: cat == self.current[0], SetTraditionCategory=lambda cat: self.current.__setitem__(0, cat),
            ReplaceTradition=lambda t: log.append(('replace', t.GetNameNoTooltip)),
            CanDiverge=False, GetDivergeBlockers='No se ha cambiado el pilar cultural', GetDivergeCostString='100 de oro', CanPayCost=True,
            GetDivergeCostBreakdown='Base 100')
        self.window = window
        culture = Loose(GetNameNoTooltip='irlandesa', GetID=5, GetName='Irlandesa', GetCollectiveNounNoTooltip='irlandeses')
        self.player = Loose(GetCulture=culture, GetID=1, MakeScope=Obj(Var=lambda key: Obj(GetValue=0)))
        self.h = harness(
            self, dv, self.CONTEXTS, {}, **environment(
                (), [], DivergenceWindow=window, Culture=culture, GetPlayer=self.player, ObjectsEqual=lambda a, b: a is b,
                StringIsEmpty=lambda v: v == '', VassalConversionWindow=Loose(GetNumberOfVassalsToConvert=1, GetNumberOfVassals=1)))
        self.h.e.values['aac_dv_open'] = 'yes'

    def test_pillars_in_the_order_of_the_window_and_intro_chooses(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'diverge_culture')
        self.assertEqual(h.speak(), 'Nombre: desmondiano.')
        self.assertEqual(h.speak('_down'), 'CULTURE_CREATION_ETHOS.')
        self.assertEqual(h.speak('_down'), 'Ceremoniosa, elegido.')
        self.assertEqual(h.speak('_down'), 'Belicosa, no disponible.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Ya hay una ética. Efecto Belicosa. Descripción Belicosa')
        h.press('confirm')
        self.assertEqual(self.log, [])
        self.assertEqual(h.announce(), 'Ya hay una ética.')
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.log, [('pillar', 'Ceremoniosa')])

    def test_summary_blocks_divergence_and_control_enter_diverges_when_possible(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        self.assertEqual(h.speak('zoom_in'), 'Resumen. CULTURE_CREATION_BLOCKERS_HEADER. No se ha cambiado el pilar cultural.')
        said = [h.speak('_down') for _ in range(5)]
        self.assertEqual(said[0], 'CULTURE_CREATION_NEW_CULTURE_HEADER. CULTURE_CREATION_NEW_CULTURE_TEXT.')
        self.assertEqual(said[1], 'Aceptación. La aceptación de los irlandeses será del 100 %.')
        self.assertEqual(said[2], 'CULTURE_CREATION_REALM_ADOPTION_HEADER. Mi familia cercana se convertirá. 1 vasallos de 1 se convertirán.')
        self.assertEqual(said[3], 'Coste: 100 de oro.')
        self.assertEqual(said[4], 'CULTURE_DIVERGENCE_COOLDOWN.')
        self.assertEqual(h.speak('_down'), 'Divergir cultura. No disponible.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [])
        self.window.__dict__['CanDiverge'] = True
        h.speak('_up')
        h.speak('_down')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['diverge', 'close'])

    def test_replacing_a_tradition_opens_the_panel_and_replaces(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), 'Pastores, 10 de oro. Intro: sustituirla.')
        self.assertEqual(h.speak('_down'), 'Poesía refinada, 20 de oro. Intro: sustituirla.')
        h.press('confirm')
        self.assertEqual(self.log, [('select', 'Poesía refinada')])
        said = h.speak()
        self.assertEqual(said, 'Sustituir tradición. CULTURE_CREATION_REPLACE_TRADITION_HEADER. Sustituye a Pastores.')
        rows = [h.speak('_down') for _ in range(8)]
        self.assertEqual(rows[0], 'Realm (2), seleccionada.')
        self.assertEqual(rows[1], 'Combat (0). Intro: ver.')
        self.assertEqual(rows[5], 'Hospitalidad, 5 de oro, no disponible. Intro: sustituir.')
        self.assertEqual(rows[6], 'Poesía refinada, 20 de oro. Intro: sustituir.')
        self.assertEqual(rows[7], 'Cancelar. Intro: volver a las tradiciones.')
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('replace', 'Poesía refinada'))
        self.assertNotIn('culture_creation_right_view', h.e.values)
        # Tras sustituir, el cursor vuelve a la lista de tradiciones.
        self.assertEqual(h.speak(), 'Tradiciones. Nombre: desmondiano.')

    def test_registry_and_contract(self):
        spec = campaign_sheets.spec('diverge_culture')
        self.assertEqual((spec.protocol, spec.prefix, spec.layer), ('AACDV1', 'aac_dv_', 'dialog'))
        self.assertEqual(list(dv.contract()['categories']), ['pillars', 'traditions', 'summary', 'replace'])


class RiteCreationTests(unittest.TestCase):
    CONTEXTS = {'RiteCreationWindow.GetTenets': 'TenetItem', 'RiteCreationWindow.GetTenetGroupItems': 'TenetGroupItem',
                'TenetGroupItem.GetTenets': 'TenetItem', 'RiteCreationWindow.GetSins': 'VirtueOrSinItem',
                'RiteCreationWindow.GetVirtues': 'VirtueOrSinItem',
                **{f"RiteCreationWindow.GetCategoryHelper('{n}').GetCategory": 'DoctrineItem'
                   for n in ('main_group', 'marriage', 'crimes', 'clergy')},
                'RiteCreationWindow.GetDoctrineCategoryWindow.GetDoctrineItems': 'DoctrineItem'}
    DATACONTEXTS = {'TenetItem.GetTenet': 'TenetType', 'TenetItem.GetFaith': 'Faith', 'TenetItem.GetRite': 'Rite',
                    'DoctrineItem.GetFaith': 'Faith', 'DoctrineItem.GetRite': 'Rite', 'DoctrineItem.GetDoctrine': 'DoctrineType',
                    'DoctrineType.GetGroup': 'DoctrineGroupType', 'DoctrineType.GetGroup.GetCategory': 'DoctrineCategoryType',
                    'RiteCreationWindow.GetFaithScope': 'TopScope', 'VirtueOrSinItem.GetTrait': 'Trait'}

    def setUp(self):
        self.log = []
        log = self.log

        class Window(Loose):
            @property
            def CreateRite(self):
                log.append('create')

            @property
            def EditRite(self):
                log.append('edit')

        self.faith = Loose(GetAdjectiveNoTooltip='católica', HasDoctrineByKey=lambda key: False, GetHeresyThreshold=65,
                           IsUnreformed=False, GetReligion=Loose(GetAdjectiveNoTooltip='cristiana'), GetNameNoTooltip='Católica')
        self.rite = Loose(GetNameNoTooltip='Rito romano', IsMain=True, GetAdherentNameNoTooltip='romanos')
        self.tenet = Loose(IsValid=True, GetBaseNameNoTooltip='Comunión', GetFaithEffectsDescription=lambda rite: 'Efectos',
                           GetDescription=lambda rite: 'Descripción')
        slot = Loose(GetTenet=self.tenet, GetFaith=self.faith, GetRite=self.rite, GetSlotIndex=0, GetDivergence=0.5,
                     CanPick=lambda founder, scope: True)
        slot.__dict__['Self'] = slot
        groups = [Loose(GetGroupTitle='Dogmas', GetTenets=[slot])]
        window = Window(
            IsEditing=False, IsCreating=True, DivergenceResultsInFaithCreation=False, GetNewRiteName='Rito galo', GetTenets=[slot],
            GetTenetCostString=lambda tenet, flag: '-50 de piedad', GetTenetCostTooltip=lambda tenet: 'Coste 50',
            GetTenetBlockersAndCost=lambda tenet: 'Sin bloqueos', GetTenetGroupItems=groups, GetSins=[], GetVirtues=[],
            GetDoctrineCategoryWindow=Loose(GetSlotIndex=0, ShowWindowSortList=lambda index: log.append(('slot', index)),
                                            GetDoctrineItems=[]),
            SelectTenet=lambda item: log.append(('select', item.GetTenet.GetBaseNameNoTooltip)), GetFounder=Loose(),
            HasBlockers=False, GetRiteDivergence=10, GetRiteDivergenceTooltip='', CalcPietyCost=100, CalcPietyMissing=0,
            GetCostTooltip='', CanCreateRite=True, CanEditRite=False, GetCreationBlockers='', GetEditBlockers='')
        for name in ('main_group', 'marriage', 'crimes', 'clergy'):
            pass
        window.__dict__['GetCategoryHelper'] = lambda key: Loose(GetCategory=[])
        self.window = window
        self.player = Loose(GetFaith=self.faith, GetRite=self.rite, GetID=1, IsValid=True, MakeScope=Obj(Var=lambda key: Obj(GetValue=0)))
        self.h = harness(
            self, rc, self.CONTEXTS, self.DATACONTEXTS, **environment(
                (), [], RiteCreationWindow=window, GetPlayer=self.player, ObjectsEqual=lambda a, b: a is b,
                StringIsEmpty=lambda v: v == '', HasViewHistory=False, IsObserver=False, TenetPickableForEditedRite=True,
                TopScope=Loose(), GetHostilityLevelName=lambda level: 'tolerado', VassalConversionWindow=Loose(GetNumberOfVassals=0, GetNumberOfSubordinates=0),
                LessThan_CFixedPoint=lambda a, b: number(a) < number(b), GreaterThan_CFixedPoint=lambda a, b: number(a) > number(b),
                Multiply_CFixedPoint=lambda a, b: number(a) * number(b), FixedPointToInt=lambda v: int(round(number(v))),
                NotEqualTo_CFixedPoint=lambda a, b: number(a) != number(b), Divide_int32=lambda a, b: int(number(a)) // int(number(b))))
        self.h.e.values['aac_rc_open'] = 'yes'

    def test_title_name_and_tenet_slots_then_the_picker_opens_and_chooses(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'rite_creation')
        self.assertEqual(h.speak(), 'Crear rito separado de la fe católica.')
        self.assertEqual(h.speak('_down'), 'Nombre: Rito galo.')
        self.assertEqual(h.speak('_down'), 'Comunión, -50 de piedad. Intro: cambiar.')
        h.press('confirm')
        self.assertEqual(self.log, [('slot', 0)])
        self.assertEqual(h.speak(), 'Elegir precepto. Elegir precepto central. Intro elige y vuelve al resumen.')
        self.assertEqual(h.speak('_down'), 'Dogmas.')
        self.assertEqual(h.speak('_down'), 'Comunión, -50 de piedad. Intro: elegir.')
        h.press('confirm')
        self.assertEqual(self.log, [('slot', 0), ('select', 'Comunión')])
        self.assertNotIn('faith_creation_right_view', h.e.values)
        self.assertEqual(h.speak(), 'Resumen. Tolerancia de fe. Tu fe considerará que el rito de tu nueva rama es tolerado.')

    def test_summary_is_reachable_with_a_list_open_and_cancel_accepts_control_enter(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('_down')
        h.speak('_down')
        h.press('confirm')
        h.speak()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'rite_creation')
        # Con la lista abierta, el resumen se sigue leyendo y Ctrl+Intro confirma sin cancelar la lista.
        said = h.speak('zoom_out')
        self.assertTrue((said or '').startswith('Resumen'), said)
        for _ in range(9):
            said = h.speak('_down')
        self.assertEqual(said, 'Crear rito. Ctrl+Intro: confirmar.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], 'create')
        # Cancelar también se acepta con Ctrl+Intro.
        h.speak('zoom_in')
        h.press('_ctrl_end', IsCtrlDown=True)
        self.assertEqual(h.speak(), 'Cancelar. Intro o Ctrl+Intro: volver.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertNotIn('faith_creation_right_view', h.e.values)

    def test_summary_confirms_with_control_enter(self):
        h = self.h
        h.claim()
        h.speak()
        for _ in range(4):
            h.speak('zoom_in')
        said = [h.speak('_down') for _ in range(9)]
        self.assertIn('Divergencia de rito: 10.', said)
        self.assertIn('Coste: 100 de piedad.', said)
        self.assertEqual(said[-1], 'Crear rito. Ctrl+Intro: confirmar.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['create'])

    def test_registry_and_contract(self):
        spec = campaign_sheets.spec('rite_creation')
        self.assertEqual((spec.protocol, spec.prefix, spec.layer), ('AACRC1', 'aac_rc_', 'dialog'))
        order = [s.focus for s in campaign_sheets.layer('dialog')]
        self.assertLess(order.index('rite_creation'), order.index('faith'))
        self.assertEqual(list(rc.contract()['categories']),
                         ['tenets', 'virtues', 'doctrines', 'summary', 'pick_tenet', 'pick_doctrine'])


class RealWindowTests(unittest.TestCase):
    def test_adapts_and_audits_the_real_windows(self):
        for module, closing in ((cu, '[CultureWindow.Close]'), (fh, '[FaithWindow.Close]'), (dv, '[DivergenceWindow.Close]'), (rc, '[RiteCreationWindow.Close]')):
            source = (GAME / module.SOURCE).read_text(encoding='utf-8-sig')
            adapted = module.adapt_window(source, 'sesion')
            self.assertIn(module.SHEET.root_widget, adapted)
            self.assertEqual(module.SHEET.audit(source, GUI, BINDINGS), [])
            with self.assertRaises(ValueError):
                module.adapt_window(source.replace(closing, '[NOP]'), 'sesion')

    def test_uses_only_gui_functions(self):
        """Cada función de datos de las hojas figura en la GUI o en la localización del juego (lección de 0.6.12)."""
        loc = ''.join(p.read_text(encoding='utf-8-sig') for p in (GAME / 'game/localization/spanish').rglob('*.yml'))
        gui = ''.join(p.read_text(encoding='utf-8-sig') for p in GUI.rglob('*.gui'))
        known = gui + loc
        types = ('CultureWindow', 'Culture', 'CultureEra', 'GuiCultureEra', 'GuiCultureEraGroup', 'CultureInnovation',
                 'CulturePillar', 'CultureTradition', 'GuiCultureTradition', 'CultureReformation', 'FaithWindow', 'Faith', 'Rite',
                 'HolyOrder', 'HolySiteItem', 'HolySite', 'TenetType', 'TenetItem', 'DoctrineType', 'DoctrineItem',
                 'DoctrineGroupItem', 'DoctrineCategoryItem', 'VirtueOrSinItem', 'Challenger', 'DivergenceWindow', 'CultureAesthetics',
                 'TraditionGrouping', 'VassalConversionWindow', 'RiteCreationWindow', 'DoctrineCategoryWindow', 'TenetGroupItem')
        pattern = r'\b((?:' + '|'.join(types) + r')\.\w+)'
        missing = set()
        for module in (cu, fh, dv, rc):
            for name in set(re.findall(pattern, module.SHEET.window_widgets('x'))):
                if name not in known:
                    missing.add(name)
        self.assertEqual(sorted(missing), [])


if __name__ == '__main__':
    unittest.main()
