"""0.5: ejércitos automáticos (army_automation_options_view, AACAU1) y sus filas de F3."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import army_automation_sheet as au  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
LOC = {'ARMY_AUTOMATION_FEATURE_NAME': 'Ejércitos automáticos', 'AOV_HEADING': 'Ajustes', 'AOV_AUTOMATED': 'Automática',
       'AOV_MANUAL': 'Manual', 'AOV_OPT_COMMANDERS': 'Asignar comandantes', 'AOV_OPT_COMMANDERS_NOT_PLAYERS': 'Limitada',
       'AOV_OPT_RAIDING': 'Asaltos', 'AOV_OPT_BARTERING': 'Trueque', 'AOV_OPT_HIRING': 'Contratar tropas',
       'AOV_OPT_HIRING_FULL': 'Contratar y prorrogar', 'AOV_OPT_HIRING_EXTEND': 'Solo prorrogar',
       'AOV_SET_TO_DEFAULT': 'Restablecer', 'AOV_APPLY': 'Aplicar'}


class AutomationTests(unittest.TestCase):
    def setUp(self):
        self.log = []
        log = self.log
        self.state = {'cmd': 'auto', 'hire': 'full', 'raid': False}
        state = self.state

        def setter(key, name, value):
            def run(*args):
                log.append(name)
                state[key] = value
            return run
        view = type('View', (), {})()
        for attr, key, value in (('IsCommanderAutomated', 'cmd', 'auto'), ('IsCommanderAutomatedNoPlayer', 'cmd', 'limited'),
                                 ('IsCommanderManual', 'cmd', 'manual'), ('IsHiringFullyAutomated', 'hire', 'full'),
                                 ('IsExtendingAutomated', 'hire', 'extend'), ('IsHiringManual', 'hire', 'manual')):
            setattr(view.__class__, attr, property(lambda self, key=key, value=value: state[key] == value))
        view.GetSettingFlag = lambda name: state['raid']
        view.AreDisplayedSettingsDefault = False
        for name, key, value in (('SetCommanderAutomated', 'cmd', 'auto'), ('SetCommanderAutomatedNoPlayer', 'cmd', 'limited'),
                                 ('SetCommanderManual', 'cmd', 'manual'), ('SetHiringFullyAutomated', 'hire', 'full'),
                                 ('SetExtendingAutomated', 'hire', 'extend'), ('SetHiringManual', 'hire', 'manual')):
            setattr(view.__class__, name, property(lambda self, name=name, key=key, value=value: setter(key, name, value)()))
        view.SetSettingFlag = lambda name: log.append('set ' + name)
        view.UnsetSettingFlag = lambda name: log.append('unset ' + name)
        view.__class__.ApplySettings = property(lambda self: log.append('apply'))
        view.__class__.Close = property(lambda self: log.append('close'))
        player = Obj(HasCompanionAI=True, CanRaid=False, HasBarterGoods=False)
        env = environment((), [], ArmyAutomationOptionsView=view, GetPlayer=player)
        env['Localize'] = lambda key: LOC.get(key, key)
        env['SelectLocalization'] = lambda condition, yes, no: yes if condition else no
        env['PostCommand'] = lambda command: log.append('toggle')
        env['GetToggleCompanionAICommand'] = 'cmd'
        self.h = harness(self, au, {}, **env)
        self.h.e.values['aac_au_open'] = 'yes'

    def test_reads_and_cycles(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Ejércitos automáticos: activados.')
        # Raiding y bartering no existen sin CanRaid / HasBarterGoods: tras «status» van los comandantes.
        self.assertEqual(h.speak('_down'), 'Asignar comandantes: Automática. Ctrl+Intro: cambiar.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['SetCommanderAutomatedNoPlayer'])
        self.assertEqual(h.announce(), 'Asignar comandantes: Limitada.')
        self.assertEqual(h.speak('_down'), 'Contratar tropas: Contratar y prorrogar. Ctrl+Intro: cambiar.')

    def test_toggle_reset_and_apply(self):
        h = self.h
        h.claim()
        h.press('confirm')
        self.assertEqual(self.log, ['toggle'])
        self.assertEqual(h.announce(), 'Ejércitos automáticos: desactivados.')
        # Sin la advertencia (activada): estado, comandantes, contratar, restablecer, aplicar.
        for _ in range(2):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Restablecer: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Aplicar: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-2:], ['apply', 'close'])

    def test_audit(self):
        source = au.SHEET.announce_native((GAME / au.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(au.SHEET.audit(source, GUI, BINDINGS), [])


if __name__ == '__main__':
    unittest.main()
