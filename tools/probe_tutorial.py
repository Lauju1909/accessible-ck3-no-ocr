"""Sonda interna acotada del tutorial; no prueba teclas físicas ni inicia campañas."""
from __future__ import annotations
import json
from pathlib import Path
import uuid
from build_mod import GAME, ROOT, generate
from gui_source import parse, apply_edits


def prepare() -> dict[str, str]:
    session=str(uuid.uuid4())
    payload=ROOT/'out/tutorial-probe'/session
    profile=ROOT/'runtime/tutorial-probe'/session
    generate(GAME,payload,session,False)
    main_path=payload/'gui/frontend_main.gui'
    main=main_path.read_text(encoding='utf-8-sig')
    tree=parse(main)
    init=next(b for b in tree.descendants() if b.get('name')=='aac_initialize')
    root=init.parent
    assert root is not None
    marker="'help help AAC_PROBE_TUTORIAL|"+session+"|open_callback|AAC_END| "+'x'*8192+"'"
    opening=f'''state = {{
        name = aac_probe_open_marker
        duration = 8
        next = aac_probe_open
        on_finish = "[ExecuteConsoleCommand({marker})]"
    }}
    state = {{
        name = aac_probe_open
        duration = 2
        on_finish = "[GetVariableSystem.Clear('aac_active')]"
        on_finish = "[FrontEndMainView.OnNewGame]"
    }}'''
    main_path.write_text(apply_edits(main,[(init.closing,init.closing,'\nnext = aac_probe_open_marker\n'),
                                         (root.closing,root.closing,opening)]),encoding='utf-8-sig')
    path=payload/'gui/frontend_bookmarks.gui'
    source=path.read_text(encoding='utf-8-sig')
    tree=parse(source)
    enter=next(b for b in tree.descendants() if b.get('name')=='aac_enter_tutorial')
    show=next(b for b in enter.children if b.get('name')=='_show')
    chain=''
    for i in range(1,4):
        next_state=f'next = aac_probe_read_{i+1}' if i<3 else 'next = aac_probe_close_marker'
        chain+=f'''state = {{
            name = aac_probe_read_{i}
            duration = 2
            {next_state}
            on_finish = "[PdxGuiTriggerAllAnimations('aac_tutorial_down')]"
        }}'''
    marker="'help help AAC_PROBE_TUTORIAL|"+session+"|close_callback|AAC_END| "+'x'*8192+"'"
    chain+=f'''state = {{
        name = aac_probe_close_marker
        duration = 2
        next = aac_probe_close
        on_finish = "[ExecuteConsoleCommand({marker})]"
    }}
    state = {{
        name = aac_probe_close
        duration = 2
        on_finish = "[GameSetup.OnSkipTutorial]"
    }}'''
    # Cadena de pruebas separada: solo avanzar foco y cerrar el modal observado.
    source=apply_edits(source,[(show.closing,show.closing,'\nnext = aac_probe_read_1\n'),
                              (enter.closing,enter.closing,chain)])
    tree = parse(source)
    destination = next(b for b in tree.descendants() if b.get('name') == 'aac_enter_bookmarks')
    shown = next(b for b in destination.children if b.get('name') == '_show')
    return_chain = '''state = {
        name = aac_probe_focus_back
        duration = 3
        next = aac_probe_return
        on_finish = "[PdxGuiTriggerAllAnimations('aac_bookmarks_down')]"
    }
    state = {
        name = aac_probe_return
        duration = 3
        on_finish = "[GetVariableSystem.Set('aac_return_main', 'yes')]"
        on_finish = "[GetVariableSystem.Clear('aac_bookmarks_active')]"
        on_finish = "[GameSetup.OnBack]"
    }'''
    source = apply_edits(source, [(shown.closing, shown.closing, '\nnext = aac_probe_focus_back\n'),
                                  (destination.closing, destination.closing, return_chain)])
    path.write_text(source,encoding='utf-8-sig')
    (profile/'mod').mkdir(parents=True)
    (profile/'mod/alfreds-accessible-ck3.mod').write_text(
        (payload/'descriptor.mod').read_text(encoding='utf-8')+f'path="{payload.as_posix()}"\n',encoding='utf-8')
    (profile/'dlc_load.json').write_text(json.dumps({'enabled_mods':['mod/alfreds-accessible-ck3.mod'],'disabled_dlcs':[]}),encoding='utf-8')
    (profile/'pdx_settings.txt').write_text('"System"={ "language"={ version=0 value="l_spanish" } }',encoding='utf-8')
    result={'session':session,'payload':str(payload),'profile':str(profile)}
    (profile/'probe.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

if __name__=='__main__': print(json.dumps(prepare()))
