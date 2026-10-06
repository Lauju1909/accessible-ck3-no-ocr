"""Sonda aislada: abrir Nueva partida con el payload completo, sin iniciar campaña."""
from pathlib import Path
import json
import uuid
from build_mod import GAME, ROOT, generate
from gui_source import parse, apply_edits

session = str(uuid.uuid4())
payload = ROOT / 'out' / 'start-crash-probe' / session
profile = ROOT / 'runtime' / 'start-crash-probe' / session
generate(GAME, payload, session, False)
main_path = payload / 'gui/frontend_main.gui'
source = main_path.read_text(encoding='utf-8-sig')
tree = parse(source)
init = next(b for b in tree.descendants() if b.get('name') == 'aac_initialize')
root = init.parent
assert root is not None
opening = '''state = { name = aac_crash_probe_open duration = 8
    on_finish = "[ExecuteConsoleCommand('help help AAC_CRASH_PROBE|opening|AAC_END|')]"
    on_finish = "[GetVariableSystem.Clear('aac_active')]"
    on_finish = "[FrontEndMainView.OnNewGame]"
}'''
main_path.write_text(apply_edits(source, [(init.closing, init.closing, '\nnext = aac_crash_probe_open\n'),
    (root.closing, root.closing, opening)]), encoding='utf-8-sig')
path = payload / 'gui/frontend_bookmarks.gui'
source = path.read_text(encoding='utf-8-sig')
# Verificar el payload real, no solo el helper de expresiones.
if 'IsGameViewOpen' in source or 'IsPauseMenuShown' in source:
    raise RuntimeError('El frontend todavía contiene consultas de partida.')
root = next(b for b in parse(source).children if b.get('name') == 'frontend_bookmarks')
reading = '''state = { name = aac_crash_probe_created trigger_on_create = yes duration = 12
    next = aac_crash_probe_stable
    on_finish = "[ExecuteConsoleCommand(Concatenate('help help AAC_CRASH_PROBE|created|', Concatenate(GameSetup.GetBookmarkName, '|AAC_END|')))]"
}
state = { name = aac_crash_probe_stable duration = 10
    on_finish = "[ExecuteConsoleCommand(Concatenate('help help AAC_CRASH_PROBE|stable|', Concatenate(GetVariableSystem.Get('aac_window'), '|AAC_END|')))]"
}'''
path.write_text(apply_edits(source, [(root.closing, root.closing, reading)]), encoding='utf-8-sig')
(profile / 'mod').mkdir(parents=True)
descriptor = (payload / 'descriptor.mod').read_text(encoding='utf-8')
(profile / 'mod/alfreds-accessible-ck3.mod').write_text(descriptor + f'path="{payload.as_posix()}"\n', encoding='utf-8')
(profile / 'dlc_load.json').write_text(json.dumps({'enabled_mods':['mod/alfreds-accessible-ck3.mod'], 'disabled_dlcs':[]}), encoding='utf-8')
(profile / 'pdx_settings.txt').write_text('"System"={ "language"={ version=0 value="l_spanish" } }', encoding='utf-8')
result = {'session':session,'profile':str(profile),'payload':str(payload)}
(profile / 'probe.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result))
