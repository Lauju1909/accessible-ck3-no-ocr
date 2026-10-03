"""El número de versión no sustituye el contrato exacto de archivos."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_mod import GAME_VERSION, verify_game_contract
from setup_identities import RULE_SOURCES, rule_definitions


class GameContractTests(unittest.TestCase):
    def test_rejects_old_version_even_with_matching_files(self):
        self.check('1.19.0.6', b'original', 'Versión de CK3 no admitida')

    def test_rejects_modified_files_even_with_supported_version(self):
        self.check(GAME_VERSION, b'modified', 'Contrato de versión no reconocido')

    def test_accepts_matching_version_and_files(self):
        self.check(GAME_VERSION, b'original', None)

    def test_rule_source_inventory_rejects_missing_or_extra_file(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in RULE_SOURCES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('rule = {}', encoding='utf-8')
            extra = root / 'game/common/game_rules/99_unreviewed.txt'
            extra.write_text('extra = {}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'fuera del contrato'):
                rule_definitions(root)
            extra.unlink()
            (root / RULE_SOURCES[-1]).unlink()
            with self.assertRaisesRegex(ValueError, 'fuera del contrato'):
                rule_definitions(root)

    def check(self, version: str, content: bytes, error: str | None) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'launcher').mkdir()
            (root/'launcher/launcher-settings.json').write_text(
                json.dumps({'rawVersion': version}), encoding='utf-8')
            (root/'fixture.gui').write_bytes(content)
            hashes = {'fixture.gui': hashlib.sha256(b'original').hexdigest().upper()}
            with patch('build_mod.HASHES', hashes):
                if error:
                    with self.assertRaisesRegex(ValueError, error):
                        verify_game_contract(root)
                else:
                    verify_game_contract(root)
