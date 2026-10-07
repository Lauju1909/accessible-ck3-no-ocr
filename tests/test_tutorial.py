"""Contrato modal contrastado con la GUI original y el receptor de mensajes."""
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import uuid
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion')]
from build_mod import GAME
from generation_cache import generate
from gui_source import parse
from new_game import BOOKMARKS
from protocol import Decoder, Focus, PREFIX, PREFIX2, END
from tutorial import contracts

SESSION = 'tutorial-test'
BINDINGS = {c['identity']: (c['window'], c['logical_id'], c['section'], c['role']) for c in contracts()}
WIRE = PREFIX2 + (SESSION+'|tutorial|gg|rr|intro|aac_tutorial_intro|tutorial|text|enabled|Estrategia e intriga.\nOtro párrafo | completo.|AAC_DESCRIPTION|Información adicional.').encode('utf-8') + END

class TutorialProtocolTests(unittest.TestCase):
    def test_all_byte_splits_preserve_paragraphs_and_pipe(self) -> None:
        for split in range(len(WIRE)+1):
            d = Decoder(SESSION, {}, BINDINGS)
            result = d.feed(WIRE[:split]) + d.feed(WIRE[split:])
            self.assertEqual(len(result), 1)
            self.assertIn('\nOtro párrafo | completo.', result[0].speech)
            self.assertIn('Información adicional.', result[0].speech)
            self.assertEqual(result[0].role, 'text')
            self.assertFalse(d.errors)

    def test_mixed_versions_and_resync(self) -> None:
        d = Decoder(SESSION, {'new_game_button': ('new', 'single')}, BINDINGS)
        main = PREFIX + (SESSION+'|main|g|r|new|new_game_button|single|enabled|Nueva partida|').encode() + END
        result = d.feed(main + b' x'*8192 + PREFIX2 + b'partial' + WIRE)
        self.assertEqual([i.window for i in result], ['main', 'tutorial'])
        self.assertEqual(len(d.errors), 1)

    def test_forged_window_role_and_unresolved_text_rejected(self) -> None:
        for a,b in ((b'|tutorial|gg|', b'|main|gg|'), (b'|text|', b'|button|'),
                    (b'Estrategia', b'[Unknown.GetText]'), (b'Estrategia', b'$UNKNOWN$')):
            d=Decoder(SESSION, {}, BINDINGS)
            self.assertEqual(d.feed(WIRE.replace(a,b)), [])
            self.assertEqual(len(d.errors), 1)

    def test_modal_history_survives_navigation_and_rejects_stale_windows(self) -> None:
        item = Decoder(SESSION, {}, BINDINGS).feed(WIRE)[0]
        focus = Focus()
        self.assertTrue(focus.accept(item))
        destination = replace(item, window='bookmarks', generation=3, revision=1)
        self.assertTrue(focus.accept(destination))
        self.assertFalse(focus.accept(replace(item, revision=99)))
        self.assertFalse(focus.accept(replace(item, generation=3, revision=3)))
        self.assertEqual(list(focus.history), [item, destination])
        # Volver debe crear otra generación, aunque el texto sea el mismo.
        self.assertTrue(focus.accept(replace(item, window='main', generation=4, revision=1)))

class TutorialGuiTests(unittest.TestCase):
    def test_actions_and_enter_never_start_tutorial_or_campaign(self) -> None:
        original = parse((GAME/BOOKMARKS).read_text(encoding='utf-8-sig'))
        with TemporaryDirectory() as folder:
            output=Path(folder)
            manifest=generate(GAME,output,str(uuid.uuid4()),False)
            tree=parse((output/'gui/frontend_bookmarks.gui').read_text(encoding='utf-8-sig'))
            actions=[p.value for b in tree.descendants() for p in b.properties if p.key=='onclick']
            for b in original.descendants():
                for p in b.properties:
                    if p.key != 'onclick':
                        continue
                    if b.get('name') == 'pick_any_character_button':
                        # Desde 0.1.32 el despacho conserva el orden nativo en
                        # un callback diferido que revalida ventana y generación.
                        dispatch = next(x for x in tree.descendants() if x.get('name') == 'aac_choose_other_dispatch')
                        native_name = p.value.split("'")[1]
                        self.assertTrue(any(native_name in q.value and 'aac_choose_allowed' in q.value
                                            for x in dispatch.descendants() for q in x.properties if q.key == 'on_finish'))
                    else:
                        self.assertTrue(p.value in actions, p.value)
            for b in tree.descendants():
                if any(p.key=='shortcut' and ('confirm' in p.value) for p in b.properties):
                    self.assertFalse(any(p.key=='onclick' and ('OnPlayTutorial' in p.value or 'StartGame' in p.value) for p in b.properties))
            close=next(b for b in tree.descendants() if b.kind=='"button_close"' and any(p.key=='onclick' and p.value=='[GameSetup.OnSkipTutorial]' for p in b.properties))
            self.assertEqual([p.value for p in close.properties if p.key == 'shortcut'], ['confirm', 'close_window'])
            self.assertIn("'close'", close.get('enabled'))
            self.assertIn('ShouldShowTutorialPrompt', close.get('enabled'))
            back=next(b for b in tree.descendants() if b.get('name')=='back_button')
            self.assertIn('Not(GameSetup.HasGameStarted)', back.get('enabled'))
            self.assertIn("'back'", back.get('enabled'))
            self.assertIn('Not(GameSetup.ShouldShowTutorialPrompt)', back.get('enabled'))
            self.assertEqual([p.value for p in back.properties if p.key == 'shortcut'], ['confirm', 'close_window'])
            self.assertEqual(len(manifest['reading_controls']),6)
            self.assertFalse(any((b.get('name') or '').startswith('aac_probe') for b in tree.descendants()))

    def test_localization_keys_exist_and_match_native_texts(self) -> None:
        g=GAME/'game/localization/spanish/gui'
        localization=(g/'frontend_gamesetup_l_spanish.yml').read_text(encoding='utf-8-sig')+(g/'common_l_spanish.yml').read_text(encoding='utf-8-sig')
        for key in ('GAMESETUP_TUTORIAL_PROMPT_HEADER','GAMESETUP_TUTORIAL_PROMPT_INTRO',
                    'GAMESETUP_TUTORIAL_PROMPT_RECOMMEND','CLOSE_LABEL','BACK_LABEL'):
            self.assertIn(' '+key+':',localization)

    def test_probe_only_opens_reads_and_closes_in_separate_profile(self) -> None:
        from probe_tutorial import prepare
        with TemporaryDirectory() as folder, patch('probe_tutorial.ROOT', Path(folder)):
            result = prepare()
            for file in ('frontend_main.gui', 'frontend_bookmarks.gui'):
                tree = parse((Path(result['payload'])/'gui'/file).read_text(encoding='utf-8-sig'))
                for block in tree.descendants():
                    if (block.get('name') or '').startswith('aac_probe'):
                        callbacks = [p.value for p in block.properties if p.key == 'on_finish']
                        for callback in callbacks:
                            self.assertFalse(any(action in callback for action in ('StartGame', 'OnStart', 'OnPlayTutorial', 'OnCustomStart')))
            self.assertTrue((Path(result['profile'])/'probe.json').is_file())

if __name__ == '__main__': unittest.main()
