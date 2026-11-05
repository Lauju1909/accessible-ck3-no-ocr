"""0.6.24: Configuración desde el menú de pausa: cursor por ordinales, lecturas AACST1, listas y generación."""
from pathlib import Path
from types import SimpleNamespace
import re
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import settings_sheet as ss  # noqa: E402
from character_sheet_model import parse_sheet  # noqa: E402
from event_accessibility import OUTBOXES  # noqa: E402
from generation_cache import generate  # noqa: E402
from gui_source import parse  # noqa: E402
from test_gui_diagnostics import GuiEvaluator  # noqa: E402

SESSION = 'settings-test'
LOCALIZATION = {'SETTINGS': 'Configuración', 'REQUIRE_RESTART_DESCRIPTION': 'Algunos ajustes no tendrán efecto hasta que reinicies el juego.',
                'SETTING_SHOW_EVENT_SHORTCUTS': 'Mostrar atajos de opciones de eventos',
                'SETTING_AUTOSAVE': 'Intervalo de autoguardado', 'SETTING_SCROLL_SPEED': 'Velocidad de desplazamiento'}
LOCALIZATION.update({key: key for key in ('SETTING_TOOLTIP_MODE', 'SETTING_MAP_OVERLORD_HIGHLIGHT',
                                          'SETTING_HIDE_COAST_BORDER_ON_ZOOM', 'RESET_REACTIVE_ADVICE_CONFIRMATION_TEXT')})


def number(value):
    return int(value.split(')')[-1]) if isinstance(value, str) else value


def states(source: str) -> dict:
    return {b.get('name'): b for b in parse(source).descendants() if b.kind == 'state'}


def receiver(statements: list[str]):
    return parse(ss.button('test', '_down', 'yes', statements)).children[0]


class Engine(GuiEvaluator):
    """Evaluador con las funciones de Configuración y del menú que usan las expresiones."""
    def __init__(self):
        super().__init__()
        self.environment.update(
            HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=True,
            HasOpenResetReactiveTutorialPopup=False, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            Localize=lambda key: LOCALIZATION[key], GetString_CUTF8String=str, IntToString=str,
            EqualTo_int32=lambda a, b: number(a) == number(b), Add_int32=lambda a, b: number(a) + number(b),
            Subtract_int32=lambda a, b: number(a) - number(b), LessThan_int32=lambda a, b: number(a) < number(b),
            GetY_CVector2i=lambda vector: vector[1], GetEnumIndex=lambda setting: (0, self.position),
            JominiGUISetting=SimpleNamespace(ShouldShow=True))
        self.position = 0
        self.values['aac_cfg_rollover'] = 'r' * 4095

    def setting(self, title: str, **extra) -> None:
        self.environment['PdxSetting'] = SimpleNamespace(GetTitle=title, GetSetting='S', GetTooltip=extra.get('tooltip', ''),
                                                         GetSettingPromoted=SimpleNamespace(RequireRestart=extra.get('restart', False)))

    def condition(self, state) -> bool:
        return eval(state.get('trigger_when')[1:-1], {'__builtins__': {}}, self.environment)

    def message(self, outbox: str = ss.OUTBOX):
        wire = self.values.get(outbox, '')
        self.values[outbox] = ''
        if not wire:
            return None
        payload = wire.removeprefix('help help AACST1|').removesuffix('|AAC_END|').encode()
        return parse_sheet(payload, SESSION, {'settings': 'fixed'}, 'pause_settings_sheet', 'AACST1', ss.NOTICES)


