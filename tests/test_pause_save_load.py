"""0.6.2: guardar y cargar partida desde el menú de pausa (Intro en el menú y las hojas de las dos ventanas hijas)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
import campaign_sheets  # noqa: E402
from gui_source import parse  # noqa: E402
import pause_load_sheet as pl  # noqa: E402
import pause_menu_sheet as pm  # noqa: E402
import pause_save_sheet as ps  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import BINDINGS, GAME, GUI, SESSION, harness  # noqa: E402
from test_pause_menu_sheet import LOC  # noqa: E402

LOC = {**LOC, 'SAVE': 'Guardar', 'SAVE_WINDOW_OVERWRITE': 'Sobrescribir', 'START_IRONMAN_SAVE': 'Iniciar Ironman',
       'CANCEL': 'Cancelar', 'LOAD': 'Cargar', 'SAVE_TO_CLOUD_LABEL': 'Guardar en la nube'}


class Live(Obj):
    """Objeto con acciones nativas que registran al leerse, como en el juego."""

    def __getattr__(self, name):
        live = self.__dict__.get('live', {})
        if name in live:
            return live[name]()
        raise AttributeError(f'Atributo no simulado: {name}')


def save_item(name, player='Ragnar', **values):
    base = dict(GetName=name, GetPlayerName=player, IsIronmanSave=False, IsCloudSave=False, IsMultiplayer=False, IsValid=True,
                HasMissingDLCs=False, HasMissingMods=False, IsDifferentVersion=False, IsSelected=False,
                HasValidCharacterToShow=True, GetHouseName='Lodbrok', GetTitleName='Conde de Kent',
                GetDate=Obj(GetString='1066.9.15'), GetLastPlayed='ayer', GetVersionName='1.20.1.2',
                GetMissingDLCInfo='', GetMissingMods='', CanGetAchievements=True)
    item = Live(**{**base, **values})
    item.selected = []
    item.live = {'Select': lambda: item.selected.append(name)}
    return item


def environment(**extra):
    return dict(IsPauseMenuShown=True, Localize=lambda key: LOC.get(key, key), GetString_CUTF8String=lambda text: text, **extra)


class SaveSheetTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.cloud = Obj(ShouldSaveToCloud=True, AreCloudSavesAvailable=True, GetCloudSaveTooltip='Sube la partida a la nube')
        self.items = [save_item('antigua'), save_item('rota', IsValid=False, IsIronmanSave=True)]
        self.window = Live(GetDefaultSaveName='ragnar_1066_09_15', IsSaveNameOk=True, IsOverwrite=False, IsIronman=False,
                           IsSaving=False, IsShowInvalid=False, GetSaveGames=self.items, AccessCloudData=self.cloud,
                           live={'Save': lambda: self.calls.append('save'), 'Cancel': lambda: self.calls.append('cancel'),
                                 'ToggleShowInvalid': lambda: self.calls.append('invalid')})
        self.h = harness(self, ps, {'SaveGameWindow.GetSaveGames': 'SaveGameItem'}, {'SaveGameWindow.AccessCloudData': 'CloudSaveData'},
                         **environment(SaveGameWindow=self.window, CloudSaveData=self.cloud))
        self.h.e.values['pause_submenu'] = 'save'

    def open(self):
        self.h.claim()
        return self.h.speak()

    def watch(self):
        watch = parse(ps.watchers(SESSION)).children[0]
        self.h.execute(next(b for b in watch.children if (b.get('name') or '').endswith('_step')))

    def test_it_opens_with_its_name_and_walks_the_window_in_order(self):
        self.assertEqual(self.open(), 'Guardar partida. Nombre propuesto: ragnar_1066_09_15.')
        self.assertEqual([self.h.speak('_down') for _ in range(7)], [
            'Guardar en la nube: sí.', 'antigua, Ragnar.', 'rota, Ragnar, Ironman, no válida.', 'Mostrar no válidos: no.',
            'Cancelar, tecla Escape.', 'Guardar, tecla Control Intro.', 'Guardar, tecla Control Intro.'])

    def test_an_invalid_name_overwriting_and_saving_are_read(self):
        self.open()
        self.window.IsSaveNameOk = False
        self.assertEqual(self.h.speak('_down'), 'Nombre de partida no válido.')
        self.window.IsSaveNameOk = True
        self.window.IsOverwrite = True
        self.h.speak('_up')
        self.assertEqual(self.h.speak('_down'), 'Ya existe una partida con ese nombre: se sobrescribirá.')
        for _ in range(5):
            self.h.speak('_down')
        self.assertEqual(self.h.speak('_down'), 'Sobrescribir, tecla Control Intro.')
        self.window.IsSaving = True
        self.h.speak('_up')
        self.assertEqual(self.h.speak('_down'), 'Sobrescribir, tecla Control Intro, no disponible.')
        self.assertEqual(self.h.speak('_shift_v', IsShiftDown=True), 'Guardando la partida.')

    def test_a_saved_game_gives_its_details_with_shift_v(self):
        self.open()
        self.h.speak('_down')
        self.h.speak('_down')
        self.assertEqual(self.h.speak('_shift_v', IsShiftDown=True),
                         'Jugador: Ragnar. Casa: Lodbrok. Título: Conde de Kent. Fecha: 1066.9.15. Última vez jugada: ayer. '
                         'Versión: 1.20.1.2.')

    def test_enter_on_the_name_starts_editing_and_the_sheet_keys_step_aside(self):
        self.open()
        self.h.press('confirm')
        self.assertEqual(self.h.e.values['aac_ps_edit'], 'yes')
        self.assertIn('Escribe el nombre', self.h.speak())
        stolen = [b.get('name') for b, c in self.h.live() if b.kind == 'button'
                  and any(p.key == 'shortcut' and p.value in ('_up', '_down', '_alt_v', '_shift_v') for p in b.properties)
                  and self.h.evaluate(b.get('enabled'), **c, IsShiftDown=False)]
        self.assertEqual(stolen, [])
        self.assertEqual(self.calls, [])

    def test_enter_or_escape_end_the_edit_and_say_so(self):
        self.open()
        self.h.press('confirm')
        self.h.e.values['aac_ps_fin'] = 'end'
        self.watch()
        self.assertEqual(self.h.e.values['aac_ps_edit'], '')
        self.assertEqual(self.h.e.values['aac_ps_said'], 'Edición terminada')
        self.assertEqual(self.h.e.values['aac_ps_fin'], '')
        self.assertEqual(self.h.speak('_down'), 'Guardar en la nube: sí.')

    def test_ctrl_enter_saves_only_with_a_valid_name(self):
        self.open()
        self.window.IsSaveNameOk = False
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.h.e.values['aac_ps_said'], 'El nombre no es válido')
        self.window.IsSaveNameOk = True
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.calls, ['save'])

    def test_enter_on_show_invalid_and_on_cancel_act_like_their_buttons(self):
        self.open()
        for _ in range(3):
            self.h.speak('_down')
        self.assertEqual(self.h.speak('_down'), 'Mostrar no válidos: no.')
        self.h.press('confirm')
        self.assertEqual(self.calls, ['invalid'])
        self.h.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.calls, ['invalid', 'cancel'])

    def test_it_is_silent_without_its_window_or_with_another_one_on_top(self):
        self.open()
        for value in ('load', 'settings'):
            self.h.e.values['pause_submenu'] = value
            self.assertEqual([b for b, _ in self.h.live() if b.kind == 'button'], [])
        del self.h.e.values['pause_submenu']
        self.assertEqual([b for b, _ in self.h.live() if b.kind == 'button'], [])

    def test_the_start_of_the_save_is_announced_once_through_the_sheet_announcer(self):
        self.h.e.values['aac_ps_said'] = ''
        self.watch()
        self.assertEqual(self.h.e.values['aac_ps_said'], '')
        self.window.IsSaving = True
        self.watch()
        self.assertEqual(self.h.e.values['aac_ps_said'], 'Guardando partida')
        self.h.e.values['aac_ps_said'] = ''
        self.watch()
        self.assertEqual(self.h.e.values['aac_ps_said'], '', 'una sola vez por guardado')
        self.window.IsSaving = False
        self.watch()
        self.window.IsSaving = True
        self.watch()
        self.assertEqual(self.h.e.values['aac_ps_said'], 'Guardando partida')

    def test_generation_swaps_the_field_focus_and_holds_escape_while_typing(self):
        source = (GAME / ps.SOURCE).read_text(encoding='utf-8-sig')
        adapted = ps.adapt_window(source, SESSION)
        tree = parse(adapted)
        fields = [b for b in tree.descendants() if b.kind == 'editbox_standard_with_label']
        self.assertEqual(len(fields), 2)
        native, own = fields
        self.assertNotIn('focus_on_visible', adapted[native.opening:native.closing])
        self.assertIn('focus_on_visible = yes', adapted[own.opening:own.closing])
        self.assertIn('Not(', native.get('visible'))
        self.assertNotIn(f'onreturnpressed = "[{ps.W}.Save]"', adapted[own.opening:own.closing])
        self.assertIn("And(Not(SaveGameWindow.IsSaving), Not(GetVariableSystem.HasValue('aac_ps_edit', 'yes')))", adapted)
        self.assertIn('blockoverride "button_close"', adapted)
        close = adapted[adapted.index('blockoverride "button_close"'):]
        self.assertIn("Not(GetVariableSystem.HasValue('aac_ps_edit', 'yes'))", close[:300])


class LoadSheetTests(unittest.TestCase):
    def setUp(self):
        self.items = [save_item('uno'), save_item('dos', HasMissingDLCs=True, GetMissingDLCInfo='Falta un DLC')]
        self.calls = []
        self.window = Live(GetSaveGames=self.items, HasSelectedSavegame=False, ShouldShowInvalidSavegames=False,
                           GetSelectedSavegame=Obj(), live={'OnLoad': lambda: self.calls.append('load'),
                                                           'OnShowInvalidSavegames': lambda: self.calls.append('invalid')})
        self.h = harness(self, pl, {'LoadIngameWindow.GetSaveGames': 'SaveGameItem'},
                         {'LoadIngameWindow.GetSelectedSavegame': 'SaveGameItem'},
                         **environment(LoadIngameWindow=self.window, PdxGuiTriggerAllAnimations=lambda name: None))
        self.h.e.values['pause_submenu'] = 'load'

    def open(self):
        self.h.claim()
        return self.h.speak()

    def choose(self, item):
        self.window.HasSelectedSavegame = True
        self.window.GetSelectedSavegame = item
        for other in self.items:
            other.IsSelected = other is item

    def test_it_opens_with_its_name_and_reads_the_list_then_the_buttons(self):
        self.assertEqual(self.open(), 'Cargar partida. uno, Ragnar. 1 de 2.')
        self.assertEqual([self.h.speak('_down') for _ in range(5)], [
            'dos, Ragnar, faltan DLC.', 'Mostrar partidas no válidas: no.', 'Volver, tecla Escape.',
            'Borrar todas las partidas, solo con el ratón.', 'Cargar, tecla Control Intro, no disponible.'])

    def test_enter_on_a_game_chooses_it_and_never_loads(self):
        self.open()
        self.h.press('confirm')
        self.assertEqual(self.items[0].selected, ['uno'])
        self.assertEqual(self.calls, [])

    def test_the_chosen_game_and_the_delete_buttons_appear_only_with_a_choice(self):
        self.open()
        for _ in range(3):
            self.h.speak('_down')
        self.assertEqual(self.h.speak('_down'), 'Borrar todas las partidas, solo con el ratón.')
        self.assertEqual(self.h.speak('_down'), 'Cargar, tecla Control Intro, no disponible.')
        self.choose(self.items[0])
        self.h.e.values['aac_pl_ready'] = 'yes'
        self.assertEqual(self.h.speak('_up'), 'Borrar partida, solo con el ratón.')
        self.assertEqual(self.h.speak('_up'), 'Partida elegida: uno, Ragnar.')
        self.assertEqual(self.h.speak('_up'), 'Borrar todas las partidas, solo con el ratón.')
        self.assertEqual(self.h.speak('_down'), 'Partida elegida: uno, Ragnar.')
        self.assertEqual(self.h.speak('_down'), 'Borrar partida, solo con el ratón.')
        self.assertEqual(self.h.speak('_down'), 'Cargar, tecla Control Intro.')

    def test_ready_flag_needs_a_choice_without_missing_dlc(self):
        widgets = parse(pl.ready_widgets())
        on, off = widgets.children
        step = lambda widget: next(b for b in widget.children if (b.get('name') or '').endswith('_step'))
        self.h.execute(step(off))
        self.assertEqual(self.h.e.values['aac_pl_ready'], '')
        self.h.execute(step(on), SaveGameItem=self.items[0])
        self.assertEqual(self.h.e.values['aac_pl_ready'], 'yes')
        self.h.execute(step(on), SaveGameItem=self.items[1])
        self.assertEqual(self.h.e.values['aac_pl_ready'], '')

    def test_ctrl_enter_loads_only_a_ready_choice_and_says_so(self):
        self.open()
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.h.e.values[pl.SHEET.v('said')], 'Elige primero una partida')
        self.choose(self.items[0])
        self.h.e.values['aac_pl_ready'] = 'yes'
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.calls, ['load'])
        self.assertEqual(self.h.e.values[pl.SHEET.v('said')], 'Cargando partida')

    def test_the_native_load_button_gives_up_enter_to_the_sheet(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        _, windows = pm.build(GAME, hud, SESSION, BINDINGS)
        tree = parse(windows['gui/frontend_ingame_menu.gui'])
        loads = [b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                 and any(p.key == 'onclick' and p.value == '[LoadIngameWindow.OnLoad]' for p in b.properties)]
        self.assertEqual(len(loads), 1)
        enabled = loads[0].get('enabled')
        self.assertIn('pause_submenu', enabled)
        self.assertIn('Not(SaveGameItem.HasMissingDLCs)', enabled)


class PauseMenuEnterTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.menu = Live(CanLoadIngame=True, LoadIngameTooltip='No se puede cargar ahora', IsLobbyOpen=False,
                         GetExitName='Salir de la partida',
                         live={'Save': lambda: self.calls.append('save'), 'LoadIngame': lambda: self.calls.append('load')})
        env = dict(IsPauseMenuShown=True, IsIronmanEnabled=False, GameIsMultiplayer=False, CanOpenLobby=True,
                   AreAchievementsAvailable=True, CanGetAchievements=True, Localize=lambda key: LOC.get(key, key), PauseMenu=self.menu)
        self.h = harness(self, pm, {}, {}, **env)
        self.h.claim()
        self.h.speak()

    def test_enter_opens_the_save_and_load_windows_without_reading_the_row_again(self):
        self.h.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.calls, ['save'])
        self.assertIsNone(self.h.publish())
        self.h.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.calls, ['save', 'load'])

    def test_enter_on_a_blocked_load_gives_the_reason_instead(self):
        self.menu.CanLoadIngame = False
        self.h.speak('_down')
        self.h.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.calls, [])
        self.assertEqual(self.h.e.values[pm.SHEET.v('said')], 'No se puede cargar ahora')

    def test_closing_a_child_window_reads_the_current_row_again(self):
        self.h.speak('_down')
        self.h.e.values['pause_submenu'] = 'save'
        self.h.hud_pulse()
        self.h.e.values['aac_pa_sub'] = 'yes'
        del self.h.e.values['pause_submenu']
        self.h.hud_pulse()
        self.h.settle()
        self.assertEqual(self.h.speak(), 'Guardar partida, tecla 1.')

    def test_the_three_sheets_are_registered_and_isolated_from_the_rest(self):
        for spec in (ps.SPEC, pl.SPEC):
            self.assertEqual(spec.layer, 'pause')
            self.assertEqual(campaign_sheets.peers(spec), ())
        self.assertEqual({s.submenu for s in campaign_sheets.SHEETS if s.layer == 'pause'}, {None, 'save', 'load', 'exit', 'settings'})
        self.assertIn('pause_submenu', pm.SHEET.live)
        self.assertNotIn('pause_submenu', ps.SHEET.live.replace("'pause_submenu', 'save'", ''))

    def test_generation_adds_the_save_window_and_composes_the_load_window_with_the_menu(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        new_hud, windows = pm.build(GAME, hud, SESSION, BINDINGS)
        parse(new_hud)
        menu = windows['gui/frontend_ingame_menu.gui']
        parse(menu)
        self.assertIn('aac_pause_menu_sheet', menu)
        self.assertIn('aac_pause_load_sheet', menu)
        self.assertEqual(menu.count('aac_pause_load_ready'), menu.count('aac_pause_load_ready'))
        new_hud, none = pl.build(GAME, hud, SESSION, BINDINGS)
        self.assertEqual(none, {})
        new_hud, windows = ps.build(GAME, hud, SESSION, BINDINGS)
        save = windows['gui/window_save_game.gui']
        parse(save)
        self.assertIn('aac_pause_save_sheet', save)
        self.assertIn('aac_pause_save_watch', save)
        self.assertIn('aac_ps_field', save)
        self.assertEqual(ps.contract()['protocol'], 'AACPS1')
        self.assertEqual(pl.contract()['protocol'], 'AACPL1')


if __name__ == '__main__':
    unittest.main()
