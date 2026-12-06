"""Panel de Pistas y alertas (0.3.1): foco «suggestions», recorrido con ocultas, grupos, Supr, avisos y AACA1."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import suggestions_panel as sp
from character_sheet_model import CharacterSheetMessage
from event_accessibility import OUTBOXES, campaign_emitter, frontend
from gui_source import parse
from protocol import Decoder
from test_gui_diagnostics import GuiEvaluator
from window_navigation import PARENTS

SESSION = 'panel-test'
CATEGORIES = sp.contract()['categories']
CONTEXTS = {sp.TOP: 'GuiActionItem', sp.CHILDREN: 'GuiActionImportantActionItem', sp.ALERTS: 'GUIAlertItem',
            sp.DIPLOMACY: 'DiplomaticItem'}
DATACONTEXTS = {'GuiActionItem.GetFirstVisibleActionItem': 'ImportantActionItem',
                'GuiActionImportantActionItem.GetImportantAction': 'ImportantActionItem'}


def number(value):
    if isinstance(value, str):
        match = re.fullmatch(r'\((?:int32|CFixedPoint)\)(-?\d+)', value)
        return int(match.group(1)) if match else value
    return value


class Obj:
    def __init__(self, **values):
        self.__dict__.update(values)
        self.__dict__.setdefault('Self', self)

    def __getattr__(self, name):
        raise AttributeError(f'Atributo no simulado: {name}')


class Action(Obj):
    """ImportantActionItem: «[ImportantActionItem.OnClick]» y «Dismiss» son llamadas en la GUI."""
    def __init__(self, log, label, dangerous=False, read=False, combined=None):
        super().__init__(GetLabel=label, GetCombinedLabel=combined or label, IsRead=read, IsUnimportant=False,
                         IsVisible=True, GetActionType=Obj(IsDangerous=dangerous),
                         GetTooltip=f'#T {label}#!\nHaz clic para actuar\nClic secundario para descartar')
        self.__dict__['log'] = log

    @property
    def OnClick(self):
        self.log.append(('click', self.GetLabel))

    @property
    def Dismiss(self):
        self.IsVisible = False


class Simple(Obj):
    def __init__(self, action):
        super().__init__(GetFirstVisibleActionItem=action, HasMultipleActions=False, IsExpanded=False,
                         GetImportantActionItems=[])

    @property
    def IsVisible(self):
        return self.GetFirstVisibleActionItem.IsVisible


class Group(Obj):
    def __init__(self, log, label, actions):
        super().__init__(HasMultipleActions=True, IsExpanded=False, GetCombinedGroupLabel=label, IsUnimportant=False,
                         GetImportantActionItems=[Obj(GetImportantAction=a) for a in actions],
                         GetCombinedTooltip=f'{label}\nClic para mostrar todo')
        self.__dict__['log'] = log

    def actions(self):
        return [w.GetImportantAction for w in self.GetImportantActionItems]

    @property
    def IsVisible(self):
        return any(a.IsVisible for a in self.actions())

    @property
    def IsRead(self):
        return all(a.IsRead for a in self.actions())

    @property
    def HasAnyActionIsDangerous(self):
        return any(a.GetActionType.IsDangerous for a in self.actions())

    @property
    def GetNumberOfVisibleItems(self):
        return sum(a.IsVisible for a in self.actions())

    @property
    def OnClick(self):
        self.IsExpanded = not self.IsExpanded

    @property
    def Dismiss(self):
        for action in self.actions():
            action.IsVisible = False


class Handler(Obj):
    def __init__(self, items):
        super().__init__(GetGuiActionItems=items, IsListVisible=False)

    def actions(self):
        for item in self.GetGuiActionItems:
            yield from (item.actions() if isinstance(item, Group) else [item.GetFirstVisibleActionItem])

    @property
    def HasAvailableCurrentSituationItems(self):
        return any(item.IsVisible for item in self.GetGuiActionItems)

    @property
    def GetNumberOfUnreadActions(self):
        return sum(not a.IsRead and a.IsVisible for a in self.actions())

    @property
    def ResetAllDismissed(self):
        for action in self.actions():
            action.IsVisible = True

    @property
    def MarkAllItemsAsRead(self):
        for action in self.actions():
            action.IsRead = True


class Alert(Obj):
    def __init__(self, alerts, label, dangerous=True):
        super().__init__(GetImportantAction=Obj(GetLabel=label), GetImportantActionType=Obj(IsDangerous=dangerous),
                         GetTooltip=f'{label}\nHaz clic para resolver', IsRemoving=False)
        self.__dict__['alerts'] = alerts

    @property
    def OnClick(self):
        self.alerts.log.append(('alert', self.GetImportantAction.GetLabel))

    @property
    def OnRightClick(self):
        self.IsRemoving = True


class Offer(Obj):
    """DiplomaticItem de la barra superior (INTERACTION_REPLY_ITEM y su plazo)."""
    def __init__(self, log, title, sender, days=45, visible=True):
        super().__init__(GetTooltip=f'{title}\nRemitente: {sender}\n', GetDaysUntilTimeout=days,
                         GetTimeoutDesc=f'Será rechazado automáticamente el {days} de diciembre.',
                         IsVisible=visible, IsRemoving=False)
        self.__dict__['log'] = log

    @property
    def OnClick(self):
        self.log.append(('offer', self.GetTooltip.split('\n')[0]))

    @property
    def OnRightClick(self):
        self.log.append(('rejected', self.GetTooltip.split('\n')[0]))


class SuggestionsTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.log = []
        log = self.log
        self.physician = Action(log, 'No empleas a un Médico personal', dangerous=True)
        self.garrison = Action(log, 'Puedes acantonar un regimiento', read=True)
        self.marry = [Action(log, 'Tu hijo Énna puede casarse', combined='Énna, 34'),
                      Action(log, 'Tu nieta Gormlaith puede casarse', combined='Gormlaith, 16', read=True)]
        self.hidden = Action(log, 'Pista descartada')
        self.hidden.IsVisible = False
        self.alliance = Action(log, 'Puedes negociar una alianza', read=True)
        self.group = Group(log, 'Puedes casar a familiares', self.marry)
        self.handler = Handler([Simple(self.physician), Simple(self.garrison), self.group, Simple(self.hidden),
                                Simple(self.alliance)])
        self.alerts = Obj(log=log)
        self.alert_items = [Alert(self.alerts, 'Puedes reclamar un título'), Alert(self.alerts, 'Faltan fondos', False)]
        self.offers = [Offer(log, 'Llamada a las armas', 'Jarl Ivar', days=12), Offer(log, 'Oculta', 'Nadie', visible=False),
                       Offer(log, 'Propuesta de alianza', 'Gran duque Artgal', days=1)]
        self.my_realm = False
        self.e.environment.update(
            HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
            IsCenterWindowOpen=False, IsInteractionConfirmationWindowOpen=False, IsMapInteractionConfirmationWindowOpen=False,
            IsRightWindowOpen=False, IsRightSubwindowOpen=False, IsRightWindowNoSidebarOpen=False,
            IsFullScreenWindowOpen=False, IsLeftWindowOpen=False,
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False,
            IsGameViewOpen=lambda view: view == 'my_realm' and self.my_realm,
            IntToString=lambda v: str(number(v)), GetDataModelSize=len,
            GreaterThan_int32=lambda a, b: number(a) > number(b), EqualTo_int32=lambda a, b: number(a) == number(b),
            LessThan_int32=lambda a, b: number(a) < number(b),
            Add_int32=lambda a, b: number(a) + number(b), Subtract_int32=lambda a, b: number(a) - number(b),
            Localize=lambda key: {'CURRENT_SITUATION_TIPS': 'Pistas',
                                  'CURRENT_SITUATION_SUGGESTIONS_EMPTY': 'Ninguna disponible'}.get(key, key),
            ActionItemHandler=self.handler, InGameTopbar=Obj(GetAlertItems=self.alert_items, GetDiplomaticItems=self.offers))
        self.panel = parse(sp.panel_widgets(SESSION))
        self.topbar = parse(sp.alert_widgets(SESSION) + '\n' + sp.diplomacy_widgets(SESSION))
        self.hud = parse(sp.hud_widgets())

    # --- simulador ---
    def evaluate(self, expression, **context):
        environment = self.e.environment.derive(context)
        return eval(expression[1:-1] if expression.startswith('[') else expression, {'__builtins__': {}}, environment)

    def execute(self, block, event='on_finish', **context):
        saved = dict(self.e.environment)
        self.e.environment.update(context)
        try:
            self.e.run(block, event)
        finally:
            self.e.environment.clear()
            self.e.environment.update(saved)

    def walk(self, block, context):
        visible = block.get('visible')
        if visible is not None and not self.evaluate(visible, **context):
            return
        bound = block.get('datacontext')
        if bound is not None:
            context = {**context, DATACONTEXTS[bound[1:-1]]: self.evaluate(bound, **context)}
        yield block, context
        model = block.get('datamodel')
        for child in block.children:
            if child.kind == 'item':
                for index, value in enumerate(self.evaluate(model, **context)):
                    inner = {**context, CONTEXTS[model[1:-1]]: value, 'PdxGuiWidget': Obj(GetIndexInDataModel=index)}
                    for grandchild in child.children:
                        yield from self.walk(grandchild, inner)
            elif child.kind in ('widget', 'button'):
                yield from self.walk(child, context)

    def live(self):
        return [pair for tree in (self.panel, self.topbar) for top in tree.children if top.kind in ('widget', 'button')
                for pair in self.walk(top, {})]

    def step(self, block, context=None):
        state = next(b for b in block.children if (b.get('name') or '').endswith('_step'))
        self.execute(state, **(context or {}))

    def named(self, name, tree=None):
        if tree is not None:
            return [(b, {}) for b in tree.children if b.get('name') == name]
        return [(b, c) for b, c in self.live() if b.get('name') == name]

    def settle(self):
        for name in ('aac_suggestions', 'aac_sg_work', 'aac_sg_readall'):
            for block, context in self.named(name):
                self.step(block, context)
        for _ in range(30):
            markers = [(b, c) for b, c in self.live() if b.kind == 'widget' and
                       re.search(r'_(forward|back|first|last|wait)$', b.get('name') or '')]
            if not markers:
                return
            self.assertEqual(len(markers), 1, [b.get('name') for b, _ in markers])
            self.step(*markers[0])
        self.fail('Marca sin resolver.')

    def hud_pulse(self):
        """Puente del panel, orden de apertura y toma/devolución del foco (HUD)."""
        for block, context in self.named('aac_sg_bridge', self.panel) + self.named('aac_suggestions'):
            self.step(block, context)
        for name in ('aac_sg_order', 'aac_sg_constants', 'aac_sg_native_return', 'aac_suggestions_release'):
            for block, _ in self.named(name, self.hud):
                if self.evaluate(block.get('visible')):
                    self.step(block)

    def open_panel(self):
        self.e.values.setdefault('aac_campaign_focus', 'campaign')
        self.handler.IsListVisible = True
        self.hud_pulse()
        self.settle()

    def press(self, shortcut, **modifiers):
        keys = {'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False, **modifiers}
        buttons = [(b, c) for b, c in self.live() if b.kind == 'button'
                   and any(p.key == 'shortcut' and p.value == shortcut for p in b.properties)
                   and self.evaluate(b.get('enabled'), **c, **keys)]
        self.assertEqual(len(buttons), 1, [b.get('name') for b, _ in buttons])
        block, context = buttons[0]
        self.execute(block, 'onclick', **context, **keys)
        self.settle()

    def decode(self, wire):
        decoder = Decoder(SESSION, {}, suggestions=CATEGORIES)
        items = decoder.feed(('Running console command: ' + wire).encode())
        self.assertEqual(decoder.errors, [])
        return items[0]

    def publish(self):
        live = [(b, c) for b, c in self.live() if b.kind == 'widget' and
                ((b.get('name') or '').endswith('_publish') or (b.get('name') or '').startswith('aac_sg_empty_'))]
        self.assertLessEqual(len(live), 1, [b.get('name') for b, _ in live])
        if not live:
            return None
        before = self.e.values.get(sp.OUTBOX)
        self.step(*live[0])
        wire = self.e.values.get(sp.OUTBOX)
        return None if wire == before else self.decode(wire)

    def speak(self, shortcut=None, **modifiers):
        if shortcut:
            self.press(shortcut, **modifiers)
        item = self.publish()
        return item.speech if item else None

    # --- pruebas ---
    def test_tab_claims_focus_and_reads_first_tip_with_unread_count(self):
        self.open_panel()
        self.assertEqual(self.e.values['aac_sg_open'], 'yes')
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>suggestions')
        item = self.publish()
        self.assertIsInstance(item, CharacterSheetMessage)
        self.assertEqual(item.path, ('campaign', 'suggestions'))
        self.assertEqual(item.speech, 'Pistas, 2 sin leer. No empleas a un Médico personal. Peligro. Nueva.')
        self.assertIsNone(self.publish())

    def test_list_is_linear_skips_hidden_tips_and_unfolds_groups(self):
        self.open_panel()
        self.publish()
        self.assertEqual(self.speak('_down'), 'Puedes acantonar un regimiento.')
        self.assertEqual(self.speak('_down'), 'Puedes casar a familiares, 2, plegado. Nueva.')
        # La pista descartada (IsVisible falso) se salta.
        self.assertEqual(self.speak('_down'), 'Puedes negociar una alianza.')
        self.assertEqual(self.speak('_down'), 'Puedes negociar una alianza.')
        self.assertEqual(self.speak('_up'), 'Puedes casar a familiares, 2, plegado. Nueva.')
        self.assertEqual(self.speak('confirm'), 'Desplegado.')
        self.assertTrue(self.group.IsExpanded)
        self.assertEqual(self.speak('_down'), 'Énna, 34. Nueva.')
        self.assertEqual(self.speak('_down'), 'Gormlaith, 16.')
        self.assertEqual(self.speak('_down'), 'Puedes negociar una alianza.')
        # Al subir, la marca «/b» entra en el grupo desplegado por su última acción.
        self.assertEqual(self.speak('_up'), 'Gormlaith, 16.')
        # Intro: acción nativa y «Activada» (la ventana que abre puede no ser accesible).
        self.assertEqual(self.speak('confirm'), 'Activada.')
        self.assertEqual(self.log, [('click', 'Tu nieta Gormlaith puede casarse')])
        self.assertEqual(self.speak('_up'), 'Énna, 34. Nueva.')
        self.assertEqual(self.speak('_up'), 'Puedes casar a familiares, 2, desplegado. Nueva.')
        self.assertEqual(self.speak('confirm'), 'Plegado.')
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'Puedes casar a familiares, 2, plegado. Nueva.')
        self.speak('_up')
        self.assertEqual(self.speak('_up'), 'No empleas a un Médico personal. Peligro. Nueva.')
        self.assertEqual(self.speak('_up'), 'No empleas a un Médico personal. Peligro. Nueva.')
        self.press('confirm')
        self.assertEqual(self.log[-1], ('click', 'No empleas a un Médico personal'))
        # Las pistas no se marcan leídas al recorrerlas (decisión del jugador): solo Alt+R.
        self.assertFalse(self.physician.IsRead)

    def test_tooltip_says_keys_instead_of_clicks(self):
        self.open_panel()
        self.publish()
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'No empleas a un Médico personal\nIntro para actuar\nSupr para descartar')

    def test_delete_dismisses_and_shift_delete_restores(self):
        self.open_panel()
        self.publish()
        self.assertEqual(self.speak('_delete'), 'Descartada. Puedes acantonar un regimiento.')
        self.assertFalse(self.physician.IsVisible)
        self.speak('_down')
        self.assertEqual(self.speak('_delete'), 'Descartada. Puedes negociar una alianza.')
        self.assertFalse(self.group.IsVisible)
        # La última: vuelve a la anterior visible.
        self.assertEqual(self.speak('_delete'), 'Descartada. Puedes acantonar un regimiento.')
        self.assertEqual(self.speak('_delete'), 'Descartada. Ninguna disponible.')
        self.assertEqual(self.speak('_shift_delete', IsShiftDown=True),
                         'Restablecidas. No empleas a un Médico personal. Peligro. Nueva.')
        self.assertTrue(self.hidden.IsVisible)

    def test_alerts_are_the_second_category(self):
        self.open_panel()
        self.publish()
        for block, _ in self.named('aac_sg_alert_bridge', self.topbar):
            self.step(block)
        self.assertEqual(self.speak('zoom_in'), 'Alertas, 2. Puedes reclamar un título. Peligro.')
        self.assertEqual(self.speak('_down'), 'Faltan fondos.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Faltan fondos\nIntro para resolver')
        self.press('confirm')
        self.assertEqual(self.log, [('alert', 'Faltan fondos')])
        self.assertEqual(self.speak('_delete'), 'Descartada. Puedes reclamar un título. Peligro.')
        self.assertTrue(self.alert_items[1].IsRemoving)
        self.assertEqual(self.speak('zoom_out'), 'Pistas, 2 sin leer. No empleas a un Médico personal. Peligro. Nueva.')

    def test_diplomatic_offers_are_the_third_category(self):
        """0.7.10 (sesión 2912bec7): sonó una oferta de la barra superior y no se anunció ni estaba en el registro."""
        self.open_panel()
        self.publish()
        for name in ('aac_sg_alert_bridge', 'aac_sg_diplo_bridge'):
            for block, _ in self.named(name, self.topbar):
                self.step(block)
        self.speak('zoom_in')
        self.assertEqual(self.speak('zoom_in'),
                         'Diplomacia, 3. Llamada a las armas. Remitente: Jarl Ivar. Quedan 12 días.')
        # La oculta se salta; con un día, singular.
        self.assertEqual(self.speak('_down'), 'Propuesta de alianza. Remitente: Gran duque Artgal. Queda 1 día.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Propuesta de alianza\nRemitente: Gran duque Artgal\n. Será rechazado automáticamente el 1 de diciembre.')
        self.assertEqual(self.speak('_up'), 'Llamada a las armas. Remitente: Jarl Ivar. Quedan 12 días.')
        self.press('confirm')
        self.assertEqual(self.log, [('offer', 'Llamada a las armas')])
        self.assertEqual(self.publish().speech, 'Activada.')
        # Supr no rechaza: el clic secundario nativo no es un simple descarte.
        buttons = [b for b, c in self.live() if b.kind == 'button'
                   and any(p.key == 'shortcut' and p.value == '_delete' for p in b.properties) and self.evaluate(b.get('enabled'), **c, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False)]
        self.assertEqual(buttons, [])
        self.assertEqual(self.log, [('offer', 'Llamada a las armas')])
        # Sin plazo cercano no se dice cuánto queda.
        self.offers[0].GetDaysUntilTimeout = 40
        self.e.values['aac_generation'] += 'g'
        self.assertEqual(self.publish().speech, 'Llamada a las armas. Remitente: Jarl Ivar.')

    def test_empty_diplomacy_category(self):
        self.offers.clear()
        self.open_panel()
        self.publish()
        for name in ('aac_sg_alert_bridge', 'aac_sg_diplo_bridge'):
            for block, _ in self.named(name, self.topbar):
                self.step(block)
        self.speak('zoom_in')
        self.assertEqual(self.speak('zoom_in'), 'Diplomacia. Ningún aviso diplomático.')

    def test_alt_r_marks_all_read_and_is_announced_once(self):
        self.open_panel()
        self.publish()
        self.assertEqual(self.speak('mark_actions_read', IsAltDown=True), 'Todo leído.')
        self.assertTrue(self.physician.IsRead)
        self.settle()
        self.assertIsNone(self.publish())
        self.assertEqual(self.speak('_alt_v', IsAltDown=True), 'No empleas a un Médico personal. Peligro.')

    def test_native_mark_read_is_also_announced(self):
        # Si el botón nativo del panel recibe Alt+R, el observador lo anuncia.
        self.open_panel()
        self.publish()
        self.settle()
        self.handler.MarkAllItemsAsRead
        self.settle()
        self.assertEqual(self.publish().speech, 'Todo leído.')

    def test_last_tip_leaving_the_model_is_rescued(self):
        self.open_panel()
        self.publish()
        for _ in range(4):
            self.speak('_down')
        # Si el juego retira la pista del modelo, la marca no tiene widget: el vigilante vuelve al final.
        self.alliance.__class__ = type('Gone', (Action,), {'Dismiss': property(
            lambda a: self.handler.GetGuiActionItems.pop())})
        self.press('_delete')
        self.assertIsNone(self.publish())
        watchdog = self.named('aac_sg_watchdog')[0]
        for _ in range(5):
            self.step(*watchdog)
        self.settle()
        self.assertEqual(self.publish().speech, 'Descartada. Puedes casar a familiares, 2, plegado. Nueva.')

    def test_new_tip_and_alert_are_announced_only_in_calm_campaign(self):
        self.e.values.update(aac_campaign_focus='campaign', aac_generation='g', aac_revision='r')
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_sg_nready'], 'yes')
        tips = self.named('aac_sg_tips_notifier', self.panel)[0][0]
        alerts = self.named('aac_sg_alerts_notifier', self.topbar)[0][0]
        # Al cargar, los contadores suben desde cero: los primeros 4 s solo fijan la base.
        self.handler.GetGuiActionItems.append(Simple(Action(self.log, 'Al cargar')))
        self.alert_items.append(Alert(self.alerts, 'Al cargar'))
        for _ in range(9):
            self.step(tips)
            self.step(alerts)
        self.assertEqual(self.e.values.get(sp.NOTIFY, ''), '')
        self.handler.GetGuiActionItems.append(Simple(Action(self.log, 'Nueva')))
        self.step(tips)
        item = self.decode(self.e.values[sp.NOTIFY])
        self.assertEqual((item.notice, item.speech), ('newtip', 'Nueva pista.'))
        # Con el buzón ocupado, la alerta espera.
        self.alert_items.append(Alert(self.alerts, 'Otra'))
        self.step(alerts)
        self.assertEqual(self.decode(self.e.values[sp.NOTIFY]).notice, 'newtip')
        self.e.values[sp.NOTIFY] = ''
        self.step(alerts)
        self.assertEqual(self.decode(self.e.values[sp.NOTIFY]).speech, 'Nueva alerta.')
        self.e.values[sp.NOTIFY] = ''
        # 0.7.10: una oferta diplomática nueva.
        offers = self.named('aac_sg_diplo_notifier', self.topbar)[0][0]
        for _ in range(9):
            self.step(offers)
        self.assertEqual(self.e.values[sp.NOTIFY], '')
        self.offers.append(Offer(self.log, 'Petición de ayuda', 'Cacique Tanhoiarn'))
        self.step(offers)
        item = self.decode(self.e.values[sp.NOTIFY])
        self.assertEqual((item.notice, item.speech), ('newdiplo', 'Nuevo aviso diplomático.'))
        self.e.values[sp.NOTIFY] = ''
        # Fuera de Campaña espera y se anuncia tras volver (un pulso de calma).
        self.e.values['aac_campaign_focus'] = 'character'
        self.handler.GetGuiActionItems.append(Simple(Action(self.log, 'Otra más')))
        self.step(tips)
        self.assertEqual(self.e.values[sp.NOTIFY], '')
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.step(tips)
        self.assertEqual(self.e.values[sp.NOTIFY], '')
        self.step(tips)
        self.assertEqual(self.decode(self.e.values[sp.NOTIFY]).notice, 'newtip')
        self.e.values[sp.NOTIFY] = ''
        # Con el panel abierto la lista ya la muestra: no hay aviso.
        self.e.values['aac_campaign_focus'] = 'suggestions'
        self.handler.GetGuiActionItems.append(Simple(Action(self.log, 'Y otra')))
        self.step(tips)
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.step(tips)
        self.step(tips)
        self.assertEqual(self.e.values[sp.NOTIFY], '')

    def test_native_window_takes_keys_and_return_keeps_the_tip(self):
        # Run 2b0c6604: «Negociar alianza» abierta encima; el Intro siguiente iba a su botón primario.
        self.open_panel()
        self.publish()
        self.speak('_down')
        self.e.environment['IsInteractionConfirmationWindowOpen'] = True
        self.step(*self.named('aac_sg_native')[0])
        self.assertEqual(self.publish().speech,
                         'Ventana del juego sin lectura todavía. El panel queda en espera; Escape la cierra.')
        self.hud_pulse()
        self.hud_pulse()
        # Run 8fbe4763: «Campaña» tapaba el aviso; el foco queda en «native», sin anunciar.
        self.assertEqual(self.e.values['aac_campaign_focus'], 'native')
        self.assertFalse([b for b, c in self.live() if b.kind == 'button'])
        # Al cerrarla, el panel recupera el foco y relee la pista en la que estaba.
        self.e.environment['IsInteractionConfirmationWindowOpen'] = False
        self.hud_pulse()
        self.settle()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        self.assertEqual(self.publish().speech, 'Puedes acantonar un regimiento.')
        # Cerrar y volver a abrir con Tab sí empieza por la primera.
        self.handler.IsListVisible = False
        self.hud_pulse()
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.open_panel()
        self.assertEqual(self.publish().speech, 'Pistas, 2 sin leer. No empleas a un Médico personal. Peligro. Nueva.')

    def test_right_window_blocks_and_closing_everything_returns_to_campaign(self):
        # Run 8fbe4763: «Nombrar médico personal» con la Corte (ventana derecha) no se detectó.
        self.open_panel()
        self.publish()
        self.e.environment['IsRightWindowOpen'] = True
        self.step(*self.named('aac_sg_native')[0])
        self.assertTrue(self.publish().speech.startswith('Ventana del juego sin lectura'))
        self.hud_pulse()
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'native')
        # Escape cierra la ventana y después el panel: vuelve a Campaña.
        self.handler.IsListVisible = False
        self.e.environment['IsRightWindowOpen'] = False
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'native')
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.assertEqual(self.e.values['aac_stack'], 'campaign')

    def test_native_return_waits_while_another_sheet_is_open(self):
        # 0.7.14: el retorno de «native» lee la apertura del último pulso de cada hoja (open_now), no la recalcula.
        self.e.values.update(aac_campaign_focus='native', aac_cs_open_now='yes')
        self.hud_pulse()
        self.hud_pulse()
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'native')
        self.e.values['aac_cs_open_now'] = ''
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'native')
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')

    def test_close_returns_to_campaign(self):
        self.open_panel()
        self.handler.IsListVisible = False
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.assertEqual(self.e.values['aac_stack'], 'campaign')

    def test_panel_over_realm_sheet_and_character_sheet_over_panel(self):
        import character_sheet as cs
        import realm_sheet as rs
        f1 = parse(cs.hud_widgets(SESSION)).children[0]
        f2 = parse(rs.hud_widgets(SESSION)).children[0]
        # F2 abierta con su foco: Tab abre el panel encima y toma el foco desde «realm».
        self.my_realm = True
        self.e.values['aac_campaign_focus'] = 'realm'
        self.hud_pulse()
        self.step(f2)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.open_panel()
        self.assertEqual(self.e.values['aac_sg_top'], 'yes')
        # 0.3.6: el panel lee la apertura de F2 de su último pulso; F2 late con el panel encima.
        self.step(f2)
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        self.step(f2)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        # Intro sobre una pista abre F1: F1 es lo último abierto y toma el foco desde el panel.
        self.e.values['aac_cs_open'] = 'yes'
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_sg_top'], '')
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        self.step(f1)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.step(f2)
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        # Al cerrar F1, el panel (aún abierto) recupera el foco sin pasar por Campaña.
        self.e.values['aac_cs_open'] = ''
        self.step(f1)
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        # Al cerrar el panel, F2 (aún abierta) lo recupera directamente.
        self.handler.IsListVisible = False
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        self.step(f2)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')
        self.hud_pulse()
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'realm')

    def test_a_dialog_over_a_sheet_opened_from_the_panel_does_not_put_the_panel_back_on_top(self):
        """0.7.2 (run 18e48e80): creencias personales desde una alerta, confirmación del juego encima y aceptarla."""
        import campaign_sheets
        dialog = campaign_sheets.spec('game_dialog').raw
        self.open_panel()
        self.assertEqual(self.e.values['aac_sg_top'], 'yes')
        self.e.values['aac_pb_open'] = 'yes'
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_sg_top'], '')
        self.assertIn("'aac_gd_open'", dialog)
        self.e.values['aac_gd_open'] = 'yes'
        self.hud_pulse()
        self.e.values['aac_gd_open'] = ''
        self.hud_pulse()
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_sg_top'], '')
        # Al cerrar las creencias (que sí taparon al panel), el panel vuelve encima.
        self.e.values['aac_pb_open'] = ''
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_sg_top'], 'yes')

    def test_battle_summary_opened_from_diplomacy_takes_the_focus_from_the_panel(self):
        """0.7.11 (sesión 20bae2bb): Intro sobre «¡Victoria!» abrió el resumen y las flechas siguieron leyendo el panel."""
        import battle_summary_sheet as bs
        summary = parse(bs.SHEET.hud_widgets(SESSION)).children[0]
        self.open_panel()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')
        self.e.values['aac_bs_open'] = 'yes'
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_sg_top'], '')
        self.step(summary)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'battle_summary')
        # Escape (Ocultar) cierra el resumen: el panel, que sigue abierto, vuelve encima y recupera el foco.
        self.e.values['aac_bs_open'] = ''
        self.step(summary)
        self.hud_pulse()
        self.assertEqual(self.e.values['aac_sg_top'], 'yes')
        self.assertEqual(self.e.values['aac_campaign_focus'], 'suggestions')

    def test_decoder_contract_and_emitter(self):
        self.assertEqual(PARENTS['suggestions'], ['campaign'])
        self.assertIn(('suggestions', sp.OUTBOX), OUTBOXES)
        self.assertIn(('notify', sp.NOTIFY), OUTBOXES)
        self.assertIn(sp.NOTIFY, campaign_emitter())
        cleared = frontend((GAME/'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig'))
        for name in ('aac_sg_cursor', 'aac_sg_open', 'aac_sg_top', sp.NOTIFY):
            self.assertIn(name, cleared)
        base = f'{SESSION}|g|r|open|0|tips|scalar|-1|0|AAC_CATEGORY|Pistas|AAC_TAB||AAC_TEXT|Hola'
        decoder = Decoder(SESSION, {}, suggestions=CATEGORIES)
        decoder.feed(f'Running console command: help help AACA1|{base.replace("tips", "otra")}|AAC_END| x'.encode())
        self.assertTrue(decoder.errors[0].startswith('AACA1: Categoría AACA1'))
        decoder = Decoder(SESSION, {})
        decoder.feed(f'Running console command: help help AACA1|{base}|AAC_END| x'.encode())
        self.assertEqual(decoder.errors, ['AACA1: AACA1 fuera del contrato instalado.'])

    def test_adapts_real_hud_and_checks_templates(self):
        templates = (GAME/'game/gui/hud_notification_templates.gui').read_text(encoding='utf-8-sig')
        sp.verify_templates(templates)
        with self.assertRaises(ValueError):
            sp.verify_templates(templates.replace('[ImportantActionItem.Dismiss]', '[NOP]'))
        source = (GAME/'game/gui/hud.gui').read_text(encoding='utf-8-sig')
        adapted = sp.adapt_hud(source, SESSION)
        tree = parse(adapted)
        panel = next(b for b in tree.children if b.kind == 'notifications_suggestions')
        self.assertIn('aac_suggestions', {b.get('name') for b in panel.descendants()})
        topbar = next(b for b in tree.children if b.get('name') == 'ingame_topbar')
        self.assertIn('aac_sg_alerts', {b.get('name') for b in topbar.descendants()})
        self.assertIn('aac_sg_diplomacy', {b.get('name') for b in topbar.descendants()})
        with self.assertRaises(ValueError):
            sp.verify_templates(templates.replace('[DiplomaticItem.OnClick]', '[NOP]'))
        self.assertEqual(adapted.count("enabled = \"[Not(GetVariableSystem.HasValue('aac_campaign_focus', 'suggestions'))]\""), 2)
        meta = next(b for b in tree.children if b.get('name') == 'meta_info')
        self.assertIn('aac_sg_order', {b.get('name') for b in meta.descendants()})


if __name__ == '__main__':
    unittest.main()
