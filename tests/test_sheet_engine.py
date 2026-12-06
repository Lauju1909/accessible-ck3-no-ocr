"""Motor de hojas 0.3.4–0.3.5: registro, lista anidada, Intro sobre datos, cesión, teclas nativas y auditoría."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
from campaign_sheets import FREE_FOCUS, Registry  # noqa: E402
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
# 0.3.5: F3 ya está registrada; las pruebas del motor usan su entrada real.
MILITARY = campaign_sheets.spec('military')
WITH_MILITARY = campaign_sheets.REGISTRY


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


class FilterViewTests(unittest.TestCase):
    def test_every_sheet_with_edges_or_reset_is_listed_in_filter_views(self):
        """0.6.10: la cesión de Inicio y X a la hoja depende de esta lista."""
        found = set()
        for spec in campaign_sheets.SHEETS:
            for category in spec.load().SHEET.categories:
                if category.edges or category.reset:
                    self.assertTrue(category.edges and category.reset, category.key)
                    found.add((spec.focus, category.key))
        self.assertEqual(found, set(campaign_sheets.FILTER_VIEWS))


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

    def test_covered_sheet_keeps_its_place_and_forgets_it_when_closed(self):
        """Run 12f7e8cf (0.3.9): al volver de «native» la hoja seguía donde estaba; cerrada, empieza de nuevo."""
        h = self.h
        h.claim()
        h.publish()
        self.assertEqual(h.speak('_down'), 'Título A.')
        h.e.environment['IsCenterWindowOpen'] = True
        h.settle()
        h.hud_pulse()
        h.hud_pulse()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'native')
        h.e.environment['IsCenterWindowOpen'] = False
        h.hud_pulse()
        h.settle()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'military')
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), 'Título A.')
        # Cerrada mientras otra cosa tiene el foco, olvida su identidad.
        h.e.values['aac_campaign_focus'] = 'native'
        self.view_open = False
        h.hud_pulse()
        self.assertEqual(h.e.values['aac_mv_char'], '')


class NativeKeyTests(unittest.TestCase):
    RAISE = NativeKey('raise', 'confirm', '[PlayerRaiseAllRegiments]', "'Levantar todos los ejércitos'")
    WINDOW = '''window = { name = "military_view"
        button_primary = { name = "raise_all" onclick = "[PlayerRaiseAllRegiments]" enabled = "[PlayerCanRaiseAnyRallyPoint]" }
        button = { name = "knights" shortcut = "knights" onclick = "[MilitaryView.ShowKnights]" }
    }'''

    def announcing(self) -> Sheet:
        categories = (Category('troops', "'Tropas'", (Scalar('title', "'Ejército'"),)),)
        return sheet(categories=categories, fixed_count=1, notices=NOTICES + ('nativekey',), native_keys=(self.RAISE,),
                     peers=campaign_sheets.peers(MILITARY))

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
        self.assertEqual(h.e.values['aac_mv_said'], 'Levantar todos los ejércitos')
        # 0.3.5: el aviso late en el HUD (tomar una decisión cierra la ventana de su hoja).
        announcer = next(b for b in h.hud.children if b.get('name') == 'aac_mv_announcer')
        h.step(announcer)
        item = h.decode(h.e.values['aac_military_outbox'])
        self.assertEqual((item.notice, item.speech), ('nativekey', 'Levantar todos los ejércitos.'))
        self.assertEqual(h.e.values['aac_mv_said'], '')

    def test_native_key_yields_to_another_sheet_or_an_event(self):
        """Con F1, el panel u otro foco de hoja o de evento, el control nativo no recibe Intro."""
        s = self.announcing()
        raise_all = next(b for b in parse(s.announce_native(self.WINDOW, GUI, BINDINGS)).descendants()
                         if b.get('name') == 'raise_all')
        e = GuiEvaluator()
        e.environment.update(HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False,
                             PlayerCanRaiseAnyRallyPoint=True)
        check = lambda: eval(raise_all.get('enabled')[1:-1], {'__builtins__': {}}, e.environment.derive())
        for focus, enabled in (('military', True), ('campaign', True), ('native', True), ('character', False),
                               ('suggestions', False), ('event', False), ('decision_detail', False)):
            e.values['aac_campaign_focus'] = focus
            self.assertEqual(check(), enabled, focus)
        e.environment['PlayerCanRaiseAnyRallyPoint'] = False
        e.values['aac_campaign_focus'] = 'military'
        self.assertFalse(check())
        # Partida multijugador: el mod está inactivo y el botón conserva su comportamiento.
        e.environment.update(GameHasMultiplePlayers=True, PlayerCanRaiseAnyRallyPoint=True)
        e.values['aac_campaign_focus'] = 'character'
        self.assertTrue(check())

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

    def test_registered_relations_of_0_3_5(self):
        from sheet_engine import CHARACTER_OPENED, REALM_OPENED, SUGGESTIONS_OPENED
        # 0.3.6: los diálogos de nombrar consejero y puesto de la corte, encima de las pestañas como el detalle.
        # 0.3.7: capa de diálogos (confirmaciones, interacción, matrimonio) encima de F1; F7, Situaciones
        # y la ventana de cada situación entre las pestañas principales.
        # 0.3.8: el menú de interacciones; la barra lateral, la última pestaña (F2…F8 la ocultan).
        # 0.3.9: las propuestas, antes que la interacción; las memorias. 0.3.10: los mensajes (M).
        # 0.4: el menú de vecinos del señorío, último diálogo.
        # 0.4.1: declarar guerra y Ver guerra, tras el menú de interacciones (que se abre encima); la lista
        # de guerras, antes que la barra lateral. 0.4.2: llamar a la guerra e intervenir, antes que Ver guerra.
        # 0.4.3: el estilo de vida y el enfoque de educación, tras los mensajes. 0.5: la lista de muertes, tras las memorias. 0.5.7: miembros y casa, tras la lista de muertes.
        main_tabs = ['activity_planner', 'activity_host', 'activity_invite', 'decision_detail', 'royal_court', 'council_choice', 'court_appoint', 'county_building', 'holding_type', 'county', 'army', 'combat', 'hired_troop', 'levy', 'maa_type', 'army_automation', 'knights', 'regiment', 'situation', 'realm', 'military', 'council', 'court',
                     'intrigue', 'decisions', 'activity_list', 'factions', 'situations', 'epidemics', 'wars', 'outliner']
        dialogs = ['game_dialog', 'proposal', 'marriage_proposal', 'call_ally_proposal', 'transfer_vassal', 'vassal_contract', 'interaction', 'marriage',
                   'interaction_menu', 'memories', 'kill_list', 'title_election', 'claimants', 'title', 'diarchy', 'culture', 'diverge_culture', 'rite_creation', 'personal_beliefs', 'faith', 'domicile', 'legacy', 'house_aspiration', 'house_relation_history', 'house_members', 'house', 'messages', 'lifestyle', 'education_focus', 'neighbors', 'declare_war',
                   'war_choice', 'war_overview', 'battle_summary', 'lesson']
        self.assertEqual([s.focus for s in campaign_sheets.layer('maintab')], main_tabs)
        self.assertEqual([s.focus for s in campaign_sheets.layer('dialog')], dialogs)
        peers = campaign_sheets.peers(campaign_sheets.spec('character'))
        self.assertEqual([focus for focus, _ in peers], dialogs + main_tabs + ['suggestions'])
        # 0.3.6: cada hoja lee la apertura de las demás calculada en el pulso de cada una.
        self.assertEqual(dict(peers)['realm'], "GetVariableSystem.HasValue('aac_mr_open_now', 'yes')")
        self.assertEqual(dict(peers)['suggestions'], "GetVariableSystem.HasValue('aac_sg_open_now', 'yes')")
        self.assertIn(REALM_OPENED, campaign_sheets.spec('realm').load().SHEET.hud_widgets('s'))
        self.assertIn(SUGGESTIONS_OPENED, campaign_sheets.spec('suggestions').load().SHEET.hud_widgets())
        self.assertEqual([focus for focus, _ in campaign_sheets.peers(campaign_sheets.spec('suggestions'))],
                         [s.focus for s in campaign_sheets.SHEETS if s.focus != 'suggestions' and s.layer != 'pause'])
        self.assertEqual(dict(campaign_sheets.peers(campaign_sheets.spec('suggestions')))['character'],
                         "GetVariableSystem.HasValue('aac_cs_open_now', 'yes')")
        self.assertIn(CHARACTER_OPENED, campaign_sheets.spec('character').load().SHEET.hud_widgets(SESSION))
        for spec in campaign_sheets.SHEETS:
            self.assertEqual(PARENTS[spec.window], ['campaign'])
            self.assertIn((spec.focus, spec.outbox), OUTBOXES)
        for view in ('my_realm', 'military', 'council_window', 'court_window', 'intrigue_window', 'decisions'):
            self.assertIn(f"IsGameViewOpen('{view}')", campaign_sheets.NATIVE_BLOCKER)
        # Detalle y pestañas principales (lado «any»): excluidos de las ventanas derechas e izquierdas ajenas.
        dialog = campaign_sheets.spec('game_dialog').raw
        self.assertIn(f"And(IsRightWindowOpen, Not(Or({dialog}", campaign_sheets.NATIVE_BLOCKER)
        unclassified = [s.raw for s in campaign_sheets.SHEETS if s.side == 'any' and s.layer not in ('panel', 'pause')]
        self.assertEqual([s.focus for s in campaign_sheets.SHEETS if s.side == 'any' and s.layer not in ('panel', 'pause')],
                         ['game_dialog', 'proposal', 'marriage_proposal', 'call_ally_proposal', 'transfer_vassal', 'vassal_contract', 'interaction', 'marriage',
                          'interaction_menu', 'memories', 'kill_list', 'title_election', 'claimants', 'title', 'diarchy', 'culture', 'diverge_culture', 'rite_creation', 'personal_beliefs', 'faith', 'domicile', 'legacy', 'house_aspiration', 'house_relation_history', 'house_members', 'house', 'messages', 'lifestyle', 'education_focus', 'neighbors', 'declare_war',
                          'war_choice', 'war_overview', 'battle_summary', 'lesson', 'activity_planner', 'activity_host', 'activity_invite', 'decision_detail', 'royal_court', 'council_choice', 'court_appoint', 'county_building', 'holding_type', 'county', 'army', 'combat', 'hired_troop', 'levy', 'maa_type', 'army_automation', 'knights', 'regiment', 'situation', 'epidemics', 'wars', 'outliner'])
        from gui_expr import any_of
        self.assertIn(f"And(IsRightSubwindowOpen, Not({any_of(unclassified)}))", campaign_sheets.NATIVE_BLOCKER)
        self.assertIn('native', FREE_FOCUS)

    def test_new_main_tab_takes_its_place_under_sheet_and_panel(self):
        self.views.add('military')
        self.e.environment['IsRightWindowOpen'] = True    # sonda del run 2f0b0095: F3 es derecha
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
        self.assertEqual([focus for focus, _ in self.registry.peers(self.registry.spec('character'))][:3],
                         ['game_dialog', 'proposal', 'marriage_proposal'])

    def test_dialogs_cover_the_character_sheet_and_their_own_class_does_not_block(self):
        """Run 2b0c6604: Intro sobre una pista abrió F1 y «Negociar alianza» a la vez (0.3.7)."""
        registry = campaign_sheets.REGISTRY
        self.values.update(aac_cs_open='yes', aac_ia_open='yes')
        self.e.environment['IsLeftWindowOpen'] = True
        self.assertTrue(self.check(registry.opened(registry.spec('interaction'))))
        self.assertFalse(self.check(registry.opened(registry.spec('character'))))
        # Su clase de ventana, sin comprobar con la sonda, no bloquea ni a ella ni a las de debajo.
        for flag in ('IsInteractionConfirmationWindowOpen', 'IsCenterWindowOpen'):
            with self.subTest(flag=flag):
                self.e.environment[flag] = True
                self.assertTrue(self.check(registry.opened(registry.spec('interaction'))))
                self.assertFalse(self.check(campaign_sheets.NATIVE_BLOCKER))
                # Otra ventana de interacción sin lectura (p. ej. declarar guerra) sí bloquea.
                self.values['aac_ia_open'] = ''
                self.assertTrue(self.check(campaign_sheets.NATIVE_BLOCKER))
                self.values['aac_ia_open'] = 'yes'
                self.e.environment[flag] = False
        # Una confirmación del juego encima de la interacción gana.
        self.values['aac_gd_open'] = 'yes'
        self.assertFalse(self.check(registry.opened(registry.spec('interaction'))))
        self.assertTrue(self.check(registry.opened(registry.spec('game_dialog'))))

    def test_main_tabs_are_right_windows_and_side_subwindows_still_block(self):
        """Run 21999dba: F3…F8 no tomaron el foco. Sonda del run 2f0b0095: son ventanas derechas (R1)."""
        sides = ('IsRightWindowOpen', 'IsRightSubwindowOpen', 'IsRightWindowNoSidebarOpen', 'IsLeftWindowOpen')
        for focus, view in (('military', 'military'), ('council', 'council_window'), ('court', 'court_window'),
                            ('intrigue', 'intrigue_window'), ('decisions', 'decisions')):
            with self.subTest(focus=focus):
                self.views.clear()
                self.views.add(view)
                self.e.environment.update({s: False for s in sides})
                self.e.environment['IsRightWindowOpen'] = True
                self.assertTrue(self.opened(focus))
                # El panel abierto encima tampoco ve la pestaña como ventana sin lectura.
                self.values.update(aac_sg_open='yes', aac_sg_top='yes')
                self.assertTrue(self.opened('suggestions'))
                self.values.clear()
                # Una subventana derecha encima (p. ej. «Nombrar médico personal») sí cede.
                self.e.environment['IsRightSubwindowOpen'] = True
                self.assertFalse(self.opened(focus))
                self.e.environment['IsRightSubwindowOpen'] = False
                # F1 (izquierda) sobre la pestaña no es ventana ajena.
                self.e.environment['IsLeftWindowOpen'] = True
                self.values['aac_cs_open'] = 'yes'
                self.assertFalse(self.check(campaign_sheets.NATIVE_BLOCKER))
                self.values.clear()
        self.views.clear()
        self.e.environment.update({s: False for s in sides})
        self.e.environment['IsRightWindowOpen'] = True
        self.assertTrue(self.check(campaign_sheets.NATIVE_BLOCKER))

    def test_earlier_main_tab_wins_and_right_side_is_excluded_when_declared(self):
        self.views.update({'my_realm', 'military'})
        self.assertTrue(self.opened('realm'))
        self.assertFalse(self.opened('military'))
        right = Registry((campaign_sheets.SHEETS[0], replace(MILITARY, side='right'), campaign_sheets.PANEL))
        self.views.discard('my_realm')
        self.e.environment['IsRightWindowOpen'] = True
        self.assertTrue(self.check(right.opened(right.spec('military'))))
        # Una hoja izquierda sí ve una ventana derecha ajena.
        left = Registry((campaign_sheets.SHEETS[0], replace(MILITARY, side='left'), campaign_sheets.PANEL))
        self.assertFalse(self.check(left.opened(left.spec('military'))))
        self.assertTrue(self.check(left.native_blocker))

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
