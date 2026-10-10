"""Motor de hojas 0.3.4: registro, lista anidada, Intro sobre datos, cesión, teclas nativas y auditoría."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
from campaign_sheets import FREE_FOCUS, Registry, SheetSpec  # noqa: E402
import character_sheet as cs  # noqa: E402
from event_accessibility import OUTBOXES  # noqa: E402
from gui_source import parse  # noqa: E402
from protocol import Decoder  # noqa: E402
import realm_sheet as rs  # noqa: E402
from sheet_engine import (Category, NativeKey, NestedRows, Rows, Scalar, Sheet, key_bindings, native_receivers,  # noqa: E402
                          gui_types)
from sheet_harness import Obj, SheetHarness  # noqa: E402
from test_gui_diagnostics import GuiEvaluator  # noqa: E402
from window_navigation import PARENTS  # noqa: E402

SESSION = 'engine-test'
GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
NOTICES = ('', 'open', 'category', 'activate', 'native')
CONTEXTS = {'View.GetTitles': 'TitleItem', 'TitleItem.GetMaa': 'Maa', 'Post.GetTasks': 'Task',
            'View.GetGroups': 'Group', 'Group.GetItems': 'Item'}
DATACONTEXTS = {'Item.GetCharacter': 'Character'}
MILITARY = SheetSpec('military', 'military_sheet', 'aac_mv_', 'AACM1', 'aac_military_outbox',
                     "IsGameViewOpen('military')", 'maintab', 'military_sheet', 'military_sheet', 'native-military/',
                     yields=True)
# Registro con una F3 hipotética entre F2 y el panel (lo que añadirá la próxima entrega).
WITH_MILITARY = Registry(campaign_sheets.SHEETS[:2] + (MILITARY,) + campaign_sheets.SHEETS[2:])


class Toggle(Obj):
    @property
    def Toggle(self):
        self.IsExpanded = not self.IsExpanded

    @property
    def ShowHide(self):
        self.IsExpanded = not self.IsExpanded


class Logged(Obj):
    @property
    def Select(self):
        self.log.append(('select', self.GetName))


def sheet(**options) -> Sheet:
    categories = (
        Category('troops', "'Tropas'", (
            Scalar('title', "'Ejército'"),
            NestedRows('titles', 'View.GetTitles', 'TitleItem.GetName', 'TitleItem.GetMaa', 'Maa.GetName',
                       visible='TitleItem.IsVisible', child_visible='Maa.IsVisible', child_action='Maa.Select'),
            Scalar('after', "'Fin de la lista'"))),
        Category('council', "'Consejo'", (
            Scalar('post', "Concatenate('Canciller', Select_CString(Post.IsExpanded, ', desplegado', ', plegado'))",
                   action='Post.ShowHide'),
            Rows('tasks', 'Post.GetTasks', 'Task.GetName', action='Task.Select', available='Post.IsExpanded'),
            Scalar('choose', "'Elegir consejero'", action='Post.Choose', notice="'activate'"),
            NestedRows('groups', 'View.GetGroups', 'Group.GetName', 'Group.GetItems', 'Character.GetName',
                       expanded='Group.IsExpanded', toggle='Group.Toggle', child_context='Item.GetCharacter',
                       child_person=True))),
    )
    values = dict(prefix='aac_mv_', root='View', focus='military', window='military_sheet', protocol='AACM1',
                  outbox='aac_military_outbox', root_widget='aac_military_sheet', identity="'uno'",
                  opened=WITH_MILITARY.opened(MILITARY), categories=categories, tabs=(), fixed_count=len(categories),
                  notices=NOTICES, yields=True)
    values.update(options)
    return Sheet(**values)


class NestedSheetTests(unittest.TestCase):
    def setUp(self):
        self.log, self.opened = [], []
        log = self.log
        maa = lambda name, visible=True: Logged(GetName=name, IsVisible=visible, log=log)
        self.titles = [Obj(GetName='Título A', IsVisible=True, GetMaa=[maa('Lanceros'), maa('Arqueros', False), maa('Caballería')]),
                       Obj(GetName='Título B', IsVisible=False, GetMaa=[maa('Oculto')]),
                       Obj(GetName='Título C', IsVisible=True, GetMaa=[])]
        self.post = Toggle(IsExpanded=False, GetTasks=[Logged(GetName='Gestionar el reino', log=log),
                                                     Logged(GetName='Relaciones exteriores', log=log)])
        self.post.__dict__['Choose'] = None
        people = [Obj(GetCharacter=Obj(GetName='Ragnar', GetID=7)), Obj(GetCharacter=Obj(GetName='Ylva', GetID=8))]
        self.groups = [Toggle(GetName='Vasallos', IsExpanded=False, GetItems=people)]
        self.view_open = True
        self.h = SheetHarness(self, sheet(), SESSION, CONTEXTS, DATACONTEXTS, environment=dict(
            View=Obj(GetTitles=self.titles, GetGroups=self.groups), Post=self.post,
            IsGameViewOpen=lambda view: view == 'military' and self.view_open,
            DefaultOnCharacterClick=self.opened.append))

    def test_nested_rows_are_linear_and_skip_hidden_items_both_ways(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'military')
        self.assertEqual(h.speak(), 'Ejército.')
        down = [h.speak('_down') for _ in range(6)]
        self.assertEqual(down, ['Título A.', 'Lanceros.', 'Caballería.', 'Título C.', 'Fin de la lista.', 'Fin de la lista.'])
        up = [h.speak('_up') for _ in range(6)]
        self.assertEqual(up, ['Título C.', 'Caballería.', 'Lanceros.', 'Título A.', 'Ejército.', 'Ejército.'])

    def test_category_entry_and_row_numbers(self):
        h = self.h
        h.claim()
        h.publish()
        self.assertEqual(h.speak('zoom_in'), 'Consejo. Canciller, plegado.')
        self.assertEqual(h.speak('zoom_out'), 'Tropas. Ejército.')
        self.assertEqual(h.speak('_down'), 'Título A.')
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), 'Título A.')

    def test_child_intro_runs_native_action(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        h.speak('_down')
        h.press('confirm')
        self.assertEqual(self.log, [('select', 'Lanceros')])

    def test_scalar_action_rereads_and_unlocks_conditional_rows(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('zoom_in')
        # Plegado: las tareas no existen y Abajo va al siguiente dato.
        self.assertEqual(h.speak('_down'), 'Elegir consejero.')
        self.assertEqual(h.speak('_up'), 'Canciller, plegado.')
        self.assertEqual(h.speak('confirm'), 'Canciller, desplegado.')
        self.assertEqual(h.speak('_down'), 'Gestionar el reino.')
        h.press('confirm')
        self.assertEqual(self.log, [('select', 'Gestionar el reino')])
        self.assertEqual(h.speak('_down'), 'Relaciones exteriores.')
        self.assertEqual(h.speak('_down'), 'Elegir consejero.')
        self.assertEqual(h.speak('confirm'), 'Activada.')

    def test_toggle_announces_only_the_state_and_opens_people(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('zoom_in')
        for _ in range(2):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Vasallos.')
        self.assertEqual(h.speak('_down'), 'Vasallos.')   # plegado y último: se repite
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), 'Vasallos.')
        self.assertEqual(h.speak('_down'), 'Ragnar.')
        self.assertEqual(h.speak('_down'), 'Ylva.')
        h.press('confirm')
        self.assertEqual(self.opened, [8])
        self.assertEqual(h.speak('_down'), 'Ylva.')
        self.assertEqual(h.speak('_up'), 'Ragnar.')
        self.assertEqual(h.speak('_up'), 'Vasallos.')

    def test_yielding_sheet_warns_and_releases_to_native_focus(self):
        h = self.h
        h.claim()
        h.publish()
        h.e.environment['IsCenterWindowOpen'] = True
        h.settle()
        self.assertEqual(h.speak(), 'Ventana del juego sin lectura todavía. La hoja queda en espera; Escape la cierra.')
        h.hud_pulse()
        h.hud_pulse()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'native')
        h.e.environment['IsCenterWindowOpen'] = False
        h.hud_pulse()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'military')


class NativeKeyTests(unittest.TestCase):
    RAISE = NativeKey('raise', 'confirm', '[PlayerRaiseAllRegiments]', "'Levantar todos los ejércitos'")
    WINDOW = '''window = { name = "military_view"
        button_primary = { name = "raise_all" onclick = "[PlayerRaiseAllRegiments]" enabled = "[PlayerCanRaiseAnyRallyPoint]" }
        button = { name = "knights" shortcut = "knights" onclick = "[MilitaryView.ShowKnights]" }
    }'''

    def announcing(self) -> Sheet:
        categories = (Category('troops', "'Tropas'", (Scalar('title', "'Ejército'"),)),)
        return sheet(categories=categories, fixed_count=1, notices=NOTICES + ('nativekey',), native_keys=(self.RAISE,))

    def test_inherited_confirm_is_a_conflict_until_declared(self):
        # button_primary hereda Intro y Alt+C (confirm y confirm_2): dos teclas en conflicto.
        problems = sheet().audit(self.WINDOW, GUI, BINDINGS)
        self.assertEqual([p.split(' ')[0] for p in problems], ['confirm', 'confirm_2'])
        self.assertTrue(all('[PlayerRaiseAllRegiments]' in p for p in problems))
        self.assertEqual(self.announcing().audit(self.WINDOW, GUI, BINDINGS), [])
        with self.assertRaisesRegex(ValueError, 'también usa'):
            sheet(notices=NOTICES + ('nativekey',), native_keys=(self.RAISE,)).audit(self.WINDOW, GUI, BINDINGS)

    def test_native_key_is_announced_by_the_sheet(self):
        s = self.announcing()
        source = s.announce_native(self.WINDOW, GUI, BINDINGS)
        raise_all = next(b for b in parse(source).descendants() if b.get('name') == 'raise_all')
        clicks = [p.value for p in raise_all.properties if p.key == 'onclick']
        self.assertEqual(clicks[-1], '[PlayerRaiseAllRegiments]')
        h = SheetHarness(self, s, SESSION, {}, environment=dict(IsGameViewOpen=lambda view: view == 'military',
                                                               PlayerRaiseAllRegiments=None))
        h.claim()
        h.publish()
        h.execute(raise_all, 'onclick')
        self.assertEqual(h.e.values['aac_mv_said'], 'raise')
        h.step(*h.named('aac_mv_announcer')[0])
        item = h.decode(h.e.values['aac_military_outbox'])
        self.assertEqual((item.notice, item.speech), ('nativekey', 'Levantar todos los ejércitos.'))
        self.assertEqual(h.e.values['aac_mv_said'], '')

    def test_audit_of_real_windows(self):
        self.assertEqual(cs.SHEET.audit((GAME / cs.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS), [])
        self.assertEqual(rs.SHEET.audit((GAME / rs.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS), [])
        military = (GUI / 'window_military.gui').read_text(encoding='utf-8-sig')
        problems = sheet().audit(military, GUI, BINDINGS)
        self.assertTrue(any('PlayerRaiseAllRegiments' in p for p in problems), problems)
        court = (GUI / 'window_court.gui').read_text(encoding='utf-8-sig')
        prison = {BINDINGS[name]: [p.value for p in b.properties if p.key == 'onclick']
                  for b, name in native_receivers(parse(court), gui_types(GUI), court) if name.startswith('sub_tab_')}
        self.assertEqual(prison['alt+3'], ["[CourtWindow.MassPrisonerAction('execute')]"])


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = WITH_MILITARY
        self.values: dict[str, str] = {}
        self.views: set[str] = set()
        self.e = GuiEvaluator()
        self.e.values = self.values
        self.e.environment.update(IsCenterWindowOpen=False, IsInteractionConfirmationWindowOpen=False,
                                  IsMapInteractionConfirmationWindowOpen=False, IsRightWindowOpen=False,
                                  IsRightSubwindowOpen=False, IsRightWindowNoSidebarOpen=False,
                                  IsFullScreenWindowOpen=False, IsLeftWindowOpen=False,
                                  IsGameViewOpen=lambda view: view in self.views)

    def check(self, expression: str) -> bool:
        return eval(expression, {'__builtins__': {}}, self.e.environment)

    def opened(self, focus: str) -> bool:
        return self.check(self.registry.opened(self.registry.spec(focus)))

    def test_registered_relations_are_the_ones_of_0_3_1(self):
        from sheet_engine import CHARACTER_OPENED, REALM_OPENED, SUGGESTIONS_OPENED
        self.assertEqual(campaign_sheets.peers(campaign_sheets.spec('character')),
                         (('realm', REALM_OPENED), ('suggestions', SUGGESTIONS_OPENED)))
        self.assertEqual(campaign_sheets.peers(campaign_sheets.spec('suggestions')),
                         (('character', CHARACTER_OPENED), ('realm', REALM_OPENED)))
        for spec in campaign_sheets.SHEETS:
            self.assertEqual(PARENTS[spec.window], ['campaign'])
            self.assertIn((spec.focus, spec.outbox), OUTBOXES)
        self.assertIn("IsGameViewOpen('my_realm')", campaign_sheets.NATIVE_BLOCKER)
        self.assertIn('native', FREE_FOCUS)

    def test_new_main_tab_takes_its_place_under_sheet_and_panel(self):
        self.views.add('military')
        self.e.environment['IsLeftWindowOpen'] = True     # F3 se clasifica como F2 (izquierda)
        self.assertTrue(self.opened('military'))
        self.values['aac_cs_open'] = 'yes'                 # F1 encima
        self.assertFalse(self.opened('military'))
        self.assertTrue(self.opened('character'))
        del self.values['aac_cs_open']
        self.values.update(aac_sg_open='yes', aac_sg_top='yes')
        self.assertFalse(self.opened('military'))
        self.assertTrue(self.opened('suggestions'))
        self.values['aac_sg_top'] = ''
        self.assertTrue(self.opened('military'))
        self.assertFalse(self.opened('suggestions'))
        self.e.environment['IsCenterWindowOpen'] = True    # cede ante una ventana sin lectura
        self.assertFalse(self.opened('military'))
        self.assertEqual([focus for focus, _ in self.registry.peers(self.registry.spec('character'))],
                         ['realm', 'military', 'suggestions'])

    def test_earlier_main_tab_wins_and_right_side_is_excluded_when_declared(self):
        self.views.update({'my_realm', 'military'})
        self.assertTrue(self.opened('realm'))
        self.assertFalse(self.opened('military'))
        right = Registry((campaign_sheets.SHEETS[0], replace(MILITARY, side='right'), campaign_sheets.SHEETS[2]))
        self.views.discard('my_realm')
        self.e.environment['IsRightWindowOpen'] = True
        self.assertTrue(self.check(right.opened(right.spec('military'))))
        self.assertTrue(self.check(self.registry.native_blocker))

    def test_registry_rejects_duplicates_and_missing_panel(self):
        with self.assertRaisesRegex(ValueError, 'repetido'):
            Registry(campaign_sheets.SHEETS + (replace(MILITARY, prefix='aac_cs_'),))
        with self.assertRaisesRegex(ValueError, 'panel'):
            Registry(campaign_sheets.SHEETS[:2])


class CompanionTests(unittest.TestCase):
    def test_manifest_sheet_is_decoded_without_companion_code(self):
        entry = campaign_sheets.manifest_entry(MILITARY, dict(categories={'troops': 'fixed'}, notices=['', 'open']))
        decoder = Decoder(SESSION, {}, sheets={'military_sheet': entry})
        wire = (f'Running console command: help help AACM1|{SESSION}|g|r|open|0|troops|scalar|-1|0'
                '|AAC_CATEGORY|Tropas|AAC_TAB||AAC_TEXT|Ejército|AAC_END|').encode()
        item = decoder.feed(wire)[0]
        self.assertEqual((item.surface, item.path, item.speech), ('military_sheet', ('campaign', 'military_sheet'), 'Ejército.'))
        decoder.feed(wire.replace(b'|open|', b'|nativekey|'))
        self.assertEqual(decoder.errors, ['AACM1: Aviso, detalle o tipo AACM1 inválido.'])

    def test_old_parameters_still_work(self):
        decoder = Decoder(SESSION, {}, character_sheet={'identity': 'fixed'})
        wire = (f'Running console command: help help AACF1|{SESSION}|g|r|open|0|identity|scalar|-1|0'
                '|AAC_CATEGORY|Identidad|AAC_TAB||AAC_TEXT|Ragnar. 40 años|AAC_END|').encode()
        self.assertEqual(decoder.feed(wire)[0].speech, 'Ragnar. 40 años.')
        decoder.feed(wire.replace(b'AACF1', b'AACR1'))
        self.assertEqual(decoder.errors, ['AACR1: AACR1 fuera del contrato instalado.'])


if __name__ == '__main__':
    unittest.main()