class SettingsCursorTests(unittest.TestCase):
    PAGE = (('Idioma', ('Idioma',)), ('Partidas guardadas', ('Intervalo de autoguardado',)),
            ('Ayuda emergente', ('Modo ayuda emergente', 'Retardo herramientas')))

    def setUp(self):
        self.e = Engine()
        self.driver = states(ss.settings_driver(SESSION))
        self.register = states(ss.register())['aac_cfg_register_when']
        self.category = states(ss.register_category())['aac_cfg_register_category_when']
        self.nav = {name: receiver(statements) for name, statements in ss.navigation().items()}
        self.e.values.update(aac_cfg_open='yes', aac_cfg_page='Partida')

    def collect(self, page, after='open'):
        """Ronda completa: inicio, notas en orden de pantalla (categoría tras sus ajustes) y fin."""
        self.e.values.update(aac_cfg_due='yes', aac_cfg_after=after)
        self.e.run(self.driver['aac_cfg_round_start_when'])
        self.assertEqual(self.e.values['aac_cfg_collect'], 'yes')
        for name, settings in page:
            for title in settings:
                self.e.setting(title)
                self.e.run(self.register)
            self.e.environment['SettingCategory'] = SimpleNamespace(GetName=name)
            self.e.run(self.category)
        self.e.run(self.driver['aac_cfg_round_end_when'])

    def press(self, key):
        self.e.run(self.nav[key], 'onclick')
        return self.e.values['aac_cfg_title'], self.e.values['aac_cfg_notice'], self.e.values['aac_cfg_cat_label']

    def test_round_numbers_settings_and_opens_on_the_first_with_page_and_category(self):
        self.collect(self.PAGE)
        self.assertEqual(self.e.values['aac_cfg_count'], 'iiii')
        self.assertEqual(self.e.values['aac_cfg_title'], 'Idioma')
        self.assertEqual((self.e.values['aac_cfg_notice'], self.e.values['aac_cfg_cat_label'], self.e.values['aac_cfg_tab_label']),
                         ('open', 'Configuración. Partida. Idioma', 'Partida'))
        self.assertEqual((self.e.values['aac_cfg_sig'], self.e.values['aac_cfg_ready']), ('', 'yes'))
        self.assertEqual((self.e.values['aac_cfg_ki'], self.e.values['aac_cfg_kii'], self.e.values['aac_cfg_kiii']),
                         ('Idioma', 'Partidas guardadas', 'Ayuda emergente'))
        # Una ventana nueva sube la generación; un cambio de página no.
        self.assertEqual(self.e.values['aac_generation'], 'g')
        self.collect(self.PAGE, after='page')
        self.assertEqual(self.e.values['aac_generation'], 'g')
        self.assertEqual(self.e.values['aac_cfg_notice'], 'tab')

    def test_arrows_cross_categories_announcing_them_and_repeat_at_the_edges(self):
        self.collect(self.PAGE)
        self.assertEqual(self.press('up')[:2], ('Idioma', ''))
        self.assertEqual(self.press('down'), ('Intervalo de autoguardado', 'category', 'Partidas guardadas'))
        self.assertEqual(self.press('down'), ('Modo ayuda emergente', 'category', 'Ayuda emergente'))
        self.assertEqual(self.press('down')[:2], ('Retardo herramientas', ''))
        self.assertEqual(self.press('down')[:2], ('Retardo herramientas', ''))
        self.assertEqual(self.press('up')[:2], ('Modo ayuda emergente', ''))
        self.assertEqual(self.press('up'), ('Intervalo de autoguardado', 'category', 'Partidas guardadas'))
        # Cada movimiento pide releer: la firma vacía hace que el productor del ajuste enfocado publique.
        self.assertEqual((self.e.values['aac_cfg_sig'], self.e.values['aac_cfg_detail']), ('', ''))

    def test_pages_keys_jump_between_categories_home_and_end(self):
        self.collect(self.PAGE)
        self.assertEqual(self.press('page_down'), ('Intervalo de autoguardado', 'category', 'Partidas guardadas'))
        self.assertEqual(self.press('page_down'), ('Modo ayuda emergente', 'category', 'Ayuda emergente'))
        self.assertEqual(self.press('page_down'), ('Modo ayuda emergente', 'category', 'Ayuda emergente'))
        self.press('down')
        self.assertEqual(self.press('page_up'), ('Intervalo de autoguardado', 'category', 'Partidas guardadas'))
        self.assertEqual(self.press('page_up'), ('Idioma', 'category', 'Idioma'))
        self.assertEqual(self.press('page_up'), ('Idioma', 'category', 'Idioma'))
        self.assertEqual(self.press('end'), ('Retardo herramientas', 'category', 'Ayuda emergente'))
        self.assertEqual(self.press('home'), ('Idioma', 'category', 'Idioma'))

    def test_shorter_page_ignores_ordinals_left_by_the_previous_one(self):
        self.collect(self.PAGE)
        self.collect((('General', ('Volumen general', 'Música')),), after='page')
        self.assertEqual((self.e.values['aac_cfg_cat_label'], self.e.values['aac_cfg_tab_label']), ('General', 'Partida'))
        self.assertEqual(self.press('down')[:2], ('Música', ''))
        self.assertEqual(self.press('down')[:2], ('Música', ''))
        self.assertEqual(self.press('page_down')[:2], ('Música', 'category'))
        self.assertEqual(self.e.values.get('aac_cfg_kiii', ''), '')

    def test_empty_page_is_reported_instead_of_reading(self):
        self.collect(())
        self.assertEqual(self.e.values['aac_cfg_ready'], '')
        self.assertEqual(self.e.values['aac_cfg_said'], 'No se pudo leer esta página.')


