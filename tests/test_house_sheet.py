"""0.5.7: casa y dinastía (house, AACHO1) y su lista de miembros (house_members, AACHM1)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import character_sheet as cs  # noqa: E402
import house_members_sheet as hm  # noqa: E402
import house_sheet as hs  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import Logged, candidate, environment, harness, listed_candidate, person  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


def character(name: str, ident: int, **values) -> Obj:
    # 0.8.2: los iconos de estado del retrato (courtier_item.STATUS) también se leen en la cabecera de la casa.
    status = dict(IsPuppetOf=lambda other: False, IsIncapable=False, CanBePunished=False,
                  PlayerHasHooksOrHookableSecrets=False, IsMyPowerfulVassal=False, IsTributaryOf=lambda other: False,
                  IsAcclaimedKnight=False, IsHouseHead=False, IsVassalOf=lambda other: False,
                  GetDynastyHeadRelationFrame=lambda flag: 9, IsImprisoned=False, ShouldShowDreadEffectIcon=False,
                  GetHouse=Obj(IsPowerful=False, IsDominant=False))
    return person(name, ident, **{**dict(GetAge=45, IsAlive=True, IsFemale=False), **status, **values})


def house(name: str, ident: int, members: int, founded=True, head=None, **values) -> Obj:
    base = dict(GetBaseNameNoTooltip=name, GetID=ident, IsFoundingHouse=ident == 1, IsPlayerMember=False,
                HasBeenFounded=founded, GetFoundYear=1010, GetFounder=character('Brian Boru', 5),
                GetNumberOfMembers=members, GetMotto='Fortis', HasHeadOfHouse=head is not None,
                GetHeadOfHouse=head if head is not None else Obj(IsValid=False, GetUINameNoTooltip='', HasDomicile=False),
                HasHeirOfHouse=False, GetHeirOfHouse=Obj(IsValid=False), IsPlayerMemberOf=False,
                HasHouseRelationWith=lambda other: False, UsesHouseAspirations=False, GetHouseUnityValue=0, GetChangelog=[],
                GetDynasty=Obj(), GetHouseAspirationFlavorNameNoTooltip='', GetHouseAspirationLevelIndex=0,
                GetHouseAspirationBonusTooltip='')
    return Obj(**{**base, **values})


class HouseSheetTests(unittest.TestCase):
    CONTEXTS = {'DynastyHouseView.GetDynastyHouses': 'DynastyHouse', 'DynastyHouseView.GetHouseModifiers': 'ModifierItem',
                'DynastyHouseView.GetDynastyModifiers': 'ModifierItem', 'DynastyHouseView.GetHouseRelations': 'HouseRelationItem'}

    def setUp(self):
        self.opened, self.log = [], []
        self.head = character('Brian mac Murchad', 7, GetMaxMilitaryStrengthWithoutHires=430, HasDomicile=False)
        self.heir = character('Murchaid', 8)
        log = self.log
        self.house = house('Briain', 1, 12, head=self.head, HasHeirOfHouse=True, GetHeirOfHouse=self.heir)
        self.dynast = character('Brian mac Murchad', 7)
        self.dynasty = Obj(GetBaseNameNoTooltip='Briain', GetDynast=self.dynast, GetNumberOfLivingMembers=30,
                           GetFoundedDynastyHousesCount=3, GetPrestigeLevelName='Ilustre',
                           GetPrestigeLevelProgressTooltip='Faltan 500 para el siguiente nivel', GetPrestige=812,
                           GetRequiredPowerToReplaceDynast=900, GetNextPerkCost=500)
        self.houses = [self.house, house('Ui Neill', 2, 4, head=character('Niall', 9)), house('Sin fundar', 3, 0, founded=False)]
        stage = Obj(GetNameNoTooltip='', GetDescription='', GetModifierDesc='')
        self.view = Logged(GetDynastyHouses=self.houses, GetHouseModifiers=[], GetDynastyModifiers=[], GetHouseRelations=[],
                           HasHouseUnity=False, GetCurrentHouseUnityStage=stage, IsPlayerEffectedByHouseUnity=False,
                           GetHouseUnityModifiers=[], GetHouseUnityStages=[], GetDecisions=lambda stage: [], GetLegacies=[],
                           log=log,
                           actions={'Close': ('close',), 'CloseMembersWindow': ('close_members',)},
                           ToggleMembersWindow=lambda kind: log.append(('members', kind)))
        self.h = harness(self, hs, self.CONTEXTS, {}, DynastyHouseView=self.view, DynastyHouse=self.house,
                         Dynasty=self.dynasty, DefaultOnHouseCoatOfArmsClick=lambda ident: log.append(('house', ident)),
                         **environment((), self.opened, DataModelFirst=lambda model, count: model[:int(count[7:-0] or 0) if False else 13],
                                       ObjectsEqual=lambda a, b: a is b,
                                       GetPlayer=Obj(GetID=1, GetHouse=Obj(IsValid=False), GetPlayerHeir=Obj(),
                                                                       MakeScope=Obj(Var=lambda k: Obj(GetValue=0)))))
        self.h.e.values['aac_ho_open'] = 'yes'

    def test_reads_the_house_with_its_head_and_opens_the_head_closing_the_window(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'house')
        self.assertEqual(h.speak(), 'Casa Briain, casa fundadora. Fundada en 1010 por Brian Boru.')
        self.assertEqual(h.speak('_down'), 'Lema: Fortis.')
        self.assertIn('Jefe de la casa: Brian mac Murchad, 45 años', h.speak('_down'))
        h.press('confirm')
        self.assertEqual(self.opened, [7])
        self.assertEqual([entry for entry in self.log if entry[0] in ('close', 'close_members')],
                         [('close',), ('close_members',)])

    def test_members_open_their_list_and_the_dynasty_is_one_page_down(self):
        h = self.h
        h.claim()
        for _ in range(4):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), '12 miembros vivos. Intro: ver la lista.')
        h.press('confirm')
        self.assertIn(('members', 'house'), self.log)
        self.assertEqual(h.speak('zoom_in'), 'Dinastía Briain. Dinastía Briain, casa de Briain.')
        self.assertTrue(h.speak('_down').startswith('Dinasta: Brian mac Murchad, 45 años'))

    def test_domicile_opens_the_displayed_house_heads_residence_with_native_tooltip(self):
        residence = Obj(GetName='Kiyohara Mansión',
                        GetLocation=Obj(GetBaronyNameExplicitly='Heiankyō'),
                        GetMapPinTooltip=lambda player: 'Mansión de la casa, situada en Heiankyō')
        self.head.__dict__.update(HasDomicile=True, GetDomicile=residence)
        self.h.datacontexts[f'{hs.HEAD}.GetDomicile'] = 'Domicile'
        self.h.e.environment['ToggleGameViewData'] = lambda view, target: self.log.append((view, target))
        h = self.h
        h.claim()
        for _ in range(6):
            said = h.speak('_down')
        self.assertEqual(said, 'Residencia: Kiyohara Mansión. Ubicación: Heiankyō. Intro: abrir.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Mansión de la casa, situada en Heiankyō')
        h.press('confirm')
        self.assertIn(('domicile', residence), self.log)
        self.assertNotIn(('close',), self.log)

    def test_dynasty_category_reads_the_dynast_splendor_and_renown(self):
        h = self.h
        h.claim()
        h.speak('zoom_in')
        spoken = [h.speak('_down') for _ in range(5)]
        self.assertTrue(spoken[0].startswith('Dinasta: Brian mac Murchad, 45 años'))
        self.assertEqual(spoken[1], 'Esplendor de dinastía: Ilustre.')
        self.assertEqual(spoken[2], 'Renombre: 812.')
        self.assertEqual(spoken[3], '30 miembros vivos en la dinastía. Intro: ver la lista.')
        self.assertEqual(spoken[4], '3 casas. Página abajo: ver las casas.')

    def test_houses_skip_unfounded_ones_and_intro_switches_house(self):
        h = self.h
        h.claim()
        h.speak('zoom_in')
        entered = h.speak('zoom_in')
        self.assertTrue(entered.startswith('Casas de la dinastía Briain. Briain, casa fundadora. Jefe: Brian mac Murchad. 12 miembros vivos'))
        second = h.speak('_down')
        self.assertTrue(second.startswith('Ui Neill, rama cadete. Jefe: Niall. 4 miembros vivos'))
        h.press('confirm')
        self.assertIn(('house', 2), self.log)
        # La tercera casa no está fundada: el juego no la muestra y la hoja tampoco (se queda en la última).
        self.assertEqual(h.speak('_down'), second)

    def test_unity_category_needs_house_unity(self):
        h = self.h
        h.claim()
        names = []
        for _ in range(4):
            names.append(h.speak('zoom_in'))
        self.assertFalse(any('Unidad de la casa' in name for name in names if name))
        self.assertEqual(names[-1], 'Relaciones de casa. La casa Briain no tiene relaciones con ninguna otra casa.')

    def test_relations_are_read_with_the_native_contexts_and_open_their_history(self):
        # 17 de octubre de 2026: con relaciones, la fila no publicaba nada en el juego (cadenas por HouseRelationItem).
        relation = Obj(GetLevel=Obj(GetName='Aliadas'), GetLatestChangeDescription='Matrimonio', GetTooltip='Alianza',
                       GetNameNoTooltip='Alianza Kimiko')
        item = Obj(GetName='Aliadas con Normandie', GetOpinion=40, GetOppositeHouse=house('Normandie', 4, 9), GetRelation=relation)
        self.view.__dict__['GetHouseRelations'] = [item]
        self.h.datacontexts.update({'HouseRelationItem.GetOppositeHouse': 'DynastyHouse', 'HouseRelationItem.GetRelation': 'HouseRelation'})
        self.h.e.environment['ToggleGameViewData'] = lambda view, what: self.log.append(('history', view))
        h = self.h
        h.claim()
        for _ in range(3):
            said = h.speak('zoom_in')
        self.assertTrue(said, 'la fila de relaciones no publicó nada')
        self.assertIn('Aliadas con la casa Normandie. Opinión: 40. Intro: ver la historia', said)
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Alianza')

    def test_f1_opens_this_window_from_house_and_dynasty(self):
        rows = {s.key: s for s in cs.SHEET.segments}
        for key in ('house', 'dynasty'):
            self.assertEqual(rows[key].action.action, 'DefaultOnHouseCoatOfArmsClick(CharacterWindow.GetCharacter.GetHouse.GetID)')
        self.assertEqual(hs.SPEC.protocol, 'AACHO1')
        self.assertEqual(hm.SPEC.protocol, 'AACHM1')
        # Los miembros van antes que la casa: abierta encima, su lista gana el foco.
        order = [s.focus for s in campaign_sheets.layer('dialog')]
        self.assertLess(order.index('house_members'), order.index('house'))

    def test_generation_is_audited(self):
        for module in (hs, hm):
            source = module.SHEET.announce_native((GAME / module.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
            self.assertEqual(module.SHEET.audit(source, GUI, BINDINGS), [])
            module.adapt_window((GAME / module.SOURCE).read_text(encoding='utf-8-sig'), 'sesion')


class HouseMembersTests(unittest.TestCase):
    CONTEXTS = {'CharacterSelectionList.GetList': 'CharacterListItem'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.log, self.opened, self.closed = [], [], []
        self.items = [listed_candidate(candidate('Ragnar', 7), self.log), listed_candidate(candidate('Sven', 8), self.log)]
        test = self

        class Selection(Obj):
            @property
            def IsBuildingList(self):
                return False

        self.window = Logged(GetHeader='Miembros vivos de la casa Briain (2)', log=self.closed, actions={'Close': ('close',)})
        self.h = harness(self, hm, self.CONTEXTS, self.DATACONTEXTS, DynastyHouseMembersWindow=self.window,
                         CharacterSelectionList=Selection(GetList=self.items), **environment((), self.opened))
        self.h.e.values['aac_hm_open'] = 'yes'

    def test_lists_the_members_and_opens_the_character_closing_the_list(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'house_members')
        self.assertEqual(h.speak(), 'Miembros vivos de la casa Briain (2): 2.')
        self.assertTrue(h.speak('_down').startswith('Ragnar, 28 años'))
        h.press('confirm')
        self.assertEqual(self.opened, [7])
        self.assertEqual(self.closed, [('close',)])


if __name__ == '__main__':
    unittest.main()
