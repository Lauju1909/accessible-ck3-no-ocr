"""Contrato del HUD real: consulta, pausa efectiva y transporte fragmentado."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import campaign_sheets
from campaign_clock import adapt, widgets
from gui_source import parse
from protocol import Decoder, ClockState
from test_gui_diagnostics import GuiEvaluator

SESSION = 'clock-test'


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.e.environment.update(HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False,
            IsShiftDown=True, IsAltDown=False, IsCtrlDown=False, IsPauseMenuShown=False,
            GetCurrentDate=SimpleNamespace(GetStringLong='1 de enero de 867'), GetCurrentGameSpeed=3,
            EqualTo_int32=lambda a,b: a == int(b.removeprefix('(int32)')),
            IsManuallyPaused=True, IsPausedByEvent=False, IsPausedBySuccession=False,
            GetPausedByEventReason='')
        self.blocks = {b.get('name'): b for b in parse(widgets(SESSION)).descendants() if b.get('name')}
        self.decoder = Decoder(SESSION, {}, campaign_clock=True)
        self.sent = []

    def check(self):
        self.e.run(next(b for b in self.blocks['aac_clock_publish'].children if b.get('name') == 'aac_clock_check'))

    def publish(self, limit=1):
        before = self.e.values.get('aac_clock_outbox')
        for _ in range(limit):
            self.check()
            if self.e.values.get('aac_clock_outbox') != before:
                break
        # El reloj no llama a consola: deja el mensaje al emisor único de la partida.
        self.assertEqual(self.e.commands, [])
        command = self.e.values['aac_clock_outbox']
        self.assertNotEqual(command, before)
        self.sent.append(command)
        return self.decoder.feed(('Running console command: '+command).encode())[0]

    def query(self):
        self.e.run(self.blocks['aac_clock_query'], 'onclick')
        return self.publish()

    def test_repeated_queries_read_date_speed_and_state_at_publication(self):
        self.e.run(self.blocks['aac_clock_query'], 'onclick')
        self.e.environment['GetCurrentGameSpeed'] = 5
        item = self.publish()
        self.assertIsInstance(item, ClockState)
        self.assertEqual(item.speech, '1 de enero de 867. Velocidad 5. En pausa.')
        self.assertEqual(self.query().revision, 2)
        self.assertEqual(self.e.values['aac_clock_pending'], '')

    def test_real_localized_date_keeps_one_period_before_speed(self):
        self.e.environment['GetCurrentDate'].GetStringLong='15º de septiembre de 1066  d. C.'
        item=self.query()
        self.assertNotIn('C..',item.speech)
        self.assertIn('C. Velocidad 3.',item.speech)
        self.assertEqual(item.date,self.e.environment['GetCurrentDate'].GetStringLong)

    def test_five_speeds_and_rollover(self):
        for speed in range(1,6):
            self.e.environment['GetCurrentGameSpeed'] = speed
            self.assertEqual(self.query().speed, speed)
        self.e.values.update(aac_clock_revision='r'*1024, aac_clock_generation='g')
        item = self.query()
        self.assertEqual((item.generation, item.revision), (2,1))

    def test_pause_reads_result_after_native_action_and_respects_other_causes(self):
        self.e.values['aac_clock_pending'] = 'pause'
        self.e.environment['IsManuallyPaused'] = False
        self.assertEqual(self.publish().speech, 'Corriendo.')
        self.e.values['aac_clock_pending'] = 'pause'
        self.e.environment.update(IsPausedByEvent=True, GetPausedByEventReason='#X Pausado por evento: Consejo#!')
        self.assertTrue(self.publish().paused)
        self.e.values['aac_clock_pending'] = 'pause'
        self.e.environment.update(IsPausedByEvent=False, IsPausedBySuccession=True, GetPausedByEventReason='')
        self.assertIn('sucesi\u00f3n', self.publish().speech)

    def test_native_z_x_announces_observed_speed_including_limits_and_pause(self):
        original=(GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        shortcuts=(GAME/'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        blocks={b.get('name'):b for b in parse(adapt(original,shortcuts,SESSION)).descendants() if b.get('name')}
        self.e.environment['IsShiftDown']=False
        def increase():
            self.e.environment['GetCurrentGameSpeed']=min(5,self.e.environment['GetCurrentGameSpeed']+1)
        def decrease():
            self.e.environment['GetCurrentGameSpeed']=max(1,self.e.environment['GetCurrentGameSpeed']-1)
        # GuiEvaluator evalua getters/callbacks; estas acciones nativas mutan al ser evaluadas.
        class Actions(dict):
            def __getitem__(inner,key):
                if key=='OnIncreaseGameSpeed':
                    return increase()
                if key=='OnDecreaseGameSpeed':
                    return decrease()
                return super().__getitem__(key)
        self.e.environment=Actions(self.e.environment)
        for paused in (True,False):
            self.e.environment['IsManuallyPaused']=paused
            self.e.environment['GetCurrentGameSpeed']=3
            for key,expected in (('increase_x',4),('increase_x',5),('increase_x',5),
                                 ('decrease_z',4),('decrease_z',3),('decrease_z',2),
                                 ('decrease_z',1),('decrease_z',1)):
                self.e.run(blocks['aac_native_'+key+'_0'],'onclick')
                item=self.publish()
                self.assertEqual(item.speed,expected)
                self.assertEqual(item.speech,f'Velocidad {expected}.')
                self.assertEqual(item.kind,'speed_up' if key=='increase_x' else 'speed_down')
        # Captura previa (solo variables), accion original intacta y despues la solicitud.
        for key,action in (('increase_x','OnIncreaseGameSpeed'),('decrease_z','OnDecreaseGameSpeed')):
            for index in (0,1):
                actions=[p.value for p in blocks[f'aac_native_{key}_{index}'].properties if p.key=='onclick']
                self.assertEqual(actions[3],f'[{action}]')
                self.assertTrue(all('aac_clock_before_' in a or 'aac_clock_wait' in a for a in actions[:3]))
                self.assertIn('aac_clock_pending',actions[4])
        self.e.environment['HasGameStartedForTheFirstTime']=False
        self.e.values['aac_clock_pending']=''
        self.e.run(blocks['aac_native_increase_x_0'],'onclick')
        self.assertEqual(self.e.values['aac_clock_pending'],'')

    def test_fragmented_transport_invalid_state_and_wrong_session(self):
        self.query()
        data = ('Running console command: '+self.sent[-1]).encode()
        decoder = Decoder(SESSION, {}, campaign_clock=True)
        items=[]
        for byte in data:
            items.extend(decoder.feed(bytes([byte])))
        self.assertEqual(len(items),1)
        self.assertEqual(Decoder('other', {}, campaign_clock=True).feed(data), [])
        disabled = Decoder(SESSION,{})
        self.assertEqual(disabled.feed(data), [])
        self.assertTrue(disabled.errors)
        for before, after in ((b'|3|1|0|0|', b'|0|1|0|0|'),
                              (b'|3|1|0|0|', b'|3|maybe|0|0|'),
                              (b'1 de enero de 867', b'[GetCurrentDate]')):
            invalid=Decoder(SESSION,{},campaign_clock=True)
            self.assertEqual(invalid.feed(data.replace(before,after)),[])
            self.assertTrue(invalid.errors)

    def test_companion_announces_without_moving_focus_and_rejects_duplicates(self):
        import json
        import tempfile
        from unittest.mock import patch
        import main
        self.query()
        first=('Running console command: '+self.sent[-1]).encode()
        self.query()
        second=('Running console command: '+self.sent[-1]).encode()
        for foreground in (True,False):
            with tempfile.TemporaryDirectory() as folder:
                directory=Path(folder)
                log=directory/'debug.log'
                log.write_bytes(b'')
                manifest=directory/'manifest.json'
                manifest.write_text(json.dumps(dict(session=SESSION, controls=[],
                    campaign_clock={'enabled':True})),encoding='utf-8')
                turns=iter((True,False,False))
                def alive():
                    result=next(turns,False)
                    if result:
                        log.write_bytes(first+second+first)
                    return result
                spoken=[]
                process=SimpleNamespace(alive=alive,foreground=lambda:foreground,close=lambda:None)
                speech=SimpleNamespace(say=spoken.append,silence=lambda:None,close=lambda text:None)
                keyboard=SimpleNamespace(drain=lambda:[],close=lambda:None)
                with patch.object(main,'GameProcess',return_value=process), patch.object(main,'Speech',return_value=speech), patch.object(main,'KeyboardTrace',return_value=keyboard), patch.object(main.time,'sleep'):
                    main.run(log,manifest,1,False,directory/'reader.jsonl')
                rows=[json.loads(line) for line in (directory/'reader.jsonl').read_text(encoding='utf-8').splitlines()]
                self.assertEqual(len(spoken),2 if foreground else 0)
                self.assertEqual(sum(row['event']=='campaign_clock' for row in rows),2)
                self.assertEqual(sum(row['event']=='clock_stale_rejected' for row in rows),1)
                self.assertFalse(any(row['event'] in ('snapshot','window_transition') for row in rows))

    def test_waits_for_engine_to_apply_speed_and_pause(self):
        # 0.2.4 (021e45a9): X anunciaba Velocidad 3 tras subir a 4; Espacio anunciaba En pausa al reanudar.
        self.e.environment['IsShiftDown']=False
        self.e.run(self.blocks['aac_clock_query'],'onclick')  # captura el estado previo
        self.e.values['aac_clock_pending']='speed_up'
        for _ in range(3):
            self.check()
            self.assertEqual(self.e.values.get('aac_clock_outbox',''),'')
        self.e.environment['GetCurrentGameSpeed']=4
        self.assertEqual(self.publish().speed,4)
        self.e.run(self.blocks['aac_clock_query'],'onclick')
        self.e.values['aac_clock_pending']='pause'
        before=self.e.values['aac_clock_outbox']
        self.check()
        self.assertEqual(self.e.values['aac_clock_outbox'],before)
        self.e.environment['IsManuallyPaused']=False
        self.assertEqual(self.publish().speech,'Corriendo.')

    def test_limits_publish_at_once_and_unchanged_state_times_out(self):
        self.e.environment.update(IsShiftDown=False, GetCurrentGameSpeed=5)
        self.e.run(self.blocks['aac_clock_query'],'onclick')
        self.e.values['aac_clock_pending']='speed_up'
        self.assertEqual(self.publish().speed,5)
        self.e.run(self.blocks['aac_clock_query'],'onclick')
        self.e.values['aac_clock_pending']='pause'
        before=self.e.values['aac_clock_outbox']
        for _ in range(16):
            self.check()
            self.assertEqual(self.e.values['aac_clock_outbox'],before)
        self.assertTrue(self.publish().paused)
        self.assertEqual(self.e.values['aac_clock_wait'],'')

    def test_timeline_heartbeat_only_while_timeline_visible(self):
        step=self.blocks['aac_campaign_clock'].children
        state=next(b for b in step if b.get('name')=='aac_timeline_step')
        self.e.environment['TimelineWidget']=SimpleNamespace(ShouldBeVisible=False)
        self.e.run(state)
        self.assertNotEqual(self.e.values.get('aac_timeline_alive'),'yes')
        self.e.environment['TimelineWidget']=SimpleNamespace(ShouldBeVisible=True)
        self.e.run(state)
        self.assertEqual(self.e.values['aac_timeline_alive'],'yes')

    def test_native_x_is_ceded_while_a_filter_view_is_visible(self):
        """0.6.10: X restablece los filtros de la hoja; el receptor nativo no sube la velocidad a la vez."""
        original = (GAME / 'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        shortcuts = (GAME / 'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        receivers = [b for b in parse(adapt(original, shortcuts, SESSION)).descendants()
                     if any(p.key == 'shortcut' and p.value == 'increase_speed_2' for p in b.properties)]
        self.assertEqual(len(receivers), 2)
        env = self.e.environment.derive({'GetVariableSystem': self.e.environment['GetVariableSystem']})
        for focus, category in campaign_sheets.FILTER_VIEWS:
            for block in receivers:
                self.e.values.update(aac_campaign_focus=focus)
                self.e.values[campaign_sheets.spec(focus).prefix + 'cat'] = category
                self.assertFalse(eval(block.get('enabled')[1:-1], {'__builtins__': {}}, env), focus)
                self.e.values[campaign_sheets.spec(focus).prefix + 'cat'] = 'otra'
                self.assertTrue(eval(block.get('enabled')[1:-1], {'__builtins__': {}}, env), focus)

    def test_original_hud_actions_and_z_competitors(self):
        original=(GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        shortcuts=(GAME/'game/gui/shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        changed=adapt(original,shortcuts,SESSION)
        # 0.2.3: marcador de tecla y AACT1 llamaban a consola y CK3 rechazaba el segundo.
        self.assertEqual(changed.count('ExecuteConsoleCommand'),original.count('ExecuteConsoleCommand'))
        self.assertNotIn('AAC_CLOCK_INPUT1',changed)
        blocks=parse(changed).descendants()
        pause=next(b for b in blocks if any(p.key=='shortcut' and p.value=='pause' for p in b.properties))
        actions=[p.value for p in pause.properties if p.key=='onclick']
        self.assertEqual(actions[3],'[OnPause]')
        self.assertTrue(all('aac_clock_before_' in a or 'aac_clock_wait' in a for a in actions[:3]))
        self.assertIn('aac_clock_pending',actions[4])
        for b in blocks:
            if any(p.key=='shortcut' and p.value=='decrease_speed_2' for p in b.properties):
                self.assertFalse(eval(b.get('enabled')[1:-1],{'__builtins__':{}},self.e.environment))
                self.e.environment['IsShiftDown']=False
                self.assertTrue(eval(b.get('enabled')[1:-1],{'__builtins__':{}},self.e.environment))
                self.e.environment['IsShiftDown']=True
        # Los otros callbacks se conservan; las dos acciones Z se trasladan intactas.
        before=[p.value for b in parse(original).descendants() for p in b.properties if p.key=='onclick']
        after=[p.value for b in blocks for p in b.properties if p.key=='onclick' and 'aac_clock_' not in p.value]
        self.assertEqual(sorted(before + ['[OnDecreaseGameSpeed]']*2 + ['[OnIncreaseGameSpeed]']*2),sorted(after))
        for key in ('HasGameStartedForTheFirstTime', 'IsShiftDown'):
            self.e.environment[key]=False
            self.assertFalse(eval(self.blocks['aac_clock_query'].get('enabled')[1:-1],{'__builtins__':{}},self.e.environment))
            self.e.environment[key]=True
        self.e.environment['GameHasMultiplePlayers']=True
        self.assertFalse(eval(self.blocks['aac_clock_query'].get('enabled')[1:-1],{'__builtins__':{}},self.e.environment))


if __name__ == '__main__':
    unittest.main()