class SettingsReadingTests(unittest.TestCase):
    def setUp(self):
        self.e = Engine()
        self.e.values.update(aac_cfg_open='yes', aac_cfg_ready='yes', aac_cfg_title='Mostrar DLC de evento', aac_cfg_n='iii',
                             aac_cfg_notice='category', aac_cfg_cat_label='Eventos', aac_cfg_tab_label='Partida',
                             aac_generation='g', aac_revision='r')
        self.e.setting('Mostrar DLC de evento', tooltip='Muestra el DLC.', restart=True)
        self.checked = True
        self.e.environment['GetIsChecked'] = lambda setting: self.checked
        self.boolean = states(ss.readers(SESSION, 'bool', "Select_CString(GetIsChecked(PdxSetting.GetSetting), 'activado', 'desactivado')"))

    def test_focused_setting_reads_title_value_and_restart_then_announces_changes(self):
        read, watch = self.boolean['aac_cfg_read_bool_when'], self.boolean['aac_cfg_watch_bool_when']
        self.assertTrue(self.e.condition(read))
        self.assertFalse(self.e.condition(watch))
        self.e.run(read)
        message = self.e.message()
        self.assertEqual((message.notice, message.category_label, message.tab_label), ('category', 'Eventos', 'Partida'))
        self.assertEqual(message.speech, 'Eventos. Mostrar DLC de evento, activado, requiere reiniciar.')
        self.assertEqual((self.e.values['aac_cfg_notice'], self.e.values['aac_revision']), ('', 'rr'))
        # Con la firma al día no vuelve a publicar ni a avisar.
        self.assertFalse(self.e.condition(read))
        self.assertFalse(self.e.condition(watch))
        self.checked = False
        self.assertTrue(self.e.condition(watch))
        self.e.run(watch)
        self.assertEqual(self.e.values['aac_cfg_said'], 'desactivado')

    def test_other_settings_stay_silent_and_tooltip_is_read_on_request(self):
        self.e.values['aac_cfg_title'] = 'Mostrar desnudos'
        self.assertFalse(self.e.condition(self.boolean['aac_cfg_read_bool_when']))
        self.e.values.update(aac_cfg_title='Mostrar DLC de evento', aac_cfg_detail='yes', aac_cfg_sig='')
        self.assertFalse(self.e.condition(self.boolean['aac_cfg_read_bool_when']))
        detail = states(ss.detail(SESSION))['aac_cfg_read_detail_when']
        self.assertTrue(self.e.condition(detail))
        self.e.run(detail)
        message = self.e.message()
        self.assertTrue(message.detail)
        self.assertEqual(message.text, 'Muestra el DLC.')

    def test_nothing_reads_until_the_round_is_over_or_outside_the_pause_menu(self):
        read = self.boolean['aac_cfg_read_bool_when']
        self.e.values['aac_cfg_ready'] = ''
        self.assertFalse(self.e.condition(read))
        self.e.values['aac_cfg_ready'] = 'yes'
        self.e.environment['IsPauseMenuShown'] = False
        self.assertFalse(self.e.condition(read))

    def test_ctrl_space_is_the_only_shortcut_on_native_controls_and_yields_outside_the_game(self):
        self.assertIn('shortcut = _ctrl_space', ss.keyboard())
        enabled = re.search(r'enabled = "\[(.*)\]"', ss.keyboard()).group(1)
        evaluate = lambda: eval(enabled, {'__builtins__': {}}, self.e.environment)
        self.assertFalse(evaluate())   # sin Ctrl
        self.e.environment['IsCtrlDown'] = True
        self.assertTrue(evaluate())
        # Regresión run 92ea3c7a: fuera de la partida o con otro ajuste enfocado el control no recibe la tecla.
        self.e.environment['IsPauseMenuShown'] = False
        self.assertFalse(evaluate())
        self.e.environment['IsPauseMenuShown'] = True
        self.e.values['aac_cfg_title'] = 'Otro ajuste'
        self.assertFalse(evaluate())


