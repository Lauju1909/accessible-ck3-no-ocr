"""Hojas de 0.3.9: propuestas que te hace el juego (genérica, matrimonio, llamada a la guerra) y memorias."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import call_ally_proposal_sheet as ca  # noqa: E402
from gui_expr import ACTIVE  # noqa: E402
import proposal_parts as pp  # noqa: E402
import campaign_sheets  # noqa: E402
import character_sheet as cs  # noqa: E402
from gui_source import parse  # noqa: E402
import marriage_proposal_sheet as mp  # noqa: E402
import memories_sheet as me  # noqa: E402
import proposal_sheet as pr  # noqa: E402
from protocol import Decoder  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_interaction_sheets import effects  # noqa: E402
from test_main_tab_sheets import BINDINGS, GUI, SESSION, Logged, candidate, environment, harness  # noqa: E402

N = 'CharacterInteractionNotificationWindow'
MODULES = (pr, mp, ca, me)


def notification(test, sender, log, auto=False, blockable=True, **values) -> Logged:
    """CharacterInteractionNotificationWindow con sus respuestas registradas en «log»."""
    base = dict(GetContextName='Propuesta de alianza', GetSender=sender,
                GetNotificationText='Nuestras casas estarían más seguras juntas', GetSigned='Atentamente,',
                GetSignature='Ragnar', GetCharacterInteraction=Obj(ShowEffectsInNotification=True),
                GetEffectsDescription=effects(test, test.me, sender), IsAutoAcceptNotification=auto,
                GetAnswerAcceptText='Aceptar', GetAnswerRejectText='Rechazar', GetAnswerAcknowledgeText='Enterado',
                GetAnswerBlockText='Bloquear', CanAccept=True, CanReject=True, CanPotentiallyBeBlocked=blockable,
                CanBeBlocked=False, GetCanBeBlockedTooltip='Solo puedes bloquear a otros jugadores', log=log,
                actions={'Accept': ('accept',), 'Reject': ('reject',), 'Acknowledge': ('acknowledge',),
                         'Block': ('block',)})
    return Logged(**{**base, **values})


class ProposalTests(unittest.TestCase):
    CONTEXTS = {f'{N}.GetEffectsDescription.GetDisplayedEffects.GetMainEffect.GetOtherEffects': 'InteractionOtherEffect'}

    def make(self, module, prefix, **values):
        self.log = []
        self.tab = 'accept'
        self.me = candidate('Harold', 1, IsLocalPlayer=True, IsPlayer=True)
        self.sender = candidate('Ragnar', 2, IsPlayer=False)
        self.window = notification(self, self.sender, self.log, **values.pop('window', {}))
        h = harness(self, module, {**self.CONTEXTS, **values.pop('contexts', {})}, **{N: self.window},
                    **environment((), []), **values)
        h.e.values.update({f'{prefix}open': 'yes'})
        return h

    def test_title_letter_effects_and_answers_with_ctrl_return(self):
        h = self.make(pr, 'aac_pr_')
        h.e.values['aac_campaign_focus'] = 'character'      # aparece con F1 abierta (run 12f7e8cf)
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'proposal')
        # Decisión del jugador: al aparecer, solo el título.
        self.assertEqual(h.speak(), 'Propuesta de alianza.')
        self.assertEqual(h.speak('_down'), 'Nuestras casas estarían más seguras juntas. Atentamente, Ragnar.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Cortesano tuyo')
        self.assertEqual(h.speak('_down'), 'Efectos: INTERACTION_SHOW_ACCEPT_EFFECTS.')
        self.assertEqual(h.speak('_down'), 'Sobre ti: +10 de prestigio.')
        self.assertEqual(h.speak('_down'), 'Sobre Ragnar: +20 de opinión.')
        self.assertEqual(h.speak('_down'), 'Su esposa se enfada.')
        self.assertEqual(h.speak('_down'), 'Aceptar: Ctrl+Intro.')
        # Intro no responde: es de la hoja (el botón nativo lo cede).
        self.assertEqual(h.speak('_down'), 'Rechazar: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Bloquear. No disponible.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Solo puedes bloquear a otros jugadores.')
        self.assertEqual(self.log, [])
        h.speak('_up')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('reject',)])
        self.assertEqual(h.announce(), 'Respuesta enviada: Rechazar.')

    def test_accept(self):
        h = self.make(pr, 'aac_pr_', window=dict(GetCharacterInteraction=Obj(ShowEffectsInNotification=False)))
        h.claim()
        h.publish()
        self.assertEqual(h.speak('_down'), 'Nuestras casas estarían más seguras juntas. Atentamente, Ragnar.')
        self.assertEqual(h.speak('_down'), 'Aceptar: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('accept',)])
        self.assertEqual(h.announce(), 'Respuesta enviada: Aceptar.')

    def test_auto_accepted_proposal_only_acknowledges(self):
        h = self.make(pr, 'aac_pr_', window=dict(IsAutoAcceptNotification=True, CanPotentiallyBeBlocked=False,
                                                 GetCharacterInteraction=Obj(ShowEffectsInNotification=False)))
        h.claim()
        h.publish()
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Enterado: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('acknowledge',)])
        self.assertEqual(h.speak('_down'), 'Enterado: Ctrl+Intro.')

    def test_ctrl_3_moves_to_the_effects_tab(self):
        h = self.make(pr, 'aac_pr_')
        h.claim()
        h.publish()
        h.speak('_down')
        h.settle()
        self.tab = 'decline'                 # Ctrl+3 nativo
        h.settle()
        self.assertEqual(h.publish().speech, 'Efectos: INTERACTION_SHOW_DECLINE_EFFECTS.')

    def test_marriage_proposal_reads_the_couple_and_prestige(self):
        ours = candidate('Godwine', 3)
        theirs = candidate('Ylva', 4)
        offer = Obj(GetSecondaryActor=ours, GetSecondaryRecipient=theirs, GetActorPrestige=50, GetRecipientPrestige=-12.6,
                    GetChanceOfChildrenDesc='Alta probabilidad de tener hijos', HasInbreedingRisk=False, GetInbreedingDesc='')
        info = Obj(GetBaseOffer=offer, GetMarriageOrBetrothal='Matrimonio', GetMatrilinealDesc='')
        ours.__dict__['GetShortUINameNoTooltip'] = 'Godwine'
        theirs.__dict__['GetShortUINameNoTooltip'] = 'Ylva'
        h = self.make(mp, 'aac_pm_', MarriageInteractionNotificationWindow=Obj(GetMarriageInfo=info),
                      window=dict(GetContextName='Propuesta de matrimonio'))
        h.claim()
        self.assertEqual(h.speak(), 'Propuesta de matrimonio.')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Matrimonio: Godwine y Ylva.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Alta probabilidad de tener hijos')
        self.assertEqual(h.speak('_down'), 'Godwine consigue: +50 de prestigio. Ylva consigue: -13 de prestigio.')
        self.assertEqual(h.speak('_down'), 'Aceptar: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Rechazar: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Rechazar: Ctrl+Intro.')

    def test_call_to_war_reads_both_sides(self):
        ally, enemy = candidate('Svend', 5), candidate('Guillermo', 6)
        others = [candidate('Olaf', 7), candidate('Malcolm', 8)]
        w = 'CallAllyInteractionNotificationWindow'
        h = self.make(ca, 'aac_pg_', contexts={f'{w}.GetSecondaryAllies': 'Character', f'{w}.GetSecondaryEnemies': 'Character'},
                      **{w: Obj(GetPrimaryAlly=ally, GetSecondaryAllies=others, GetPrimaryEnemy=enemy, GetSecondaryEnemies=[],
                                HasRejectEffectDescription=True, GetRejectEffectDescription='Perderás prestigio')},
                      window=dict(GetContextName='Llamada a la guerra',
                                  GetCharacterInteraction=Obj(ShowEffectsInNotification=False)))
        h.claim()
        self.assertEqual(h.speak(), 'Llamada a la guerra.')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'WAR_ALLIES: Svend.')
        self.assertEqual(h.speak('_down'), 'Olaf.')
        self.assertEqual(h.speak('_down'), 'Malcolm.')
        self.assertEqual(h.speak('_down'), 'WAR_ENEMIES: Guillermo.')
        self.assertEqual(h.speak('_down'), 'Aceptar: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Rechazar: Ctrl+Intro.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Perderás prestigio')

    WARNING = ('Escape no cierra esta propuesta, para no rechazarla sin querer. '
               'Responde con Control Intro sobre Aceptar o Rechazar.')

    def test_escape_warns_instead_of_rejecting_the_call_to_war(self):
        """0.7.1: Escape (la X nativa) rechazaba la llamada a la guerra; ahora la hoja solo avisa, cada vez."""
        w = 'CallAllyInteractionNotificationWindow'
        h = self.make(ca, 'aac_pg_', contexts={f'{w}.GetSecondaryAllies': 'Character', f'{w}.GetSecondaryEnemies': 'Character'},
                      **{w: Obj(GetPrimaryAlly=candidate('Svend', 5), GetSecondaryAllies=[], GetPrimaryEnemy=candidate('Guillermo', 6),
                                GetSecondaryEnemies=[], HasRejectEffectDescription=False, GetRejectEffectDescription='')},
                      window=dict(GetContextName='Llamar a la guerra', GetNotificationText='¡Únete a mí en la guerra!',
                                  GetCharacterInteraction=Obj(ShowEffectsInNotification=False)))
        h.claim()
        h.publish()
        # Run cc6994f8: «…Lodbrok!. Firmado»; la compañera quita el punto tras la exclamación.
        self.assertEqual(h.speak('_down'), '¡Únete a mí en la guerra! Atentamente, Ragnar.')
        for _ in range(2):
            h.press('close_window')
            self.assertEqual(h.announce(), self.WARNING)
        self.assertEqual(self.log, [])
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), '¡Únete a mí en la guerra! Atentamente, Ragnar.')

    def test_escape_is_native_on_an_auto_accepted_proposal(self):
        """Con «Enterado» cerrar no rechaza nada: la hoja no toma Escape y la X nativa cierra como en el juego."""
        h = self.make(pr, 'aac_pr_', window=dict(IsAutoAcceptNotification=True, CanPotentiallyBeBlocked=False,
                                                 GetCharacterInteraction=Obj(ShowEffectsInNotification=False)))
        h.claim()
        h.publish()
        keys = {'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False}
        own = [b.get('name') for b, c in h.live() if b.kind == 'button' and b.get('shortcut') == 'close_window'
               and h.evaluate(b.get('enabled'), **c, **keys)]
        self.assertEqual(own, [])

    def test_generated_windows_disable_the_native_close_while_unanswered(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        for module, files in ((pr, ('interaction_notification_window', 'interaction_interfere_in_war_notification')),
                              (mp, ('interaction_marriage_notification_window',)),
                              (ca, ('interaction_call_ally_notification_window',))):
            _, windows = module.build(GAME, hud, SESSION, BINDINGS)
            for name in files:
                tree = parse(windows[f'gui/{name}.gui'])
                close = [b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                         and any(p.key == 'onclick' and p.value in (pp.CLOSE, pp.CALL_ALLY_CLOSE) for p in b.properties)]
                self.assertEqual(len(close), 1, name)
                enabled = close[0].get('enabled')
                self.assertIn(f'Or(Not({ACTIVE}), {N}.IsAutoAcceptNotification)', enabled, name)
                self.assertTrue(any(b.get('name') == f'{module.SPEC.prefix}escape' for b in tree.descendants()), name)

    def test_generated_windows_beat_and_cede_their_buttons(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        for module, files in ((pr, ('interaction_notification_window', 'interaction_interfere_in_war_notification')),
                              (mp, ('interaction_marriage_notification_window',)),
                              (ca, ('interaction_call_ally_notification_window',))):
            new_hud, windows = module.build(GAME, hud, SESSION, BINDINGS)
            self.assertIn(f'name = {module.SPEC.prefix}watch', new_hud)
            for name in files:
                text = windows[f'gui/{name}.gui']
                tree = parse(text)
                root = next(b for b in tree.children if b.kind == 'window')
                self.assertTrue(any(b.get('name') == f'{module.SPEC.prefix}beat' for b in root.descendants()), name)
                accept = next(b for b in tree.descendants() if b.get('name') == '"accept_button"' or b.get('name') == 'accept_button')
                enabled = next(p.value for p in accept.properties if p.key == 'enabled')
                self.assertIn('aac_campaign_focus', enabled, name)


class Memory(Obj):
    pass


class MemoriesTests(unittest.TestCase):
    CONTEXTS = {'MemoriesWindow.GetFilteredMemories': 'CharacterMemory'}

    def setUp(self):
        self.log = log = []
        self.descending = False
        self.pinned = False
        self.memories = [
            Memory(GetCreationDate=Obj(GetString='15 de septiembre de 1066'), GetDescription='Me casé con Ealdgyth',
                   GetName='Boda', HasDuration=False, GetEndDate=Obj(GetString='')),
            Memory(GetCreationDate=Obj(GetString='2 de octubre de 1066'), GetDescription='Perdí a mi hermano',
                   GetName='Muerte de un familiar', HasDuration=True, GetEndDate=Obj(GetString='2 de octubre de 1076'))]
        test = self

        class Window(Logged):
            @property
            def IsListOrderDescending(self):
                return test.descending

            @property
            def IsPinned(self):
                return test.pinned

            @property
            def GetFilteredMemories(self):
                return list(reversed(test.memories)) if test.descending else test.memories

        self.character = candidate('Harold', 1, GetShortUINameNoTooltip='Harold', IsAlive=True, IsDeadAndValid=False,
                                   GetDeathOrBirthDateInfo='Nacido el 1 de enero de 1022')
        self.window = Window(GetCharacter=self.character, log=log,
                             actions={'ToggleListOrder': ('order',), 'CopyMemoriesToClipboard': ('copy',),
                                      'TogglePinned': ('pin',)})
        self.h = harness(self, me, self.CONTEXTS, MemoriesWindow=self.window,
                         IsDataModelEmpty=lambda model: not model, **environment((), []))
        self.h.e.values.update(aac_me_open='yes', aac_campaign_focus='character')

    def test_heading_order_copy_memories_and_pin(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'memories')
        self.assertEqual(h.speak(), 'Memorias de Harold.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Nacido el 1 de enero de 1022')
        self.assertEqual(h.speak('_down'), 'Orden: más antiguos primero. Intro: invertir.')
        self.assertEqual(h.speak('_down'), 'COA_DESIGNER_COPY_TO_CLIPBOARD_BUTTON: Intro.')
        h.press('confirm')
        self.assertEqual(self.log, [('copy',)])
        self.assertEqual(h.announce(), 'Memorias copiadas al portapapeles.')
        self.assertEqual(h.speak('_down'), '15 de septiembre de 1066: Me casé con Ealdgyth.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Boda')
        self.assertEqual(h.speak('_down'), '2 de octubre de 1066: Perdí a mi hermano.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Muerte de un familiar. Hasta el 2 de octubre de 1076')
        self.assertEqual(h.speak('_down'), 'Fijar la ventana: Intro.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('pin',))
        self.assertEqual(h.announce(), 'Ventana fijada.')

    def test_inverting_the_order_goes_to_the_first_memory(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        h.settle()
        h.press('confirm')
        self.assertEqual(self.log, [('order',)])
        self.assertEqual(h.announce(), 'Orden: más recientes primero.')
        self.descending = True
        h.settle()
        self.assertEqual(h.publish().speech, '2 de octubre de 1066: Perdí a mi hermano.')

    def test_without_memories(self):
        self.memories = []
        h = self.h
        h.claim()
        h.publish()
        self.assertEqual(h.speak('_down'), 'Orden: más antiguos primero. Intro: invertir.')
        self.assertEqual(h.speak('_down'), 'Aún no ha pasado nada reseñable….')

    def test_character_sheet_opens_the_memories(self):
        memories = next(s for s in cs.SHEET.segments if s.key == 'memories')
        self.assertEqual(memories.action.action, "ToggleGameViewData('memories', CharacterWindow.GetCharacter.GetID)")
        self.assertIn('nativekey', cs.NOTICES)

    def test_generated_window_beats(self):
        new_hud, windows = me.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        self.assertIn('name = aac_me_watch', new_hud)
        root = next(b for b in parse(windows['gui/window_memories.gui']).children if b.get('name') == me.ROOT)
        self.assertTrue(any(b.get('name') == 'aac_me_beat' for b in root.descendants()))


class RegistryTests(unittest.TestCase):
    def test_new_sheets_are_dialogs_with_manifest_entries(self):
        for module in MODULES:
            spec = module.SPEC
            self.assertEqual(spec.layer, 'dialog')
            entry = campaign_sheets.manifest_entry(spec, module.contract())
            decoder = Decoder(SESSION, {}, sheets={spec.window: entry})
            self.assertIsNotNone(decoder)
            for name in module.VARIABLES:
                self.assertIn(name, campaign_sheets.variables())
        dialogs = [s.focus for s in campaign_sheets.layer('dialog')]
        # Las propuestas van antes que la interacción: si llegan con una abierta, se leen primero.
        self.assertLess(dialogs.index('proposal'), dialogs.index('interaction'))


if __name__ == '__main__':
    unittest.main()
