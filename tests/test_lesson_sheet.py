"""0.6.9: lecciones del tutorial (tutorial_window, AACLC1) y nombre legible de los consejos reactivos (alertas «?»)."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import lesson_sheet as ls  # noqa: E402
import reactive_advice  # noqa: E402
import suggestions_panel  # noqa: E402
from gui_source import parse  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, SheetHarness  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
LOC = {'TUTORIAL_STEP_INSTRUCTIONS': 'Para continuar:', 'tutorial_lesson_button_read_later': 'Leer más tarde'}


class Lesson(Obj):
    """El contexto Tutorial: una lección de cinco pasos con transiciones, que se registran al pulsarlas."""

    def __init__(self, log):
        super().__init__(ShouldBeVisible=True, GetStepName='Ritos, fes y religiones', GetStepHeaderInfo='1/5',
                         GetStepText='Todos los personajes creen en un rito.', HasStepInstructions=True,
                         GetStepInstructions='Abrir la vista Rito (resaltada)', log=log, enabled={'next': False},
                         present={'next', 'skip', 'read_later'}, labels={'next': 'Siguiente', 'skip': 'Omitir lección',
                                                                         'back': 'Atrás', 'repeat': 'Repetir'})
        self.HasTransition = lambda name: name in self.present
        self.IsTransitionEnabled = lambda name: self.enabled.get(name, True)
        self.GetTransitionText = lambda name: self.labels.get(name, '')
        self.OnClickTransition = lambda name: log.append(name)


class LessonSheetTests(unittest.TestCase):
    def setUp(self):
        self.log = []
        self.lesson = Lesson(self.log)
        env = environment((), [], Tutorial=self.lesson, StringIsEmpty=lambda text: text == '',
                          Localize=lambda key: LOC.get(key, key))
        self.h = harness(self, ls, {}, {}, **env)
        self.h.e.values['aac_lc_open'] = 'yes'

    def test_reads_the_lesson_in_the_order_of_the_window(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'lesson')
        self.assertEqual(h.speak(), 'Lección: Ritos, fes y religiones (1/5).')
        self.assertEqual(h.speak('_down'), 'Leer más tarde.')
        self.assertEqual(h.speak('_down'), 'Todos los personajes creen en un rito.')
        self.assertEqual(h.speak('_down'), 'Para continuar: Abrir la vista Rito (resaltada).')
        self.assertEqual(h.speak('_down'), 'Omitir lección, tecla Control Intro.')
        self.assertEqual(h.speak('_down'), 'Siguiente, no disponible.')

    def test_the_only_tooltip_of_the_window_is_the_close_button(self):
        h = self.h
        h.claim()
        h.speak('_down')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Leer más tarde')

    def test_buttons_without_a_transition_are_not_read(self):
        h = self.h
        self.lesson.present = {'back', 'repeat', 'next', 'skip'}
        h.claim()
        self.assertEqual(h.speak(), 'Lección: Ritos, fes y religiones (1/5).')
        self.assertEqual(h.speak('_down'), 'Todos los personajes creen en un rito.')
        for expected in ('Para continuar: Abrir la vista Rito (resaltada).', 'Atrás.', 'Repetir.'):
            self.assertEqual(h.speak('_down'), expected)

    def test_next_says_the_pending_instruction_until_it_is_enabled_then_advances(self):
        h = self.h
        h.claim()
        for _ in range(5):
            h.speak('_down')
        h.press('confirm')
        self.assertEqual(self.log, [])
        self.assertEqual(h.announce(), 'Aún no puedes continuar. Abrir la vista Rito (resaltada).')
        self.lesson.enabled['next'] = True
        h.press('confirm')
        self.assertEqual(self.log, ['next'])

    def test_skip_is_control_enter_and_plain_enter_does_nothing(self):
        h = self.h
        h.claim()
        spoken = [h.speak('_down') for _ in range(4)]
        self.assertEqual(spoken[-1], 'Omitir lección, tecla Control Intro.')
        buttons = [b for b, c in h.live() if b.kind == 'button' and (b.get('name') or '').startswith('aac_lc_skip_open')]
        self.assertEqual(buttons, [])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['skip'])
        self.assertEqual(h.announce(), 'Lección omitida.')

    def test_close_later_with_enter(self):
        h = self.h
        h.claim()
        h.speak('_down')
        h.press('confirm')
        self.assertEqual(self.log, ['read_later'])

    def test_a_new_step_rereads_from_the_title(self):
        h = self.h
        h.claim()
        for _ in range(3):
            h.speak('_down')
        self.lesson.GetStepName, self.lesson.GetStepHeaderInfo = 'Ritos, fes y religiones', '2/5'
        h.settle()
        h.hud_pulse()
        h.settle()
        self.assertEqual(h.speak(), 'Lección: Ritos, fes y religiones (2/5).')

    def test_escape_and_the_toggle_key_return_the_focus(self):
        h = self.h
        h.claim()
        h.press('close_window')
        self.assertEqual(h.e.values['aac_lc_open'], '')
        h.e.values['aac_lc_open'] = 'yes'
        h.claim()
        h.press('_ctrl_shift_t', IsCtrlDown=True, IsShiftDown=True)
        self.assertEqual(h.e.values['aac_lc_open'], '')

    def test_a_missing_lesson_closes_nothing_by_itself_but_the_watch_clears_the_request(self):
        """El latido solo marca «seen» con la lección a la vista; el vigilante, sin latido, retira la petición."""
        h = self.h
        self.lesson.ShouldBeVisible = False
        window = parse(ls.window_widgets('0' * 8))
        beat = next(b for b in window.children if b.get('name') == 'aac_lc_beat')
        h.e.values['aac_lc_seen'] = ''
        h.step(beat)
        self.assertEqual(h.e.values['aac_lc_seen'], '')
        watch = parse(ls.watch()).children[0]
        h.step(watch)
        self.assertEqual(h.e.values['aac_lc_seen'], 'miss')
        h.step(watch)
        self.assertEqual(h.e.values['aac_lc_open'], '')

    def test_the_lesson_is_announced_once_per_step_and_only_with_a_free_focus(self):
        h = self.h
        h.e.values.update(aac_lc_open='', aac_campaign_focus='campaign', aac_sg_nready='yes', aac_sg_nrollover='r' * 4095,
                          aac_generation='g', aac_revision='r')
        window = parse(ls.window_widgets('0' * 8))
        announce = next(b for b in window.children if b.get('name') == 'aac_lc_announce')
        h.step(announce)
        wire = h.e.values[suggestions_panel.NOTIFY]
        self.assertIn('|newalert|0|alerts|', wire)
        self.assertIn('Lección: Ritos, fes y religiones (1/5). Control Mayús T para leerla', wire)
        h.e.values[suggestions_panel.NOTIFY] = ''
        h.step(announce)
        self.assertEqual(h.e.values[suggestions_panel.NOTIFY], '')
        self.lesson.GetStepHeaderInfo = '2/5'
        # Con Pistas en foco el HUD no tomaría el foco con la tecla: el aviso espera a que se cierre el panel.
        for focus in ('character', 'suggestions'):
            h.e.values['aac_campaign_focus'] = focus
            h.step(announce)
            self.assertEqual(h.e.values[suggestions_panel.NOTIFY], '')
        h.e.values['aac_campaign_focus'] = 'campaign'
        h.step(announce)
        self.assertIn('(2/5)', h.e.values[suggestions_panel.NOTIFY])

    def test_enter_on_an_advice_alert_makes_the_lesson_take_the_focus(self):
        h = self.h
        h.e.values.update(aac_lc_open='', aac_lc_want='w', aac_lc_seen='')
        beat = next(b for b in parse(ls.window_widgets('0' * 8)).children if b.get('name') == 'aac_lc_beat')
        self.lesson.ShouldBeVisible = False
        h.step(beat)
        self.assertEqual((h.e.values['aac_lc_open'], h.e.values['aac_lc_want']), ('', 'w'))
        self.lesson.ShouldBeVisible = True
        h.step(beat)
        self.assertEqual((h.e.values['aac_lc_open'], h.e.values['aac_lc_want']), ('yes', ''))
        self.assertIn("Set('aac_lc_want', 'w')", suggestions_panel.alert_widgets('0' * 8))
        watch = parse(ls.watch()).children[0]
        h.e.values['aac_lc_want'] = 'w' * 20
        h.step(watch)
        self.assertEqual(h.e.values['aac_lc_want'], '')

    def test_closing_with_the_native_escape_is_announced(self):
        """La X nativa (Escape con Campaña) cierra la lección: el control marca «later» y el HUD lo dice."""
        source = ls.adapt_window((GAME / ls.SOURCE).read_text(encoding='utf-8-sig'), '0' * 8)
        mark = "onclick = \"[GetVariableSystem.Set('aac_lc_later', 'yes')]\""
        self.assertEqual(source.count(mark), 1)
        self.assertLess(source.index(mark), source.index("onclick = \"[Tutorial.OnClickTransition('read_later')]\""))
        h = self.h
        h.e.values.update(aac_lc_later='yes', aac_sg_nready='yes', aac_sg_nrollover='r' * 4095, aac_generation='g', aac_revision='r')
        notice = parse(ls.later_notice('0' * 8)).children[0]
        h.step(notice)
        wire = h.e.values[suggestions_panel.NOTIFY]
        self.assertIn('|newalert|0|alerts|', wire)
        self.assertIn('Lección guardada para leerla más tarde', wire)
        self.assertEqual(h.e.values['aac_lc_later'], '')
        h.e.values[suggestions_panel.NOTIFY] = ''
        h.step(notice)
        self.assertEqual(h.e.values[suggestions_panel.NOTIFY], '')

    def test_the_hotkey_opens_only_with_a_visible_lesson_and_a_free_focus(self):
        h = self.h
        h.e.values.update(aac_lc_open='', aac_campaign_focus='campaign')
        for visible, focus, opens in ((True, 'campaign', True), (True, 'native', True), (False, 'campaign', False),
                                      (True, 'character', False), (True, 'suggestions', False)):
            self.lesson.ShouldBeVisible = visible
            h.e.values.update(aac_lc_open='', aac_campaign_focus=focus)
            window = parse(ls.window_widgets('0' * 8))
            key = next(b for b in window.children if b.get('name') == 'aac_lc_open_key')
            enabled = h.evaluate(key.get('enabled'), IsCtrlDown=True, IsShiftDown=True, IsAltDown=False)
            self.assertEqual(bool(enabled), opens, (visible, focus))

    def test_registration_audit_and_layer(self):
        self.assertEqual(ls.SPEC.protocol, 'AACLC1')
        source = ls.SHEET.announce_native((GAME / ls.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(ls.SHEET.audit(source, GUI, BINDINGS), [])
        self.assertIn('enabled = "[And(Tutorial.IsTransitionEnabled(\'next\')', source)
        self.assertEqual(source.count("onclick = \"[Tutorial.OnClickTransition('read_later')]\""), 1)
        self.assertIn('window_tutorial.gui', (ROOT / 'tools/dev-common.ps1').read_text(encoding='utf-8'))
        self.assertIn('lesson', [s.focus for s in campaign_sheets.layer('dialog')])
        adapted = ls.adapt_window((GAME / ls.SOURCE).read_text(encoding='utf-8-sig'), '0' * 8)
        self.assertIn('aac_lesson_sheet', adapted)
        self.assertEqual(adapted.count('widget = { name = aac_lc_beat '), 1)

    def test_no_widget_of_the_hud_reads_the_tutorial_context(self):
        self.assertNotIn('Tutorial.', ls.SHEET.hud_widgets('0' * 8) + ls.watch())


class ReactiveAdviceTests(unittest.TestCase):
    def test_the_list_matches_the_tutorial_actions_of_the_game(self):
        self.assertEqual(reactive_advice.game_keys(GAME), reactive_advice.KEYS)

    def test_the_alert_label_of_a_reactive_advice_is_resolved_and_the_rest_is_kept(self):
        h = SheetHarness.__new__(SheetHarness)
        from test_gui_diagnostics import GuiEvaluator, literal
        names = {'action_reactive_advice_puppets': 'Consejo: Títeres'}
        expression = reactive_advice.readable('Label')
        for label, expected in (('action_reactive_advice_puppets_label', 'Consejo: Títeres'), ('Heredero soltero', 'Heredero soltero')):
            value = eval(literal(expression), {'__builtins__': {}},
                         {'Label': label, 'Localize': lambda key: names.get(key, key), 'EqualTo_string': lambda a, b: a == b,
                          'Select_CString': lambda c, a, b: a if c else b})
            self.assertEqual(value, expected)

    def test_the_pistas_alert_text_uses_it(self):
        text = suggestions_panel.ALERT_TEXT
        self.assertIn("EqualTo_string(GUIAlertItem.GetImportantAction.GetLabel, 'action_reactive_advice_puppets_label')", text)
        self.assertIn("Localize('action_reactive_advice_puppets')", text)


if __name__ == '__main__':
    unittest.main()