class SliderTests(unittest.TestCase):
    """Run 0.6.24: la barra enlazada se movió (50 → 45 → 40) y se avisó «no cambió» aunque había cambiado."""
    def test_value_change_clears_the_pending_nudge_so_it_does_not_expire_falsely(self):
        e = Engine()
        e.setting('Velocidad de desplazamiento')
        self.volume = '40%'
        e.environment['PdxValueSetting'] = SimpleNamespace(GetFormatedValue=lambda setting: self.volume)
        e.values.update(aac_cfg_open='yes', aac_cfg_ready='yes', aac_cfg_title='Velocidad de desplazamiento', aac_cfg_n='i',
                        aac_cfg_sig='g/i/', aac_generation='g', aac_cfg_value='45%', aac_cfg_nudge='prev')
        watch = states(ss.readers(SESSION, 'value', 'PdxValueSetting.GetFormatedValue(PdxSetting.GetSetting)'))['aac_cfg_watch_value_when']
        self.assertTrue(e.condition(watch))
        e.run(watch)
        self.assertEqual((e.values['aac_cfg_said'], e.values['aac_cfg_nudge']), ('40%', ''))
        expire = states(ss.slider_nudge()[1])['aac_cfg_nudge_expire_when']
        e.values['aac_cfg_said'] = ''
        e.run(expire)
        self.assertEqual(e.values['aac_cfg_said'], '')

    def test_every_nudged_slider_has_a_step_and_localization_key(self):
        self.assertIn('SETTING_SCROLL_SPEED', ss.NUDGE_STEPS)
        self.assertNotIn('SETTING_RENDER_SCALE', ss.NUDGE_STEPS)
        self.assertEqual(float(ss.NUDGE_STEPS['SETTING_Music']), 0.05)


