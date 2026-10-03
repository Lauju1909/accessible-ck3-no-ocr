"""Prepara una sonda aislada de callbacks; no acredita teclado ni audición."""
from __future__ import annotations

import json
import argparse
import hashlib
from dataclasses import asdict
from pathlib import Path
import sys
import uuid

from build_mod import GAME, ROOT, generate
from gui_source import apply_edits, parse
from shortcut_diagnostics import join
from window_navigation import active
from dlc_accessibility import ready

sys.path.insert(0, str(ROOT/'companion'))
from control_model import ControlSnapshot
from protocol import Decoder
from window_state import WindowTransition


def prepare() -> dict[str, str]:
    session = str(uuid.uuid4())
    payload = ROOT/'out/dlc-ironman-probe'/session
    profile = ROOT/'runtime/dlc-ironman-probe'/session
    generate(GAME, payload, session, False)
    path = payload/'gui/frontend_main.gui'
    source = path.read_text(encoding='utf-8-sig')
    tree = parse(source)
    init = next(b for b in tree.descendants() if b.get('name') == 'aac_initialize')
    assert init.parent is not None
    opening = '''state = { name = aac_probe_open duration = 4
        on_finish = "[GetVariableSystem.Set('aac_probe_stage', 'initial')]"
        on_finish = "[GetVariableSystem.Clear('aac_active')]"
        on_finish = "[FrontEndMainView.OnNewGame]" }'''
    path.write_text(apply_edits(source, [(init.closing, init.closing, '\nnext = aac_probe_open\n'),
        (init.parent.closing, init.parent.closing, opening)]), encoding='utf-8-sig')
    path = payload/'gui/frontend_bookmarks.gui'
    source = path.read_text(encoding='utf-8-sig')
    tree = parse(source)
    root = next(b for b in tree.children if b.get('name') == 'frontend_bookmarks')
    blocks = {b.get('name'): b for b in tree.descendants() if b.get('name')}

    def callbacks(name: str) -> str:
        return '\n'.join(f'on_finish = "{p.value}"' for p in blocks[name].properties if p.key == 'onclick')

    def stage(value: str) -> str:
        return f"on_finish = \"[GetVariableSystem.Set('aac_probe_stage', '{value}')]\""

    def marker(label: str) -> str:
        fields = [f"'help help AAC_DLC_PROBE|{session}|{label}|'",
                  "Select_CString(IsIronmanEnabled, 'yes', 'no')"]
        for key in ('aac_generation','aac_dlc_ready','aac_dlc_valid','aac_dlc_count','aac_dlc_cursor','aac_dlc_saved'):
            fields.extend(["'|'", f"GetVariableSystem.Get('{key}')"])
        fields.append("'|AAC_END| " + 'x'*8192 + "'")
        return f'on_finish = "[GetVariableSystem.Set(\'aac_diag_out_main_new\', {join(fields)})]"'

    def widget(name: str, condition: str, actions: str) -> str:
        return f'''widget = {{ name = {name} size = {{ 1 1 }} alwaystransparent = yes datacontext = "[GameSetup.GetDlcCollection]" visible = "[{condition}]"
            state = {{ name = _show duration = 2 {actions} }} }}'''

    def at(window: str, value: str) -> str:
        return f"And({active(window)}, GetVariableSystem.HasValue('aac_probe_stage', '{value}'))"

    additions = widget('aac_probe_skip', f"And({active('tutorial')}, GetVariableSystem.HasValue('aac_probe_stage', 'initial'))",
        stage('start') + '\non_finish = "[GameSetup.OnSkipTutorial]"')
    additions += widget('aac_probe_start', f"And({active('bookmarks')}, GetVariableSystem.HasValue('aac_probe_stage', 'start'))",
        '''on_finish = "[GetVariableSystem.Set('aac_bookmarks_focus', 'options')]"
        on_finish = "[GetVariableSystem.Set('aac_options_focus', 'ironman')]"''' + stage('toggle'))
    additions += widget('aac_probe_toggle', at('bookmarks', 'toggle'),
        marker('before') + '\n' + callbacks('aac_semantic_bookmarks_ironman_confirm') + '\n' + stage('toggle_again'))
    additions += widget('aac_probe_toggle_again', f"And({at('bookmarks', 'toggle_again')}, EqualTo_string(GetVariableSystem.Get('aac_ironman_pending'), ''))",
        marker('after') + '\n' + callbacks('aac_semantic_bookmarks_ironman_confirm') + '\n' + stage('open'))
    additions += widget('aac_probe_dlc_open', f"And({at('bookmarks', 'open')}, EqualTo_string(GetVariableSystem.Get('aac_ironman_pending'), ''))",
        marker('restored') + '''\non_finish = "[GetVariableSystem.Set('aac_options_focus', 'dlc')]"\n'''
        + stage('first') + '\n' + callbacks('aac_semantic_bookmarks_dlc_confirm'))
    for label, following in (('first', 'reopen'), ('second', 'done')):
        condition = f"And({active('dlc')}, And(GetVariableSystem.HasValue('aac_probe_stage', '{label}'), {ready()}))"
        additions += widget('aac_probe_read_'+label, condition,
            marker(label) + '\n' + callbacks('aac_dlc_end') + '\n' + stage(label+'_reading'))
        additions += widget('aac_probe_close_'+label, at('dlc', label+'_reading'),
            marker(label+'_last') + '''\non_finish = "[GetVariableSystem.Set('aac_dlc_focus', 'close')]"\n'''
            + callbacks('aac_semantic_dlc_close_confirm') + '\n' + stage(following))
    additions += widget('aac_probe_reopen', f"And({active('bookmarks')}, GetVariableSystem.HasValue('aac_probe_stage', 'reopen'))",
        stage('second') + '\n' + callbacks('aac_semantic_bookmarks_dlc_confirm'))
    additions += widget('aac_probe_done', f"And({active('bookmarks')}, GetVariableSystem.HasValue('aac_probe_stage', 'done'))",
        marker('done') + '\n' + stage('finished'))
    path.write_text(apply_edits(source, [(root.closing, root.closing, additions)]), encoding='utf-8-sig')
    (profile/'mod').mkdir(parents=True)
    (profile/'mod/alfreds-accessible-ck3.mod').write_text(
        (payload/'descriptor.mod').read_text(encoding='utf-8')+f'path="{payload.as_posix()}"\n', encoding='utf-8')
    (profile/'dlc_load.json').write_text(json.dumps(dict(enabled_mods=['mod/alfreds-accessible-ck3.mod'], disabled_dlcs=[])), encoding='utf-8')
    (profile/'pdx_settings.txt').write_text('"System"={ "language"={ version=0 value="l_spanish" } }', encoding='utf-8')
    result = dict(session=session, payload=str(payload), profile=str(profile))
    (profile/'probe.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result


def check(profile: Path) -> dict[str, object]:
    probe = json.loads((profile/'probe.json').read_text(encoding='utf-8'))
    manifest = json.loads((Path(probe['payload'])/'aac-manifest.json').read_text(encoding='utf-8'))
    decoder = Decoder(manifest['session'],
        {c['identity']: (c['logical_id'], c['section']) for c in manifest['controls']},
        {c['identity']: (c['window'], c['logical_id'], c['section'], c['role']) for c in manifest['reading_controls']},
        collections=manifest['collections'], controls=manifest['semantic_controls'],
        windows=manifest['windows'], identity_families=manifest['identity_families'])
    with (profile/'logs/debug.log').open('rb') as stream:
        stream.seek(0, 2)
        stream.seek(max(0, stream.tell()-8*1024*1024))
        data = stream.read()
    records = decoder.feed(data)
    prefix = ('help help AAC_DLC_PROBE|'+manifest['session']+'|').encode()
    markers = [line.split(prefix, 1)[1].split(b'|AAC_END|', 1)[0].decode('utf-8').split('|')
               for line in data.splitlines() if prefix in line]
    values = {row[0]: row[1:] for row in markers}
    failures = list(decoder.errors)
    for label, expected in (('before','no'), ('after','yes')):
        if label not in values or values[label][0] != expected:
            failures.append('Estado Ironman no comprobado: '+label)
    for label in ('first_last','second_last'):
        value = values.get(label, [])
        if (len(value) != 7 or value[2:4] != ['yes','yes'] or not value[4].isdigit()
                or not value[5].isdigit() or int(value[5]) != int(value[4])-1 or not value[6]):
            failures.append('Mapa y última fila no comprobados: '+label)
    if 'done' not in values:
        failures.append('La sonda no completó el regreso.')
    snapshots = [asdict(record) for record in records if isinstance(record, ControlSnapshot)
                 and (record.identity.startswith('aac_dlc_') or record.identity == 'aac_control_bookmarks_ironman')]
    ironman = [row['state']['checked'] for row in snapshots if row['window'] == 'bookmarks']
    if ironman != [False, True, False]:
        failures.append('Las lecturas del motor no acreditan la restauración de Ironman.')
    dlc = [row for row in snapshots if row['window'] == 'dlc']
    if len({row['generation'] for row in dlc}) < 2:
        failures.append('No hay lectura de una fila DLC en ambas aperturas.')
    errors = (profile/'logs/error.log').read_text(encoding='utf-8-sig', errors='replace')
    engine_errors = [line for line in errors.splitlines() if line.strip()]
    if any('Could not find item in store backend.' not in line for line in engine_errors):
        failures.append('Hay errores del motor adicionales a los de catálogo de tienda al arrancar.')
    report = dict(probe, version=manifest['version'], passed=not failures, failures=failures,
        scope='Callbacks internos y estados del motor; sin teclado físico ni voz.', markers=values,
        snapshots=snapshots, windows=[asdict(r) for r in records if isinstance(r, WindowTransition)],
        engine_errors=engine_errors,
        diagnostic_markers_not_received=[label for label in ('restored','second') if label not in values],
        marker_delivery='El buzón diagnóstico puede agrupar marcadores; se exige la secuencia AAC5 de Ironman y filas en dos generaciones.',
        game_contract=manifest['hashes'], payload_hashes={name:hashlib.sha256((Path(probe['payload'])/'gui'/name).read_bytes()).hexdigest()
            for name in ('frontend_main.gui','frontend_bookmarks.gui','game_rules.gui','window_dlc_info.gui')})
    evidence = ROOT/'docs/evidencia/dlc-ironman-0.1.22.json'
    evidence.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return dict(passed=not failures, failures=failures, evidence=str(evidence))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', type=Path)
    args = parser.parse_args()
    result = check(args.check) if args.check else prepare()
    print(json.dumps(result, ensure_ascii=False))
    if args.check and not result['passed']:
        raise SystemExit(1)
