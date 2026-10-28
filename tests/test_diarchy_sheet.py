"""0.6.16: reparto de poder / diarquía (diarchy_window, AACDC1)."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import diarchy_sheet as dc  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_courtier_item import courtier  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
BREAKDOWN = 'Breakdown'
NOBODY = Obj(IsValid=False)


def mandate(name, description):
    return Obj(GetName=name, GetDescription=description)


def breakdown(*items):
    return Obj(GetSubValues=[Obj(GetName=name, ShouldShowValue=True, GetValue=value, GetSubValues=[]) for name, value in items])


class Window(Obj):
    """DiarchyWindow: los métodos de la GUI sin argumentos son propiedades que anotan la acción."""

    def __init__(self, world, **values):
        super().__init__(world=world, **values)

    def log(self, what):
        self.world.log.append(what)

    @property
    def ToggleAvailableDiarchs(self):
        self.log('toggle')
        self.IsAvailableDiarchsShown = not self.IsAvailableDiarchsShown

    @property
    def SetYourDiarchyTab(self):
        self.log('tab_yours')
        self.IsYourDiarchyShown, self.IsLiegeDiarchyShown = True, False

    @property
    def SetLiegeDiarchyTab(self):
        self.log('tab_liege')
        self.IsYourDiarchyShown, self.IsLiegeDiarchyShown = False, True

    @property
    def Close(self):
        self.log('close')


class World:
    def __init__(self):
        self.log, self.interactions, self.opened = [], [], []
        who = self
        valid = {'swing_scales_currency_interaction', 'diarch_entrench_regency_interaction', 'END'}

        def person(name, ident, **values):
            base = dict(GetAge=20, GetRelationToString=lambda other: 'Tu hijo', GetDiarchLoyaltyLabel='desinteresado', IsDiarchAble=True,
                        GetSkill=lambda key: {'diplomacy': 8, 'martial': 6, 'stewardship': 10, 'intrigue': 3, 'learning': 8, 'prowess': 5}[key],
                        IsLocalPlayer=False, GetShortUIName=name, GetDiarchTitle='regente',
                        IsPlayerInteractionShown=lambda key: key in valid, IsPlayerInteractionValid=lambda key: key in valid,
                        GetPlayerInteractionTooltip=lambda key: f'Tooltip de {key}',
                        GetPlayerInteractionValidBlockers=lambda key: f'Bloqueo de {key}',
                        GetPlayerInteractionName=lambda key: 'Afianzar la regencia',
                        OpenPlayerInteraction=lambda key: who.interactions.append(key))
            return courtier(name, ident, **{**base, **values})

        self.person = person
        self.heir = person('Tadg', 20, IsMyPowerfulVassal=False)
        self.owner = person('Muiredach', 21, IsLocalPlayer=True, GetDiarchyTypeName='regencia', GetDiarchyTypeNameNoTooltip='regencia',
                            Custom=lambda key: 'la')
        self.owner.GetDiarchy = Obj(IsValid=True)
        self.player = Obj(MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), IsIndependentRuler=True, GetPlayerHeir=self.heir)
        levels = [Obj(GetValue=value, IsVisible=visible) for value, visible in ((0, False), (10, True), (30, True), (60, True), (80, True))]
        self.levels = levels
        self.successors = [Obj(GetCharacter=person('Cormac', 22), GetScore=26), Obj(GetCharacter=person('Donnchad', 23), GetScore=12)]
        self.candidates = [Obj(GetCharacter=person('Ailean', 24), GetText=lambda key: {'aptitude_label': 'Alta', 'loyalty_label': 'egoísta'}[key],
                               GetFixedPoint=lambda key: 31)]
        self.view = Window(
            self, IsVisible=True, IsAvailableDiarchsShown=False, IsYourDiarchyShown=True, IsLiegeDiarchyShown=False,
            GetDiarchyOwner=self.owner, GetDisplayedDiarch=self.heir, GetCharacter=self.player,
            GetAvailableMandates=[mandate('Equilibrar', 'Mantiene la balanza'), mandate('Enriquecer', 'Más oro')],
            IsMandateActive=lambda m: m.GetName == 'Equilibrar', CanChangeMandate=True,
            GetAlternativePowerLevels=Obj(GetItems=levels),
            GetLevelForSwing=lambda value: {10: 1, 30: 2, 60: 3, 80: 4}.get(number(value), 0),
            IsCurrentPowerLevel=lambda value: number(value) == 30, GetPowerLevelTooltip=lambda index: f'Efectos del nivel {index}',
            GetSwingChangeDescription='La balanza se mueve +2 al mes', GetDiarchLabel='Presumible regente de Desmond',
            GetDisplayedSuccessionScore=48, GetDiarchAptitudeText=lambda c: 'Media',
            GetDiarchAptitudeTooltip=lambda c: breakdown(('Aprendizaje', '+2'), ('Edad', '-1')),
            GetDiarchyLoyaltyTooltip=lambda c: breakdown(('Familia', '+5')),
            GetDiarchySuccessionTooltip=lambda c: breakdown(('Primogenitura', '+10')),
            GetModifierDescription=lambda c: 'pérdida de estrés: +10%', HasSuccession=True, HasActiveScalesOfPower=False,
            GetDiarchySuccession=self.successors, GetEndInteractionName='END', CanDesignateDiarch=True,
            IsDesignateDiarchOnCooldown=False, GetNextDesignationText='el 1 de enero', DesignateDiarch=lambda c: self.log.append(('designate', c.GetID)),
            GetAvailableDiarchs=Obj(IsBuildingList=False, GetList=self.candidates), SetMandate=lambda m: self.log.append(('mandate', m.GetName)))


class DiarchyTests(unittest.TestCase):
    CONTEXTS = {'DiarchyWindow.GetAvailableMandates': 'Mandate', 'DiarchyWindow.GetAlternativePowerLevels.GetItems': 'ComplexBarItem',
                'DiarchyWindow.GetDiarchySuccession': 'DiarchySuccessor', 'DiarchyWindow.GetAvailableDiarchs.GetList': 'CharacterListItem',
                'ValueBreakdown.GetSubValues': 'ValueBreakdown'}
    DATACONTEXTS = {'DiarchyWindow.GetDisplayedDiarch': 'Character', 'DiarchyWindow.GetDiarchyOwner': 'Character',
                    'DiarchySuccessor.GetCharacter': 'Character', 'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.w = World()
        w = self.w
        for key in ('score', 'aptitude', 'loyalty'):
            self.CONTEXTS[f'{dc.SOURCES[key]}.GetSubValues'] = 'ValueBreakdown'
        env = environment((), w.opened, DiarchyWindow=w.view, StringIsEmpty=lambda text: text == '', ObjectsEqual=lambda a, b: a is b,
                          NotEqualTo_int32=lambda a, b: number(a) != number(b), GetPlayer=w.player,
                          Localize=lambda key: {'DIARCHY_WINDOW_SCALES_OF_POWER_HELP': 'Inclínala a tu favor mediante interacción o, como diarca, cumple tu mandato'}.get(key, key))
        self.h = harness(self, dc, self.CONTEXTS, self.DATACONTEXTS, **env)
        self.h.e.values['aac_dy_open'] = 'yes'
        self.h.e.environment['GetVariableSystem'].Toggle = (
            lambda key: self.h.e.values.pop(key) if key in self.h.e.values else self.h.e.values.__setitem__(key, 'true'))

    def read(self, count):
        return [self.h.speak('_down') for _ in range(count)]

    def go_to(self, expected):
        """Baja hasta la fila que empieza por «expected» (con un máximo de pasos)."""
        for _ in range(30):
            said = self.h.speak('_down')
            if said and said.startswith(expected):
                return said
        self.fail(f'No se llegó a {expected}')

    def test_opening_reads_the_status_mandates_scales_and_the_diarch(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'diarchy')
        self.assertEqual(h.speak(), 'Reparto de poder. Compartiendo poder en la regencia.')
        self.assertEqual(self.read(4), ['Mandatos.', 'Equilibrar, activo. Intro: elegir este mandato.',
                                        'Enriquecer. Intro: elegir este mandato.', 'Balanza de poder.'])
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Balanza de poder. La balanza se mueve +2 al mes')
        self.assertEqual(self.read(5), ['Nivel 1.', 'Nivel 2, nivel actual.', 'Nivel 3.', 'Nivel 4.',
                                        'Inclínala a tu favor mediante interacción o, como diarca, cumple tu mandato.'])
        h.speak('_up')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efectos del nivel 4')
        h.speak('_down')
        self.assertEqual(self.read(2), ['Mover la balanza. Intro: abrir.', 'Nombrar regente. Intro: ver candidatos.'])
        text = self.go_to('Presumible regente de Desmond: Tadg, 20 años, Tu hijo, opinión +5. ')
        self.assertNotIn('heredero jugable', text)
        self.assertNotIn('Destreza', text)
        self.assertIn('game_concept_diplomacy 8, game_concept_martial 6', text)
        self.assertEqual(self.read(3), ['Puntuación de sucesión: 48. Intro: desplegar el desglose.',
                                        'Aptitud general: Media. Intro: desplegar el desglose.',
                                        'Lealtad: desinteresado. Intro: desplegar el desglose.'])
        self.assertEqual(h.speak('_down'), 'Señor consigue pérdida de estrés: +10%.')

    def test_the_tabs_switch_with_enter_when_the_player_is_not_independent(self):
        self.w.player.IsIndependentRuler = False
        h = self.h
        h.claim()
        h.speak()
        self.assertEqual(h.speak('_down'), 'Tu diarquía, pestaña abierta.')
        self.assertEqual(h.speak('_down'), 'Reparto de poder del señor. Intro: abrir.')
        h.press('confirm')
        self.assertEqual(self.w.log, ['tab_liege'])
        self.assertTrue(self.w.view.IsLiegeDiarchyShown)

    def test_enter_on_a_mandate_chooses_it_only_when_the_game_allows(self):
        h = self.h
        h.claim()
        h.speak()
        self.read(2)
        h.press('confirm')
        self.assertEqual(self.w.log, [('mandate', 'Equilibrar')])
        self.assertEqual(h.announce(), 'Mandato: Equilibrar.')
        self.w.view.CanChangeMandate = False
        h.speak('_alt_v', IsAltDown=True)
        h.press('confirm')
        self.assertEqual(self.w.log, [('mandate', 'Equilibrar')])
        self.assertEqual(h.announce(), 'No se puede cambiar el mandato ahora.')

    def test_swing_the_scales_and_the_regency_interactions_open_the_game_windows(self):
        h = self.h
        self.w.heir.IsLocalPlayer = True
        h.claim()
        h.speak()
        self.go_to('Mover la balanza')
        h.press('confirm')
        self.assertEqual(self.w.interactions, ['swing_scales_currency_interaction'])
        self.go_to('Fin de regencia')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tooltip de END')
        h.press('confirm')
        self.assertEqual(self.w.interactions[-1], 'END')
        self.assertEqual(self.go_to('Afianzar la regencia'), 'Afianzar la regencia. Intro: abrir.')
        h.press('confirm')
        self.assertEqual(self.w.interactions[-1], 'diarch_entrench_regency_interaction')

    def test_the_diarch_opens_the_character_sheet_and_closes_the_window(self):
        h = self.h
        h.claim()
        h.speak()
        self.go_to('Presumible regente')
        h.press('confirm')
        self.assertEqual(self.w.opened, [20])
        self.assertIn('close', self.w.log)

    def test_breakdowns_unfold_with_enter_and_are_walked(self):
        h = self.h
        h.claim()
        h.speak()
        self.go_to('Puntuación de sucesión')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Desglose desplegado.')
        self.assertEqual(h.speak('_down'), 'Primogenitura: +10.')
        self.assertEqual(h.speak('_down'), 'Aptitud general: Media. Intro: desplegar el desglose.')

    def test_succession_lists_the_successors_with_score_and_loyalty(self):
        h = self.h
        h.claim()
        h.speak()
        self.assertEqual(h.speak('zoom_in'), 'Sucesión de regencia.')
        self.assertEqual(h.speak('_down'), 'Cormac, 20 años, Tu hijo, opinión +5. Puntuación de sucesión: 26. Lealtad: desinteresado.')
        self.assertIn('Cortesano tuyo', h.speak('_shift_v', IsShiftDown=True))
        h.press('confirm')
        self.assertEqual(self.w.opened, [22])
        self.assertIn('close', self.w.log)

    def test_a_regency_without_succession_says_so(self):
        self.w.view.HasSuccession = False
        self.w.view.HasActiveScalesOfPower = True
        h = self.h
        h.claim()
        h.speak()
        self.assertEqual(h.speak('zoom_in'), 'Sucesión de regencia.')
        self.assertEqual(h.speak('_down'), 'regencia no usa la sucesión de diarca.')

    def test_without_a_diarchy_the_status_and_the_end_button_follow_the_window(self):
        self.w.owner.GetDiarchy = Obj(IsValid=False)
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Reparto de poder. No compartiendo poder.')
        text = '\n'.join(h.speak('_down') or '' for _ in range(20))
        self.assertNotIn('Fin de', text)
        self.assertIn('Señor consigue pérdida de estrés: +10%', text)
        self.assertIn('Sin reparto de poder', h.speak('_shift_v', IsShiftDown=True))

    def test_choosing_another_regent_lists_candidates_and_ctrl_enter_names_one(self):
        h = self.h
        h.claim()
        h.speak()
        self.go_to('Nombrar regente')
        h.press('confirm')
        self.assertEqual(self.w.log, ['toggle'])
        self.assertEqual(h.speak(), 'Candidatos a regente. Volver al reparto de poder. Intro.')
        self.assertEqual(h.speak('_down'), 'Candidatos a regente: 1.')
        said = h.speak('_down')
        self.assertTrue(said.startswith('Ailean, 20 años'), said)
        self.assertIn('aptitud Alta, lealtad egoísta, puntuación de sucesión 31. Ctrl+Intro: nombrar', said)
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.w.log[-1], ('designate', 24))
        h.press('confirm')
        self.assertEqual(self.w.opened, [24])
        # Volver: el mismo botón de la ventana; la hoja regresa al reparto de poder.
        h.speak('_up')
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.w.log.count('toggle'), 2)
        self.assertEqual(h.speak(), 'Diarquía. Reparto de poder. Compartiendo poder en la regencia.')

    def test_naming_a_regent_on_cooldown_says_why(self):
        self.w.view.IsDesignateDiarchOnCooldown = True
        h = self.h
        h.claim()
        h.speak()
        said = self.go_to('Nombrar regente')
        self.assertEqual(said, 'Nombrar regente. No se puede nombrar a uno nuevo hasta que el 1 de enero.')
        h.press('confirm')
        self.assertEqual(self.w.log, [])
        self.assertEqual(h.announce(), 'el 1 de enero.')

    def test_uses_only_gui_functions(self):
        """Las funciones de DiarchyWindow, Mandate… figuran en window_diarchy.gui o en su localización."""
        text = dc.SHEET.window_widgets('x')
        pattern = r'\b((?:DiarchyWindow|DiarchySuccessor|Mandate|ComplexBarItem)\.\w+)'
        gui = (GUI / 'window_diarchy.gui').read_text(encoding='utf-8-sig')
        loc = ''.join(p.read_text(encoding='utf-8-sig') for p in (GAME / 'game/localization/spanish').rglob('*.yml'))
        self.assertEqual(sorted(set(re.findall(pattern, text)) - set(re.findall(pattern, gui + loc))), [])
        for name in ('GetDiarchLoyaltyLabel', 'IsDiarchAble', 'GetDiarchyTypeNameNoTooltip', 'GetPlayerInteractionValidBlockers',
                     'GetPlayerInteractionName', 'GetDiarchTitle', 'GetDiarchy'):
            self.assertIn(name, gui + loc)

    def test_adapts_the_real_window_and_cedes_the_native_end_button(self):
        source = (GAME / dc.SOURCE).read_text(encoding='utf-8-sig')
        adapted = dc.adapt_window(source, 'sesion')
        self.assertIn('aac_diarchy_sheet', adapted)
        self.assertIn('aac_dy_beat', adapted)
        # El «Fin de …» nativo hereda Intro (button_primary): la hoja lo cede.
        self.assertEqual(dc.SHEET.audit(source, GUI, BINDINGS), [])
        output = dc.SHEET.announce_native(adapted, GUI, BINDINGS)
        self.assertIn('Character.OpenPlayerInteraction( DiarchyWindow.GetEndInteractionName )', output)
        with self.assertRaises(ValueError):
            dc.adapt_window(source.replace('[DiarchyWindow.Close]', '[NOP]'), 'sesion')

    def test_registry_and_contract(self):
        spec = campaign_sheets.spec('diarchy')
        self.assertEqual((spec.protocol, spec.prefix, spec.layer), ('AACDC1', 'aac_dy_', 'dialog'))
        self.assertEqual(dc.contract()['categories'], {'diarchy': 'fixed', 'succession': 'fixed', 'candidates': 'fixed'})


if __name__ == '__main__':
    unittest.main()
