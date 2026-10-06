"""Selección de titulares vivos, ficha, protocolo y retorno sin iniciar campaña."""
from __future__ import annotations

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from control_model import parse_control
from geography_gui import build as build_geography_gui
from gui_source import parse
from lobby_accessibility import observers
from test_geography import fixture
from test_gui_diagnostics import GuiEvaluator


class LobbyCharacterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = fixture()
        source, cls.contracts = build_geography_gui(cls.geo, 's')
        cls.tree = parse(source + observers('s'))
        cls.blocks = {b.get('name'): b for b in cls.tree.descendants() if b.get('name')}

    def setUp(self):
        self.e = GuiEvaluator()
        self.person = SimpleNamespace(IsValid=True, GetID=140, GetUINameNoTooltip='Rey Harold II Godwineson de Inglaterra',
            GetAge=44, GetAIPersonalityNoTooltip='Personalidad viva',
            GetCulture=SimpleNamespace(GetName='Anglosajona', GetNameNoTooltip='Anglosajona'), GetRite=SimpleNamespace(GetNameNoTooltip='Católica', GetAdjectiveNoTooltip='cristiana romana', Self='rite'),
            GetGovernment=SimpleNamespace(GetName='Feudal'), GetDynastyHouseNameNoTooltip='Godwin',
            GetPrimaryTitle=SimpleNamespace(GetNameNoTooltip='Reino de Inglaterra'),
            IsImprisoned=False, HasRegnalName=False, HasObscuredText=False, GetObscuredText='', GetHeirToDesc='',
            Custom=lambda key: 'Esposo de Ealdgyth', Self='harold', GetTraitIndices=[],
            HasDynasty=True, GetHouse=SimpleNamespace(GetBaseNameNoTooltip='Godwin', GetMotto='Lema'),
            GetDynasty=SimpleNamespace(GetBaseNameNoTooltip='Godwin'), HasDifficultyInfo=False, GetDifficultyInfoText='',
            GetSexuality='Heterosexual', IsFemale=False, GetCurrentLocation=SimpleNamespace(GetName='Londres'),
            GetImprisonedBy=SimpleNamespace(GetUINameNoTooltip=''), GetOriginalFirstName='Harold')
        self.previous = SimpleNamespace(GetID=1)
        self.title = SimpleNamespace(IsValid=True, HasHolder=True, GetHolder=self.person, GetNameNoTooltip='Earldom de Berkshire')
        self.lobby = SimpleNamespace(HasSelectedPlayable=True, GetSelectedPlayable=SimpleNamespace(GetCharacter=self.previous))
        self.calls = []
        self.e.environment.update(Character=self.person, Title=self.title, LobbyView=self.lobby,
            GetTitleByKey=lambda key: self.title, GetAllGeographicalRegions=list(self.geo.regions), GetDataModelSize=len,
            AccessGameRules=SimpleNamespace(AccessNamedGameRule=lambda key: SimpleNamespace(GetSetting=SimpleNamespace(GetName='Normal'))),
            GameIsMultiplayer=False, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            IsBetterPlayedWithTGP=lambda character: False,
            UIntToString=str, IntToString=str, EqualTo_int32=lambda a,b: a == int(b.removeprefix('(int32)')),
            DefaultOnCharacterClick=self.select, Localize=lambda key: {'SEXUALITY_TT': 'Heterosexual',
                'CHARACTER_LOCATION_TOOLTIP': 'En Londres', 'CHARACTER_IMPRISONED_TOOLTIP': '', 'CHARACTER_BIRTH_NAME_TOOLTIP': ''}[key],
            PdxGuiWidget=SimpleNamespace(AccessParent=SimpleNamespace(TriggerAnimation=self.trigger)), NOP=None)
        self.e.values.update(aac_lobby_active='yes', aac_lobby_session='s', aac_geo_open='yes', aac_window='geography',
            aac_generation='gg', aac_revision='r', aac_geo_menu='test_menu', aac_geo_loaded='test_menu', aac_geo_cursor='c_one',
            aac_geo_test_menu_c_one_key='c_one', aac_geo_test_menu_c_one_kind='county', aac_geo_test_menu_c_one_position='1',
            aac_geo_test_menu_count='1', aac_bm_transport_pulse='yes', aac_traits_owner='gg/140/0', aac_traits_state='ready')

    def state(self, name):
        block = self.blocks[name]
        return block if block.kind == 'state' else next(c for c in block.children if c.get('name') == '_show')

    def trigger(self, name):
        self.e.run(self.blocks[name], 'on_start')

    def select(self, person):
        self.calls.append(person)
        # El motor debe confirmar por separado; la llamada sola no basta.

    def frame(self):
        payload = self.e.values['aac_bm_pending'].split('AAC5|')[1].split('|AAC_END|')[0]
        return parse_control(payload.encode(), 's', self.contracts)

    def test_county_selects_king_and_waits_for_observed_selection_then_returns(self):
        self.e.environment['IsAltDown'] = True
        self.e.run(self.blocks['aac_lc_open'], 'onclick')
        self.assertEqual(self.calls, [140])
        self.e.run(self.blocks['aac_lc_open'], 'onclick')
        self.assertEqual(self.calls, [140])
        self.e.run(self.blocks['aac_lc_confirm'])
        self.assertNotEqual(self.e.values.get('aac_lc_open'), 'yes')
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.e.environment['IsAltDown'] = False
        self.e.run(self.blocks['aac_lc_confirm'])
        self.assertEqual(self.e.values['aac_lc_open'], 'yes')
        self.e.run(self.state('aac_lobby_observer_lobby_character'))
        self.assertEqual(self.e.values['aac_stack'], 'lobby>geography>lobby_character')
        self.e.values['aac_window_pending'] = ''
        self.e.run(self.state('aac_control_lobby_character_name_publisher'))
        item = self.frame()
        self.assertEqual(item.value, self.person.GetUINameNoTooltip)
        self.assertEqual(item.identity, 'aac_lobby_character/c_one/name/140')
        self.e.run(self.blocks['aac_geo_down'], 'onclick')
        self.assertEqual(self.e.values['aac_geo_cursor'], 'c_one')
        self.e.run(self.blocks['aac_lc_close'], 'onclick')
        self.assertEqual(self.e.values['aac_lc_open'], 'yes')
        self.e.run(self.blocks['aac_lc_close_deferred'])
        self.e.run(self.state('aac_lobby_observer_geography'))
        self.assertEqual(self.e.values['aac_window'], 'geography')
        self.assertEqual((self.e.values['aac_geo_menu'], self.e.values['aac_geo_cursor']), ('test_menu', 'c_one'))

    def test_shift_v_selects_and_reads_same_holder_without_opening_card(self):
        self.e.environment['IsShiftDown'] = True
        self.e.run(self.blocks['aac_lc_describe'], 'onclick')
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.e.run(self.blocks['aac_lc_confirm'])
        item = self.frame()
        self.assertEqual(item.identity, 'aac_lobby_character/c_one/tooltip/140')
        self.assertIn(self.person.GetUINameNoTooltip, item.value)
        self.assertIn('44 años', item.value)
        self.assertIn('Orientación sexual: Heterosexual', item.value)
        self.assertIn('Género: masculino', item.value)
        self.assertIn('Ubicación: Londres', item.value)
        self.assertIn('Casa: Godwin', item.value)
        self.assertIn('Rito: cristiana romana', item.value)
        self.assertEqual(self.e.values['aac_window'], 'geography')
        self.assertEqual(self.e.values['aac_lc_described'], 'yes')
        previous = self.e.values['aac_bm_pending']
        self.e.run(self.state('aac_control_geography_holder_publisher'))
        self.assertEqual(self.e.values['aac_bm_pending'], previous)

    def test_new_identity_and_situation_fields_are_reachable_and_match_tooltip(self):
        from lobby_character_fields import tooltip
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.e.values.update(aac_lc_open='yes', aac_window='lobby_character',
                             aac_lc_title='c_one', aac_lc_person='140', aac_lc_focus='name')
        self.person.IsFemale = True
        self.person.GetSexuality = 'Bisexual'
        self.person.HasRegnalName = True
        self.person.GetOriginalFirstName = 'Nombre original'
        self.person.IsImprisoned = True
        self.person.GetImprisonedBy.GetUINameNoTooltip = 'Persona que la mantiene presa'
        self.person.HasObscuredText = True
        self.person.GetObscuredText = 'Información contextual del motor'
        summary = eval(tooltip(), {'__builtins__': {}}, self.e.environment)
        for key, expected in (('age', '44 años'), ('gender', 'femenino'),
                              ('sexuality', 'Bisexual'), ('birth_name', 'Nombre original')):
            self.e.run(self.blocks['aac_lc_down'], 'onclick')
            self.assertEqual(self.e.values['aac_lc_focus'], key)
            self.e.run(self.state('aac_control_lobby_character_' + key + '_publisher'))
            self.assertEqual(self.frame().value, expected)
            self.assertIn(expected, summary)
        for _ in range(5):
            self.e.run(self.blocks['aac_lc_next'], 'onclick')
        self.assertEqual(self.e.values['aac_lc_focus'], 'location')
        self.e.run(self.state('aac_control_lobby_character_location_publisher'))
        self.assertEqual(self.frame().value, 'Encarcelamiento por Persona que la mantiene presa')
        self.assertIn(self.frame().value, summary)
        self.assertNotIn('Ubicación: Londres', summary)
        self.e.run(self.blocks['aac_lc_down'], 'onclick')
        self.assertEqual(self.e.values['aac_lc_focus'], 'obscured')
        self.e.run(self.state('aac_control_lobby_character_obscured_publisher'))
        self.assertEqual(self.frame().value, self.person.GetObscuredText)
        self.assertIn(self.frame().value, summary)

    def test_optional_new_fields_respect_native_conditions(self):
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.e.values.update(aac_lc_open='yes', aac_window='lobby_character',
                             aac_lc_title='c_one', aac_lc_person='140')
        for key, expected in (('birth_name', 'Sin nombre de nacimiento distinto indicado.'),
                              ('obscured', 'Sin información adicional indicada.')):
            self.e.values['aac_lc_focus'] = key
            self.e.run(self.state('aac_control_lobby_character_' + key + '_missing_publisher'))
            self.assertEqual(self.frame().value, expected)
        self.e.values['aac_lc_focus'] = 'location'
        self.e.run(self.state('aac_control_lobby_character_location_publisher'))
        self.assertEqual(self.frame().value, 'Ubicación: Londres')

    def test_dlc_notice_matches_native_condition_localization_and_keyboard_field(self):
        from build_mod import GAME
        from lobby_character_fields import FIELDS
        source = parse((GAME / 'game/gui/multiplayer_types.gui').read_text(encoding='utf-8-sig'))
        notice = next(b for b in source.descendants() if b.get('name') == 'better_played_with_tgp_info')
        field = next(f for f in FIELDS if f.key == 'dlc_recommendation')
        self.assertEqual(field.available.replace(' ', ''), notice.get('visible')[1:-1].replace(' ', ''))
        self.assertEqual(field.value, "Localize('" + notice.get('text') + "')")
        import re
        localization = (GAME / 'game/localization/spanish/playable_difficulty_infos_l_spanish.yml').read_text(encoding='utf-8-sig')
        native = re.search(r' pdi_better_with_tgp: "(.*)"', localization)[1]
        # El motor resuelve el nombre del DLC y serializa las marcas tipográficas.
        native = native.replace('$DLC022_EP4$', 'All Under Heaven').replace('#', '\x15')
        self.e.environment['Localize'] = lambda key: native if key == notice.get('text') else key
        self.e.environment['IsBetterPlayedWithTGP'] = lambda character: character is self.person
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.e.values.update(aac_lc_open='yes', aac_window='lobby_character',
                             aac_lc_title='c_one', aac_lc_person='140', aac_lc_focus='difficulty_info')
        self.e.run(self.blocks['aac_lc_down'], 'onclick')
        self.assertEqual(self.e.values['aac_lc_focus'], 'dlc_recommendation')
        self.e.run(self.state('aac_control_lobby_character_dlc_recommendation_publisher'))
        self.assertEqual(self.frame().value,
                         'Este gobernante tiene más experiencia con la expansión All Under Heaven')
        self.e.environment['IsBetterPlayedWithTGP'] = lambda character: False
        self.e.run(self.state('aac_control_lobby_character_dlc_recommendation_missing_publisher'))
        self.assertEqual(self.frame().value, 'Sin DLC recomendado en esta ficha.')
        self.e.run(self.blocks['aac_lc_next'], 'onclick')
        self.assertEqual(self.e.values['aac_lc_focus'], 'traits')

    def test_shortcuts_switch_receivers_between_territory_and_native_lobby_card(self):
        shortcuts = ('aac_lc_open', 'aac_lc_describe', 'aac_lc_repeat', 'aac_lc_tooltip')

        def enabled():
            return [name for name in shortcuts
                    if eval(self.blocks[name].get('enabled')[1:-1], {'__builtins__': {}}, self.e.environment)]

        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        for modifier, expected in (('IsAltDown', 'aac_lc_open'), ('IsShiftDown', 'aac_lc_describe')):
            self.e.environment[modifier] = True
            self.assertEqual(enabled(), [expected])
            self.e.environment[modifier] = False
        self.e.environment['IsAltDown'] = True
        self.e.run(self.blocks['aac_lc_open'], 'onclick')
        self.e.run(self.blocks['aac_lc_confirm'])
        self.e.values['aac_window'] = 'lobby_character'
        self.assertEqual(enabled(), ['aac_lc_repeat'])
        self.e.environment['IsAltDown'] = False
        self.e.environment['IsShiftDown'] = True
        self.assertEqual(enabled(), ['aac_lc_tooltip'])
        self.assertEqual(self.blocks['aac_lc_card_context'].get('datacontext'),
                         '[LobbyView.GetSelectedPlayable.GetCharacter]')
        self.e.values['aac_bookmarks_active'] = 'yes'
        self.assertEqual(enabled(), [])
        self.e.run(self.state('aac_control_lobby_character_name_publisher'))
        self.assertEqual(self.e.values['aac_bm_pending'], '')

    def test_lobby_reads_live_liege_with_no_bookmark_history_or_related_list(self):
        self.e.values.update(aac_lc_open='yes', aac_window='lobby_character', aac_lc_title='c_one',
                             aac_lc_person='140', aac_lc_focus='liege')
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.person.GetLiege = SimpleNamespace(IsValid=True, IsSelected=False,
            GetUINameNoTooltip='Rey del personaje seleccionado')
        self.e.run(self.state('aac_control_lobby_character_liege_publisher'))
        self.assertEqual(self.frame().value, self.person.GetLiege.GetUINameNoTooltip)
        self.person.GetLiege.IsValid = False
        self.e.run(self.state('aac_control_lobby_character_liege_missing_publisher'))
        self.assertEqual(self.frame().value, 'Sin señor.')
        from lobby_character_fields import FIELDS
        self.assertNotIn('description', [f.key for f in FIELDS])
        self.assertNotIn('related', [f.key for f in FIELDS])
        self.assertTrue(all('BookmarkCharacter' not in f.value for f in FIELDS))

    def test_modals_sessions_missing_holders_and_regions_do_not_dispatch(self):
        self.e.environment['IsAltDown'] = True
        for key,value in (('aac_window', 'rules'), ('aac_lobby_session', 'old'),
                          ('aac_geo_test_menu_c_one_kind', 'region'), ('aac_geo_loaded', '')):
            saved = self.e.values[key]
            self.e.values[key] = value
            self.e.run(self.blocks['aac_lc_open'], 'onclick')
            self.assertEqual(self.calls, [])
            self.e.values[key] = saved
        self.title.HasHolder = False
        self.e.run(self.blocks['aac_lc_open'], 'onclick')
        self.assertEqual(self.calls, [])
        self.title.HasHolder = True
        self.e.environment['GetAllGeographicalRegions'] = []
        self.e.run(self.blocks['aac_lc_open'], 'onclick')
        self.assertEqual(self.calls, [])

    def test_delayed_selection_or_changed_owner_cannot_publish_old_person(self):
        self.e.environment['IsAltDown'] = True
        self.e.run(self.blocks['aac_lc_open'], 'onclick')
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.title.GetHolder = self.previous
        self.e.run(self.blocks['aac_lc_confirm'])
        self.assertNotEqual(self.e.values.get('aac_lc_open'), 'yes')
        self.assertEqual(self.e.values.get('aac_bm_pending'), '')
        for _ in range(20):
            self.e.run(self.blocks['aac_lc_timeout'])
        self.e.run(self.state('aac_control_geography_character_selection_failed_publisher'))
        self.assertIn('No se ha confirmado', self.frame().value)

    def test_character_id_contract_is_strict_and_never_falls_back_to_other_title(self):
        self.e.environment['IsShiftDown'] = True
        self.e.run(self.blocks['aac_lc_describe'], 'onclick')
        self.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.e.run(self.blocks['aac_lc_confirm'])
        payload = self.e.values['aac_bm_pending'].split('AAC5|')[1].split('|AAC_END|')[0]
        for suffix in ('0', '-1', '01', '4294967296', 'wrong', '140/age'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                parse_control(payload.replace('/tooltip/140', '/tooltip/' + suffix).encode(), 's', self.contracts)
        with self.assertRaises(ValueError):
            parse_control(payload.replace('/c_one/', '/c_unknown/').encode(), 's', self.contracts)
        with self.assertRaises(ValueError):
            parse_control(payload.replace('/tooltip/140', '/tooltip').encode(), 's', self.contracts)


if __name__ == '__main__':
    unittest.main()
