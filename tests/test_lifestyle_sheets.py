"""0.4.3: estilo de vida (AACLS1), enfoque de educación (AACEF1) y su apertura desde F1 (Ctrl+Mayús+L)."""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import character_sheet as cs  # noqa: E402
import education_focus_sheet as ef  # noqa: E402
from gui_source import parse  # noqa: E402
import lifestyle_sheet as ls  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import BINDINGS, GUI, SESSION, candidate, environment, harness  # noqa: E402

L = ls.L


class LifestyleTests(unittest.TestCase):
    CONTEXTS = {f'{L}.GetLifestyles': 'Lifestyle', f'{L}.GetFocuses': 'FocusType', f'{L}.GetPerkTrees': 'PerkGuiTree',
                'PerkGuiTree.GetItems': 'PerkLineItem'}
    DATACONTEXTS = {'PerkLineItem.GetItem': 'Perk'}

    def setUp(self):
        self.log = log = []
        test = self
        self.opened = None
        self.owned = {'thoughtful'}
        self.refundable = True

        def lifestyle(key, name, points=0, used=0, highlighted=False):
            item = Obj(GetKey=key, GetNameNoTooltip=name, GetDescription=f'Descripción de {name}',
                       IsHighlightedForCharacter=lambda character: highlighted,
                       GetHighlightDescription='Encaja con tus habilidades', GetPerksInLifestyle=27, GetXpPerLevel=1000,
                       points=points, used=used)
            item.IsValid = True
            return item
        self.lifestyles = [lifestyle('diplomacy_lifestyle', 'Diplomacia', points=1, used=1, highlighted=True),
                           lifestyle('martial_lifestyle', 'Marcial')]

        def focus(key, name, selectable=True):
            return Obj(GetKey=key, GetNameNoTooltip=name, GetDescription=lambda ident: f'{name}: descripción',
                       GetEffectDescription='+1 Diplomacia', GetLifestyle=self.lifestyles[0],
                       GetGainAmount=lambda character: 1.2, selectable=selectable)
        self.focuses = [focus('diplomacy_foreign_affairs_focus', 'Asuntos exteriores'),
                        focus('diplomacy_majesty_focus', 'Majestad', selectable=False)]

        def perk(key, name, trait=None):
            return Obj(key=key, GetNameNoTooltip=lambda character: name, HasUnlockTrait=trait is not None,
                       GetUnlockTrait=Obj(GetNameNoTooltipWithDefault=lambda character: trait or ''),
                       GetEffectDescription=lambda character: f'Efecto de {name}')
        self.perks = [perk('thoughtful', 'Reflexivo'), perk('ducal_conquest', 'Conquista ducal'),
                      perk('diplomat', 'Diplomático', trait='Diplomático')]
        trees = [Obj(GetName='Asuntos exteriores', IsCompleted=False,
                     GetItems=[Obj(GetItem=p) for p in self.perks])]
        self.me = candidate('Harold', 1, IsLocalPlayer=True, IsPlayer=True, GetShortUINameNoTooltip='Harold',
                            GetTotalPerkPoints=1, GetFocus=self.focuses[0], GetLifestyle=self.lifestyles[0],
                            GetPerkPoints=lambda lifestyle: lifestyle.points,
                            GetPerkPointsUsed=lambda lifestyle: lifestyle.used,
                            GetLifestyleXp=lambda lifestyle, rounded: '(CFixedPoint)450',
                            HasPerk=lambda perk: perk.key in test.owned)
        self.me.GetFocus.IsValid = True
        self.me.GetLifestyle.IsValid = True

        class Window(Obj):
            @property
            def GetSelectedLifestyle(self):
                return test.opened or Obj(IsValid=False, GetKey='', GetNameNoTooltip='')

            @property
            def CanRefundPerks(self):
                return test.refundable

            @property
            def OpenRefundPerks(self):
                log.append(('refund',))

        self.window = Window(
            GetCharacter=self.me, GetLifestyles=self.lifestyles, GetFocuses=self.focuses, GetPerkTrees=trees,
            OpenLifestyle=lambda lifestyle: (log.append(('open', lifestyle.GetKey)), setattr(test, 'opened', lifestyle)),
            CanSelectFocus=lambda focus: focus.selectable,
            CanSelectFocusDesc=lambda focus: 'Es demasiado pronto para volver a cambiar de enfoque.',
            SelectFocus=lambda focus: log.append(('focus', focus.GetKey)),
            CanSelectPerk=lambda perk: perk.key == 'ducal_conquest',
            CanSelectPerkDesc=lambda perk: 'No tienes el don Conquista ducal',
            SelectPerk=lambda perk: log.append(('perk', perk.key)),
            CanRefundPerksDesc='Ya has restablecido tus dones', RefundPerksEffectsDesc='Reiniciar todos los dones',
            GetLifestyleProgressTooltip=lambda lifestyle: 'Tiempo hasta el siguiente don: 3 años')
        self.h = harness(self, ls, self.CONTEXTS, self.DATACONTEXTS, **{L: self.window}, Character=self.me,
                         GetLifestyleTooltipForCharacter=lambda character: 'Estilo de vida: Diplomacia',
                         PdxGuiTriggerAllAnimations=lambda name: log.append(('refresh', name)),
                         **environment((), []))
        self.h.e.values.update(aac_ls_open='yes', aac_campaign_focus='character')

    def test_choose_a_lifestyle_and_read_it(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'lifestyle')
        self.assertEqual(h.speak(), 'Tu estilo de vida. Enfoque actual: Asuntos exteriores. 1 don por desbloquear.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Estilo de vida: Diplomacia')
        self.assertEqual(h.speak('_down'), 'Diplomacia, actual, 1 don por desbloquear. Dones desbloqueados: 1 de 27.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Descripción de Diplomacia. Encaja con tus habilidades')
        self.assertEqual(h.speak('_down'), 'Marcial.')
        # Sin estilo abierto, solo hay la lista: Av Pág se queda.
        self.assertEqual(h.speak('zoom_in'), 'Estilos de vida. Marcial. 2 de 2.')
        h.speak('_up')
        # Run 4c4eb782: Ctrl+Intro sobre un estilo callaba.
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Intro abre este estilo de vida.')
        self.assertEqual(self.log, [])
        h.press('confirm')
        self.assertEqual(self.log, [('open', 'diplomacy_lifestyle'), ('refresh', 'lifestyle_tabs_refresh')])
        self.assertEqual(h.announce(), 'Abierto: Diplomacia.')
        h.settle()
        self.assertEqual(h.speak('zoom_in'), 'Estilo de vida Diplomacia. Descripción de Diplomacia. Encaja con tus habilidades.')
        self.assertEqual(h.speak('_down'), 'Experiencia: 450 de 1000.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tiempo hasta el siguiente don: 3 años')
        self.assertEqual(h.speak('_down'), 'Dones por desbloquear: 1. Desbloqueados: 1 de 27.')
        self.assertEqual(h.speak('_down'), 'REFUND_PERKS: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('refund',))
        self.assertEqual(h.announce(), 'REFUND_PERKS.')

    def open(self):
        self.opened = self.lifestyles[0]
        h = self.h
        h.claim()
        h.publish()
        return h

    def test_focuses_are_chosen_with_ctrl_return(self):
        h = self.open()
        self.assertEqual(h.speak('zoom_in'), 'Estilo de vida Diplomacia. Descripción de Diplomacia. Encaja con tus habilidades.')
        self.assertEqual(h.speak('zoom_in'), 'Enfoques. Asuntos exteriores, actual. 1 de 2.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Asuntos exteriores: descripción. +1 Diplomacia. Experiencia de Diplomacia: 120 % al mes. '
                         'Ctrl+Intro: elegir este enfoque.')
        self.assertEqual(h.speak('_down'), 'Majestad, no disponible.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Majestad: descripción. +1 Diplomacia. Experiencia de Diplomacia: 120 % al mes. '
                         'Es demasiado pronto para volver a cambiar de enfoque.')
        # Decisión del jugador: Intro no elige; Ctrl+Intro elige o dice el motivo.
        h.press('confirm')
        self.assertEqual(h.announce(), 'Es demasiado pronto para volver a cambiar de enfoque.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Es demasiado pronto para volver a cambiar de enfoque.')
        h.speak('_up')
        # Run fbd78cb3: Intro sobre un enfoque callaba; ahora dice cómo se elige.
        h.press('confirm')
        self.assertEqual(h.announce(), 'Ctrl+Intro para elegir este enfoque.')
        self.assertEqual(self.log, [])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('focus', 'diplomacy_foreign_affairs_focus')])
        self.assertEqual(h.announce(), 'Eligiendo enfoque: Asuntos exteriores.')

    def test_perk_trees_are_read_in_line_and_unlocked_with_ctrl_return(self):
        h = self.open()
        for _ in range(2):
            h.speak('zoom_in')
        self.assertEqual(h.speak('zoom_in'), 'Dones. Asuntos exteriores. 1 de 1.')
        self.assertEqual(h.speak('_down'), 'Reflexivo, desbloqueado.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'No tienes el don Conquista ducal.')
        self.assertEqual(h.speak('_down'), 'Conquista ducal, disponible.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efecto de Conquista ducal. Ctrl+Intro: desbloquear.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Ctrl+Intro para desbloquear este don.')
        self.assertEqual(self.log, [])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('perk', 'ducal_conquest')])
        self.assertEqual(h.announce(), 'Desbloqueando: Conquista ducal.')
        self.assertEqual(h.speak('_down'), 'Diplomático, bloqueado. Da el rasgo Diplomático.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efecto de Diplomático. No tienes el don Conquista ducal')

    def test_another_character_is_read_only(self):
        self.me.IsLocalPlayer = False
        h = self.open()
        for _ in range(3):
            h.speak('zoom_in')
        self.assertEqual(h.speak('_down'), 'Reflexivo, desbloqueado.')
        self.assertEqual(h.speak('_down'), 'Conquista ducal.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [])
        self.assertEqual(h.announce(), 'Solo puedes desbloquear tus propios dones.')

    def test_first_creation_run_does_not_move_the_cursor(self):
        """Lección de 0.4.1: el ciclo de cada widget corre una vez al crearse aunque no sea visible."""
        h = self.open()
        cursor = h.e.values['aac_ls_cursor']
        markers = re.compile(r'_(forward|back|next|first|last|firstk|lastk|skip)$')
        for block in parse(ls.SHEET.window_widgets(SESSION)).descendants():
            if block.kind == 'widget' and markers.search(block.get('name') or ''):
                state = next((b for b in block.children if (b.get('name') or '').endswith('_step')), None)
                if state is not None:
                    try:
                        h.execute(state, Lifestyle=self.lifestyles[0], FocusType=self.focuses[0],
                                  PerkGuiTree=Obj(GetItems=[]), Perk=self.perks[0])
                    except (AttributeError, KeyError, NameError, TypeError):
                        pass
        self.assertEqual(h.e.values['aac_ls_cursor'], cursor)


class EducationFocusTests(unittest.TestCase):
    def setUp(self):
        self.log = log = []
        test = self
        self.selected = None
        names = ('Diplomacia', 'Marcial', 'Administración', 'Erudición', 'Intriga')
        self.focuses = [Obj(GetNameNoTooltip=f'Educación en {name}', IsValid=True,
                            GetDescription=lambda ident, name=name: f'Aprende {name}', GetEffectDescription='+2 al aprender')
                        for name in names]
        child = candidate('Edmund', 3, IsLocalPlayer=False)

        class Window(Obj):
            def GetFocus(self, index):
                return test.focuses[int(str(index).removeprefix('(int32)'))]

            def IsSelectedFocus(self, index):
                return test.selected == int(index)

            @property
            def GetSelectedFocusName(self):
                return '' if test.selected is None else test.focuses[test.selected].GetNameNoTooltip

            @property
            def CanChangeFocus(self):
                return test.selected is not None

            @property
            def OnClickChangeFocus(self):
                log.append(('change',))

        self.window = Window(
            GetCharacter=child, GetWindowTitle='Educación de Edmund', IsCharacterFocus=lambda index: index == '1',
            OnClickSetSelectedFocus=lambda index: (log.append(('select', index)), setattr(test, 'selected', int(index))),
            GetSelectedFocusDescription='Edmund aprenderá diplomacia.', GetSelectedFocusEffectDesc='+2 Diplomacia',
            GetFocusDescriptionFromDatabase='Elegida por su tutor.', GetSelectedFocusModifierDesc='',
            GetWarningText='', GetCanChangeFocusDescription='Elige un enfoque')
        self.h = harness(self, ef, {}, {}, **{ef.FW: self.window}, StringIsEmpty=lambda text: text == '',
                         **environment((), []))
        self.h.e.values.update(aac_ef_open='yes', aac_campaign_focus='character')

    def test_select_and_choose_a_focus(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'education_focus')
        self.assertEqual(h.speak(), 'Educación de Edmund.')
        self.assertEqual(h.speak('_down'), 'Educación en Diplomacia.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Aprende Diplomacia. +2 al aprender')
        self.assertEqual(h.speak('_down'), 'Educación en Marcial, actual.')
        for _ in range(3):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'EDUCATION_FOCUS_SELECTED_EMPTY_STATE.')
        self.assertEqual(h.speak('_down'), 'CHOOSE_FOCUS. No disponible: Elige un enfoque.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Elige un enfoque.')
        for _ in range(6):
            h.speak('_up')
        self.assertEqual(h.e.values['aac_ef_cursor'], 'focus_0')
        h.press('confirm')
        self.assertEqual(self.log, [('select', '0')])
        self.assertEqual(h.announce(), 'Seleccionado: Educación en Diplomacia.')
        h.speak('_down')
        self.assertEqual(h.speak('_up'), 'Educación en Diplomacia, seleccionado.')
        for _ in range(4):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Educación en Diplomacia. Edmund aprenderá diplomacia. +2 Diplomacia.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Elegida por su tutor.')
        self.assertEqual(h.speak('_down'), 'CHOOSE_FOCUS: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('change',))
        self.assertEqual(h.announce(), 'Eligiendo enfoque: Educación en Diplomacia.')


class SpeechTests(unittest.TestCase):
    """Run fbd78cb3: lo que la compañera dice de estas hojas."""

    def decode(self, notice, category_label, text):
        from protocol import Decoder
        decoder = Decoder(SESSION, {}, sheets={ef.SHEET.window: campaign_sheets.manifest_entry(ef.SPEC, ef.contract())})
        wire = (f'help help AACEF1|{SESSION}|g|r|{notice}|0|education|scalar|-1|0|AAC_CATEGORY|{category_label}'
                f'|AAC_TAB||AAC_TEXT|{text}|AAC_END| x')
        items = decoder.feed(('Running console command: ' + wire).encode())
        self.assertEqual(decoder.errors, [])
        return items[0].speech

    def test_category_named_like_its_first_item_is_said_once(self):
        self.assertEqual(self.decode('category', 'Elegir enfoque de educación', 'Elegir enfoque de educación'),
                         'Elegir enfoque de educación.')
        self.assertEqual(self.decode('category', 'Educación', 'Elegir enfoque'), 'Educación. Elegir enfoque.')

    def test_game_text_ending_in_a_stop_is_not_doubled(self):
        self.assertEqual(self.decode('', 'x', 'Ganarás guerras.. Gracias a tu educación…'),
                         'Ganarás guerras. Gracias a tu educación….')


class CharacterSheetTests(unittest.TestCase):
    """El elemento de Identidad y Ctrl+Mayús+L abren la ventana con el clic del botón nativo."""

    def test_identity_elements_open_with_the_native_button(self):
        keys = [s.key for s in cs.FIXED[0].segments]
        self.assertEqual(keys[keys.index('memories') + 1:keys.index('memories') + 3], ['focus', 'no_focus'])
        for key in ('focus', 'no_focus'):
            scalar = next(s for s in cs.SHEET.segments if s.key == key)
            self.assertEqual(scalar.action.action, 'CharacterWindow.OnClickFocusButton')
            self.assertEqual(scalar.action.enabled, 'CharacterWindow.CanClickFocusButton')

    def test_ctrl_shift_l_and_not_ctrl_l(self):
        """Decisión del jugador: Ctrl+L es el modo de mapa de leyendas del juego."""
        widgets = cs.SHEET.window_widgets(SESSION)
        self.assertIn('shortcut = _ctrl_shift_l', widgets)
        self.assertNotIn('shortcut = _ctrl_l ', widgets)
        self.assertEqual(BINDINGS['_ctrl_shift_l'], 'ctrl+shift+l')
        game = (GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig')
        bound = [line for line in game.splitlines() if re.search(r'=\s*"ctrl\+shift\+l"', line, re.I)]
        self.assertEqual([line.split('=')[0].strip() for line in bound], ['_ctrl_shift_l'])
        tree = parse(widgets)
        buttons = [b for b in tree.descendants() if any(p.key == 'shortcut' and p.value == '_ctrl_shift_l' for p in b.properties)]
        self.assertEqual([b.get('name') for b in buttons], ['aac_cs_focus_key', 'aac_cs_focus_key_refused'])
        opening = next(p.value for p in buttons[0].properties if p.key == 'onclick')
        self.assertEqual(opening, '[CharacterWindow.OnClickFocusButton]')


class F1BackTests(unittest.TestCase):
    """Run 4c4eb782: Retroceso con el enfoque de educación encima llegaba al botón nativo de F1."""

    def test_f1_back_cedes_while_a_dialog_sheet_has_the_focus(self):
        import neighbors_sheet as nb
        from test_gui_diagnostics import GuiEvaluator, literal
        condition = nb.CEDE_BACK.split(' = ', 1)[1].strip('"')[1:-1]
        e = GuiEvaluator()
        for focus, enabled in (('character', True), ('campaign', True), ('native', True),
                               ('education_focus', False), ('lifestyle', False), ('memories', False)):
            e.values.update(aac_campaign_focus=focus, aac_nb_on='')
            self.assertEqual(eval(literal(condition), {'__builtins__': {}}, e.environment), enabled, focus)
        e.values.update(aac_campaign_focus='character', aac_nb_on='yes')
        self.assertFalse(eval(literal(condition), {'__builtins__': {}}, e.environment))

    def test_f1_escape_cedes_while_a_dialog_sheet_has_the_focus(self):
        """Run f3092a33: con la interacción de una pista encima, Escape cerraba F1 y dejaba la interacción abierta."""
        import neighbors_sheet as nb
        from test_gui_diagnostics import GuiEvaluator, literal
        condition = nb.CEDE.split(' = ', 1)[1].strip('"')[1:-1]
        e = GuiEvaluator()
        for focus, enabled in (('character', True), ('campaign', True), ('native', True), ('suggestions', True),
                               ('interaction', False), ('marriage', False), ('house', False), ('education_focus', False)):
            e.values.update(aac_campaign_focus=focus, aac_nb_on='')
            self.assertEqual(eval(literal(condition), {'__builtins__': {}}, e.environment), enabled, focus)
        e.values.update(aac_campaign_focus='character', aac_nb_on='yes')
        self.assertFalse(eval(literal(condition), {'__builtins__': {}}, e.environment))


class RegistryTests(unittest.TestCase):
    def test_registered_as_dialogs_with_classes_and_gui_mode(self):
        """Lección de 0.4.1: las clases de ventana y el modo de la interfaz se declaran desde el principio."""
        for module in (ls, ef):
            spec = module.SPEC
            self.assertEqual(spec.layer, 'dialog')
            self.assertTrue(spec.gui_mode)
            self.assertEqual(spec.classes, campaign_sheets.DECLARABLE)
            self.assertIn(campaign_sheets.FULL_CLASS, spec.classes)
            for name in module.VARIABLES:
                self.assertIn(name, campaign_sheets.variables())
        dialogs = [s.focus for s in campaign_sheets.layer('dialog')]
        # Las confirmaciones del juego (elegir enfoque, desbloquear un don) se leen encima.
        self.assertLess(dialogs.index('game_dialog'), dialogs.index('lifestyle'))

    def test_full_screen_class_no_longer_blocks_the_lifestyle_sheet(self):
        blocker = campaign_sheets.NATIVE_BLOCKER
        self.assertNotIn('Or(IsFullScreenWindowOpen,', blocker)
        self.assertIn("And(IsFullScreenWindowOpen, Not(", blocker)

    def test_only_the_education_focus_is_a_new_installer_file(self):
        """El estilo de vida ya era salida de eventos (Alt+1…3 de sus enfoques ceden en un evento)."""
        events = set(json.loads((ROOT / 'tools/event_contract.json').read_text(encoding='utf-8'))['outputs'])
        common = (ROOT / 'tools/dev-common.ps1').read_text(encoding='utf-8-sig')
        builder = (ROOT / 'tools/build_mod.py').read_text(encoding='utf-8')
        self.assertIn('gui/window_character_lifestyle.gui', events)
        self.assertIn("$script:EducationFocusFiles = @('gui/window_character_focus.gui')", common)
        self.assertNotIn('gui/window_character_focus.gui', events)
        self.assertIn("'window_character_focus.gui'", builder)
        self.assertNotIn("'window_character_lifestyle.gui'", builder)

    def test_generated_windows_beat(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        for module, root, relative in ((ls, ls.ROOT, 'gui/window_character_lifestyle.gui'),
                                       (ef, ef.ROOT, 'gui/window_character_focus.gui')):
            new_hud, windows = module.build(GAME, hud, SESSION, BINDINGS)
            self.assertIn(f'name = {module.SPEC.prefix}watch', new_hud)
            block = next(b for b in parse(windows[relative]).children if b.get('name') == root)
            self.assertTrue(any(b.get('name') == f'{module.SPEC.prefix}beat' for b in block.descendants()))
        # «Elegir enfoque» (button_primary) cede Intro mientras una hoja tiene el foco.
        tree = parse(windows['gui/window_character_focus.gui'])
        primary = next(b for b in tree.descendants() if any(p.key == 'onclick' and p.value == f'[{ef.CHANGE}]'
                                                            for p in b.properties) and b.kind == 'button_primary')
        self.assertIn('aac_campaign_focus', next(p.value for p in primary.properties if p.key == 'enabled'))


if __name__ == '__main__':
    unittest.main()
