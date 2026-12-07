"""Traducción del mod (0.9.2, docs/traduccion-infraestructura-0.9.2.md): catálogos, localización, idioma y literales.

La guarda de literales cuenta, por archivo de tools/ y companion/, los textos en español que quedan fuera de los
catálogos y los compara con tests/translation_pending.json: al traducir una superficie baja su cuenta y hay que
regenerar la lista con `python tests/test_translation.py --pending`; un texto nuevo en español la hace fallar.
Es heurística (acentos y palabras españolas frecuentes): una palabra suelta sin acento, como «Oro», se le escapa.

0.9.3 (docs/traduccion-gui-0.9.3.md): un literal de la GUI que está en `gui_phrases_english.PHRASES` ya no cuenta,
porque la generación lo cambia por Localize. `GeneratedPhraseTests` mira la salida generada: todas las frases se usan,
solo dentro de expresiones, y las superficies traducidas no conservan español.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import string
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
from generation_cache import generate
import campaign_summary as summary
import gui_expr
import gui_text
from gui_source import parse
import translate_gui
from protocol import ClockState, Decoder, Item
from test_gui_diagnostics import GuiEvaluator
from translation import Environment, game_localize
import voice_text

PENDING = ROOT / 'tests/translation_pending.json'
SESSION = 'translation-test'
# Herramientas del desarrollador: su salida nunca llega al jugador (el trabajo interno sigue en español).
EXEMPT = {
    'tools/build_release.py', 'tools/update_game_contract.py', 'tools/check_engine_api.py', 'tools/survey_window.py',
    'tools/latency_report.py', 'tools/check_probe.py', 'tools/check_character_probe.py', 'tools/check_tutorial_probe.py',
    'tools/check_bookmark_collections_probe.py', 'tools/gui_text_spanish.py', 'companion/voice_text_spanish.py',
    'tools/translate_gui.py', 'tools/gui_phrases_english.py', 'tools/gui_phrases_english_sheets.py',
    'tools/gui_phrases_english_county.py', 'tools/gui_text_german.py', 'tools/gui_phrases_german.py',
    'companion/voice_text_german.py',
}
# 0.9.3: superficies cuya GUI generada ya no lleva español (la vista de condado, desde 0.9.5).
TRANSLATED_OUTPUTS = ('gui/window_character.gui', 'gui/hud.gui', 'gui/frontend_ingame_menu.gui',
                      'gui/window_save_game.gui', 'gui/frontend_load.gui', 'gui/frontend_main.gui',
                      'gui/frontend_bookmarks.gui', 'gui/settings/setting_types.gui', 'gui/window_message_settings.gui',
                      'gui/window_resign_confirmation.gui', 'gui/window_tutorial.gui', 'gui/window_county_view.gui')
SPANISH = re.compile(r'[áéíóúñÁÉÍÓÚÑ¿¡]|\b(?:de|del|la|las|el|los|en|por|para|con|sin|una?|al|que|sus?|más|años?|intro|'
                     r'mayús|espacio|retroceso|supr|pág|abrir|cerrar|disponible|ninguno|ninguna|sí)\b', re.IGNORECASE)
GUI_LITERAL = re.compile(r"'([^'\n]*)'")
ERRORS = {'ValueError', 'KeyError', 'TypeError', 'RuntimeError', 'AssertionError', 'Exception', 'OSError', 'print'}


def _docstrings(tree: ast.AST) -> set[int]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                found.add(id(first.value))
    return found


def _ignored(tree: ast.AST) -> set[int]:
    """Textos del desarrollador: excepciones, errores del decodificador, print, aserciones y ayudas de argparse."""
    skipped: set[int] = set()

    def skip(node: ast.AST) -> None:
        skipped.update(id(n) for n in ast.walk(node))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Raise, ast.Assert)):
            skip(node)
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ''
            owner = func.value if isinstance(func, ast.Attribute) else None
            owner_name = (owner.attr if isinstance(owner, ast.Attribute) else owner.id if isinstance(owner, ast.Name)
                          else '')
            if name in ERRORS or (name == 'append' and owner_name.endswith('errors')):
                skip(node)
            for keyword in node.keywords:
                if keyword.arg in ('help', 'description'):
                    skip(keyword.value)
    return skipped


def spanish_texts(path: Path) -> list[str]:
    """Textos en español de un módulo: en tools/, cada literal de la GUI ('…') y cada cadena sin comillas de la GUI."""
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    skipped = _docstrings(tree) | _ignored(tree)
    texts: list[str] = []
    inside_fstring: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            inside_fstring.update(id(n) for n in ast.walk(node) if n is not node)
    for node in ast.walk(tree):
        if id(node) in skipped or id(node) in inside_fstring:
            continue
        if isinstance(node, ast.JoinedStr):
            value = ''.join(v.value if isinstance(v, ast.Constant) else '{}' for v in node.values)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value
        else:
            continue
        literals = GUI_LITERAL.findall(value)
        if literals:
            texts += [literal for literal in literals if SPANISH.search(literal) and literal not in gui_text.PHRASES]
        elif SPANISH.search(value) and value not in gui_text.PHRASES:
            texts.append(value)
    return texts


def pending_counts() -> dict[str, int]:
    counts = {}
    for folder in ('tools', 'companion'):
        for path in sorted((ROOT / folder).glob('*.py')):
            relative = path.relative_to(ROOT).as_posix()
            if relative not in EXEMPT:
                count = len(spanish_texts(path))
                if count:
                    counts[relative] = count
    return counts


class CatalogTests(unittest.TestCase):
    def test_gui_catalogs_are_complete_and_valid(self):
        gui_text.check()
        self.assertEqual(set(gui_text.CATALOGS), {'english', 'german', 'spanish'})

    def test_gui_catalog_rejects_engine_and_transport_characters(self):
        for bad in ('[Get]', '$X$', '#bold', '@icon!', 'a|b', 'a"b', 'line\nbreak', ''):
            with self.subTest(bad=bad):
                saved = gui_text.CATALOGS['spanish']['of']
                gui_text.CATALOGS['spanish']['of'] = bad
                try:
                    with self.assertRaises(ValueError):
                        gui_text.check()
                finally:
                    gui_text.CATALOGS['spanish']['of'] = saved

    def test_voice_catalogs_have_the_same_keys_and_fields(self):
        english = voice_text.CATALOGS['english']
        fields = lambda text: sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)
        for language in ('german', 'spanish'):
            other = voice_text.CATALOGS[language]
            self.assertEqual(set(english), set(other), language)
            for key in english:
                self.assertEqual(fields(english[key]), fields(other[key]), (language, key))

    def test_voice_tables_have_the_same_keys(self):
        for table in ('ICONS', 'SHEET_ICONS', 'CHARACTERS', 'RULES'):
            english = getattr(voice_text.MODULES['english'], table)
            self.assertTrue(all(isinstance(value, str) and value for value in english.values()), table)
            for language in ('german', 'spanish'):
                other = getattr(voice_text.MODULES[language], table)
                self.assertEqual(set(english), set(other), (language, table))
        for language in ('english', 'german', 'spanish'):
            for key, pattern in voice_text.MODULES[language].RULES.items():
                re.compile(pattern)
                self.assertFalse(any(ord(c) < 32 for c in pattern), (language, key))

    def test_unknown_key_is_refused_at_generation(self):
        with self.assertRaises(KeyError):
            gui_text.t('no_such_text')


class PhraseTests(unittest.TestCase):
    def test_phrases_become_localize_only_inside_expressions(self):
        gui = ('# \'Ubicación: \' en un comentario\n'
               'text = "Ubicación: [Concatenate(\'Ubicación: \', Localize(\'Ninguno.\'))]"\n'
               'raw = "[Select_CString(x, \'Ninguno.\', \'[no]\')]"\n')
        used: set[str] = set()
        out = gui_text.localize_phrases(gui, used)
        key = f"Localize('AAC_{gui_text.phrase_key('Ubicación: ')}')"
        none = f"Localize('AAC_{gui_text.phrase_key('Ninguno.')}')"
        self.assertEqual(out, ('# \'Ubicación: \' en un comentario\n'
                               f'text = "Ubicación: [Concatenate({key}, Localize(\'Ninguno.\'))]"\n'
                               f'raw = "[Select_CString(x, {none}, \'[no]\')]"\n'))
        self.assertEqual(used, {'Ubicación: ', 'Ninguno.'})
        # Expresión suelta (la usan las pruebas): un literal tras un Localize no se desalinea.
        self.assertEqual(gui_text.localize_phrases("Concatenate(Localize('AAC_x'), 'Ninguno.')"),
                         f"Concatenate(Localize('AAC_x'), {none})")

    def test_phrase_texts_by_language_and_rules(self):
        key = gui_text.phrase_key('Ubicación: ')
        self.assertEqual(gui_text.text(key, 'spanish'), 'Ubicación: ')
        self.assertEqual(gui_text.text(key, 'english'), 'Location: ')
        self.assertEqual(gui_text.text(key, 'german'), 'Ort: ')
        self.assertEqual(gui_text.text(key, 'french'), 'Location: ')
        self.assertEqual(gui_text.resolve(f'AAC_{key}', 'english'), 'Location: ')
        for bad in ({'guerra': 'war'}, {'Mar ': 'Sea '}, {'Oro: ': "Gold's: "}, {'Oro: ': '[Gold]'}, {'Oro: ': ' '}):
            with self.subTest(bad=bad):
                saved = dict(gui_text.PHRASES)
                gui_text.PHRASES.update(bad)
                gui_text._PHRASE_KEYS.update({gui_text.phrase_key(k): k for k in bad})
                try:
                    with self.assertRaises(ValueError):
                        gui_text.check()
                finally:
                    gui_text.PHRASES.clear()
                    gui_text.PHRASES.update(saved)
                    gui_text._PHRASE_KEYS.clear()
                    gui_text._PHRASE_KEYS.update({gui_text.phrase_key(k): k for k in saved})


class GeneratedPhraseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.output = Path(cls.folder.name)
        cls.manifest = generate(GAME, cls.output, '0aac0093-0000-4000-8000-000000000093', False)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def gui(self, relative: str) -> str:
        return (self.output / relative).read_text(encoding='utf-8-sig')

    def test_every_phrase_is_used_and_only_inside_expressions(self):
        translation = self.manifest['translation']
        self.assertEqual((translation['phrases'], translation['phrases_used']), (len(gui_text.PHRASES),) * 2)
        marker = f"Localize('{gui_text.PREFIX}p"
        for path in sorted((self.output / 'gui').rglob('*.gui')):
            text = path.read_text(encoding='utf-8-sig')
            if marker in text:
                inside = sum(expression.count(marker) for expression in translate_gui.expressions(text))
                self.assertEqual(text.count(marker), inside, path.relative_to(self.output).as_posix())

    def test_translated_surfaces_have_no_spanish_left(self):
        # 0.9.4: toda la GUI generada salvo UNTRANSLATED_OUTPUTS (vacío desde 0.9.5, que traduce la vista de condado).
        outputs = sorted(path.relative_to(self.output).as_posix() for path in (self.output / 'gui').rglob('*.gui'))
        self.assertTrue(set(TRANSLATED_OUTPUTS) <= set(outputs))
        for relative in outputs:
            if relative in gui_text.UNTRANSLATED_OUTPUTS:
                continue
            with self.subTest(relative=relative):
                self.assertEqual(dict(translate_gui.spanish_tokens(self.gui(relative))), {})

    def test_county_view_is_translated_and_its_cursor_does_not_grow(self):
        # 0.9.5: la vista de condado se traduce; sus dos onclick gigantes del cursor (test_expression_budget) no llevan
        # texto, así que el paso final no los toca.
        text = self.gui('gui/window_county_view.gui')
        for phrase in ('Baronías', 'Distritos posibles', 'Sin tipos de posesión.'):
            self.assertIn(f"Localize('{gui_text.PREFIX}{gui_text.phrase_key(phrase)}')", text)
        giants = [expression for expression in translate_gui.expressions(text) if len(expression) > 128 * 1024]
        self.assertEqual(len(giants), 2)
        for expression in giants:
            self.assertNotIn(f"Localize('{gui_text.PREFIX}p", expression)

    def test_localization_files_carry_the_phrases(self):
        key = f"{gui_text.PREFIX}{gui_text.phrase_key('Ubicación: ')}"
        english = (self.output / 'localization/english/aac_ui_l_english.yml').read_text(encoding='utf-8-sig')
        spanish = (self.output / 'localization/spanish/aac_ui_l_spanish.yml').read_text(encoding='utf-8-sig')
        self.assertIn(f' {key}:0 "Location: "', english)
        self.assertIn(f' {key}:0 "Ubicación: "', spanish)


class LocalizationFileTests(unittest.TestCase):
    def test_nine_languages_with_the_same_keys_spanish_and_english_texts(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            gui_text.write_localization(GAME, output)
            pattern = re.compile(r'^ ([A-Za-z_]+):0 "(.*)"$', re.MULTILINE)
            files = {}
            for relative, language in zip(gui_text.localization_outputs(), gui_text.LANGUAGES):
                raw = (output / relative).read_bytes()
                self.assertTrue(raw.startswith(b'\xef\xbb\xbf'), relative)
                text = raw.decode('utf-8-sig').replace('\r\n', '\n')
                self.assertTrue(text.startswith(f'l_{language}:\n'))
                files[language] = dict(pattern.findall(text))
            self.assertEqual(len(files), 9)
            keys = set(files['english'])
            for language, values in files.items():
                self.assertEqual(set(values), keys, language)
                self.assertEqual(values['AAC_LANG'], language)
                expected = language if language in gui_text.CATALOGS else 'english'
                self.assertEqual(values['AAC_per_month'], gui_text.text('per_month', expected), language)
            self.assertEqual(files['spanish']['AAC_decimal'], ',')
            self.assertEqual(files['german']['AAC_decimal'], ',')
            self.assertEqual(files['french']['AAC_decimal'], '.')

    def test_keys_do_not_collide_with_game_keys(self):
        from province_navigation import game_localization_hashes, murmur3
        taken = game_localization_hashes(GAME)
        self.assertFalse([k for k in gui_text.keys() if murmur3(k) in taken])


class LanguageMarkTests(unittest.TestCase):
    def test_campaign_emitter_and_menu_messages_carry_the_language_before_the_pad(self):
        from event_accessibility import campaign_emitter
        import main_menu
        self.assertIn("Concatenate(' AACLANG=', Concatenate(Localize('AAC_LANG'), ' xxxx", campaign_emitter())
        message = main_menu.message(SESSION, 'new', 'new_game_button', 'single', "'(bool)yes'", "'Nueva'", "''", "''")
        engine = GuiEvaluator()
        engine.values['aac_generation'], engine.values['aac_revision'] = 'g', 'r'
        for language in ('spanish', 'english'):
            engine.environment.language = language
            text = eval(message, {'__builtins__': {}}, engine.environment)
            self.assertIn(f'|AAC_END| AACLANG={language} xxxx', text)
            self.assertEqual(voice_text.LanguageMarks().feed(text.encode()), language)

    def test_marks_split_between_reads_are_found_once(self):
        marks = voice_text.LanguageMarks()
        self.assertIsNone(marks.feed(b'help help AAC1|x|AAC_END| AACLA'))
        self.assertEqual(marks.feed(b'NG=spanish xxxxxxxx'), 'spanish')
        self.assertIsNone(marks.feed(b'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'))
        self.assertEqual(marks.feed(b'|AAC_END| AACLANG=french xx'), 'french')
        self.assertIsNone(marks.feed(b'|AAC_END| AACLANG=klingon xx'))

    def test_settings_language_reads_the_multiline_block(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder)
            self.assertIsNone(voice_text.settings_language(profile))
            (profile / 'pdx_settings.txt').write_text(
                'System={\n\t"language"={\n\t\tversion=0\n\t\tvalue="l_spanish"\n\t}\n}\n', encoding='utf-8')
            self.assertEqual(voice_text.settings_language(profile), 'spanish')

    def test_other_game_languages_speak_english(self):
        with voice_text.speaking('german'):
            self.assertEqual((voice_text.game_language(), voice_text.language()), ('german', 'german'))
            self.assertEqual(voice_text.t('paused'), 'Pausiert')
        with voice_text.speaking('french'):
            self.assertEqual((voice_text.game_language(), voice_text.language()), ('french', 'english'))
            self.assertEqual(voice_text.t('paused'), 'Paused')
        self.assertEqual(voice_text.language(), 'spanish')


class EnglishSpeechTests(unittest.TestCase):
    def test_clock_and_control_states(self):
        clock = lambda kind, **f: ClockState(SESSION, 1, 1, kind, '1st of January, 867', 5, f.get('manual', True),
                                             f.get('event', False), f.get('succession', False), f.get('reason', ''))
        with voice_text.speaking('english'):
            self.assertEqual(clock('query').speech, '1st of January, 867. Speed 5. Paused.')
            self.assertEqual(clock('speed_up').speech, 'Speed 5.')
            self.assertEqual(clock('pause', manual=False).speech, 'Running.')
            self.assertEqual(clock('pause', event=True, reason='Advice').speech, 'Paused by an event. Advice.')
            item = Item(SESSION, 'lobby', 1, 1, 'x', 'x', 's', False, 'Ironman', '', role='checkbox', checked=True)
            self.assertEqual(item.speech, 'Ironman. Checked. Unavailable')
        self.assertEqual(clock('query').speech, '1st of January, 867. Velocidad 5. En pausa.')

    def test_shared_numbers_follow_the_game_language(self):
        environment = Environment(GuiEvaluator().environment, language='english')
        environment.update(IntToString=str, EqualTo_int32=lambda a, b: int(a) == int(str(b).split(')')[-1]),
                           FixedPointToInt=int, Multiply_CFixedPoint=lambda a, b: a * int(str(b).split(')')[-1]),
                           Abs_int32=abs, LessThan_int32=lambda a, b: int(a) < int(str(b).split(')')[-1]),
                           Add_int32=lambda a, b: int(a) + int(str(b).split(')')[-1]),
                           Divide_int32=lambda a, b: int(a) // int(str(b).split(')')[-1]),
                           Modulo_int32=lambda a, b: int(a) % int(str(b).split(')')[-1]))
        run = lambda expression, language: eval(expression, {'__builtins__': {}},
                                                Environment(environment, language=language))
        self.assertEqual(run(gui_expr.years('1'), 'english'), '1 year')
        self.assertEqual(run(gui_expr.years('41'), 'english'), '41 years')
        self.assertEqual(run(gui_expr.years('41'), 'spanish'), '41 años')
        self.assertEqual(run(gui_expr.decimal('2.66'), 'english'), '2.7')
        self.assertEqual(run(gui_expr.decimal('2.66'), 'spanish'), '2,7')
        self.assertEqual(run(gui_expr.balance('-1.25'), 'english'), '-1.2')


class EnglishSummaryTests(unittest.TestCase):
    """Alt+Z con el juego en inglés: textos del mod del catálogo inglés y nombres de los recursos del juego."""

    def test_gold_renown_and_pause_in_english(self):
        import test_campaign_summary as fixture
        case = fixture.SummaryTests('test_alt_z_opens_on_gold_and_reads_the_native_values')
        case.setUp()
        case.e.environment.language = 'english'
        case.e.environment['Localize'] = game_localize('english', fixture.CONCEPTS)
        with voice_text.speaking('english'):
            self.assertEqual(case.press('aac_summary_toggle', alt=True).speech, 'Gold: 378, +9.7 per month.')
            case.e.values['aac_summary_cursor'] = 'renown'
            self.assertEqual(case.press('aac_summary_repeat', alt=True).speech,
                             'Renown: 475, +1.2 per month. Level of Splendor: Ilustre.')
            case.e.values['aac_summary_cursor'] = 'pause'
            self.assertEqual(case.press('aac_summary_repeat', alt=True).speech, 'Paused.')
            self.assertEqual(case.press('aac_summary_toggle', alt=True).speech, 'Summary closed.')


class EnglishCompanionTests(unittest.TestCase):
    """Lo que dice la compañera con el juego en inglés: iconos, mapa, acantonamiento, eventos, hojas y eco."""

    def test_icons_and_game_text_rules(self):
        from collection_model import _clean_description
        from character_sheet_model import clean_sheet_text, keys_for_clicks
        with voice_text.speaking('english'):
            self.assertEqual(_clean_description('+10 \x16stress_gain_icon!'), '+10 Stress Gain.')
            self.assertEqual(_clean_description('Level of Splendor: \x16dynasty_prestige_icon! Insignificant'),
                             'Level of Splendor: Renown. Insignificant')
            # «You gained [stress_gain_i]20 [stress|E]»: el icono no se dice delante de su valor y de «Stress».
            self.assertEqual(_clean_description('You gained \x16stress_gain_icon!20 Stress'), 'You gained 20 Stress')
            self.assertEqual(_clean_description('\x16skill_diplomacy_icon!, \x16skill_martial_icon! and \x16skill_intrigue_icon!'),
                             'Diplomacy, Martial and Intrigue.')
            self.assertEqual(clean_sheet_text('Salary: 0.16 @gold_icon!/month'), 'Salary: 0.16 Gold per month')
            self.assertEqual(clean_sheet_text('@piety_icon_christian_2! 110'), 'Piety. 110')
            self.assertEqual(keys_for_clicks('Click to view. Right-click to cancel'), 'Enter to view. Delete to cancel')
        self.assertEqual(_clean_description('+10 \x16stress_gain_icon!'), '+10 Ganancia de estrés.')
        self.assertEqual(clean_sheet_text('Salario: 0.16 @gold_icon!/mes'), 'Salario: 0.16 Oro al mes')

    def test_summary_renown_level_without_its_icon(self):
        """Sesión 4f86e4ee: «Level of Splendor: Renombre. Insignificant.»; el icono del nivel ya no se dice."""
        from protocol import parse_summary
        payload = ('translation-test|g|r|move|renown|AAC_TEXT|Renown: 170, +0.6 per month. Level of Splendor: '
                   '\x16dynasty_prestige_icon! \x15L; \x15TOOLTIP:GAME_CONCEPT,dynasty_prestige_level_2 Insignificant\x15!\x15!').encode()
        with voice_text.speaking('english'):
            self.assertEqual(parse_summary(payload, SESSION, ['renown']).speech,
                             'Renown: 170, +0.6 per month. Level of Splendor: Insignificant.')

    def test_map_speech(self):
        from province_model import ProvinceMessage, LocationMap, location_text, neighbor_text
        row = lambda kind, **f: ProvinceMessage(SESSION, 1, 1, kind, 'capital', 1, 'c_dublin', f.get('slot', '-'),
                                                'c_meath', 'b_meath', f.get('direction', 'none'), f.get('passage', ''),
                                                'Dubhlinn', 'Norse-Gael', 'Catholic', f.get('holder', 'you'),
                                                f.get('neighbor', 'Meath'), f.get('neighbor_holder', ''))
        with voice_text.speaking('english'):
            self.assertEqual(row('home').speech,
                             'Camera on your capital. Dubhlinn. Culture: Norse-Gael. Faith: Catholic. Ruler: you.')
            self.assertEqual(row('query', holder='').speech,
                             'Dubhlinn. Culture: Norse-Gael. Faith: Catholic. Ruler: no ruler.')
            self.assertEqual(row('neighbor', slot='1', direction='ne', passage='mar', neighbor_holder='Earl Ruaidrí').speech,
                             'Meath, northeast, by sea. Ruler: Earl Ruaidrí.')
            self.assertEqual(row('neighbor', slot='2').speech, 'No neighbor in that position.')
            data = LocationMap({'1': [0, 0, 'c_a'], '2': [0, -10, 'c_b'], '3': [10, 0, 'c_c']},
                               {'c_a': ['c_b'], 'c_b': ['c_a', 'c_c'], 'c_c': ['c_b']})
            self.assertEqual(location_text('AACLOC~c~1~2~Location: Ailech.~Enter to view', data),
                             'Location: Ailech. North, county next to your capital. Enter to view')
            self.assertEqual(location_text('AACLOC~u~1~3~Location: Derry~', data),
                             'Location: Derry. East, 2 counties from your location')
            self.assertEqual(neighbor_text('AACNB~c_a~1~p~ple~3~1+~Kingdom of Scotland~King Malcolm~c_b~mar~905~guerra',
                                           {'c_a': [0, 0], 'c_b': [0, -10]}),
                             'King Malcolm, north, by sea. soldiers 905, at war. 3 vassals and more than 1 own counties, collapsed.')

    def test_station_event_sheet_and_typing(self):
        from station_model import target_text
        from event_model import EventMessage, EventReader
        from character_sheet_model import CharacterSheetMessage
        from gui_diagnostics import LoadWatch
        from keyboard_trace import key_text
        with voice_text.speaking('english'):
            self.assertEqual(target_text(('2', '6', 'k', '1', 'Dover', 'Kent', '1.0', '0.5', '0', '0', '0', '', '1')),
                             'Dover, Kent. Damage +1.0, toughness +0.5, pursuit +0, screen +0, siege +0. Current station. 2 of 6.')
            message = EventMessage(SESSION, 1, 1, 'event', 'option', 0, 2, False, False, False, 'Flee', '')
            self.assertEqual(EventReader().accept(message),
                             'Event. Option 1 of 2. Flee. Unavailable. Options not expanded')
            sheet = CharacterSheetMessage(SESSION, 1, 1, 'tab', False, 'traits', 'row', 0, 4, 'Traits', 'traits', 'Lustful')
            self.assertEqual(sheet.speech, 'Tab Traits. Lustful. 1 of 4.')
            self.assertEqual(LoadWatch().expired(0.0), None)
            self.assertEqual((key_text(0x08, ''), key_text(0x41, 'A'), key_text(0xBF, '?')),
                             ('backspace', 'capital A', 'question mark'))
        self.assertEqual(key_text(0x41, 'A'), 'mayúscula A')

    def test_save_name_row_turns_on_the_typing_echo_in_both_languages(self):
        # 0.9.3 (sesión f8130438): la hoja llega como Item con el texto en `name`, como la construye main.py.
        from main import is_typing
        row = lambda text, window='pause_save_sheet': Item(SESSION, window, 1, 1, 'name', 'name', 'save_window', True,
                                                           text, '', role='text')
        with voice_text.speaking('english'):
            self.assertTrue(is_typing(row('Type the name. Enter or Escape finish. Control Enter saves')))
            self.assertFalse(is_typing(row('Suggested name: autosave')))
            self.assertFalse(is_typing(row('Type the name.', window='pause_load_sheet')))
        with voice_text.speaking('spanish'):
            self.assertTrue(is_typing(row('Escribe el nombre. Intro o Escape terminan. Control Intro guarda')))


class SpanishLiteralGuardTests(unittest.TestCase):
    def test_spanish_texts_outside_the_catalogs_only_shrink(self):
        expected = json.loads(PENDING.read_text(encoding='utf-8'))
        actual = pending_counts()
        changed = {path: (expected.get(path, 0), count) for path, count in actual.items() if expected.get(path, 0) != count}
        changed.update({path: (count, 0) for path, count in expected.items() if path not in actual})
        grown = {path: pair for path, pair in changed.items() if pair[1] > pair[0]}
        self.assertEqual(grown, {}, 'Textos nuevos en español fuera de los catálogos (antes, ahora): usa gui_text.t o '
                                    'voice_text.t.')
        self.assertEqual(changed, {}, 'Bajó la cuenta de textos en español: regenera la lista con '
                                      '«python tests/test_translation.py --pending».')

    def test_translated_surfaces_have_no_spanish_left(self):
        for relative in ('tools/campaign_summary.py', 'tools/gui_expr.py', 'tools/gui_text.py', 'companion/voice_text.py',
                         'tools/event_names.py',
                         'companion/character_sheet_model.py', 'companion/collection_model.py', 'companion/event_model.py',
                         'companion/province_model.py', 'companion/station_model.py', 'companion/protocol.py'):
            self.assertEqual(spanish_texts(ROOT / relative), [], relative)

    def test_detector_sees_gui_literals_and_ignores_developer_texts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sample.py'
            path.write_text('"""Módulo de la sección."""\n'
                            'A = "\'Oro: \', \'Ningún vecino: \'"\n'
                            "B = f\"Select_CString({x}, ': marcada', ': sin rellenar')\"\n"
                            "C = 'Ninguno disponible'\n"
                            "def f():\n    raise ValueError('Inventario incompatible de la GUI')\n"
                            "D = 'help help AAC1|' + 'GetVariableSystem'\n", encoding='utf-8')
            # «Oro» se escapa (palabra suelta sin acento): la guarda es heurística.
            self.assertEqual(spanish_texts(path), ['Ningún vecino: ', ': sin rellenar', 'Ninguno disponible'])


if __name__ == '__main__':
    if sys.argv[1:] == ['--pending']:
        PENDING.write_text(json.dumps(pending_counts(), ensure_ascii=False, indent=1, sort_keys=True) + '\n',
                           encoding='utf-8')
        print(f'{PENDING.relative_to(ROOT)}: {sum(pending_counts().values())} textos en español pendientes.')
    else:
        unittest.main()
