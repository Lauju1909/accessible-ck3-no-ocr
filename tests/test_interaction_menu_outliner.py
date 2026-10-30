"""0.3.8: menú de interacciones (Mayús+Intro), barra lateral (Ctrl+Mayús+Q) y Mayús+Intro sobre personas."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
from generation_cache import generate  # noqa: E402
from gui_source import parse  # noqa: E402
import interaction_menu_sheet as im  # noqa: E402
import main_tab_sheet  # noqa: E402
import outliner_sheet as ol  # noqa: E402
from sheet_engine import Category, Scalar, Sheet, sheet_options  # noqa: E402
from sheet_harness import Obj, SheetHarness, base_environment  # noqa: E402
from test_main_tab_sheets import BINDINGS, GUI, SESSION, Logged, environment, harness  # noqa: E402

M = im.M


def interaction(name: str, log: list, valid=True, accept=True, odds=False, more=False, marriage=False, warning=False,
                puppet=False) -> Logged:
    return Logged(GetName=name, IsValid=valid, IsPotentialAccept=accept, HasPreviewSchemeOdds=odds, GetPreviewSchemeOdds=30,
                  ShouldUseExtraIcon=False, GetExtraIconText='', IsPuppetInteraction=puppet, HasWarningIcon=warning,
                  GetWarningTooltipDesc='Romperás una tregua', GetTooltip=f'Requisitos de {name}', IsMarriageSetting=marriage,
                  IsMore=more, GetCheckboxFrame=2, CheckboxEnabled=True, GetCheckboxTooltip='Puede casarse', log=log,
                  actions={'OnClick': ('click', name), 'OnClickCheckbox': ('checkbox', name)})


class InteractionMenuTests(unittest.TestCase):
    CONTEXTS = {f'{M}.GetCategoryItems': 'InteractionCategoryItem', 'InteractionCategoryItem.GetInteractions': 'InteractionItem',
                f'{M}.GetMoreInteractions': 'InteractionItem', f'{M}.GetAvailablePuppets': 'PuppetInteractionsFilter'}

    def setUp(self):
        self.log = log = []
        self.target = Logged(GetUINameNoTooltip='Godwine', GetID=7, IsLocalPlayer=False, IsPinned=False,
                             GetRelationToStringExtended=lambda other: 'Tu hijo', log=log,
                             actions={'ToggleCharacterPinned': ('pin',)})
        categories = [
            Obj(GetName='Diplomacia', IsVisible=True, GetInteractions=[
                interaction('Concertar matrimonio', log), interaction('1 más…', log, more=True)]),
            Obj(GetName='Oculta', IsVisible=False, GetInteractions=[interaction('Nada', log)]),
            Obj(GetName='Personal', IsVisible=True, GetInteractions=[
                interaction('Influencia (conjura)', log, odds=True), interaction('Asesinato (conjura)', log, valid=False),
                interaction('Pedir alianza', log, accept=False, warning=True),
                interaction('Permitir', log, marriage=True)]),
        ]
        self.window = Obj(GetCharacter=self.target, IsPuppetViewActive=False, GetCurrentPuppetCharacter=None,
                          OutsideDiplomaticRange=False, IsFiltered=False, GetFilterDescription='', GetAvailablePuppets=[],
                          GetCategoryItems=categories, GetMoreInteractions=[interaction('Encontrar cónyuge', log)],
                          AreMoreInteractionsVisisble=False, GetSelectedPuppetType=None,
                          SelectPuppet=lambda kind: log.append(('puppet', kind.GetNameNoTooltip)),
                          GetAvailableActionsForPuppetType=lambda kind: 3)
        self.h = harness(self, im, self.CONTEXTS, {}, **{M: self.window}, **environment((), []),
                         GetSchemeOddsLevelNameFromValue=lambda value: 'Fácil', ObjectsEqual=lambda a, b: a is b)
        self.h.e.values.update(aac_im_open='yes')

    def test_reads_categories_and_opens_interactions(self):
        h = self.h
        h.e.values['aac_campaign_focus'] = 'character'          # Mayús+Intro desde F1
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'interaction_menu')
        self.assertEqual(h.speak(), 'Interacciones: Godwine.')
        self.assertEqual(h.speak('_down'), 'Fijar en la barra lateral.')
        h.press('confirm')
        self.assertEqual(self.log, [('pin',)])
        self.assertEqual(h.announce(), 'Fijado en la barra lateral.')
        self.assertEqual(h.speak('_down'), 'Diplomacia.')
        self.assertEqual(h.speak('_down'), 'Concertar matrimonio.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('click', 'Concertar matrimonio'))
        self.assertIsNone(h.announce())
        self.assertEqual(h.speak('_down'), '1 más….')
        # La categoría oculta se salta.
        self.assertEqual(h.speak('_down'), 'Personal.')
        self.assertEqual(h.speak('_down'), 'Influencia (conjura), dificultad: Fácil.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Requisitos de Influencia (conjura)')
        self.assertEqual(h.speak('_down'), 'Asesinato (conjura), no disponible.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Requisitos de Asesinato (conjura).')
        self.assertEqual(self.log[-1], ('click', 'Concertar matrimonio'))
        self.assertEqual(h.speak('_down'), 'Pedir alianza, no aceptará, con aviso.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Requisitos de Pedir alianza. Romperás una tregua')
        self.assertEqual(h.speak('_down'), 'CHARACTER_INTERACTION_ALLOWED_TO_MARRY, activado.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('checkbox', 'Permitir'))
        self.assertEqual(h.announce(), 'Desactivado: CHARACTER_INTERACTION_ALLOWED_TO_MARRY.')

    def test_more_list_appears_and_takes_the_cursor(self):
        h = self.h
        h.claim()
        h.publish()
        h.settle()
        self.window.__dict__['AreMoreInteractionsVisisble'] = True
        h.settle()
        self.assertEqual(h.publish().speech, 'Encontrar cónyuge.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('click', 'Encontrar cónyuge'))

    def test_puppets_and_puppet_view(self):
        h = self.h
        kind = Obj(GetNameNoTooltip='Vasallo')
        self.window.__dict__.update(GetAvailablePuppets=[Obj(GetPuppetType=kind, GetPuppetTypeTooltip='Tus vasallos')],
                                    GetCurrentPuppetCharacter=Obj(GetShortUINameNoTooltip='Ragnar'), GetSelectedPuppetType=kind)
        h.claim()
        h.publish()
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Vasallo, 3 acciones.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('puppet', 'Vasallo'))
        self.assertEqual(h.announce(), 'Actuar como: Vasallo.')
        h.settle()
        self.window.__dict__['IsPuppetViewActive'] = True
        h.settle()
        self.assertEqual(h.publish().speech, 'Actuar como Ragnar. Intro: volver a tus interacciones.')
        self.assertEqual(h.speak('_down'), 'Fijar en la barra lateral.')
        self.assertEqual(h.speak('_down'), 'Vasallo, 3 acciones, elegido.')

    def test_heartbeat_opens_and_closes(self):
        h = self.h
        beat, watch = parse(main_tab_sheet.beat(im.SHEET)).children[0], parse(main_tab_sheet.watch(im.SHEET)).children[0]
        h.e.values.update(aac_im_open='', aac_im_seen='')
        h.step(beat)
        h.step(watch)
        self.assertEqual(h.e.values['aac_im_open'], 'yes')
        h.step(watch)
        self.assertEqual(h.e.values['aac_im_open'], 'yes')   # 0.4.2 (run 34c20461): un pulso sin latido ya no cierra; el segundo, sí.
        h.step(watch)
        self.assertEqual(h.e.values['aac_im_open'], '')

    def test_reopening_starts_from_the_top(self):
        """Run 12f7e8cf: tras abrir una interacción desde el menú, reabrirlo desde F1 seguía donde se dejó."""
        h = self.h
        watch = parse(main_tab_sheet.watch(im.SHEET, fresh=True)).children[0]
        h.e.values['aac_campaign_focus'] = 'character'
        h.claim()
        h.publish()
        self.assertEqual(h.speak('_down'), 'Fijar en la barra lateral.')
        # Intro sobre una interacción: el menú se cierra y la interacción toma el foco.
        h.e.values.update(aac_campaign_focus='interaction', aac_im_seen='')
        h.step(watch)
        self.assertEqual(h.e.values['aac_im_char'], '7', 'un pulso sin latido no olvida la apertura')
        h.step(watch)
        self.assertEqual(h.e.values['aac_im_char'], '7', 'el segundo cierra la ventana; la identidad se borra después')
        self.assertEqual(h.e.values['aac_im_open'], '')
        h.step(watch)
        self.assertEqual(h.e.values['aac_im_char'], '')
        # De vuelta en F1, Mayús+Intro otra vez.
        h.e.values.update(aac_campaign_focus='character', aac_im_open='yes')
        h.claim()
        self.assertEqual(h.publish().speech, 'Interacciones: Godwine.')

    def test_generated_window_has_beat_and_sheet_in_its_root(self):
        _, windows = im.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        tree = parse(windows['gui/interaction_menu_window.gui'])
        root = next(b for b in tree.children if b.get('name') == im.ROOT)
        names = {b.get('name') for b in root.children}
        self.assertTrue({'aac_im_beat', 'aac_interaction_menu_sheet'} <= names)
        self.assertEqual(im.SHEET.audit((GAME / im.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS), [])


class OutlinerTests(unittest.TestCase):
    CONTEXTS = {'Outliner.GetPinnedCharacters': 'Character', 'Outliner.GetUnitItems': 'UnitItem',
                'Outliner.GetHoldingItems': 'OutlinerHoldingItem', 'Outliner.GetPinnedProvinces': 'OutlinerHoldingItem',
                'Outliner.GetPinnedTitles': 'Title'}
    DATACONTEXTS = {'UnitItem.GetArmy': 'Army'}

    def setUp(self):
        self.log = log = []
        self.opened = []
        self.shown = {'pinned_character', 'unit', 'holding'}
        pinned = Logged(GetUINameNoTooltip='Bjorn', GetID=4, GetAge=30, IsDeadAndValid=False, IsFemale=False, IsAlive=True,
                        GetOpinionOf=lambda other: 12, IsAtWar=True, GetRelationToString=lambda other: 'Aliado',
                        GetRelationToStringExtended=lambda other: 'Tu aliado', HasLandedTitles=True,
                        GetMilitaryStrengthText='2,1 mil', log=log, actions={'ToggleCharacterPinned': ('unpin', 'Bjorn')})
        army = Obj(GetNameNoTooltip='1.º Ejército', GetSoldierCountString='0', IsArmySufferingFromAttrition=False,
                   GetCommander=Obj(IsValid=False, GetUINameNoTooltip=''), GetArmyStatusTooltip='Sin levantar')
        unit = Logged(GetArmy=army, GetStatusDescription='', GetOutlinerWarning='', log=log,
                      actions={'SelectAndPanUnit': ('army', '1.º Ejército')})
        province = Obj(GetNameNoTooltip='Wiltshire', HasSiege=False, HasActiveRaid=False,
                       GetHolding=Obj(IsConstructionInProgress=False, GetIncome=1.37, GetMaxLevySize=200))
        holding = Logged(GetTitle=Obj(GetProvince=province, GetNameNoTooltip='Condado de Wiltshire'), log=log,
                         actions={'OnClick': ('holding', 'Wiltshire')})
        title = Obj(GetNameNoTierNoTooltip='Normandía', HasHolder=True, GetHolder=Obj(GetUINameNoTooltip='Guillermo'), GetID=5)
        counts = {'pinned_character': 1, 'unit': 1, 'holding': 1, 'pinned_titles': 1}
        self.outliner = Obj(IsCategoryShown=lambda c: c in self.shown, GetCategoryItemsCount=lambda c: counts.get(c, 0),
                            GetPinnedCharacters=[pinned], GetUnitItems=[unit], GetHoldingItems=[holding], GetPinnedProvinces=[],
                            GetPinnedTitles=[title], ToggleCategory=lambda c: log.append(('toggle', c)))
        env = environment((), self.opened)
        env['GetPlayer'] = Obj(GetDomicile=Obj(IsValid=False), MakeScope=env['GetPlayer'].MakeScope)
        self.h = harness(self, ol, self.CONTEXTS, self.DATACONTEXTS, Outliner=self.outliner, **env,
                         IsDataModelEmpty=lambda model: not model, IsNomad=lambda who: False,
                         DefaultOnCharacterRightClick=lambda ident: log.append(('menu', ident)),
                         DefaultOnCoatOfArmsClick=lambda ident: log.append(('title', ident)))
        self.h.e.values.update(aac_ol_open='yes', aac_ol_shown='yes')

    def test_groups_rows_and_actions(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'outliner')
        self.assertEqual(h.speak(), 'OUTLINER_PINNED_CHARACTERS (1).')
        self.assertEqual(h.speak('_down'), 'Bjorn, 30 años, opinión +12, en guerra, Aliado, fuerza militar 2,1 mil.')
        h.press('confirm')
        self.assertEqual(self.opened, [4])
        h.press('_shift_return', IsShiftDown=True)
        self.assertEqual(self.log[-1], ('menu', 4))
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('unpin', 'Bjorn'))
        self.assertEqual(h.announce(), 'Quitado de la barra lateral: Bjorn.')
        self.assertEqual(h.speak('zoom_in'), 'OUTLINER_ARMIES. OUTLINER_ARMIES (1).')
        self.assertEqual(h.speak('_down'), '1.º Ejército, soldados: 0, sin comandante.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('army', '1.º Ejército'))
        self.assertEqual(h.announce(), 'Ejército seleccionado. Su ventana aún no se lee.')
        self.assertEqual(h.speak('zoom_in'), 'OUTLINER_HOLDINGS. OUTLINER_HOLDINGS (1).')
        self.assertEqual(h.speak('_down'), 'Wiltshire, impuestos +1,3, levas 200.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Condado de Wiltshire')
        # Sin residencia ni posesiones fijadas: de las posesiones a los títulos fijados (contraídos).
        self.assertEqual(h.speak('zoom_in'), 'OUTLINER_PINNED_TITLES. OUTLINER_PINNED_TITLES (1), contraído.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('toggle', 'pinned_titles'))
        self.shown.add('pinned_titles')
        self.assertEqual(h.speak('_down'), 'Normandía, titular: Guillermo.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('title', 5))

    def test_escape_returns_to_campaign(self):
        h = self.h
        h.claim()
        h.publish()
        h.press('close_window')
        self.assertEqual(h.e.values['aac_ol_open'], '')
        h.hud_pulse()
        h.hud_pulse()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'campaign')

    def test_ctrl_shift_q_focuses_or_shows_the_bar(self):
        h = self.h
        tree = parse(ol.opener())
        focus, show = (next(b for b in tree.children if b.get('name') == n) for n in ('aac_ol_focus', 'aac_ol_show'))
        watcher = next(b for b in tree.children if b.get('name') == 'aac_ol_drawn')
        keys = dict(IsCtrlDown=True, IsShiftDown=True, IsAltDown=False)
        values = h.e.values
        values.update(aac_ol_open='', aac_campaign_focus='campaign')
        self.assertTrue(h.evaluate(focus.get('enabled'), **keys))
        self.assertFalse(h.evaluate(show.get('enabled'), **keys))
        self.assertFalse(h.evaluate(focus.get('enabled'), IsCtrlDown=True, IsShiftDown=False, IsAltDown=False))
        h.execute(focus, 'onclick')
        self.assertEqual(values['aac_ol_open'], 'yes')
        # Oculta con Q: la muestra y espera a que se dibuje.
        views = []
        values.update(aac_ol_open='', aac_ol_shown='')
        self.assertFalse(h.evaluate(focus.get('enabled'), **keys))
        self.assertTrue(h.evaluate(show.get('enabled'), **keys))
        h.execute(show, 'onclick', ToggleGameView=views.append)
        self.assertEqual((values['aac_ol_open'], views), ('wait', ['outliner']))
        h.step(watcher)
        self.assertEqual(values['aac_ol_open'], 'wait')
        values['aac_ol_shown'] = 'yes'
        h.step(watcher)
        self.assertEqual(values['aac_ol_open'], 'yes')
        # Con una ventana derecha no se dibuja: se cierra y Ctrl+Mayús+Q no hace nada.
        h.e.environment['IsRightWindowOpen'] = True
        h.step(watcher)
        self.assertEqual(values['aac_ol_open'], '')
        self.assertFalse(h.evaluate(focus.get('enabled'), **keys) or h.evaluate(show.get('enabled'), **keys))
        # Con otra hoja con el foco tampoco.
        h.e.environment['IsRightWindowOpen'] = False
        values['aac_campaign_focus'] = 'character'
        self.assertFalse(h.evaluate(focus.get('enabled'), **keys))

    def test_generated_window_marks_its_root(self):
        _, windows = ol.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        tree = parse(windows['gui/hud_outliner.gui'])
        root = next(b for b in tree.children if b.get('name') == ol.ROOT)
        states = {s.get('name'): ''.join(p.value for p in s.properties) for s in root.children if s.kind == 'state'}
        self.assertIn("aac_ol_shown', 'yes'", states['_show'])
        self.assertIn("aac_ol_shown', ''", states['_hide'])
        self.assertIn('aac_outliner_sheet', {b.get('name') for b in root.children})
        self.assertEqual(ol.SHEET.audit((GAME / ol.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS), [])


class PersonMenuTests(unittest.TestCase):
    """Mayús+Intro abre el menú de la persona enfocada; en F1, fuera de una persona, el del personaje mostrado."""

    def setUp(self):
        self.log = []
        spec = campaign_sheets.spec('character')
        category = Category('identity', "'Identidad'", (
            Scalar('name', "'Harold'"), Scalar('spouse', "'Cónyuge: Edith'", person='Spouse')))
        self.sheet = Sheet(**sheet_options(spec), root='Shown', root_widget='aac_test_sheet', identity="'harold'",
                           categories=(category,), tabs=(), fixed_count=1, notices=('', 'open', 'category', 'native'),
                           menu='Shown')
        env = {**base_environment(), 'Shown': Obj(GetID=1), 'Spouse': Obj(GetID=2, IsValid=True),
               'DefaultOnCharacterRightClick': lambda ident: self.log.append(('menu', ident)),
               'DefaultOnCharacterClick': lambda ident: self.log.append(('sheet', ident))}
        self.h = SheetHarness(self, self.sheet, SESSION, {}, environment=env)
        self.h.e.values.update(aac_cs_open='yes')

    def test_shift_return_on_person_or_shown_character(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Harold.')
        h.press('_shift_return', IsShiftDown=True)
        self.assertEqual(self.log, [('menu', 1)])
        self.assertEqual(h.speak('_down'), 'Cónyuge: Edith.')
        h.press('_shift_return', IsShiftDown=True)
        self.assertEqual(self.log[-1], ('menu', 2))
        h.press('confirm')
        self.assertEqual(self.log[-1], ('sheet', 2))
        h.speak('_up')
        h.press('_shift_return', IsShiftDown=True)
        self.assertEqual(self.log[-1], ('menu', 1))


class RegistryAndPayloadTests(unittest.TestCase):
    def test_variables_cleanup_and_manifest(self):
        names = campaign_sheets.variables()
        for name in ('aac_im_seen', 'aac_im_jump0', 'aac_ol_shown', 'aac_ol_open', 'aac_cs_person_at'):
            self.assertIn(name, names)
        for module in (im, ol):
            entry = campaign_sheets.manifest_entry(module.SPEC, module.contract())
            self.assertEqual(entry['protocol'], module.SPEC.protocol)

    def test_generated_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            manifest = generate(GAME, output, '00000000-0000-4000-8000-000000000038', False)
            self.assertEqual(manifest['version'], '0.6.22.1-experimental')
            self.assertIn('interaction_menu_sheet', manifest['sheets'])
            self.assertIn('outliner_sheet', manifest['sheets'])
            self.assertFalse((output / 'gui/aac.shortcuts').exists())
            hud = (output / 'gui/hud.gui').read_text(encoding='utf-8-sig')
            for name in ('aac_ol_focus', 'aac_ol_show', 'aac_ol_drawn', 'aac_im_watch'):
                self.assertIn(f'name = {name} ', hud)
            character = parse((output / 'gui/window_character.gui').read_text(encoding='utf-8-sig'))
            menu = next(b for b in character.descendants() if b.get('name') == 'aac_cs_menu')
            self.assertIn("HasValue('aac_campaign_focus', 'event')", menu.get('enabled'))
            inventory = (ROOT / 'tools/dev-common.ps1').read_text(encoding='utf-8-sig')
            self.assertIn("$script:RetiredFiles = @('gui/aac.shortcuts')", inventory)


if __name__ == '__main__':
    unittest.main()