class DropdownTests(unittest.TestCase):
    def setUp(self):
        self.e = Engine()
        self.e.setting('Mostrar atajos de opciones de eventos')

    def key(self, step, position, current):
        self.e.position = position
        self.e.environment['EnumSettingEntry'] = SimpleNamespace(GetEnumString=current)
        key, status = ss.dropdown_key(step)
        evaluate = lambda expression: eval(expression, {'__builtins__': {}}, self.e.environment)
        return evaluate(key), evaluate(status)

    def test_neighbour_key_by_position_with_the_current_option_verified(self):
        self.assertEqual(self.key(1, 0, 'ONLY_TOOLTIPS'), ('OPTIONS_AND_TOOLTIPS', 'yes'))
        self.assertEqual(self.key(1, 1, 'OPTIONS_AND_TOOLTIPS'), ('NOWHERE', 'yes'))
        self.assertEqual(self.key(1, 2, 'NOWHERE'), ('', 'yes'))
        self.assertEqual(self.key(-1, 0, 'ONLY_TOOLTIPS'), ('', 'yes'))
        self.assertEqual(self.key(-1, 2, 'NOWHERE'), ('OPTIONS_AND_TOOLTIPS', 'yes'))
        # Si la opción actual no es la esperada, no se elige nada.
        self.assertEqual(self.key(1, 0, 'NOWHERE'), ('', 'no'))

    def test_unknown_lists_use_options_learnt_from_an_opened_dropdown(self):
        self.e.setting('Modo de visualización')
        self.assertEqual(self.key(1, 0, 'windowed'), ('', ''))
        self.e.values.update(aac_cfg_otitle='Modo de visualización', aac_cfg_o1='borderless')
        self.assertEqual(self.key(1, 0, 'windowed'), ('borderless', 'yes'))

    def test_step_chooses_the_key_once_and_refusals_are_spoken(self):
        actors = states(ss.dropdown_actors())
        chosen = []
        self.e.environment.update(ShouldShowSegmentedControlForSetting=lambda setting: False,
                                  SelectEnumWithString=lambda key, setting: chosen.append(key))
        self.e.position = 0
        self.e.environment['EnumSettingEntry'] = SimpleNamespace(GetEnumString='ONLY_TOOLTIPS', AccessSetting='S')
        self.e.values.update(aac_cfg_open='yes', aac_cfg_ready='yes', aac_cfg_title='Mostrar atajos de opciones de eventos',
                             aac_cfg_step='next')
        self.assertTrue(self.e.condition(actors['aac_cfg_list_next_when']))
        self.assertFalse(self.e.condition(actors['aac_cfg_list_prev_when']))
        self.e.run(actors['aac_cfg_list_next_when'])
        self.assertEqual((self.e.values['aac_cfg_choice'], self.e.values['aac_cfg_refusal'], self.e.values['aac_cfg_step']),
                         ('OPTIONS_AND_TOOLTIPS', '', ''))
        self.e.run(actors['aac_cfg_list_choose_when'])
        self.assertEqual(chosen, ['OPTIONS_AND_TOOLTIPS'])
        self.e.values['aac_cfg_step'] = 'prev'
        self.e.run(actors['aac_cfg_list_prev_when'])
        self.assertEqual(self.e.values['aac_cfg_refusal'], 'yes')
        self.assertFalse(self.e.condition(actors['aac_cfg_list_choose_when']))
        self.e.run(actors['aac_cfg_list_refuse_when'])
        self.assertEqual(self.e.values['aac_cfg_said'], 'Sin más opciones.')
        self.e.setting('Desplazamiento ratón')
        self.e.values.update(aac_cfg_title='Desplazamiento ratón', aac_cfg_step='next')
        self.e.run(actors['aac_cfg_list_next_when'])
        self.e.run(actors['aac_cfg_list_refuse_when'])
        self.assertEqual(self.e.values['aac_cfg_said'], 'Esta lista aún no se puede cambiar con el teclado.')


class RegistryTests(unittest.TestCase):
    def test_sheet_is_a_pause_layer_child_with_its_own_outbox_and_unique_variables(self):
        spec = campaign_sheets.spec('pause_settings')
        self.assertEqual((spec.layer, spec.submenu, spec.protocol), ('pause', 'settings', 'AACST1'))
        self.assertIn(('pause_settings', ss.OUTBOX), OUTBOXES)
        self.assertEqual(len(ss.VARIABLES), len(set(ss.VARIABLES)))
        self.assertEqual(ss.contract()['protocol'], 'AACST1')
        self.assertIn('settings', ss.contract()['categories'])
        self.assertIn('pause_settings_sheet', campaign_sheets.parents()) if callable(campaign_sheets.parents) else None

    def test_pause_menu_opens_settings_with_enter_and_prefixes_saved_notice(self):
        import pause_menu_sheet as pm
        row = next(s for s in pm.SEGMENTS if s.key == 'settings')
        self.assertEqual(row.action.action, 'PauseMenu.OpenSettings')
        self.assertIn(ss.SAVED, row.text)
        self.assertNotIn('settings', [k.key for k in pm.NATIVE_KEYS])


class SettingsGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name)
        cls.manifest = generate(GAME, cls.output, str(uuid.uuid4()), False)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def read(self, relative):
        return (self.output / relative).read_text(encoding='utf-8-sig')

    def test_manifest_and_driver_in_meta_info(self):
        self.assertEqual(self.manifest['sheets']['pause_settings_sheet']['protocol'], 'AACST1')
        hud = self.read('gui/hud.gui')
        meta = next(b for b in parse(hud).children if b.get('name') == 'meta_info')
        self.assertIn('aac_pause_settings', hud[meta.opening:meta.closing])

    def test_window_has_no_cycles_and_never_calls_the_console(self):
        source = self.read('gui/settings/setting_types.gui')
        self.assertNotIn('ExecuteConsoleCommand', source)
        for block in parse(source).descendants():
            if block.kind == 'state' and (block.get('name') or '').startswith('aac_'):
                self.assertIsNone(block.get('next'), block.get('name'))
                if block.get('name') != 'aac_cfg_harvest_once':
                    self.assertIsNone(block.get('trigger_on_create'), block.get('name'))

    def test_utf8_texts_are_converted_before_string_functions(self):
        for line in self.read('gui/settings/setting_types.gui').splitlines():
            if 'aac_cfg' not in line:
                continue
            for getter in ('PdxSetting.GetTitle', 'SettingCategory.GetName', 'SettingsPage.GetName',
                           'AccessActivePage.GetName', 'EnumSettingEntry.GetGUIName', 'PdxSetting.GetTooltip'):
                raw = len(re.findall(re.escape(getter), line))
                wrapped = len(re.findall(r'GetString_CUTF8String\((?:JominiSettingsWindow\.)?' + re.escape(getter), line))
                self.assertEqual(raw, wrapped, line[:200])

    def test_native_controls_keep_callbacks_and_vale_yields_enter(self):
        tree = parse(self.read('gui/settings/setting_types.gui'))
        check = next(b for b in tree.descendants() if b.get('name') == 'setting_bool_cb')
        self.assertIsNone(check.get('onclick'))
        self.assertEqual(check.get('shortcut'), '_ctrl_space')
        action = next(b for b in tree.descendants() if b.get('name') == 'setting_callback_button')
        self.assertEqual(action.get('shortcut'), '_ctrl_space')
        vale = next(b for b in tree.descendants() if b.kind == 'button_primary' and b.get('onclick') == '[JominiSettingsWindow.SaveAndClose]')
        self.assertEqual(vale.get('shortcut'), 'close_window')
        self.assertIn(f'Not({ss.CFG_BASE})', vale.get('enabled'))
        # Escape sigue cerrando y guardando con el aspa de la cabecera.
        names = {b.get('name') for b in tree.descendants()}
        for name in ('aac_cfg_down', 'aac_cfg_up', 'aac_cfg_page_down', 'aac_cfg_page_up', 'aac_cfg_home', 'aac_cfg_end',
                     'aac_cfg_left', 'aac_cfg_right', 'aac_cfg_repeat', 'aac_cfg_detail', 'aac_cfg_save'):
            self.assertIn(name, names)
        bar = next(b for b in tree.descendants() if b.get('name') == 'setting_value_scrollbar')
        self.assertIn('Add_float(PdxValueSetting.GetValue(PdxSetting.GetSetting)', bar.get('value'))

    def test_every_shortcut_added_to_the_window_depends_on_the_pause_menu(self):
        # Regresión run 92ea3c7a: Intro de la ventana oculta de Configuración se quedaba con Continuar y Nueva partida
        # del menú principal. Ningún receptor propio o puesto en un control nativo puede estar vivo fuera del menú de pausa.
        tree = parse(self.read('gui/settings/setting_types.gui'))
        added = [b for b in tree.descendants() if b.get('shortcut') in ('_up', '_down', 'zoom_in', 'zoom_out', '_home', '_end',
                                                                          '_left', '_right', '_alt_v', '_shift_v', '_ctrl_return',
                                                                          '_ctrl_space')]
        self.assertGreaterEqual(len(added), 13)
        for block in added:
            self.assertIn('IsPauseMenuShown', block.get('enabled') or '', block.get('name'))
        for block in tree.descendants():
            if block.kind in ('dropdown_menu_standard', 'dropDown', 'dropdown'):
                self.assertIsNone(block.get('shortcut'), block.get('name'))
            if block.get('shortcut') in ('confirm', 'confirm_2', '_return') and block.kind != 'button_primary':
                self.fail(f'Intro en un control de Configuración: {block.get("name")}')

    def test_pause_menu_reads_the_saved_notice_and_opens_settings(self):
        source = self.read('gui/frontend_ingame_menu.gui')
        self.assertIn(ss.SAVED, source)
        self.assertNotIn('Esta ventana aún no tiene lectura', source)


if __name__ == '__main__':
    unittest.main()
