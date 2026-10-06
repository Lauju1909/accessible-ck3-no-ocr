"""Rasgos nativos, publicación atómica y aislamiento por persona/generación."""
from types import SimpleNamespace
import unittest

import test_lobby_character as fixture
import lobby_traits


class LobbyTraitsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.LobbyCharacterTests.setUpClass()

    def setUp(self):
        self.h = fixture.LobbyCharacterTests()
        self.h.setUp()
        self.e = self.h.e
        self.person = self.h.person
        self.h.lobby.GetSelectedPlayable.GetCharacter = self.person
        self.e.values.update(aac_lc_person='140', aac_lc_title='c_one', aac_window='lobby_character',
                             aac_lc_open='yes', aac_traits_state='', aac_traits_owner='')
        self.person.GetTraitIndices = [1, 2, 3]
        self.e.environment.update(Add_int32=lambda a,b: a + int(b.removeprefix('(int32)')),
                                 PdxGuiWidget=SimpleNamespace(GetIndexInDataModel=0))
        self.traits = [SimpleNamespace(IsPersonality=True, GetNameNoTooltipWithDefault=lambda c: 'Valiente',
                          GetFullDescription=lambda c,r: 'No teme enfrentarse al peligro.'),
                       SimpleNamespace(IsPersonality=False, GetNameNoTooltipWithDefault=lambda c: 'Educación',
                          GetFullDescription=lambda c,r: 'No pertenece a los iconos del panel.'),
                       SimpleNamespace(IsPersonality=True, GetNameNoTooltipWithDefault=lambda c: 'Ambicioso',
                          GetFullDescription=lambda c,r: 'Desea poder y reconocimiento.')]

    def state(self, name):
        self.e.run(self.h.state(name))

    def row(self, index):
        self.e.environment['PdxGuiWidget'].GetIndexInDataModel = index
        self.e.environment['Trait'] = self.traits[index]
        self.state('aac_traits_row')

    def value(self, details=False):
        return eval(lobby_traits.value(details), {'__builtins__': {}}, self.e.environment)

    def test_names_and_full_descriptions_match_visible_personality_filter(self):
        self.state('aac_traits_reset')
        self.row(0)
        self.assertEqual(self.value(), 'Cargando rasgos.')
        self.row(1)
        self.row(2)
        self.state('aac_traits_complete')
        self.assertEqual(self.value(), 'Valiente. Ambicioso. ')
        self.assertIn('No teme enfrentarse al peligro.', self.value(True))
        self.assertIn('Desea poder y reconocimiento.', self.value(True))
        self.assertNotIn('Educación', self.value(True))

    def test_initially_visible_context_initializes_without_show_and_is_idempotent(self):
        reset = self.h.blocks['aac_traits_reset']
        self.assertEqual(reset.kind, 'state')
        self.assertEqual(reset.get('trigger_on_create'), 'yes')
        condition = reset.get('trigger_when').strip('[]')
        self.assertTrue(eval(condition, {'__builtins__': {}}, self.e.environment))
        self.e.run(reset)
        self.row(0)
        partial = dict(self.e.values)
        self.e.run(reset)  # creación y trigger pueden coincidir
        self.assertEqual(self.e.values['aac_traits_index'], '1')
        self.assertEqual(self.e.values['aac_traits_names'], partial['aac_traits_names'])
        self.row(1)
        self.row(2)
        self.state('aac_traits_complete')
        self.assertIn('Valiente', self.value())

    def test_late_selection_and_stale_reset_callback(self):
        reset = self.h.blocks['aac_traits_reset']
        self.e.values['aac_lc_person'] = ''
        self.e.run(reset)  # creación antes de seleccionar al titular
        self.assertEqual(self.e.values['aac_traits_owner'], '')
        self.e.values['aac_lc_person'] = '140'
        condition = reset.get('trigger_when').strip('[]')
        self.assertTrue(eval(condition, {'__builtins__': {}}, self.e.environment))
        self.e.run(reset)
        self.row(0)
        self.e.values.update(aac_lobby_active='', aac_generation='ggg')
        self.e.run(reset)
        self.assertEqual(self.e.values['aac_traits_owner'], 'gg/140/3')
        self.assertEqual(self.e.values['aac_traits_index'], '1')

    def test_timeout_follows_nonempty_native_animation_chain(self):
        self.state('aac_traits_reset')
        current = 'aac_traits_clock'
        for _ in range(24):
            state = self.h.blocks[current]
            self.assertTrue(any(p.key in ('on_start', 'on_finish') for p in state.properties),
                            'CK3 rechaza una animación sin propiedades ni callbacks')
            self.e.run(state)
            current = state.get('next')
        self.assertEqual(current, 'aac_traits_clock')
        self.assertIn('No se pudo completar', self.value())

    def test_changed_person_generation_and_count_invalidate_partial_data(self):
        self.state('aac_traits_reset')
        self.row(0)
        for key, new in (('GetID', 141), ('GetTraitIndices', [1])):
            saved = getattr(self.person, key)
            setattr(self.person, key, new)
            self.row(1)
            self.state('aac_traits_complete')
            self.assertEqual(self.value(True), 'Cargando rasgos.')
            setattr(self.person, key, saved)
        self.e.values['aac_generation'] = 'ggg'
        self.state('aac_traits_complete')
        self.assertEqual(self.value(), 'Cargando rasgos.')

    def test_empty_and_timeout_are_distinct_and_partial_data_is_never_spoken(self):
        self.person.GetTraitIndices = []
        self.state('aac_traits_reset')
        self.state('aac_traits_complete')
        self.assertEqual(self.value(), 'Sin rasgos de personalidad.')
        self.person.GetTraitIndices = [1, 2, 3]
        self.state('aac_traits_reset')
        self.row(0)
        for _ in range(12): self.state('aac_traits_timeout')
        self.assertIn('No se pudo completar', self.value(True))
        self.assertNotIn('Valiente', self.value(True))

    def test_new_buffer_resets_timeout_elapsed(self):
        self.state('aac_traits_reset')
        for _ in range(11): self.state('aac_traits_timeout')
        self.e.values['aac_generation'] = 'ggg'
        self.state('aac_traits_reset')
        self.state('aac_traits_timeout')
        self.assertEqual(self.e.values['aac_traits_state'], 'loading')
        self.assertEqual(self.e.values['aac_traits_elapsed'], 't')

    def test_shift_v_cannot_use_failure_from_another_person(self):
        self.e.values.update(aac_lc_open='', aac_window='geography', aac_traits_owner='gg/999/3', aac_traits_state='error')
        self.e.environment['IsShiftDown'] = True
        self.e.environment['PdxGuiWidget'].AccessParent = SimpleNamespace(TriggerAnimation=self.h.trigger)
        self.e.run(self.h.blocks['aac_lc_describe'], 'onclick')
        self.state('aac_lc_confirm')
        self.assertEqual(self.e.values['aac_lc_request'], 'describe')
        self.assertEqual(self.e.values['aac_bm_pending'], '')
        self.state('aac_traits_reset')
        for index in range(3): self.row(index)
        self.state('aac_traits_complete')
        self.state('aac_lc_confirm')
        self.assertIn('No teme enfrentarse al peligro.', self.h.frame().value)

    def test_culture_rite_house_difficulty_and_shift_v_trait_description(self):
        self.state('aac_traits_reset')
        for index in range(3): self.row(index)
        self.state('aac_traits_complete')
        for key, expected in (('culture', 'Anglosajona'), ('rite', 'cristiana romana'), ('house', 'Godwin'),
                              ('dynasty', 'Godwin'), ('difficulty', 'Normal')):
            self.e.values['aac_lc_focus'] = key
            self.state('aac_control_lobby_character_' + key + '_publisher')
            self.assertEqual(self.h.frame().value, expected)
        self.e.values['aac_lc_focus'] = 'traits'
        self.e.environment['IsShiftDown'] = True
        self.e.environment['PdxGuiWidget'].AccessParent = SimpleNamespace(TriggerAnimation=lambda name: None)
        self.e.run(self.h.blocks['aac_lc_tooltip'], 'onclick')
        self.assertEqual(self.e.values['aac_lc_focus'], 'trait_descriptions')
        self.state('aac_control_lobby_character_trait_descriptions_publisher')
        self.assertIn('No teme enfrentarse al peligro.', self.h.frame().value)


if __name__ == '__main__': unittest.main()
