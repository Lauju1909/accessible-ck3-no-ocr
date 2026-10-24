"""0.5.9: contratos GUI reales, nominación condicionada, niveles y envío propios."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'companion'), str(ROOT/'tests')]
from build_mod import GAME
import campaign_sheets
import title_election_sheet as te
import transfer_vassal_sheet as tv
import vassal_contract_sheet as vc
from gui_source import parse
from sheet_engine import key_bindings
from sheet_harness import Obj, number
from test_main_tab_sheets import environment, harness, person, player, with_toggle
from test_interaction_sheets import interaction_window, listed, candidate, list_filter

GUI = GAME/'game/gui'
BINDINGS = key_bindings((GUI/'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class NativeContractsTests(unittest.TestCase):
    def test_native_windows_generate_and_cede_their_real_send_buttons(self):
        for module in (tv, vc, te):
            with self.subTest(module=module.__name__):
                source = (GAME/module.SOURCE).read_text(encoding='utf-8-sig')
                self.assertEqual(module.SHEET.audit(source, GUI, BINDINGS), [])
                generated = module.SHEET.announce_native(module.adapt_window(source, 'test'), GUI, BINDINGS)
                parse(generated)
                self.assertIn(module.SPEC.protocol, generated)
                self.assertIn(module.SPEC.prefix + 'beat', generated)
        self.assertEqual(tv.SHEET.confirm[0].action, 'TransferVassalWindow.Send')
        self.assertEqual(vc.SHEET.confirm[0].action, 'ModifySubjectContractInteractionWindow.Send')
        self.assertEqual(tv.SHEET.confirm_ready[0], tv.parts.PICKED)

    def test_interactions_take_focus_above_election_and_tooltips_keep_native_sources(self):
        order = [s.focus for s in campaign_sheets.SHEETS]
        self.assertLess(order.index('interaction'), order.index('title_election'))
        self.assertIn('GetObligationLevelTooltipFor', vc.MAJOR.child_detail)
        self.assertIn('GetUnselectedLevelIndex', vc.RIGHTS.action.action)
        self.assertEqual(vc.RIGHTS.action.then, ('ObligationLevelCheckbox.ToggleSelection',))


class ElectionTests(unittest.TestCase):
    def setUp(self):
        self.actions = []
        self.nominee = person('', 0, IsValid=False)
        self.char = person('Príncipe Eadmund', 7, GetAge=16, GetSkill=lambda key: 3,
                           GetHouse=Obj(IsValid=True, GetBaseNameNoTooltip='Godwin'), GetFaith=Obj(GetName='Católica'),
                           GetDynasty=Obj())
        self.item = Obj(GetCharacter=self.char, GetTraits=[], HasTitleItems=False)
        self.choice = Obj(GetElectionRank=2, GetScore=4, GetVotesInFavor='Harold: 3; Edwin: 1')
        self.candidates = Obj(GetList=[self.item], IsBuildingList=False,
                              IsSortingBySkill=lambda index: False,
                              GetFilter=lambda key: Obj(GetOptions=[]))
        self.electors = Obj(GetList=[], IsBuildingList=False)
        self.title = Obj(GetID=12, GetNameNoTooltip='Reino de Inglaterra', IsPlayerElector=True,
                         GetPlayerNominee=self.nominee, CanCharacterControlVote=lambda who: True,
                         GetCanCharacterControlVoteReason=lambda who: '',
                         OnPlayerNominatesSuccessor=self.actions.append)
        self.window = Obj(GetTitle=self.title, GetCandidates=self.candidates, GetElectors=self.electors,
                          GetSuccessionLaw=Obj(GetName='Electiva sajona'),
                          GetElectorsGrouping='Gobernante y vasallos', GetCandidatesGrouping='Niños, pretendientes y vasallos',
                          GetElectorsGroupingTooltip='Quién vota', GetCandidatesGroupingTooltip='Quién puede presentarse',
                          GetCandidateFromCharacter=lambda who: self.choice,
                          GetVoteStrength=lambda who: 3, GetElectorVoteStrengthBreakdown=lambda who: 'Tres votos')
        contexts = {f'{te.CANDIDATES}.GetList': 'CharacterListItem', 'CharacterListItem.GetTraits': 'Trait'}
        datacontexts = {te.CANDIDATES: 'CharacterSelectionList',
                        f'{te.W}.GetTitle': 'Title', 'CharacterListItem.GetCharacter': 'Character',
                        f'{te.W}.GetCandidateFromCharacter(Character.Self)': te.C}
        self.h = harness(self, te, contexts, datacontexts, SuccessionElectionWindow=self.window,
                         **environment((), self.actions, GetPlayer=player(GetDynasty=self.char.GetDynasty),
                                       IsDataModelEmpty=lambda model: not model, ObjectsEqual=lambda a, b: a is b,
                                       GetNullCharacterDataModel=lambda count: [Obj(IsValid=False)] * number(count)))
        self.h.e.values['aac_te_open'] = 'yes'
        with_toggle(self.h)

    def test_header_order_no_nominee_and_strength_tooltip(self):
        h = self.h
        h.claim()
        self.assertIn('Reino de Inglaterra', h.speak())
        self.assertIn('Ley de sucesión: Electiva sajona', h.speak('_down'))
        self.assertIn('Electores: Gobernante y vasallos', h.speak('_down'))
        self.assertIn('Quién vota', h.speak('_shift_v', IsShiftDown=True))
        self.assertIn('Candidatos: Niños', h.speak('_down'))
        self.assertEqual(h.speak('_down'), 'Ningún candidato elegido.')
        self.assertIn('Tu fuerza de voto: 3', h.speak('_down'))
        self.assertIn('Tres votos', h.speak('_shift_v', IsShiftDown=True))

    def candidate_focus(self) -> None:
        h = self.h
        h.e.values.update(aac_campaign_focus='title_election', aac_te_char='12',
                          aac_te_tab='candidates', aac_te_cat='candidates', aac_te_cursor='candidate_rows/0')
        h.settle()

    def test_nominate_calls_native_title_and_blocked_vote_keeps_choice(self):
        self.candidate_focus()
        self.assertIn('Príncipe Eadmund', self.h.speak())
        self.assertIn('Grado: 2', self.h.speak('_shift_v', IsShiftDown=True))
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.actions, [self.char])
        self.actions.clear()
        self.title.CanCharacterControlVote = lambda who: False
        self.title.GetCanCharacterControlVoteReason = lambda who: 'Voto obligado'
        self.h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.actions, [])
        self.assertIn('Voto obligado', self.h.announce())

    def test_elector_tab_updates_category_and_empty_list_is_announced(self):
        h = self.h
        h.claim()
        h.e.values['election_view_candidates'] = 'true'
        h.settle()
        self.assertEqual(h.e.values['aac_te_cat'], 'electors')
        self.assertIn('Electores: 0', h.speak())
        self.assertIn('Ningún elector', h.speak('_down'))

    def test_elector_without_candidate_never_evaluates_missing_candidate(self):
        h = self.h
        self.char.IsPlayer = self.char.IsOtherPlayer = False
        self.char.IsPlayerInteractionShown = lambda interaction: False
        self.title.HasElectionType = lambda key: False
        self.electors.GetList = [self.item]
        elector = Obj(GetElectorCandidate=Obj(GetCandidate=Obj(IsValid=False)), GetVoteStrength=3,
                      GetVoteStrengthBreakdown='Tres votos')
        self.window.GetElectorFromCharacter = lambda who: elector
        def candidate_of(who):
            if not who.IsValid:
                raise AssertionError('Se consultó una candidatura que no existe')
            return self.choice
        self.window.GetCandidateFromCharacter = candidate_of
        h.contexts[f'{te.ELECTORS}.GetList'] = 'CharacterListItem'
        h.datacontexts[f'{te.W}.GetElectorFromCharacter(Character.Self)'] = te.E
        h.e.values.update(aac_campaign_focus='title_election', election_view_candidates='true')
        h.claim()
        h.e.values.update(aac_te_cat='electors', aac_te_cursor='elector_details/0')
        h.settle()
        self.assertIn('Príncipe Eadmund', h.speak())
        detail = h.speak('_shift_v', IsShiftDown=True)
        self.assertIn('Ninguna candidatura', detail)
        self.assertIn('Fuerza de voto: 3', detail)
        self.assertIn('Tres votos', detail)
        self.assertIn('Not(SuccessionElectionElector.GetElectorCandidate.GetCandidate.IsValid)',
                      te.ELECTOR_DETAILS.variants[-1].condition)

    def test_arrows_move_directly_between_named_candidates_and_skills_are_only_in_detail(self):
        second = person('Príncipe Godwine', 8, GetAge=17, GetSkill=lambda key: 9,
                        GetDynasty=self.char.GetDynasty)
        self.candidates.GetList.append(Obj(GetCharacter=second))
        self.candidate_focus()
        first = self.h.speak()
        self.assertTrue(first.startswith('Príncipe Eadmund,'))
        self.assertNotIn('Diplomacia', first)
        self.assertIn('game_concept_diplomacy 3', self.h.speak('_shift_v', IsShiftDown=True))
        self.assertTrue(self.h.speak('_down').startswith('Príncipe Godwine,'))
        self.assertTrue(self.h.speak('_up').startswith('Príncipe Eadmund,'))
        self.window.Close = None
        self.h.press('confirm')
        self.assertIn(self.char.GetID, self.actions)

    def test_score_uses_unsigned_conversion_in_rows_and_summary(self):
        class Unsigned(int):
            pass
        self.choice.GetScore = Unsigned(4)
        original = self.h.e.environment['IntToString']
        def strict_int(value):
            if isinstance(value, Unsigned):
                raise AssertionError('GetScore es uint32, no int32')
            return original(value)
        self.h.e.environment['IntToString'] = strict_int
        self.candidate_focus()
        self.assertIn('Puntos: 4', self.h.speak())
        self.assertIn('Puntos totales: 4', self.h.speak('_shift_v', IsShiftDown=True))
        self.title.GetPlayerNominee = self.char
        self.h.e.values.update(aac_te_cat='summary', aac_te_cursor='nominee', aac_te_detail='', aac_te_sig='')
        self.h.settle()
        self.assertIn('Tu candidatura: Príncipe Eadmund', self.h.speak())

    def test_filter_callbacks_do_not_repeat_the_runtime_signature_error(self):
        text = te.adapt_window((GAME/te.SOURCE).read_text(encoding='utf-8-sig'), 'test')
        self.assertNotIn('SetCurrentFilterFromIndex(', text)

    def test_third_category_announces_and_filter_parent_owns_the_options(self):
        h = self.h
        labels = {'range_filter': 'Alcance', 'ruler_filter': 'Gobernantes'}
        filters = {key: list_filter(labels.get(key, key), ('Todos', 'Solo gobernantes'), self.actions)
                   for key in te.FILTER_KEYS}
        self.candidates.GetFilter = filters.__getitem__
        h.e.environment['GetNullCharacterDataModel'] = lambda count: [Obj(IsValid=False)] * number(count)
        h.contexts["GetNullCharacterDataModel('(int32)1')"] = 'Character'
        h.contexts['CharacterListFilter.GetOptions'] = 'CharacterListFilterOption'
        for key in te.FILTER_KEYS:
            h.datacontexts[f"CharacterSelectionList.GetFilter('{key}')"] = 'CharacterListFilter'
        h.claim()
        self.assertIn('Candidatos: 1', h.speak('zoom_in'))
        self.assertIn('Filtros de candidatos', h.speak('zoom_in'))
        self.assertEqual(h.e.values['aac_te_cat'], 'filters')
        h.settle()
        # 0.6.10: una fila por filtro con su valor; Intro despliega sus opciones y elegir una pliega y vuelve a la fila.
        self.assertEqual(h.speak('_down'), 'Alcance: Todos.')
        self.assertEqual(h.speak('_down'), 'Gobernantes: Todos.')
        self.assertEqual(h.speak('_up'), 'Alcance: Todos.')
        h.press('confirm')
        self.assertEqual(h.publish().speech, 'Alcance: Todos. Opciones desplegadas.')
        self.assertEqual(h.speak('_down'), 'Todos, seleccionado.')
        self.assertIn('Descripción de Todos', h.speak('_shift_v', IsShiftDown=True))
        self.assertEqual(h.speak('_down'), 'Solo gobernantes.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Alcance: Solo gobernantes.')
        self.assertEqual(h.e.values['aac_te_cursor'], 'filter_range_filter/0')
        self.assertEqual(h.e.values['aac_te_filter_open'], '')
        h.settle()
        self.assertIsNone(h.publish())  # el aviso ya lo dijo: la fila no se repite
        h.e.values['aac_te_sig'] = ''
        self.assertEqual(h.speak(), 'Alcance: Solo gobernantes.')
        self.assertEqual(h.speak('_down'), 'Gobernantes: Todos.')


class ContractLevelTests(unittest.TestCase):
    def test_contract_navigation_reads_level_tooltip_and_keeps_current_when_blocked(self):
        from test_main_tab_sheets import Logged
        calls = []
        subject = person('Condesa Eadgifu', 9, GetGovernment=Obj(IsType=lambda key: key == 'feudal_government'))
        preview = Obj(GetSubject=subject, GetLiege=player(), IsTributary=False,
                      GetContractGroup=Obj(GetName='Feudal'), GetSubjectOpinionModification=0)
        options = [Obj(GetName='Exentos', enabled=False), Obj(GetName='Normal', enabled=True)]
        current = options[1]
        group = Obj(GetName='Impuestos del Feudal', ShouldShow=lambda contract: True)
        tree = Obj(GetContainerData=group, AccessItems=[Obj(AccessItem=option) for option in options])
        displayed = Obj(HasAnyEffects=False, HasActorEffects=False, HasRecipientEffects=False,
                        HasIntermediaryEffects=False, GetMainEffect=Obj(GetOtherEffects=[]))
        effects = Obj(GetDisplayedEffects=displayed, IsMaybeAnswer=False, HasRejectionEffect=False)
        interaction = Obj(GetRecipient=subject, GetInteractionTooltip='Pacto actual', GetEffectsDescription=effects,
                          GetOptionItems=[], HasExclusiveOptions=False, CanSend=False, GetCanSendDescription='No hay cambios',
                          GetSendName='Modificar pacto de vasallaje')
        window = Logged(GetCharacterInteractionConfirmationWindow=interaction, GetContractPreview=preview,
                        AccessObligationLevelLineTrees=[tree], AccessObligationLevelRadioButtons=[],
                        AccessObligationLevelCheckboxes=[], IsPreviewSameAsCurrent=True, IsRightfulLiege=True,
                        HasContractTaxObligations=True, HasContractLevyObligations=True,
                        GetContractPreviewCachedTax=0.71, GetContractPreviewCachedLeviesFormatted='147',
                        GetContractPreviewTaxBreakdown=Obj(GetSubValues=[]),
                        GetContractPreviewLeviesBreakdown=Obj(GetSubValues=[]),
                        GetContractPreviewOpinionBreakdown=Obj(GetSubValues=[]),
                        IsObligationLevelEnabled=lambda option: option.enabled,
                        IsCurrentObligationLevel=lambda option: option is current,
                        IsObligationLevelSelected=lambda option: option is current,
                        GetObligationLevelTooltipFor=lambda option: 'Los niveles no son adyacentes',
                        SelectObligationLevel=calls.append, log=calls, actions={})
        contexts = {f'{vc.W}.AccessObligationLevelLineTrees': 'ObligationLevelLineTree',
                    'ObligationLevelLineTree.AccessItems': 'ObligationLevelLineItem'}
        datacontexts = {f'{vc.W}.GetCharacterInteractionConfirmationWindow': vc.I,
                        vc.PREVIEW: 'SubjectContract', f'{vc.I}.GetRecipient': 'Character',
                        'ObligationLevelLineTree.GetContainerData': 'ObligationContainerData',
                        'ObligationLevelLineItem.AccessItem': vc.O}
        h = harness(self, vc, contexts, datacontexts, ModifySubjectContractInteractionWindow=window,
                    ObjectsEqual=lambda a, b: a is b, **environment((), []))
        h.e.values['aac_vc_open'] = 'yes'
        h.claim()
        self.assertIn('Pacto de Feudal', h.speak())
        self.assertEqual(h.speak('_down'), 'Impuestos del Feudal.')
        self.assertIn('Exentos, no disponible', h.speak('_down'))
        self.assertIn('no son adyacentes', h.speak('_shift_v', IsShiftDown=True))
        h.press('confirm')
        self.assertEqual(calls, [])
        self.assertIn('no son adyacentes', h.announce())
        self.assertIn('Normal, actual, seleccionado', h.speak('_down'))
        self.assertIn('Pacto de Feudal', h.speak('zoom_in'))
        self.assertIn('pacto de vasallaje actual', h.speak('_down'))
        self.assertIn('Nivel de impuestos: +0,71', h.speak('_down'))
        self.assertIn('Nivel de levas: 147', h.speak('_down'))
        self.assertIn('Opinión: 0', h.speak('_down'))

    def test_disabled_level_and_checkbox_follow_native_callback_order(self):
        # Evalúa las acciones reales de la hoja con los dos estados del modelo.
        calls = []
        choice = Obj(Self='high')
        window = Obj(IsObligationLevelEnabled=lambda option: False,
                     GetObligationLevelTooltipFor=lambda option: 'Los niveles no son adyacentes',
                     SelectObligationLevel=calls.append)
        h = harness(self, vc, {}, {}, ModifySubjectContractInteractionWindow=window)
        ctx = {vc.O: choice}
        self.assertFalse(h.evaluate(vc.SELECT.enabled, **ctx))
        self.assertEqual(h.evaluate(vc.SELECT.reason, **ctx), 'Los niveles no son adyacentes')
        window.IsObligationLevelEnabled = lambda option: True
        self.assertTrue(h.evaluate(vc.SELECT.enabled, **ctx))
        h.evaluate(vc.SELECT.action, **ctx)
        self.assertEqual(calls, ['high'])


class TransferTests(unittest.TestCase):
    def test_choose_and_send_only_through_transfer_window(self):
        self.picked, self.tab = False, 'accept'
        self.chosen = candidate('Waltheof', 3, GetFaith=Obj(GetName='Católica'), GetCulture=Obj(GetName='Anglosajona'))
        log = []
        items = [listed(self.chosen, log)]
        me, recipient = candidate('Harold', 1, IsLocalPlayer=True), candidate('Eadwin', 2, IsPlayer=False)
        interaction = interaction_window(self, me, recipient, items, [], log, name='Transferir vasallo')
        from test_main_tab_sheets import Logged
        window = Logged(GetAllianceItems=Obj(GetList=items), IsRightfulLiege=lambda who: True,
                        log=log, actions={'Send': ('transfer_send',)})
        h = harness(self, tv, {
            'TransferVassalWindow.GetAllianceItems.GetList': 'CharacterListItem',
            f'{tv.I}.GetOptionItems': 'OptionItem',
            f'{tv.I}.GetEffectsDescription.GetDisplayedEffects.GetMainEffect.GetOtherEffects': 'InteractionOtherEffect'},
            {'CharacterListItem.GetCharacter': 'Character'},
            TransferVassalWindow=window, CharacterInteractionConfirmationWindow=interaction, **environment((), []))
        h.e.values['aac_tv_open'] = 'yes'
        h.claim()
        self.assertIn('Transferir vasallo', h.speak())
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertIn('Elige primero', h.announce())
        self.assertEqual(log, [])
        h.speak('_down')
        self.assertIn('Waltheof', h.speak('_down'))
        h.press('confirm')
        self.assertIn(('pick', 'Waltheof'), log)
        self.picked = True
        h.settle()
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(log[-1], ('transfer_send',))
        self.assertNotIn(('send',), log)


if __name__ == '__main__':
    unittest.main()
