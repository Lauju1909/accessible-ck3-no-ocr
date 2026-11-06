"""Hojas de 0.3.7: interacción genérica, matrimonio, Facciones (F7), Situaciones y la ventana de cada situación."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import character_sheet as cs  # noqa: E402
import factions_sheet as fa  # noqa: E402
import interaction_sheet as ia  # noqa: E402
import main_tab_sheet  # noqa: E402
import marriage_sheet as mg  # noqa: E402
from gui_source import parse  # noqa: E402
from protocol import Decoder  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
import situation_sheet as st  # noqa: E402
import situations_sheet as sl  # noqa: E402
from test_main_tab_sheets import BINDINGS, GUI, SESSION, Logged, candidate, environment, harness, with_toggle  # noqa: E402

MODULES = (ia, mg, fa, sl, st)
W = 'CharacterInteractionConfirmationWindow'


def listed(character, log, selectable=True):
    return Logged(GetCharacter=character, IsSelectable=selectable, GetUnselectableReason='No cumple los requisitos.',
                  GetOtherCharacterItems=[], OnClick=lambda what: log.append(('pick', character.GetUINameNoTooltip)),
                  log=log, actions={})


def list_filter(name: str, labels: tuple[str, ...], log: list) -> Obj:
    owner = Obj(GetName=name, current=0)
    class FilterOption(Obj):
        @property
        def IsSelected(self):
            return owner.current == self.index

        @property
        def OnClick(self):
            owner.current = self.index
            log.append(('filter', name, self.index))
            return None
    owner.GetOptions = [FilterOption(GetName=label, GetDescription=f'Descripción de {label}', index=i)
                        for i, label in enumerate(labels)]
    return owner


def option(name, log, on=False, valid=True, shown=True):
    item = Logged(GetName=name, HasOption=on, IsValid=valid, CanBeChanged=True, IsShown=shown,
                  GetTooltip=f'Motivo de {name}', log=log, actions={})
    item.__dict__['OnClick'] = None

    class Toggle(Logged):
        def __getattr__(self, attr):
            if attr == 'OnClick':
                log.append(('option', name))
                self.__dict__['HasOption'] = not self.__dict__['HasOption']
                return None
            return Logged.__getattr__(self, attr)
    toggled = Toggle(**{k: v for k, v in item.__dict__.items() if k not in ('OnClick', 'Self')})
    return toggled


class Effects(Obj):
    pass


def effects(test, me, other) -> Obj:
    main = Obj(GetActorEffect='+10 de prestigio', GetRecipientEffect='+20 de opinión', GetIntermediaryEffect='',
               GetOtherEffects=[Obj(GetEffect='Su esposa se enfada')])
    shown = Obj(HasAnyEffects=True, HasActorEffects=True, HasRecipientEffects=True, HasIntermediaryEffects=False,
                GetMainEffect=main)

    class Description(Obj):
        @property
        def IsShowingOnAcceptEffects(self):
            return test.tab == 'accept'

        @property
        def IsShowingRecipientDeclineEffect(self):
            return test.tab == 'decline'

    return Description(GetDisplayedEffects=shown, GetActor=me, GetRecipient=other, GetIntermediary=other,
                       IsMaybeAnswer=True, HasRejectionEffect=True, IsIntermediaryVisible=False)


def interaction_window(test, me, other, items, options, log, name='Pedir alianza'):
    class Window(Logged):
        @property
        def HasPickedCharacters(self):
            return test.picked

        @property
        def CanSend(self):
            return test.picked

    return Window(GetSendName=name, GetPuppetOrActor=me, GetRecipient=other, IsActorRecipientSame=False,
                  HasInteractionDescription=True, GetInteractionDescription='Propón una alianza.', GetInteractionTooltip='',
                  GetSecondaryActor=Obj(IsValid=False), GetSecondaryRecipient=test.chosen, ShouldShowSecondaryRecipient=True,
                  GetRecipientSecondaryLabel='Cónyuge', GetActorSecondaryLabel='', CanChangeActorCharacter=False,
                  CanRevertActorCharacter=False, CanChangeRecipientCharacter=True, CanRevertRecipientCharacter=False,
                  GetPrompt='Elige con quién', GetCharacterList=Obj(GetList=items), UsesTitleTarget=False,
                  UsesArtifactTarget=False, UsesMaaTarget=False, GetSelectedTitle=Obj(IsValid=False), HasSelectedArtifact=False,
                  HasSelectedMaa=False, ShouldShowScheme=False, GetEffectsDescription=effects(test, me, other),
                  GetOptionItems=options, HasExclusiveOptions=False, ShouldShowAnswer=True, IsForcedToAccept=False,
                  GetAnswer='Aceptará', IsAiMaybe=False, GetAnswerScore=12, GetAnswerReason='Le caes bien',
                  HasOnDeclineSummary=False, GetOnDeclineSummary='', HasCost=True, GetCostDescription='50 de oro',
                  GetCostTooltip='Oro', GetCanSendDescription='Elige antes a alguien', log=log,
                  actions={'Send': ('send',), 'OnChangeOrRevertRecipientCharacter': ('change',)})


class InteractionTests(unittest.TestCase):
    CONTEXTS = {f'{W}.GetCharacterList.GetList': 'CharacterListItem', f'{W}.GetOptionItems': 'OptionItem',
                f'{W}.GetEffectsDescription.GetDisplayedEffects.GetMainEffect.GetOtherEffects': 'InteractionOtherEffect'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character'}

    @staticmethod
    def suitor(name, ident, **values):
        base = dict(IsDeadAndValid=False, GetHealth=5, GetHealthInfo='Salud: Normal', HasDynasty=True, GetRite=Obj(Self='rito'),
                    GetHouse=Obj(GetBaseNameNoTooltip='Carthaigh'), GetRelationToString=lambda other: 'Cortesano',
                    GetFaith=Obj(GetNameNoTooltip='Católica'), GetCulture=Obj(GetNameNoTooltip='Noruega'))
        return candidate(name, ident, **{**base, **values})

    def setUp(self):
        self.log = log = []
        self.picked, self.tab = False, 'accept'
        self.me = candidate('Harold', 1, IsLocalPlayer=True, IsPlayer=True)
        self.other = candidate('Bjorn', 2, IsPlayer=False)
        self.chosen = candidate('Ylva', 3)
        self.items = [listed(candidate('Ylva', 3), log), listed(candidate('Astrid', 4), log, selectable=False)]
        self.options = [option('Usar anzuelo', log), option('Oculta', log, shown=False)]
        self.window = interaction_window(self, self.me, self.other, self.items, self.options, log)
        self.h = harness(self, ia, self.CONTEXTS, self.DATACONTEXTS, **{W: self.window}, **environment((), []))
        self.h.e.values.update(aac_ia_open='yes')

    def test_choose_then_effects_options_answer_cost_and_send(self):
        h = self.h
        h.e.values['aac_campaign_focus'] = 'character'      # se abre con F1 debajo (run 2b0c6604)
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'interaction')
        self.assertEqual(h.speak(), 'Pedir alianza, a Bjorn.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Propón una alianza.')
        self.assertEqual(h.speak('_down'), 'Elige con quién.')
        self.assertEqual(h.speak('_down'), 'Ylva, 28 años, Cortesano, opinión +5.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Elige antes a alguien.')
        self.assertEqual(h.speak('_down'), 'Astrid, 28 años, Cortesano, opinión +5.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'No cumple los requisitos.')
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.log, [('pick', 'Ylva')])
        self.assertEqual(h.announce(), 'Elegido: Ylva.')
        # Elegir oculta la lista: el cursor vuelve al principio y lo lee.
        self.picked = True
        h.settle()
        self.assertEqual(h.publish().speech, 'Pedir alianza, a Bjorn.')
        self.assertEqual(h.speak('_down'), 'Cónyuge: Ylva. Intro: cambiar.')
        self.assertEqual(h.speak('_down'), 'Efectos: INTERACTION_SHOW_ACCEPT_EFFECTS.')
        self.assertEqual(h.speak('_down'), 'Sobre ti: +10 de prestigio.')
        self.assertEqual(h.speak('_down'), 'Sobre Bjorn: +20 de opinión.')
        self.assertEqual(h.speak('_down'), 'Su esposa se enfada.')
        self.assertEqual(h.speak('_down'), 'Usar anzuelo, desactivada.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('option', 'Usar anzuelo'))
        self.assertEqual(h.announce(), 'Activada: Usar anzuelo.')
        # La opción oculta se salta.
        self.assertEqual(h.speak('_down'), 'Aceptará, puntuación +12.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Le caes bien')
        self.assertEqual(h.speak('_down'), 'INTERACTION_COST 50 de oro.')
        self.assertEqual(h.speak('_down'), 'Pedir alianza: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('send',))
        self.assertEqual(h.announce(), 'Enviando: Pedir alianza.')

    def test_closing_over_another_open_sheet_does_not_announce_campaign(self):
        """Run 3a16f2cf: tras enviar con F1 y el panel debajo se oyó «Campaña» antes del panel."""
        h = self.h
        h.claim()
        h.e.values.update(aac_ia_open='', aac_ia_seen='', aac_cs_open='yes')
        h.hud_pulse()
        h.hud_pulse()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'native')
        h.e.values['aac_ia_open'] = 'yes'
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'interaction')
        h.e.values.update(aac_ia_open='', aac_cs_open='')
        h.hud_pulse()
        h.hud_pulse()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'campaign')

    def test_invalid_recipient_is_not_named(self):
        """Runs 7cfbfa4b y 3a16f2cf: «Concertar matrimonio, a.» mientras se elige."""
        self.window.__dict__['GetRecipient'] = Obj(IsValid=False, GetUINameNoTooltip='high !', IsPlayer=False, GetID=0)
        self.h.claim()
        self.assertEqual(self.h.speak(), 'Pedir alianza.')

    def test_ctrl_3_moves_to_the_effects_tab(self):
        h = self.h
        self.picked = True
        h.claim()
        h.publish()
        self.assertEqual(h.speak('_down'), 'Cónyuge: Ylva. Intro: cambiar.')
        h.settle()
        self.tab = 'decline'                 # Ctrl+3 nativo
        h.settle()
        self.assertEqual(h.publish().speech, 'Efectos: INTERACTION_SHOW_DECLINE_EFFECTS.')

    def test_change_the_chosen_character(self):
        h = self.h
        self.picked = True
        h.claim()
        h.publish()
        h.speak('_down')
        h.press('confirm')
        self.assertEqual(self.log, [('change',)])
        self.assertEqual(h.announce(), 'Elige de nuevo.')

    def test_generated_window_beats_and_cedes_send(self):
        _, windows = ia.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        tree = parse(windows['gui/interaction_confirmation.gui'])
        root = next(b for b in tree.children if b.get('name') == ia.ROOT)
        self.assertTrue(any(b.get('name') == 'aac_ia_beat' for b in root.descendants()))
        states = {s.get('name'): s for s in root.children if s.kind == 'state'}
        self.assertIn("aac_ia_open', 'yes'", ''.join(p.value for p in states['_show'].properties))
        native = [b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                  and any(p.key == 'onclick' and p.value == ia.SEND for p in b.properties)]
        self.assertEqual(len(native), 2)
        own = next(b for b in tree.descendants() if b.get('name') == 'aac_ia_confirm0')
        h = self.h
        self.picked = True
        h.e.values['aac_campaign_focus'] = 'interaction'
        keys = dict(IsCtrlDown=True, IsAltDown=False, IsShiftDown=False)
        self.assertTrue(h.evaluate(own.get('enabled'), **keys))
        for button in native:
            self.assertFalse(h.evaluate(button.get('enabled'), **keys))
        h.e.values['aac_campaign_focus'] = 'native'
        for button in native:
            self.assertTrue(h.evaluate(button.get('enabled'), **keys))

    def test_heartbeat_opens_and_closes(self):
        h = self.h
        beat, watch = parse(main_tab_sheet.beat(ia.SHEET)).children[0], parse(main_tab_sheet.watch(ia.SHEET)).children[0]
        h.e.values.update(aac_ia_open='', aac_ia_seen='')
        h.step(beat)
        h.step(watch)
        self.assertEqual(h.e.values['aac_ia_open'], 'yes')
        h.step(watch)
        self.assertEqual(h.e.values['aac_ia_open'], 'yes')   # 0.4.2 (run 34c20461): un pulso sin latido ya no cierra; el segundo, sí.
        h.step(watch)
        self.assertEqual(h.e.values['aac_ia_open'], '')


class MarriageTests(unittest.TestCase):
    M = 'MatchmakerInteractionWindow'
    CONTEXTS = {f'{M}.GetCharacterList.GetList': 'CharacterListItem', f'{W}.GetOptionItems': 'OptionItem',
                f'{W}.GetEffectsDescription.GetDisplayedEffects.GetMainEffect.GetOtherEffects': 'InteractionOtherEffect',
                'MarriageInteractionWindow.GetMarriageInfo.GetBaseOffer.GetInheritableTraitItems': 'MatchmakerTraitInfo',
                'MarriageInteractionWindow.GetMarriageInfo.GetAllianceItems': 'AllianceInfo',
                'CharacterListItem.GetTraits': 'Trait', 'CharacterListItem.GetOtherCharacterItems': 'Character',
                "GetNullCharacterDataModel('(int32)2')": 'Character'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character', 'MatchmakerTraitInfo.GetTrait': 'Trait',
                    'MatchmakerTraitInfo.GetCharacter': 'Character', 'AllianceInfo.GetCharacter': 'Character',
                    'AllianceInfo.GetMilitaryInfo': 'GuiMilitaryStrength',
                    'MarriageInteractionWindow.GetMarriageInfo': 'MarriageInfo'}

    @staticmethod
    def suitor(name, ident, **values):
        base = dict(IsDeadAndValid=False, GetHealth=5, GetHealthInfo='Salud: Normal', HasDynasty=True, GetRite=Obj(Self='rito'),
                    GetHouse=Obj(GetBaseNameNoTooltip='Carthaigh'), GetRelationToString=lambda other: 'Cortesano',
                    GetFaith=Obj(GetNameNoTooltip='Católica'), GetCulture=Obj(GetNameNoTooltip='Noruega'))
        return candidate(name, ident, **{**base, **values})

    def read_lists(self):
        """Un pase de los lectores de rasgos y aliados: reinicio, un elemento tras otro y cierre."""
        for stage in ('_reset', '_row', '_complete'):
            for block, context in self.h.live():
                for state in block.children:
                    if state.kind == 'state' and (state.get('name') or '') in {p + stage for p in ('aac_mg_t', 'aac_mg_a')}:
                        self.h.execute(state, **context)

    def speak_list(self, shortcut=None, **modifiers):
        """Como speak, pero deja trabajar a los lectores de listas hasta que la fila se publica."""
        if shortcut:
            self.h.press(shortcut, **modifiers)
        for _ in range(4):
            item = self.h.publish()
            if item:
                return item.speech
            self.read_lists()
        return None

    def setUp(self):
        self.log = log = []
        self.picked, self.tab = False, 'accept'
        test = self
        me = candidate('Harold', 1, IsLocalPlayer=True, IsPlayer=True)
        other = candidate('Bjorn', 2, IsPlayer=False)
        self.chosen = Obj(IsValid=False)
        faith = Obj(GetNameNoTooltip='Católica')
        ylva = self.suitor('Ylva', 3, GetFaith=faith, GetCulture=Obj(GetNameNoTooltip='Noruega'), GetMilitaryStrengthText='1200')
        items = [listed(ylva, log)]
        ally = candidate('Svend', 9, GetMilitaryStrengthText='1116', GetRelationToString=lambda other: '', GetOpinionOf=lambda other: 12)
        trait = Obj(IsValid=True, GetNameNoTooltipWithDefault=lambda c: 'Valiente',
                    GetFullDescription=lambda c, r: 'Pierde menos estrés al luchar')
        items[0].__dict__['GetOtherCharacterItems'] = [ally]
        items[0].__dict__['GetTraits'] = [trait]
        self.ciw = interaction_window(self, me, other, [], [], log, name='Concertar matrimonio')
        son = candidate('Énna', 5)

        class Matchmaker(Logged):
            @property
            def HasPickedCharacters(self):
                return test.picked

            @property
            def GetRecipientToMatch(self):
                return ylva if test.picked else Obj(IsValid=False)

        labels = {'religion_filter': 'Fe', 'culture_filter': 'Cultura', 'alliance_filter': 'Alianza militar'}
        self.filters = {key: list_filter(labels.get(key, key), ('Todos', 'Sí', 'No'), log) for key in mg.FILTER_KEYS}
        class Selection(Logged):
            @property
            def OnResetFilters(self):
                for item in test.filters.values():
                    item.current = 0
                log.append(('reset_filters',))
                return None

        self.selection = Selection(GetList=items, GetTotalNumber=1, IsBuildingList=False,
                                IsSortingBySkill=lambda index: False,
                                SortBySkill=lambda index: log.append(('sort', number(index))),
                                GetFilter=self.filters.__getitem__, log=log, actions={'RevertSortOrder': ('reverse',)})
        self.matchmaker = Matchmaker(GetActorToMatch=son, CanChangeActorCharacter=False, CanRevertActorCharacter=False,
                                     CanChangeRecipientCharacter=True, CanRevertRecipientCharacter=False,
                                     GetCharacterList=self.selection, log=log,
                                     actions={'Send': ('propose',), 'OnChangeOrRevertRecipientCharacter': ('change',)})
        ylva.__dict__['GetShortUINameNoTooltip'] = 'Ylva'
        son.__dict__['GetShortUINameNoTooltip'] = 'Énna'
        self.offer = Obj(GetChanceOfChildrenDesc='Hijos probables', GetChanceOfChildrenTooltip='Fertilidad media',
                         HasInbreedingRisk=False, GetInbreedingDesc='Riesgo de consanguinidad', IsSameSex=False,
                         GetChildrensHouse='Los hijos nacerán en la casa Carthaigh', GetActorPrestige=0,
                         GetRecipientPrestige=300, GetActorPrestigeDesc='Sin prestigio', GetRecipientPrestigeDesc='Dote',
                         HasInheritableTraits=True,
                         GetInheritableTraitItems=[Obj(GetTrait=Obj(GetNameNoTooltipWithDefault=lambda c: 'Fuerte'),
                                                       GetCharacter=ylva, IsGuaranteed=True, CanUpgrade=False,
                                                       GetInheritanceInfo='Hereda de Ylva')])
        self.info = Logged(IsMatrilineal=False, IsGrandWeddingPromise=False, IsGrandWeddingPromiseValid=False,
                           GetGrandWeddingPromiseDesc='Necesitas un salón', GetMarriageOrBetrothal='Matrimonio',
                           GetMatrilinealDesc='', GetBaseOffer=self.offer, HasAlliances=True, HasHouseRelationChange=True,
                           GetHouseRelationChange=0.1, GetSecondaryActorHouse=Obj(GetName='Carthaigh'),
                           GetSecondaryRecipientHouse=Obj(GetName='Dál Fiatach'), GetNewHouseRelationLevel=Obj(GetName='Neutral'),
                           GetAllianceItems=[Obj(GetCharacter=candidate('Svend', 9), GetMilitaryInfo=Obj(
                               GetTargetTotal=655, GetRatioName='similar'))],
                           log=log, actions={'ToggleMatrilineal': ('matrilineal',)})
        marriage = Obj(GetMarriageInfo=self.info, GetPrompt='Elige pareja para Énna')
        self.h = harness(self, mg, self.CONTEXTS, self.DATACONTEXTS, **{W: self.ciw, self.M: self.matchmaker},
                         MarriageInteractionWindow=marriage, HasDlcFeature=lambda key: True, ObjectsEqual=lambda a, b: a is b,
                         GetNullCharacterDataModel=lambda count: [Obj(IsValid=False)] * number(count), **environment((), []))
        self.h.datacontexts[mg.LIST] = 'CharacterSelectionList'
        for key in mg.FILTER_KEYS:
            self.h.datacontexts[f"CharacterSelectionList.GetFilter('{key}')"] = 'CharacterListFilter'
        self.h.contexts["GetNullCharacterDataModel('(int32)1')"] = 'Character'
        self.h.contexts['CharacterListFilter.GetOptions'] = 'CharacterListFilterOption'
        self.h.e.values.update(aac_mg_open='yes')

    def test_choose_a_spouse_and_send_the_proposal(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Concertar matrimonio, a Bjorn.')
        self.assertEqual(h.speak('_down'), 'Remitente: Harold.')
        self.assertEqual(h.speak('_down'), 'Receptor: Bjorn, opinión +5.')
        self.assertEqual(h.speak('_down'), 'Tu lado: Énna, opinión +5.')
        self.assertEqual(h.speak('_down'), 'MARRIAGE_MATRILINEAL_TOGGLE, desactivado.')
        h.press('confirm')
        self.assertEqual(self.log, [('matrilineal',)])
        self.assertEqual(h.announce(), 'Activado: MARRIAGE_MATRILINEAL_TOGGLE.')
        self.assertEqual(h.speak('_down'), 'Gran boda, desactivado.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Necesitas un salón.')
        # Run 7cfbfa4b: sin pareja, Ctrl+Intro no consulta CanSend (errores de script).
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Elige antes con quién.')
        self.assertEqual(h.speak('_down'), 'Elige pareja para Énna.')
        self.assertEqual(h.speak('_down'), 'Ylva, 28 años, Cortesano, salud normal, opinión +5.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Cortesano tuyo. Salud 5,0: Salud: Normal')
        # Fila 2: habilidades y rasgos (el lector de la lista espera a terminar); Mayús+V: la descripción de cada rasgo.
        self.assertEqual(self.speak_list('_down'), 'game_concept_diplomacy 12, game_concept_martial 9, '
                         'game_concept_stewardship 1, game_concept_intrigue 5, game_concept_learning 15, '
                         'game_concept_prowess 3. Rasgos: Valiente.')
        self.assertEqual(self.speak_list('_shift_v', IsShiftDown=True), 'Valiente. Pierde menos estrés al luchar')
        # Fila 3: fe, cultura, casa y alianza posible; Mayús+V: cada aliado con su fuerza militar.
        self.assertEqual(self.speak_list('_down'), 'Fe: Católica. Cultura: Noruega. Casa: Carthaigh. Alianza posible.')
        self.assertEqual(self.speak_list('_shift_v', IsShiftDown=True), 'Aliados posibles: Svend, fuerza militar 1116, opinión +12')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('pick', 'Ylva'))
        self.picked = True
        h.settle()
        self.assertTrue(h.publish().speech.endswith('Concertar matrimonio, a Bjorn.'))
        self.assertEqual(h.speak('_down'), 'Remitente: Harold.')
        self.assertEqual(h.speak('_down'), 'Receptor: Bjorn, opinión +5.')
        self.assertEqual(h.speak('_down'), 'Tu lado: Énna, opinión +5.')
        self.assertEqual(h.speak('_down'), 'Otro lado: Ylva, opinión +5. Intro: cambiar.')
        self.assertEqual(h.speak('_down'), 'Énna consigue: 0 de prestigio.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Sin prestigio')
        self.assertEqual(h.speak('_down'), 'Ylva consigue: +300 de prestigio.')
        self.assertEqual(h.speak('_down'), 'Matrimonio.')
        self.assertEqual(h.speak('_down'), 'Los hijos nacerán en la casa Carthaigh.')
        self.assertEqual(h.speak('_down'), 'Hijos probables.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Fertilidad media')
        self.assertEqual(h.speak('_down'), 'INHERITABLE_TRAITS.')
        self.assertEqual(h.speak('_down'), 'Fuerte, garantizado.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Hereda de Ylva')
        self.assertEqual(h.speak('_down'), 'Alianzas.')
        self.assertEqual(h.speak('_down'), 'Svend, 655 similar.')
        self.assertEqual(h.speak('_down'), 'La relación de casa Carthaigh-Dál Fiatach mejorará un +10% (Neutral).')
        self.assertEqual(h.speak('_down'), 'Sobre ti: +10 de prestigio.')
        for _ in range(4):
            h.speak('_down')
        self.assertEqual(h.publish(), None)
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('propose',))
        self.assertEqual(h.announce(), 'Enviando: Concertar matrimonio.')

    def test_skill_order_matches_the_image_and_uses_native_actions(self):
        h = self.h
        h.claim()
        for i, key in enumerate(('diplomacy', 'martial', 'stewardship', 'intrigue', 'learning')):
            h.e.values.update(aac_mg_cat='filters', aac_mg_cursor='sort_' + key, aac_mg_sig='')
            self.assertIn('Ordenar por', h.speak())
            h.press('confirm')
            self.assertIn(('sort', i), self.log)
        h.e.values.update(aac_mg_cursor='sort_reverse')
        h.press('confirm')
        self.assertIn(('reverse',), self.log)

    def test_filters_are_one_row_each_and_open_on_enter(self):
        h = self.h
        h.claim()
        h.settle()
        self.assertIn('Ordenar y filtrar', h.speak('zoom_in'))
        self.assertEqual(h.e.values['aac_mg_cat'], 'filters')
        self.assertEqual(h.speak('_down'), '1 de 1 personas.')
        self.assertIn('Invertir orden', h.speak('_down'))
        for _ in range(5):
            self.assertIn('Ordenar por', h.speak('_down'))
        # Una fila por filtro, con su valor: sin recorrer las opciones de los demás.
        self.assertEqual(h.speak('_down'), 'Fe: Todos.')
        self.assertEqual(h.speak('_down'), 'Cultura: Todos.')
        self.assertEqual(h.speak('_down'), 'Alianza militar: Todos.')
        self.assertEqual(h.speak('_up'), 'Cultura: Todos.')
        self.assertEqual(h.speak('_up'), 'Fe: Todos.')
        h.press('confirm')
        self.assertEqual(h.publish().speech, 'Fe: Todos. Opciones desplegadas.')
        self.assertEqual(h.e.values['aac_mg_filter_open'], 'religion_filter')
        self.assertEqual(h.speak('_down'), 'Todos, seleccionado.')
        self.assertEqual(h.speak('_down'), 'Sí.')
        self.assertIn('Descripción de Sí', h.speak('_shift_v', IsShiftDown=True))
        h.press('confirm')
        self.assertEqual(self.filters['religion_filter'].current, 1)
        self.assertEqual(h.announce(), 'Fe: Sí.')
        self.assertEqual(h.e.values['aac_mg_filter_open'], '')
        self.assertEqual(h.e.values['aac_mg_cursor'], 'filter_religion_filter/0')
        self.assertIsNone(h.publish())
        h.settle()
        h.e.values['aac_mg_sig'] = ''
        self.assertEqual(h.speak(), 'Fe: Sí.')
        # Con el filtro plegado, Abajo pasa al siguiente filtro sin entrar en sus opciones.
        self.assertEqual(h.speak('_down'), 'Cultura: Todos.')
        self.assertFalse(self.picked)
        self.assertNotIn(('propose',), self.log)

    def test_only_one_filter_is_open_and_enter_on_it_folds_it(self):
        h = self.h
        h.claim()
        h.settle()
        h.speak('zoom_in')
        h.e.values.update(aac_mg_cursor='filter_culture_filter/0', aac_mg_sig='')
        h.press('confirm')
        self.assertEqual(h.e.values['aac_mg_filter_open'], 'culture_filter')
        h.e.values.update(aac_mg_cursor='filter_alliance_filter/0', aac_mg_sig='')
        h.press('confirm')
        self.assertEqual(h.e.values['aac_mg_filter_open'], 'alliance_filter')
        self.assertEqual(h.publish().speech, 'Alianza militar: Todos. Opciones desplegadas.')
        h.press('confirm')
        self.assertEqual(h.e.values['aac_mg_filter_open'], '')
        self.assertEqual(h.publish().speech, 'Alianza militar: Todos. Plegado.')

    def test_all_native_filters_are_listed_with_their_names(self):
        self.assertEqual(len(mg.FILTER_KEYS), 15)
        self.assertEqual(len(set(mg.FILTER_KEYS)), 15)
        h = self.h
        h.claim()
        h.settle()
        h.speak('zoom_in')
        spoken = [h.speak('_down') for _ in range(2 + 6 + 15)]
        self.assertEqual([line for line in spoken if line.endswith(': Todos.')],
                         ['Fe: Todos.', 'Cultura: Todos.', 'Alianza militar: Todos.'] +
                         [f'{key}: Todos.' for key in mg.FILTER_KEYS[3:]])

    def test_home_and_end_jump_in_the_category_and_inside_open_options(self):
        h = self.h
        h.claim()
        h.settle()
        h.speak('zoom_in')
        self.assertIn('Restablecer filtros', h.speak('_end'))
        self.assertIn('Ordenar y filtrar candidatos', h.speak('_home'))
        h.e.values.update(aac_mg_cursor='filter_culture_filter/0', aac_mg_sig='')
        self.assertEqual(h.speak(), 'Cultura: Todos.')
        self.assertIn('Restablecer filtros', h.speak('_end'))
        h.e.values.update(aac_mg_cursor='filter_culture_filter/0', aac_mg_sig='')
        h.speak()
        self.assertIn('Ordenar y filtrar candidatos', h.speak('_home'))
        # Con las opciones desplegadas saltan a la primera y a la última opción.
        h.e.values.update(aac_mg_cursor='filter_culture_filter/0', aac_mg_sig='')
        h.speak()
        h.press('confirm')
        h.publish()
        self.assertEqual(h.speak('_down'), 'Todos, seleccionado.')
        self.assertEqual(h.speak('_end'), 'No.')
        self.assertEqual(h.speak('_home'), 'Todos, seleccionado.')
        self.assertEqual(h.speak('_end'), 'No.')
        self.assertFalse(self.picked)
        self.assertEqual(self.log, [])

    def test_x_resets_filters_from_any_element_and_announces_it(self):
        h = self.h
        for item in self.filters.values():
            item.current = 2
        h.claim()
        h.settle()
        h.speak('zoom_in')
        for cursor in ('filter_heading', 'sort_martial', 'filter_culture_filter/0', 'filter_culture_filter/0/1'):
            for item in self.filters.values():
                item.current = 2
            self.log.clear()
            h.e.values.update(aac_mg_cursor=cursor, aac_mg_sig='', aac_mg_filter_culture_filter_g='0')
            h.press('_x')
            self.assertEqual(h.announce(), 'Filtros restablecidos.', cursor)
            self.assertEqual(self.log, [('reset_filters',)])
            self.assertTrue(all(item.current == 0 for item in self.filters.values()))
        # Fuera de ordenar y filtrar, X no hace nada.
        for item in self.filters.values():
            item.current = 2
        self.log.clear()
        h.e.values.update(aac_mg_cat='marriage', aac_mg_cursor='prompt', aac_mg_sig='')
        with self.assertRaises(AssertionError):   # ningún receptor habilitado
            h.press('_x')
        self.assertEqual(self.log, [])
        self.assertTrue(all(item.current == 2 for item in self.filters.values()))

    def test_announcement_in_the_mailbox_is_not_overwritten_by_the_next_row(self):
        """Run 513afd25: X y Abajo 0,2 s después: «Filtros restablecidos» (revisión 206) se perdió."""
        h = self.h
        h.claim()
        h.settle()
        h.speak('zoom_in')
        h.e.values.update(aac_mg_cursor='sort_martial', aac_mg_sig='')
        h.press('_x')
        announcer = next(b for b in h.hud.children if b.get('name') == 'aac_mg_announcer')
        h.step(announcer)
        pending = h.e.values[mg.SHEET.outbox]
        self.assertIn('Filtros restablecidos', pending)
        h.press('_down')
        self.assertIsNone(h.publish())
        self.assertEqual(h.e.values[mg.SHEET.outbox], pending)
        h.e.values[mg.SHEET.outbox] = ''
        h.step(announcer)
        self.assertIn('Ordenar por', h.publish().speech)

    def test_reset_after_last_filter_uses_native_action_without_sending(self):
        h = self.h
        for item in self.filters.values():
            item.current = 2
        h.claim()
        h.settle()
        h.speak('zoom_in')
        h.e.values.update(aac_mg_cursor='filter_claim_filter/0', aac_mg_sig='')
        self.assertEqual(h.speak(), 'claim_filter: No.')
        self.assertIn('Restablecer filtros', h.speak('_down'))
        h.press('confirm')
        self.assertEqual(h.announce(), 'Filtros restablecidos.')
        self.assertTrue(all(item.current == 0 for item in self.filters.values()))
        self.assertEqual(self.log, [('reset_filters',)])
        self.assertFalse(self.picked)
        self.assertFalse(self.info.IsMatrilineal)
        self.assertFalse(self.info.IsGrandWeddingPromise)
        h.settle()
        h.e.values.update(aac_mg_cursor='filter_religion_filter/0', aac_mg_sig='')
        self.assertEqual(h.speak(), 'Fe: Todos.')

    def test_alt_v_inspects_second_candidate_and_escape_restores_same_row(self):
        h = self.h
        second = self.suitor('Agnès', 44)
        item = listed(second, self.log)
        item.__dict__.update(GetOtherCharacterItems=[], GetTraits=[])
        self.selection.GetList.append(item)
        def open_character(ident):
            self.log.append(('inspect', ident))
            h.e.values['aac_cs_open'] = 'yes'
        h.e.environment['DefaultOnCharacterClick'] = open_character
        h.claim()
        h.e.values.update(aac_mg_cursor='candidates/1', aac_mg_sig='')
        h.settle()
        self.assertIn('Agnès', h.speak())
        h.press('_alt_v', IsAltDown=True)
        self.assertEqual(self.log, [('inspect', 44)])
        self.assertFalse(self.picked)
        self.assertFalse(h.evaluate(mg.SHEET.opened))
        self.assertTrue(h.evaluate(cs.SHEET.opened))
        h.e.values.update(aac_campaign_focus='character', aac_cs_open_now='yes')
        h.hud_pulse()
        _, windows = mg.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        close = next(b for b in parse(windows['gui/interaction_marriage.gui']).descendants()
                     if b.get('onclick') == f'[{mg.M}.Close]')
        self.assertFalse(h.evaluate(close.get('enabled')))
        # Ejecutar el ciclo de cierre generado para la ficha, sin cerrar matrimonio.
        native = cs.adapt_window((GUI / 'window_character.gui').read_text(encoding='utf-8-sig'), SESSION)
        root = next(b for b in parse(native).children if b.get('name') == 'character_window')
        hide = next(b for b in root.children if b.kind == 'state' and b.get('name') == '_hide')
        h.execute(hide, 'on_start')
        self.assertEqual(h.e.values['aac_cs_open'], '')
        self.assertEqual(h.e.values['aac_mg_inspecting'], '')
        h.e.values['aac_cs_open_now'] = ''
        h.hud_pulse()
        h.settle()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'marriage')
        self.assertEqual(h.e.values['aac_mg_cursor'], 'candidates/1')
        self.assertIn('Agnès', h.speak())
        self.assertTrue(h.evaluate(close.get('enabled')))
        h.press('confirm')
        self.assertEqual(self.log[-1], ('pick', 'Agnès'))

    def test_candidate_lines_choose_and_inspect_from_any_line(self):
        h = self.h
        second = self.suitor('Agnès', 44, HasDynasty=False)
        item = listed(second, self.log)
        item.__dict__.update(GetOtherCharacterItems=[], GetTraits=[])
        self.selection.GetList.append(item)
        def open_character(ident):
            self.log.append(('inspect', ident))
            h.e.values['aac_cs_open'] = 'yes'
        h.e.environment['DefaultOnCharacterClick'] = open_character
        h.claim()
        # Sin casa ni aliados, la fila 3 solo dice fe y cultura.
        h.e.values.update(aac_mg_cursor='candidates/1/1', aac_mg_candidates_g='1', aac_mg_sig='')
        self.assertEqual(self.speak_list(), 'Fe: Católica. Cultura: Noruega.')
        self.assertEqual(self.speak_list('_shift_v', IsShiftDown=True), 'Aliados posibles: ninguno')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('pick', 'Agnès'))
        self.assertEqual(h.announce(), 'Elegido: Agnès.')
        # Sin rasgos, la fila 2 lo dice y Alt+V abre la ficha sin elegir.
        h.e.values.update(aac_mg_cursor='candidates/1/0', aac_mg_sig='', aac_mg_detail='')
        self.assertTrue(self.speak_list().endswith('Rasgos: ninguno.'))
        self.log.clear()
        h.settle()
        h.press('_alt_v', IsAltDown=True)
        self.assertEqual(self.log, [('inspect', 44)])
        h.e.values['aac_cs_open'] = ''

    def test_trait_reader_times_out_instead_of_staying_mute(self):
        h = self.h
        h.claim()
        h.e.values.update(aac_mg_cursor='candidates/0/0', aac_mg_candidates_g='0', aac_mg_sig='')
        h.settle()
        self.assertIsNone(h.publish())
        self.read_lists()
        h.e.values['aac_mg_t_state'] = 'error'
        self.assertTrue(h.publish().speech.endswith('Rasgos: no se pudieron leer.'))

    def test_loading_does_not_allow_choosing_stale_candidates(self):
        self.selection.IsBuildingList = True
        self.h.claim()
        self.h.e.values.update(aac_mg_cat='marriage', aac_mg_cursor='loading', aac_mg_sig='')
        self.assertEqual(self.h.speak(), 'Cargando candidatos.')
        self.assertFalse(any('candidates_open' in (b.get('name') or '') for b, ctx in self.h.live()))

    def test_send_button_in_the_template_cedes_intro(self):
        _, windows = mg.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        self.assertEqual(set(windows), {'gui/interaction_marriage.gui', 'gui/interaction_templates.gui'})
        tree = parse(windows['gui/interaction_templates.gui'])
        button = next(b for b in tree.descendants() if any(p.key == 'onclick' and p.value == mg.SEND for p in b.properties))
        enabled = button.get('enabled')
        self.assertIn("aac_campaign_focus', 'marriage'", enabled)
        h = self.h
        self.picked = True
        for focus, allowed in (('marriage', False), ('character', False), ('event', False), ('native', True)):
            h.e.values['aac_campaign_focus'] = focus
            self.assertEqual(h.evaluate(enabled), allowed, focus)


# --- F7 Facciones ---
def faction(name, log, member=False, leader=None, joinable=True, at_war=False, members=()):
    item = Logged(GetFaction=Obj(GetName=name, HasSpecialCharacterOrLeader=leader is not None,
                                 GetSpecialCharacterOrLeader=leader or Obj(), GetSpecialCharacterTitle='Líder',
                                 IsAtWar=at_war, IsDangerous=False, GetShortEffectDescription=f'Quiere {name}'),
                  GetPower=0.85, GetDiscontent=0.4, IsDiscontentAtMax=False, IsDiscontentIncreasing=True,
                  GetMonthsUntilMaxDiscontent=7, IsPlayerMember=member, IsPlayerLeader=member, ShowJoinButton=not member,
                  CanJoinFaction=joinable, BuildJoinFactionTooltip='No eres vasallo', CanLeaveFaction=True,
                  BuildLeaveFactionTooltip='', CanPressDemands=False, BuildPressDemandsTooltip='Poco poder',
                  HasCountyMembers=True, GetCountyMembers=[Obj(), Obj()], GetCharacterMembers=list(members),
                  log=log, actions={'JoinFaction': ('join', name), 'LeaveFaction': ('leave', name),
                                    'PressDemmands': ('demands', name), 'ShowPotentialMembers': ('add', name)})
    return item


class FactionsTests(unittest.TestCase):
    F = 'FactionsWindow'
    CONTEXTS = {f'{F}.GetTargetingFactions': 'FactionItem', f'{F}.GetJoinedFactions': 'FactionItem',
                f'{F}.GetJoinableFactions': 'FactionItem', f'{F}.GetCreateFactionItems': 'CreateFactionItem',
                f'{F}.GetCantCreateOrJoinFactionVassals': 'CantCreateOrJoinFactionVassal',
                'FactionItem.GetCharacterMembers': 'FactionCharacterMember'}
    DATACONTEXTS = {'FactionItem.GetFaction': 'Faction', 'FactionCharacterMember.GetMember': 'Character',
                    'CantCreateOrJoinFactionVassal.GetVassal': 'Character'}

    def setUp(self):
        self.log = log = []
        self.opened = []
        bjorn = candidate('Bjorn', 2)
        members = [Obj(GetMember=candidate('Ragnar', 7))]
        create = Logged(IsShown=True, CanPlayerCreateFaction=True, GetCreateFactionText='Crear facción de independencia',
                        BuildCreateFactionTooltip='Pide la independencia', log=log, actions={'CreateFaction': ('create',)})
        self.window = Obj(GetTargetingFactions=[faction('Independencia', log, leader=bjorn, members=members)],
                          GetCantCreateOrJoinFactionVassals=[], GetJoinedFactions=[faction('Pretendiente', log, member=True)],
                          GetJoinableFactions=[faction('Libertad', log, joinable=False)], GetCreateFactionItems=[create],
                          GetMembersAvailableToForce=2)
        self.h = harness(self, fa, self.CONTEXTS, self.DATACONTEXTS, FactionsWindow=self.window,
                         **environment(('factions_window',), self.opened))
        with_toggle(self.h)
        self.h.e.values['targeting_factions'] = 'true'
        self.h.e.environment['IsRightWindowOpen'] = True

    def test_faction_rows_unfold_with_leader_actions_and_members(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña FACTIONS_WINDOW_TARGETING_FACTIONS. Independencia, poder 85 %, descontento 40 %.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Quiere Independencia. Puede enviar un ultimátum dentro de 7 meses')
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        self.assertEqual(h.speak('_down'), 'Líder: Bjorn.')
        h.press('confirm')
        self.assertEqual(self.opened, [2])
        self.assertEqual(h.speak('_down'), 'FACTION_WINDOW_JOIN.')
        h.press('confirm')
        self.assertEqual(self.log, [('join', 'Independencia')])
        self.assertEqual(h.announce(), 'Te unes a Independencia.')
        self.assertEqual(h.speak('_down'), 'Condados miembros: 2.')
        self.assertEqual(h.speak('_down'), 'Ragnar, 28 años, Cortesano, opinión +5.')

    def test_my_factions_leave_demands_and_create(self):
        h = self.h
        h.e.values.pop('targeting_factions')
        h.e.values['my_factions'] = 'true'
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Contra tu señor. FACTION_WINDOW_JOINED_FACTIONS. Pretendiente, poder 85 %, descontento 40 %.')
        h.speak('confirm')
        self.assertEqual(h.speak('_down'), 'FACTION_WINDOW_LEAVE.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Abandonas Pretendiente.')
        self.assertEqual(h.speak('_down'), 'FACTION_WINDOW_PRESS_DEMANDS: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Poco poder.')
        self.assertEqual(h.speak('_down'), 'Añadir miembros (2).')
        self.assertEqual(h.speak('zoom_in'), 'FACTION_WINDOW_OTHER_FACTIONS. Libertad, poder 85 %, descontento 40 %.')
        h.speak('confirm')
        h.speak('_down')
        h.press('confirm')
        self.assertEqual(h.announce(), 'No eres vasallo.')
        self.assertEqual(h.speak('zoom_in'), 'FACTION_WINDOW_FACTIONS_TO_CREATE. Crear facción de independencia.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('create',))
        self.assertEqual(h.announce(), 'Creando: Crear facción de independencia.')


# --- Situaciones ---
class EmptyListTests(unittest.TestCase):
    def test_empty_list_needs_its_category(self):
        """Runs 7cfbfa4b y 3a16f2cf: F7 desde F8 y F6 desde F7 publicaron un vacío sin categoría."""
        widgets = parse(fa.SHEET.window_widgets(SESSION))
        empty = next(b for b in widgets.descendants() if b.get('name') == 'aac_fa_empty_creatable')
        self.assertIn("HasValue('aac_fa_cat', 'creatable')", empty.get('visible'))


class SituationsTests(unittest.TestCase):
    CONTEXTS = {'SituationListWindow.GetSituationGroupItems': 'SituationGroupItem', 'SituationGroupItem.GetItems': 'SituationItem'}

    def setUp(self):
        self.log = []
        story = Obj(GetName='Tu perro', GetDesc='Un perro fiel')
        steppe = Obj(GetNameNoTooltip='La Gran Estepa', GetTopCurrentPhase=Obj(GetName='Verano'), GetDesc='La estepa',
                     GetWindowName='the_great_steppe', GetID=9)
        struggle = Obj(GetNameNoTooltip='Lucha ibérica', GetCurrentPhase=Obj(GetName='Conflicto'), GetSummary='Iberia', GetID=4)
        none = Obj()
        items = [Obj(IsStoryCycle=True, IsSituation=False, IsStruggle=False, IsParticipant=True, GetStoryCycle=story,
                     GetSituation=none, GetStruggle=none),
                 Obj(IsStoryCycle=False, IsSituation=True, IsStruggle=False, IsParticipant=False, GetStoryCycle=none,
                     GetSituation=steppe, GetStruggle=none),
                 Obj(IsStoryCycle=False, IsSituation=False, IsStruggle=True, IsParticipant=True, GetStoryCycle=none,
                     GetSituation=none, GetStruggle=struggle)]
        groups = [Obj(GetGroupType=Obj(GetName='En curso'), GetItems=items), Obj(GetGroupType=Obj(GetName='Vacío'), GetItems=[])]
        self.h = harness(self, sl, self.CONTEXTS, {}, SituationListWindow=Obj(GetSituationGroupItems=groups),
                         IsDataModelEmpty=lambda model: not model,
                         ToggleGameViewData=lambda view, ident: self.log.append((view, ident)),
                         **environment(('situations',), []))
        with_toggle(self.h)
        self.h.e.environment['IsRightWindowOpen'] = True

    def test_groups_stories_situations_and_struggles(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'En curso (3).')
        self.assertEqual(h.speak('_down'), 'Tu perro.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Un perro fiel')
        self.assertEqual(h.speak('_down'), 'La Gran Estepa, fase actual: Verano.')
        h.press('confirm')
        self.assertEqual(self.log, [('the_great_steppe', 9)])
        self.assertEqual(h.speak('_down'), 'Lucha ibérica, fase actual: Conflicto, participas.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('struggle', 4))
        self.assertEqual(h.announce(), 'Ventana de la lucha: lectura pendiente.')
        # El grupo vacío se salta: al final se repite el último.
        self.assertEqual(h.speak('_down'), 'Lucha ibérica, fase actual: Conflicto, participas.')
        self.assertEqual(h.speak('_up'), 'La Gran Estepa, fase actual: Verano.')
        h.speak('_up')
        h.speak('_up')
        self.assertEqual(h.speak('confirm'), 'Plegado.')


class SituationTests(unittest.TestCase):
    CONTEXTS = {'Situation.GetSubRegions': 'SituationSubRegion',
                'Situation.GetTopSubRegion.GetParticipantGroups': 'SituationParticipantGroup',
                'SituationParticipantGroup.GetCharacters': 'Character'}

    def setUp(self):
        self.opened = []
        region = lambda name: Obj(GetNameNoTooltip=name, GetCurrentPhase=Obj(GetName='Invierno'), GetNextPhaseProgressDesc='Pronto')
        group = Obj(GetNameNoTooltip='Pastores', GetCharacters=[candidate('Temüjin', 8)], GetDescription='Nómadas')
        situation = Obj(GetNameNoTooltip='La Gran Estepa', GetTopCurrentPhase=Obj(GetName='Verano'), GetDesc='La estepa',
                        HasMultipleSubRegions=True, GetSubRegions=[region('Este'), region('Oeste')],
                        GetTopSubRegion=Obj(GetParticipantGroups=[group]))
        self.h = harness(self, st, self.CONTEXTS, {}, Situation=situation, **environment((), self.opened))
        with_toggle(self.h)
        self.h.e.values['aac_st_open'] = 'yes'

    def test_reads_phase_regions_and_participants(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'La Gran Estepa, fase actual: Verano.')
        self.assertEqual(h.speak('_down'), 'Este, fase actual: Invierno.')
        self.assertEqual(h.speak('_down'), 'Oeste, fase actual: Invierno.')
        self.assertEqual(h.speak('_down'), 'Pastores, 1 personaje.')
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        self.assertEqual(h.speak('_down'), 'Temüjin, 28 años, Cortesano, opinión +5.')
        h.press('confirm')
        self.assertEqual(self.opened, [8])

    def test_the_same_sheet_goes_into_five_windows(self):
        _, windows = st.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        self.assertEqual(len(windows), 5)
        for relative, text in windows.items():
            with self.subTest(relative=relative):
                root = next(r for f, r, _ in st.WINDOWS if f.removeprefix('game/') == relative)
                block = next(b for b in parse(text).children if b.get('name') == root)
                self.assertTrue(any(b.get('name') == 'aac_situation_sheet' for b in block.descendants()))


class RealWindowTests(unittest.TestCase):
    def test_new_windows_adapt_audit_and_parse(self):
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        for module in MODULES:
            with self.subTest(module=module.__name__):
                hud_out, windows = module.build(GAME, hud, SESSION, BINDINGS)
                self.assertIn(f'{module.SHEET.root_widget}_release', hud_out)
                for text in windows.values():
                    parse(text)
                source = (GAME / module.SOURCE).read_text(encoding='utf-8-sig')
                self.assertEqual(module.SHEET.audit(source, GUI, BINDINGS), [])

    def test_manifest_entries_are_decoded(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                contract = module.contract()
                entry = campaign_sheets.manifest_entry(module.SPEC, contract)
                decoder = Decoder(SESSION, {}, sheets={module.SHEET.window: entry})
                category = next(iter(contract['categories']))
                wire = (f'Running console command: help help {module.SPEC.protocol}|{SESSION}|g|r|category|0|{category}|scalar|-1|0'
                        '|AAC_CATEGORY|Categoría|AAC_TAB||AAC_TEXT|Dato|AAC_END|').encode()
                item = decoder.feed(wire)[0]
                self.assertEqual(decoder.errors, [])
                self.assertEqual(item.speech, 'Categoría. Dato.')

    def test_beating_windows_clear_their_seen_flag_on_return_to_menu(self):
        names = campaign_sheets.variables()
        for name in ('aac_ia_seen', 'aac_mg_seen', 'aac_gd_seen', 'aac_ia_jump0', 'aac_fa_tf_0', 'aac_sl_fold_0',
                     'aac_st_fold_0'):
            self.assertIn(name, names)


if __name__ == '__main__':
    unittest.main()


class CompanionTests(unittest.TestCase):
    def run_companion(self, log_text: bytes, extra: dict | None = None):
        import json
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch
        import main
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            log = directory / 'debug.log'
            log.write_bytes(b'')
            entry = campaign_sheets.manifest_entry(ia.SPEC, ia.contract())
            manifest = directory / 'manifest.json'
            manifest.write_text(json.dumps(dict(session=SESSION, controls=[], sheets={ia.SHEET.window: entry}, windows={'campaign': [''], **campaign_sheets.parents()},
                                                character_sheet={'enabled': True, 'categories': {'identity': 'fixed'}}, **(extra or {}))),
                                encoding='utf-8')
            # La compañera lee desde el final del registro: se escribe en la primera vuelta.
            pending = [log_text]

            def alive():
                if pending:
                    log.write_bytes(pending.pop())
                return next(turns, False)
            turns = iter((True,) * 6)
            clock = iter(range(0, 1000, 2))
            spoken = []
            process = SimpleNamespace(alive=alive, foreground=lambda: True, close=lambda: None)
            speech = SimpleNamespace(say=lambda text, interrupt=True: spoken.append(text), silence=lambda: None, close=lambda text: None)
            keyboard = SimpleNamespace(drain=lambda: [], close=lambda: None, event_navigation=True)
            with patch.object(main, 'GameProcess', return_value=process), patch.object(main, 'Speech', return_value=speech), \
                    patch.object(main, 'KeyboardTrace', return_value=keyboard), patch.object(main.time, 'sleep'), \
                    patch.object(main.time, 'monotonic', side_effect=lambda: float(next(clock))):
                main.run(log, manifest, 1, False, directory / 'reader.jsonl')
            rows = [json.loads(line) for line in (directory / 'reader.jsonl').read_text(encoding='utf-8').splitlines()]
            return rows, spoken

    def test_character_sheet_under_an_interaction_is_not_reported_silent(self):
        """Run 7cfbfa4b: una pista abrió F1 y la interacción encima; se dijo «La ficha de personaje no respondió»."""
        message = (f'[02:31:08][D][console.cpp:1164]: Running console command: help help AACB1|{SESSION}|g|r|open|0|interaction'
                   '|scalar|-1|0|AAC_CATEGORY|Comenzar conjura|AAC_TAB||AAC_TEXT|Comenzar conjura, a Stigand|AAC_END| x\n')
        marker = '[02:31:08][D][character_window.cpp:1040]: Open character\n'
        rows, spoken = self.run_companion((message + marker).encode('utf-8'))
        self.assertIn('Comenzar conjura, a Stigand.', spoken)
        self.assertFalse(any(row['event'] == 'character_sheet_unconfirmed' for row in rows))

    def test_silent_character_sheet_is_still_reported(self):
        marker = '[02:31:08][D][character_window.cpp:1040]: Open character\n'
        rows, spoken = self.run_companion(marker.encode('utf-8'))
        self.assertTrue(any(row['event'] == 'character_sheet_unconfirmed' for row in rows))


class LocateTests(CompanionTests):
    def test_locate_is_said_again_after_campaign(self):
        """0.7.5: Ctrl+Intro en la ubicación de F1 dice «Cámara en …» y el cierre de la ficha («Campaña.») lo cortaba
        (run 1e2b6fb0); la repetición usó un atributo que Item no tiene y cerró la compañera (run cf26df54)."""
        locate = (f'[02:31:08][D][console.cpp:1164]: Running console command: help help AACP1|{SESSION}|g|r|locate|focus|1593'
                  '|c_west_riding|-|none|none|none|AAC_NAME|Riding Oeste|AAC_CULTURE|anglosajona|AAC_FAITH|Calcedonianismo'
                  '|AAC_HOLDER|Jarl Halfdan|AAC_NEIGHBOR||AAC_NEIGHBOR_HOLDER||AAC_END| x\n')
        campaign = (f'[02:31:09][D][console.cpp:1164]: Running console command: help help AACE1|{SESSION}|gg|rr|campaign|campaign'
                    '|-1|0|0|0|1|AAC_TEXT|Campaña|AAC_DESCRIPTION||AAC_END| x\n')
        rows, spoken = self.run_companion((locate + campaign).encode('utf-8'), dict(
            province_navigation={'enabled': True}, event_accessibility={'surfaces': ['campaign', 'event']}))
        self.assertFalse(any(row['event'] == 'companion_error' for row in rows), rows[-3:])
        said = [s if isinstance(s, str) else getattr(s, 'text', s) for s in spoken]
        located = 'Cámara en Riding Oeste. Cultura: anglosajona. Rito: Calcedonianismo. Gobernante: Jarl Halfdan.'
        self.assertEqual(said[-2:], ['Campaña.', located], spoken)
        self.assertTrue(any(row['event'] == 'province_locate_requeued' for row in rows))
