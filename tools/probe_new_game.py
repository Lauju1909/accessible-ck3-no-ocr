"""Prepara una sonda aislada de Nueva partida; no inicia ninguna campaña.

No forma parte del mod instalado ni acredita navegación o voz en esa pantalla.
Reutiliza el generador validado y conserva los callbacks del juego.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import uuid

from build_mod import GAME, ROOT, concatenate, generate
from gui_source import apply_edits, parse

BOOKMARKS = 'game/gui/frontend_bookmarks.gui'
BOOKMARKS_HASH = 'C853B48F42A5A3B84208B2FC570C02F5FCB5DA217133553C6A5B70B7F8F0F267'


def prepare(game: Path, session: str) -> dict[str, str]:
    uuid.UUID(session)
    source = (game / BOOKMARKS).read_text(encoding='utf-8-sig')
    if hashlib.sha256((game / BOOKMARKS).read_bytes()).hexdigest().upper() != BOOKMARKS_HASH:
        raise ValueError('Contrato de frontend_bookmarks.gui no reconocido.')
    payload = ROOT / 'out' / 'new-game-probe' / session
    profile = ROOT / 'runtime' / 'new-game-probe' / session
    if payload.exists() or profile.exists():
        raise ValueError('La sesión ya existe; utiliza una identidad nueva.')
    generate(game, payload, session, False)

    main_file = payload / 'gui' / 'frontend_main.gui'
    main = main_file.read_text(encoding='utf-8-sig')
    buttons = [b for b in parse(main).descendants() if b.get('name') == 'new_game_button']
    if len(buttons) != 1:
        raise ValueError('Botón Nueva partida no único.')
    button = buttons[0]
    # Una animación de sonda no debe incrementar contadores de despacho de teclado.
    callbacks = [p.value for p in button.properties if p.key == 'onclick'
                 and "GetVariableSystem.Set('aac_diag_" not in p.value]
    if callbacks != ["[GetVariableSystem.Clear('aac_active')]", '[FrontEndMainView.OnNewGame]']:
        raise ValueError('Callbacks nativos inesperados en Nueva partida.')
    callback_lines = '\n'.join(f'on_finish = "{callback}"' for callback in callbacks)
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
    main_file.write_text(apply_edits(main, [(button.closing, button.closing, opening)]), encoding='utf-8-sig')

    fields = [
        ('bookmark', 'GameSetup.GetBookmarkName'),
        ('date', 'GameSetup.GetSelectedDate.GetStringLong'),
        ('groups', 'IntToString(GetDataModelSize(GameSetup.AccessBookmarkGroups))'),
        ('ungrouped', 'IntToString(GetDataModelSize(GameSetup.GetUngroupedBookmarks))'),
        ('characters', 'IntToString(GetDataModelSize(GameSetup.GetSelectedBookmarkCharacters))'),
        ('tutorial', "Select_CString(GameSetup.ShouldShowTutorialPrompt, 'yes', 'no')"),
        ('selected_character', "Select_CString(GameSetup.HasSelectedCharacter, 'yes', 'no')"),
        ('can_start', "Select_CString(GameSetup.CanStart, 'yes', 'no')"),
        ('playable', "Select_CString(GameSetup.IsCurrentBookmarkPlayable, 'yes', 'no')"),
    ]
    parts = [f"'help help AAC_RESEARCH1|{session}|bookmarks'"]
    for key, expression in fields:
        parts.extend([f"'|{key}='", expression])
    parts.extend(["'|AAC_RESEARCH_END|'", "' " + 'x' * 8192 + "'"])
    command = concatenate(parts)
    reading = f'''
    widget = {{
        name = aac_research_read_bookmarks
        size = {{ 1 1 }}
        alwaystransparent = yes
        visible = "[And(GetVariableSystem.Exists('aac_research_opened'), Not(GetVariableSystem.Exists('aac_research_read')))]"
        state = {{
            name = _show
            duration = 4
            on_finish = "[GetVariableSystem.Set('aac_research_read', 'yes')]"
            on_finish = "[ExecuteConsoleCommand({command})]"
        }}
    }}
'''
    roots = [b for b in parse(source).children if b.get('name') == 'frontend_bookmarks']
    if len(roots) != 1:
        raise ValueError('Raíz frontend_bookmarks no única.')
    modified = apply_edits(source, [(roots[0].closing, roots[0].closing, reading)])
    (payload / 'gui' / 'frontend_bookmarks.gui').write_text(modified, encoding='utf-8-sig')

    (profile / 'mod').mkdir(parents=True)
    descriptor = (payload / 'descriptor.mod').read_text(encoding='utf-8')
    (profile / 'mod' / 'alfreds-accessible-ck3.mod').write_text(
        descriptor + f'path="{payload.as_posix()}"\n', encoding='utf-8')
    (profile / 'dlc_load.json').write_text(json.dumps({
        'enabled_mods': ['mod/alfreds-accessible-ck3.mod'], 'disabled_dlcs': [],
    }), encoding='utf-8')
    (profile / 'pdx_settings.txt').write_text(
        '"System"={ "language"={ version=0 value="l_spanish" } }', encoding='utf-8')
    result = {'session': session, 'profile': str(profile), 'payload': str(payload),
              'bookmarks_sha256': BOOKMARKS_HASH}
    (profile / 'probe.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path, default=GAME)
    parser.add_argument('--session', default=str(uuid.uuid4()))
    arguments = parser.parse_args()
    print(json.dumps(prepare(arguments.game, arguments.session)))
