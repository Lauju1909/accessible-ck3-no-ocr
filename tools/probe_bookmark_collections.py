"""Prepara una sonda aislada de identidades y colecciones de Nueva partida.

La sonda abre Nueva partida, espera a que no haya modal, publica las filas una
a una y cambia una sola vez de escenario mediante sus callbacks nativos. Nunca
habilita Empezar ni llama a acciones de inicio de campana.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
import hashlib
import json
from pathlib import Path
import uuid

from bookmark_inventory import (
    character_identity,
    load_inventory,
    resolve_identity,
)
from bookmark_probe_gui import RowProbe, collection_observer, controller, row_scan_states, switch_states
from gui_source import Block, apply_edits, parse
from new_game import BOOKMARKS, BOOKMARKS_HASH
from shortcut_diagnostics import transport


ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III")
GROUPS = "game/common/bookmarks/groups/00_bookmark_groups.txt"
BOOKMARK_DEFINITIONS = "game/common/bookmarks/bookmarks/00_bookmarks.txt"
GROUPS_HASH = "54B025E71AE5E09770B835B19F15936FE61C23DB408125DDD44CCF9E4D29F381"
BOOKMARK_DEFINITIONS_HASH = "205C66F5B1A830D4BE141D18EAFF979F3655B3F722DCB3E7A0F68443B9390312"


def _callbacks(block: Block) -> list[str]:
    return [prop.value for prop in block.properties if prop.key == "onclick"]


def _unique_block(document: Block, predicate: Callable[[Block], bool],
                  description: str) -> Block:
    matches = [block for block in document.descendants() if predicate(block)]
    if len(matches) != 1:
        raise ValueError(f"{description} no unico: {len(matches)}")
    return matches[0]


def _open_new_game(main_source: str) -> str:
    document = parse(main_source)
    button = _unique_block(
        document,
        lambda block: block.get("name") == "new_game_button",
        "Boton Nueva partida",
    )
    callbacks = [callback for callback in _callbacks(button)
                 if "GetVariableSystem.Set('aac_diag_" not in callback]
    if callbacks != ["[GetVariableSystem.Clear('aac_active')]", "[FrontEndMainView.OnNewGame]"]:
        raise ValueError("Callbacks nativos inesperados en Nueva partida.")
    callback_lines = "\n".join(f'            on_finish = "{callback}"' for callback in callbacks)
    opening = f'''
    widget = {{
        name = aac_research_open_new_game
        size = {{ 1 1 }}
        alwaystransparent = yes
        visible = "[And(GetVariableSystem.Exists('aac_active'), Not(GetVariableSystem.Exists('aac_research_opened')))]"
        state = {{
            name = _show
            duration = 5
            on_finish = "[GetVariableSystem.Set('aac_research_opened', 'yes')]"
{callback_lines}
        }}
    }}
'''
    return apply_edits(main_source, [(button.closing, button.closing, opening)])


def _verify_hash(path: Path, expected: str) -> None:
    actual = hashlib.sha256(path.read_bytes()).hexdigest().upper()
    if actual != expected:
        raise ValueError(f"Contrato no reconocido para {path}: {actual}")


def instrument_payload(game: Path, payload: Path, session: str, *,
                       auto_open: bool) -> dict[str, object]:
    """Añade la sonda al payload ya generado y devuelve su contrato."""
    _verify_hash(game / BOOKMARKS, BOOKMARKS_HASH)
    _verify_hash(game / GROUPS, GROUPS_HASH)
    _verify_hash(game / BOOKMARK_DEFINITIONS, BOOKMARK_DEFINITIONS_HASH)
    inventory = load_inventory(game / GROUPS, game / BOOKMARK_DEFINITIONS)

    if auto_open:
        main_path = payload / "gui" / "frontend_main.gui"
        main_path.write_text(_open_new_game(main_path.read_text(encoding="utf-8-sig")),
                             encoding="utf-8-sig")

    bookmarks_path = payload / "gui" / "frontend_bookmarks.gui"
    source = bookmarks_path.read_text(encoding="utf-8-sig")
    document = parse(source)
    group_callbacks = [
        "[GameSetup.SelectBookmarkGroup( BookmarkGroup.Self )]",
        "[PdxGuiTriggerAllAnimations('bookmark_group_reset')]",
        "[PdxGuiInterruptThenTriggerAllAnimations('bookmark_group_change','bookmark_group_change')]",
        "[PdxGuiInterruptThenTriggerAllAnimations('bookmark_change','bookmark_change')]",
        "[PdxGuiInterruptThenTriggerAllAnimations('map_characters_appear','map_characters_appear')]",
        "[GetVariableSystem.Clear( 'show_character_info' )]",
    ]
    scenario_callbacks = [
        "[PdxGuiInterruptThenTriggerAllAnimations('bookmark_change','bookmark_change')]",
        "[PdxGuiTriggerAllAnimations('bookmark_tab_reset')]",
        "[PdxGuiInterruptThenTriggerAllAnimations('map_characters_appear','map_characters_appear')]",
        "[GameSetup.SetSelectedBookmark( Bookmark.Self )]",
        "[GetVariableSystem.Clear( 'show_character_info' )]",
    ]
    group_block = _unique_block(document, lambda block: _callbacks(block) == group_callbacks,
                                "Receptor de grupo")
    scenario_block = _unique_block(document, lambda block: _callbacks(block) == scenario_callbacks,
                                   "Receptor de escenario agrupado")
    _unique_block(
        document,
        lambda block: block.get("name") == "bookmark_character_selection_button",
        "Receptor de personaje",
    )
    root = _unique_block(document, lambda block: block.get("name") == "frontend_bookmarks",
                         "Raiz frontend_bookmarks")

    group = RowProbe(
        "groups",
        resolve_identity("BookmarkGroup.Self", "GetBookmarkGroup", inventory.groups),
        "BookmarkGroup.GetName",
        "'(bool)yes'",
        "GameSetup.IsBookmarkGroupSelected(BookmarkGroup.Self)",
    )
    scenario = RowProbe(
        "scenarios",
        resolve_identity("Bookmark.Self", "GetBookmark", inventory.bookmark_keys),
        "Bookmark.GetName",
        "Bookmark.HasRequiredDLC",
        "GameSetup.IsBookmarkSelected(Bookmark.Self)",
    )
    character = RowProbe(
        "characters",
        character_identity(inventory),
        "BookmarkCharacter.GetName",
        "BookmarkCharacter.ShouldDisplay",
        "GameSetup.IsCharacterSelected(BookmarkCharacter.Self)",
    )

    emitter = _unique_block(document, lambda block: block.get('name') == 'aac_bm_transport',
                            'Transporte de Nueva partida')
    shared = transport(collection_probe=True)
    for old, new in (('aac_transport', 'aac_bm_transport'), ('aac_single_emitter', 'aac_bm_emitter'),
                     ('aac_pending', 'aac_bm_pending'), ('aac_dispatch', 'aac_bm_dispatch'),
                     ('aac_emitting', 'aac_bm_emitting'), ('aac_active', 'aac_bookmarks_active')):
        shared = shared.replace(old, new)
    edits = [
        (emitter.opening, emitter.closing + 1, shared[shared.index('{'):shared.rindex('}') + 1]),
        (group_block.closing, group_block.closing,
         row_scan_states(session, group, "group")),
        (scenario_block.closing, scenario_block.closing,
         switch_states(scenario, scenario_callbacks)),
        (root.closing, root.closing,
         collection_observer(session, scenario,
             "GameSetup.GetBookmarksInGroup(GameSetup.GetSelectedBookmarkGroup)",
             ("scenario", "post_scenario"))
         + collection_observer(session, character,
             "GameSetup.GetSelectedBookmarkCharacters", ("character", "post_character"))
         + controller(
            session,
            inventory,
            "GetVariableSystem.Exists('aac_research_opened')" if auto_open else (
                "And(GetVariableSystem.Exists('aac_bookmarks_active'), "
                "GetVariableSystem.HasValue('aac_window', 'bookmarks'))"
            ),
        )),
    ]
    bookmarks_path.write_text(apply_edits(source, edits), encoding="utf-8-sig")

    return {
        "enabled": True,
        "protocol": "AAC_COLLECTION1",
        "mode": "isolated-auto-open" if auto_open else "installed-keyboard-entry",
        "activation_policy": "visible-known-only",
        "changes_scenario_once": True,
        "starts_campaign": False,
        "groups": len(inventory.groups),
        "bookmarks": len(inventory.bookmarks),
        "visible_characters": len(inventory.visible_character_pairs),
        "definition_hashes": {
            GROUPS: GROUPS_HASH,
            BOOKMARK_DEFINITIONS: BOOKMARK_DEFINITIONS_HASH,
        },
    }


def prepare(game: Path, session: str) -> dict[str, object]:
    uuid.UUID(session)
    payload = ROOT / "out" / "bookmark-collections-probe" / session
    profile = ROOT / "runtime" / "bookmark-collections-probe" / session
    if payload.exists() or profile.exists():
        raise ValueError("La sesion ya existe; utiliza una identidad nueva.")
    from build_mod import generate

    generate(game, payload, session, False)
    probe_contract = instrument_payload(game, payload, session, auto_open=True)
    manifest_path = payload / "aac-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    manifest["version"] = "0.1.6-collections-probe-isolated"
    manifest["collection_probe"] = probe_contract
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    (profile / "mod").mkdir(parents=True)
    descriptor = (payload / "descriptor.mod").read_text(encoding="utf-8")
    (profile / "mod" / "alfreds-accessible-ck3.mod").write_text(
        descriptor + f'path="{payload.as_posix()}"\n', encoding="utf-8")
    (profile / "dlc_load.json").write_text(json.dumps({
        "enabled_mods": ["mod/alfreds-accessible-ck3.mod"],
        "disabled_dlcs": [],
    }), encoding="utf-8")
    (profile / "pdx_settings.txt").write_text(
        '"System"={ "language"={ version=0 value="l_spanish" } }', encoding="utf-8")
    result: dict[str, object] = {
        "session": session,
        "profile": str(profile),
        "payload": str(payload),
        "scope": "Sonda aislada; no habilita Empezar ni inicia campanas.",
        "groups": probe_contract["groups"],
        "bookmarks": probe_contract["bookmarks"],
        "visible_characters": probe_contract["visible_characters"],
        "hashes": {
            BOOKMARKS: BOOKMARKS_HASH,
            GROUPS: GROUPS_HASH,
            BOOKMARK_DEFINITIONS: BOOKMARK_DEFINITIONS_HASH,
        },
    }
    (profile / "probe.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=GAME)
    parser.add_argument("--session", default=str(uuid.uuid4()))
    arguments = parser.parse_args()
    print(json.dumps(prepare(arguments.game, arguments.session), ensure_ascii=False))
