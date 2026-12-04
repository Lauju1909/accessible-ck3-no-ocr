"""Pruebas de la sonda aislada de identidades y colecciones."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import uuid


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from bookmark_inventory import character_identity, load_inventory, resolve_identity
from build_mod import GAME, GAME_VERSION
from generation_cache import generate
from check_bookmark_collections_probe import check, check_installed, parse_messages
from gui_source import parse
from probe_bookmark_collections import (
    BOOKMARK_DEFINITIONS,
    GROUPS,
    prepare,
)


class BookmarkInventoryTests(unittest.TestCase):
    def test_verified_inventory_has_stable_technical_identities(self) -> None:
        inventory = load_inventory(GAME / GROUPS, GAME / BOOKMARK_DEFINITIONS)

        self.assertEqual(len(inventory.groups), 3)
        self.assertEqual(len(inventory.bookmarks), 22)   # CK3 1.21: mercaderes de 1066 y 1178
        self.assertEqual(len(inventory.visible_character_pairs), 113)
        self.assertEqual(inventory.maximum_grouped_bookmarks, 8)
        self.assertEqual(inventory.maximum_characters, 18)
        self.assertEqual(len(set(inventory.visible_character_pairs)), 113)
        self.assertTrue(all(str(key).startswith("bm_group_") for key in inventory.groups))

    def test_expressions_distinguish_unknown_and_ambiguous(self) -> None:
        inventory = load_inventory(GAME / GROUPS, GAME / BOOKMARK_DEFINITIONS)
        groups = resolve_identity("BookmarkGroup.Self", "GetBookmarkGroup", inventory.groups)
        characters = character_identity(inventory)

        self.assertIn("GetBookmarkGroup('bm_group_867')", groups.value)
        self.assertIn("'unknown'", groups.status)
        self.assertIn("'ambiguous'", groups.status)
        self.assertIn("BookmarkCharacter.GetBookmark", characters.value)
        self.assertIn("BookmarkCharacter.GetLandedTitleTemplate.Self", characters.value)
        self.assertNotIn("BookmarkCharacter.GetLandedTitleTemplate,", characters.value)
        evidence_path = Path(__file__).resolve().parents[1] / 'docs/evidencia/funcion-personajes-1.20.0.3.json'
        evidence = json.loads(evidence_path.read_text(encoding='utf-8'))
        # La evidencia es histórica (volcado de 1.20.0.3); no se reescribe al subir de versión.
        self.assertEqual(evidence['game_version'], '1.20.0.3')
        declaration = next(d['text'] for d in evidence['declarations']
                           if 'Definition type: Global promote' in d['text'])
        getter = declaration.split('( Arg0 )', 1)[0]
        self.assertIn("Return type: LandedTitleTemplate", declaration)
        for expression in (characters.value, characters.status, characters.known):
            self.assertIn(getter + "('", expression)
            self.assertNotIn('GetLandedTitpleTemplate', expression)
        self.assertIn("Concatenate('scenario_'", characters.status)
        self.assertIn("Concatenate('title_'", characters.status)
        self.assertIn("'ambiguous'", characters.status)
        self.assertNotIn("GetName", characters.value)
        self.assertNotIn("GetIndexInDataModel", characters.value)

    def test_duplicate_visible_title_is_rejected(self) -> None:
        with TemporaryDirectory() as folder:
            root = Path(folder)
            groups = root / "groups.txt"
            bookmarks = root / "bookmarks.txt"
            groups.write_text("bm_group_test = {}\n", encoding="utf-8")
            bookmarks.write_text(
                "bm_test = { group = bm_group_test "
                "character = { title = d_test } "
                "character = { title = d_test } }\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "Titulos visibles ambiguos"):
                load_inventory(groups, bookmarks)


class BookmarkCollectionsProbeTests(unittest.TestCase):
    def test_build_mod_produces_installable_probe_without_automatic_entry(self) -> None:
        with TemporaryDirectory() as folder:
            payload = Path(folder) / "payload"
            manifest = generate(
                GAME,
                payload,
                str(uuid.uuid4()),
                False,
                collection_probe=True,
            )
            main = (payload / "gui" / "frontend_main.gui").read_text(encoding="utf-8-sig")
            bookmarks = (payload / "gui" / "frontend_bookmarks.gui").read_text(
                encoding="utf-8-sig")

        self.assertEqual(manifest["version"], "0.1.6-collections-probe.4")
        self.assertTrue(manifest["collection_probe"]["enabled"])
        self.assertEqual(manifest["collection_probe"]["mode"],
                         "installed-keyboard-entry")
        self.assertFalse(manifest["collection_probe"]["starts_campaign"])
        self.assertNotIn("aac_research_open_new_game", main)
        self.assertIn("AAC_COLLECTION1", bookmarks)
        self.assertIn("GetVariableSystem.Exists('aac_bookmarks_active')", bookmarks)
        self.assertIn("GetVariableSystem.HasValue('aac_window', 'bookmarks')", bookmarks)
        self.assertIn("AAC_COLLECTION_TRACE1", bookmarks)
        self.assertIn("aac_probe_entry_trace", bookmarks)

    def test_probe_is_isolated_and_only_switches_one_safe_scenario(self) -> None:
        with TemporaryDirectory() as folder, patch(
                "probe_bookmark_collections.ROOT", Path(folder)):
            session = str(uuid.uuid4())
            baseline = Path(folder) / "baseline"
            generate(GAME, baseline, session, False)
            result = prepare(GAME, session)
            payload = Path(str(result["payload"]))
            produced_path = payload / "gui" / "frontend_bookmarks.gui"
            produced_text = produced_path.read_text(encoding="utf-8-sig")
            produced = parse(produced_text)
            console_writers = [
                (block, prop.value)
                for block in produced.descendants()
                for prop in block.properties
                if prop.key in ("on_start", "on_finish", "onclick")
                and "ExecuteConsoleCommand(" in prop.value
            ]
            # Empezar publica seis marcas de diagnostico desde 0.1.52;
            # no son emisores de lectura ni pertenecen a esta sonda.
            start_writers = [(block, value) for block, value in console_writers
                             if 'help help AAC_START1|' in value]
            self.assertEqual({block.get('name') for block, _ in start_writers},
                {f'aac_start_{window}_{kind}' for window in ('bookmarks', 'character')
                 for kind in ('missing', 'blocked', 'activate')})
            self.assertEqual(len(start_writers), 6)
            console_writers = [(block, value) for block, value in console_writers
                               if 'help help AAC_START1|' not in value]
            self.assertNotIn('AACT1|', produced_text)
            self.assertEqual(len(console_writers), 1,
                             "La sonda debe compartir el único emisor del lector.")
            self.assertIn("aac_bm_transport_wire", console_writers[0][1])
            for block in produced.descendants():
                if (block.get("name") or "").startswith("aac_probe_scan_"):
                    self.assertIn("EqualTo_string(GetVariableSystem.Get('aac_probe_pending'), '')",
                                  block.get("trigger_when") or "")
                    callbacks = [prop.value for prop in block.properties
                                 if prop.key == "on_finish"]
                    self.assertTrue(any("Set('aac_probe_pending'" in callback for callback in callbacks))
            self.assertIn("HasValue('aac_probe_channel', 'aac_probe_entry_pending')", produced_text)
            original = parse((baseline / "gui" / "frontend_bookmarks.gui").read_text(
                encoding="utf-8-sig"))

            original_clicks = [
                prop.value
                for block in original.descendants()
                for prop in block.properties
                if prop.key == "onclick"
            ]
            produced_clicks = [
                prop.value
                for block in produced.descendants()
                for prop in block.properties
                if prop.key == "onclick"
            ]
            self.assertEqual(produced_clicks, original_clicks)

            probes = [
                block for block in produced.descendants()
                if (block.get("name") or "").startswith("aac_probe")
            ]
            probe_callbacks = [
                prop.value
                for block in probes
                for prop in block.properties
                if prop.key in ("on_start", "on_finish", "onclick")
            ]
            forbidden = ("StartGame", "OnStart]", "OnCustomStart", "OnPlayTutorial",
                         "SetSelectedCharacter")
            self.assertFalse(any(token in callback
                                 for callback in probe_callbacks
                                 for token in forbidden))
            self.assertEqual(sum("SetSelectedBookmark( Bookmark.Self )" in callback
                                 for callback in probe_callbacks), 1)
            self.assertFalse(any(prop.key == "shortcut"
                                 for block in probes for prop in block.properties))

            names = {(block.get("name") or "") for block in probes}
            # Una animación bajo visible=HasRequiredDLC no visita las filas ocultas.
            # Los observadores deben conservar el datamodel nativo fuera de esa rama.
            for collection, phase, model in (
                ("scenarios", "scenario", "GameSetup.GetBookmarksInGroup(GameSetup.GetSelectedBookmarkGroup)"),
                ("characters", "character", "GameSetup.GetSelectedBookmarkCharacters"),
            ):
                observer = next(block for block in probes
                                if block.get("name") == f"aac_probe_observer_{collection}")
                self.assertEqual(observer.get("datamodel"), f"[{model}]")
                scan = next(block for block in observer.descendants()
                            if block.get("name") == f"aac_probe_scan_{phase}")
                parent = scan.parent
                while parent is not None and parent is not observer.parent:
                    self.assertIsNone(parent.get("visible"))
                    parent = parent.parent
                self.assertFalse(any("SetSelectedBookmark" in prop.value
                                     for block in observer.descendants()
                                     for prop in block.properties))
            self.assertIn("Select_CString(Bookmark.HasRequiredDLC, Bookmark.GetName, '')", produced_text)
            self.assertIn("Select_CString(BookmarkCharacter.ShouldDisplay, BookmarkCharacter.GetName, '')", produced_text)
            self.assertTrue({
                "aac_probe_scan_group",
                "aac_probe_scan_scenario",
                "aac_probe_scan_character",
                "aac_probe_scan_post_scenario",
                "aac_probe_scan_post_character",
                "aac_probe_switch_use",
                "aac_probe_identity_failure",
                "aac_probe_collection_complete",
            }.issubset(names))
            self.assertIn("identity_error_activation_disabled", produced_text)
            self.assertIn("collection_rebuilt_after_scenario_change", produced_text)
            self.assertIn("GetVariableSystem.HasValue('aac_probe_identity_status', 'known')",
                          produced_text)
            self.assertEqual(result["groups"], 3)
            self.assertEqual(result["bookmarks"], 22)
            self.assertEqual(result["visible_characters"], 113)
            self.assertTrue((Path(str(result["profile"])) / "probe.json").is_file())

    def test_unknown_gui_contract_is_rejected_before_writing(self) -> None:
        with TemporaryDirectory() as folder:
            game = Path(folder) / "game-root"
            bookmarks = game / "game" / "gui" / "frontend_bookmarks.gui"
            bookmarks.parent.mkdir(parents=True)
            bookmarks.write_text("widget = {}", encoding="utf-8")
            (game / 'launcher').mkdir()
            (game / 'launcher/launcher-settings.json').write_text(
                json.dumps({'rawVersion': GAME_VERSION}), encoding='utf-8')
            output = Path(folder) / "output"
            with patch("probe_bookmark_collections.ROOT", output):
                with self.assertRaisesRegex(ValueError, "Contrato.*no reconocido"):
                    prepare(game, str(uuid.uuid4()))
            self.assertFalse(output.exists())


class BookmarkCollectionsProbeCheckTests(unittest.TestCase):
    def test_gui_load_failure_is_reported_without_console_error(self) -> None:
        with TemporaryDirectory() as folder:
            profile = Path(folder)
            (profile / "logs").mkdir()
            (profile / "logs" / "debug.log").write_text("", encoding="utf-8")
            (profile / "logs" / "error.log").write_text(
                "[E][pdx_data_factory.cpp:1437]: Could not find data system function "
                "'GetLandedTitleTemplate' in 'BookmarkCharacter.GetLandedTitleTemplate'.\n",
                encoding="utf-8")
            pointer = profile / "probe.json"
            pointer.write_text(json.dumps({"session": "test", "profile": str(profile)}),
                               encoding="utf-8")
            result = check(pointer)
        self.assertFalse(result["passed"])
        self.assertEqual(result["console_errors"], [])
        self.assertEqual(len(result["gui_errors"]), 1)
        self.assertTrue(any("no publico" in failure for failure in result["failures"]))

    def test_normal_installation_reports_recovery_without_traceback(self) -> None:
        with TemporaryDirectory() as folder:
            user_dir = Path(folder)
            target = user_dir / "mod" / "alfreds-accessible-ck3"
            target.mkdir(parents=True)
            (target / "aac-manifest.json").write_text(json.dumps({
                "version": "0.1.6-experimental",
                "collection_probe": {"enabled": False},
            }), encoding="utf-8")
            result = subprocess.run([
                sys.executable, "-B",
                str(Path(__file__).resolve().parents[1] / "tools" /
                    "check_bookmark_collections_probe.py"),
                "--user-dir", str(user_dir),
            ], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("0.1.6-experimental", result.stderr)
        self.assertIn("dev_start_collection_probe.bat", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    @staticmethod
    def _row(session: str, generation: str, collection: str, identity: str,
             index: int, *, selected: bool = False, status: str = "known",
             visible: bool = True) -> str:
        activation = "enabled" if visible and status == "known" else "disabled"
        return (
            f"AAC_COLLECTION1|{session}|{generation}|row|{collection}|"
            f"identity={identity}|identity_status={status}|activation={activation}|"
            f"index={index}|visible={'yes' if visible else 'no'}|"
            f"selected={'yes' if selected else 'no'}|name=nombre|AAC_COLLECTION_END|"
        )

    def test_checker_requires_new_generation_without_stale_characters(self) -> None:
        session = str(uuid.uuid4())
        messages = [
            self._row(session, "g", "groups", "bm_group_1066", 0, selected=True),
            self._row(session, "g", "scenarios", "bm_first", 0, selected=True),
            self._row(session, "g", "scenarios", "bm_second", 1),
            self._row(session, "g", "characters", "bm_first:d_one", 0),
            self._row(session, "gg", "scenarios", "bm_first", 0),
            self._row(session, "gg", "scenarios", "bm_second", 1, selected=True),
            self._row(session, "gg", "characters", "bm_second:d_two", 0),
            f"AAC_COLLECTION1|{session}|gg|event|collection_rebuilt_after_scenario_change|AAC_COLLECTION_END|",
        ]
        rows, events = parse_messages("prefijo\n" + "\n".join(messages))
        self.assertEqual(len(rows), 7)
        self.assertEqual([event.name for event in events],
                         ["collection_rebuilt_after_scenario_change"])

        with TemporaryDirectory() as folder:
            profile = Path(folder) / "profile"
            (profile / "logs").mkdir(parents=True)
            (profile / "logs" / "debug.log").write_text(
                "\n".join(messages), encoding="utf-8")
            (profile / "logs" / "error.log").write_text("", encoding="utf-8")
            pointer = Path(folder) / "probe.json"
            pointer.write_text(json.dumps({
                "session": session,
                "profile": str(profile),
                "payload": str(Path(folder) / "payload"),
            }), encoding="utf-8")
            result = check(pointer)
        self.assertTrue(result["passed"], result["failures"])

    def test_checker_reads_the_installed_manifest_and_profile_logs(self) -> None:
        session = str(uuid.uuid4())
        messages = [
            self._row(session, "g", "scenarios", "bm_first", 0, selected=True),
            self._row(session, "g", "characters", "bm_first:d_one", 0),
            self._row(session, "gg", "scenarios", "bm_second", 0, selected=True),
            self._row(session, "gg", "characters", "bm_second:d_two", 0),
            f"AAC_COLLECTION1|{session}|gg|event|collection_rebuilt_after_scenario_change|AAC_COLLECTION_END|",
        ]
        with TemporaryDirectory() as folder:
            user_dir = Path(folder)
            target = user_dir / "mod" / "alfreds-accessible-ck3"
            (user_dir / "logs").mkdir(parents=True)
            target.mkdir(parents=True)
            (target / "aac-manifest.json").write_text(json.dumps({
                "session": session,
                "version": "0.1.6-collections-probe",
                "collection_probe": {"enabled": True},
            }), encoding="utf-8")
            (user_dir / "logs" / "debug.log").write_text(
                "\n".join(messages), encoding="utf-8")
            result = check_installed(user_dir)
        self.assertTrue(result["passed"], result["failures"])

    def test_checker_rejects_visible_ambiguity_and_stale_identity(self) -> None:
        session = str(uuid.uuid4())
        messages = [
            self._row(session, "g", "scenarios", "bm_first", 0, selected=True),
            self._row(session, "g", "characters", "bm_first:d_one", 0,
                      status="title_ambiguous"),
            self._row(session, "gg", "scenarios", "bm_second", 0, selected=True),
            self._row(session, "gg", "characters", "bm_first:d_one", 0),
            f"AAC_COLLECTION1|{session}|gg|event|collection_rebuilt_after_scenario_change|AAC_COLLECTION_END|",
        ]
        with TemporaryDirectory() as folder:
            profile = Path(folder) / "profile"
            (profile / "logs").mkdir(parents=True)
            (profile / "logs" / "debug.log").write_text(
                "\n".join(messages), encoding="utf-8")
            pointer = Path(folder) / "probe.json"
            pointer.write_text(json.dumps({
                "session": session,
                "profile": str(profile),
                "payload": str(Path(folder) / "payload"),
            }), encoding="utf-8")
            result = check(pointer)
        self.assertFalse(result["passed"])
        self.assertTrue(any("no resuelta" in failure for failure in result["failures"]))
        self.assertTrue(any("arrastradas" in failure for failure in result["failures"]))


if __name__ == "__main__":
    unittest.main()
