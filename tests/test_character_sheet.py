"""Ficha de personaje F1 (0.2.9): foco, categorías, filas, pestañas nativas y AACF1."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME
import character_sheet as cs
from character_sheet_model import CharacterSheetMessage, SheetOpenWatch, parse_sheet
import character_sheet_model as csm
from event_accessibility import OUTBOXES, campaign_emitter, frontend
from gui_source import parse
from protocol import Decoder
from test_gui_diagnostics import GuiEvaluator

SESSION = 'sheet-test'
CATEGORIES = cs.contract()['categories']
ROW_SEGMENTS = {s.key for c in cs.CATEGORIES for s in c.segments if isinstance(s, cs.Rows)}


def number(value):
    if isinstance(value, str):
        match = re.fullmatch(r'\((?:int32|CFixedPoint)\)(-?\d+)', value)
        return int(match.group(1)) if match else value
    return value


class Obj:
    """Objeto del motor con atributos explícitos; un nombre ausente es un error de la prueba."""
    def __init__(self, **values):
        self.__dict__.update(values)
        self.__dict__.setdefault('Self', self)

    def __getattr__(self, name):
        raise AttributeError(f'Atributo no simulado: {name}')


# 0.8.2: iconos de estado del retrato de cada persona (courtier_item.STATUS), todos apagados salvo que la prueba los encienda.
STATUS = dict(GetPlayerDynastyRelationFrame=9, GetPlayerDynastyRelationTooltip='Miembro de tu dinastía', IsTraveling=False,
              IsPuppetOf=lambda other: False, IsIncapable=False, CanBePunished=False, PlayerHasHooksOrHookableSecrets=False,
              HookTooltip='Tienes un gancho fuerte', IsMyPowerfulVassal=False, GetPowerfulVassalTooltip='Vasallo poderoso',
              IsTributaryOf=lambda other: False, IsAcclaimedKnight=False, IsHouseHead=False, IsVassalOf=lambda other: False,
              GetHouse=Obj(IsPowerful=False, IsDominant=False), GetDynastyHeadRelationFrame=lambda flag: 9,
              GetDynastyHeadRelationTooltip='', GetPlayableFrameTooltip='Es tu heredero jugable', IsImprisoned=False,
              GetImprisonedBy=Obj(GetUINameNoTooltip=''), HasLandedTitles=False, ShouldShowDreadEffectIcon=False,
              GetPlayerDreadEffectTooltip='', IsAwayFromHome=False)


def character(identifier, name, age, **extra):
    values = dict(GetID=identifier, GetUINameNoTooltip=name, GetUINameNotMeNoTooltip=name, GetAge=age,
                  IsValid=True, IsAlive=True, IsFemale=False, IsLocalPlayer=False, IsPlayer=False, IsHostage=False,
                  GetOpinionOf=lambda other: extra.get('opinion', 0),
                  GetCulture=Obj(GetNameNoTooltip='noruega'), GetRite=Obj(GetAdjectiveNoTooltip='cristiana romana', Self='rito'),
                  GetRelationToString=lambda other: extra.get('relation', ''),
                  GetRelationToStringExtended=lambda other: 'relación extendida',
                  GetOpinionHeadingText=lambda other: 'Opinión sobre ti:', GetOpinionBreakdownText=lambda other: 'Amistad +10',
                  IsPowerfulVassal=False, RealmSize=0, GetPrimaryTitle=Obj(GetTierFrame=3, GetNameNoTooltip='Condado de Agder'),
                  GetLiege=Obj(IsLocalPlayer=False, IsValid=False), GetSuzerain=Obj(IsLocalPlayer=False, IsValid=False),
                  **STATUS)
    values.update({k: v for k, v in extra.items() if k not in ('opinion', 'relation')})
    return Obj(**values)


INVALID = Obj(IsValid=False, IsAlive=False, IsLocalPlayer=False, GetUINameNoTooltip='', GetAge=0, GetID=0,
              GetOpinionOf=lambda other: 0)
# 0.7.9: niveles de legitimidad 0…5 con su umbral, efectos y nombre (legitimacy_level_N de 00_legitimacy_values.txt).
THRESHOLDS = (0, 60, 140, 240, 480.4, 600)
LEGITIMACY_LEVELS = [Obj(GetIndex=i, Self=f'nivel {i}', GetThreshold=lambda c, t=t: t, GetModifierDesc=f'+{i} % de impuestos',
                         GetOnLevelEnteredDesc=lambda c: '') for i, t in enumerate(THRESHOLDS)]
FLAVORS = {f'nivel {i}': name for i, name in enumerate(('Ilegítimo', 'Pretendiente', 'Reconocido', 'Legítimo', 'Auténtico',
                                                       'Ordenado'))}


class Recorder(Obj):
    """Objeto cuyas llamadas sin argumentos del motor (PanCameraTo, Close) se anotan en «calls»."""
    def __getattr__(self, name):
        if name in self.__dict__.get('_actions', ()):
            self.__dict__['_calls'].append(name)
            return None
        return super().__getattr__(name)


def location(calls, province=3311, land=True, name='Niðaróss'):
    """0.7.5: ubicación del personaje de la ficha (provincia de tierra o de mar)."""
    title = Obj(IsValid=land, GetKey='b_nidaros' if land else '')
    coa = Obj(GetNameWithUnderlyingNoTooltip='Niðaróss', GetSpecialDescription='', GetRankConcept='Baronía',
              GetCOADefaultTooltip='Titular: tú')
    return Recorder(GetName=name, GetID=province, IsValid=True, GetTitle=title, GetCoATitle=coa,
                    _actions=('PanCameraTo',), _calls=calls)


def player_locations():
    return dict(GetCapitalLocation=Obj(IsValid=True, GetID=3300), GetCurrentLocation=Obj(IsValid=True, GetID=3300))


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.e = GuiEvaluator()
        self.opened = []
        self.calls = []
        self.tab = ''
        self.player = character(7, 'tú', 51, IsLocalPlayer=True)
        self.children = [character(10 + i, f'Hijo {i}', 20 + i, opinion=100 - i) for i in range(3)]
        self.lists = {'CharacterWindow.GetChildren': self.children, 'CharacterWindow.GetParents': [],
                      'CharacterWindow.GetTraitArrays.GetPersonalityTraits': ['Valiente', 'Codicioso'],
                      'CharacterWindow.GetTraitArrays.GetTraits': ['Estratega'],
                      'CharacterWindow.GetTitles': [], 'CharacterWindow.GetClaims': ['c_x'],
                      'CharacterWindow.GetDiplomacyItems': [], 'CharacterWindow.GetTimedModifiers': []}
        self.window_character = self.make_character(1066, 'Rey Haraldr IV «Hardrada» de Noruega')
        self.e.environment.update(
            HasGameStartedForTheFirstTime=True, GameHasMultiplePlayers=False, IsPauseMenuShown=False,
            IsCenterWindowOpen=False, IsInteractionConfirmationWindowOpen=False, IsMapInteractionConfirmationWindowOpen=False,
            IsRightWindowOpen=False, IsRightSubwindowOpen=False, IsRightWindowNoSidebarOpen=False,
            IsFullScreenWindowOpen=False, IsLeftWindowOpen=False,
            IsAltDown=False, IsCtrlDown=False, IsShiftDown=False, HasViewHistory=False,
            IsGameViewOpen=lambda view: False,
            IntToString=lambda v: str(number(v)), UIntToString=str, FixedPointToInt=lambda v: int(v),
            GreaterThan_int32=lambda a, b: number(a) > number(b), GreaterThanOrEqualTo_int32=lambda a, b: number(a) >= number(b),
            EqualTo_int32=lambda a, b: number(a) == number(b), NotEqualTo_int32=lambda a, b: number(a) != number(b),
            Add_int32=lambda a, b: number(a) + number(b), Subtract_int32=lambda a, b: number(a) - number(b),
            GreaterThan_CFixedPoint=lambda a, b: number(a) > number(b),
            # 0.7.9: niveles, umbrales y redondeo (gui_expr.whole).
            LessThan_int32=lambda a, b: number(a) < number(b), Min_int32=lambda a, b: min(number(a), number(b)),
            Abs_int32=abs, Divide_int32=lambda a, b: number(a) // number(b), Modulo_int32=lambda a, b: number(a) % number(b),
            Multiply_CFixedPoint=lambda a, b: a * number(b), Subtract_CFixedPoint=lambda a, b: number(a) - number(b),
            EqualTo_CFixedPoint=lambda a, b: number(a) == number(b),
            GetPrestigeLevelName=lambda level: ('Desacreditado', 'Consolidado', 'Distinguido', 'Ilustre')[level],
            GetPietyLevelName=lambda level: ('Pecador', 'Obediente', 'Fiel', 'Sirviente devoto')[level],
            GetInfluenceLevelName=lambda level: 'Irrelevante',
            GetDataModelSize=len, GetNullCharacterDataModel=lambda n: [None] * min(5, number(n)), Localize=lambda key: {'CV_DIPLOMACY': 'Diplomacia', 'CV_TAB_FAMILY': 'Familia',
                                                       'CV_CHILDREN_HEADING': 'Hijos (3)', 'PARENTS': 'Progenitores'}.get(key, key),
            ObjectsEqual=lambda a, b: a is b, GetRelation=lambda key: key, IsNomad=lambda c: False,
            GetPlayer=Obj(GetPlayerHeir=None, MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), GetStressLevel=1, GetStress=60, StressLevelEffect='',
                          StressProgressDesc='Faltan 40 puntos', GetOpinionOf=lambda other: 0, **player_locations()),
            OpenGameViewData=lambda view, target: self.opened.append((view, target)),
            GetMaxStress=100, DefaultOnCoatOfArmsClick=self.opened.append, StringIsEmpty=lambda v: v == '',
            DefaultOnCharacterClick=self.opened.append,
            CharacterWindow=self.make_window())

    def make_character(self, identifier, name):
        return character(identifier, name, 51, IsLocalPlayer=True, IsPlayer=True, IsDeadAndValid=False,
            GetDeathOrBirthDateInfo='Nació en 1015', GetHealthInfo='Salud: buena', GetHumanName='Alfred',
            GetAIPersonalityNoTooltip='', GetSexuality='heterosexual', HasDynasty=True,
            GetHouse=Obj(GetBaseNameNoTooltip='Yngling', GetID=77, IsPlayerMember=True,
                         HasHouseRelationWith=lambda other: False),
            IsHouseHead=True, IsDynast=True, IsLegitimateMemberOfHouse=True,
            GetDynasty=Obj(GetBaseNameNoTooltip='Yngling', GetPrestigeLevelProgressTooltip='Faltan 500'), IsImprisoned=False,
            GetImprisonedBy=INVALID, GetCurrentLocation=location(self.calls), GetProwess=23,
            GetProwessBreakdown='desglose', GetDread=0, HasLandedTitles=True, GetDreadBreakdown='temor',
            GetPlayerHeir=character(30, 'Magnús', 18, opinion=100),
            GetPrimaryTitle=Obj(GetHeir=INVALID, GetNameNoTooltip='Reino de Noruega', HasFaction=False, GetTierFrame=4,
                                GetSuccessionResultTypeName='Gavelkind', GetSuccessionResultTypeDesc='Se reparte entre los hijos.'),
            GetLiegeEvenWhenDead=INVALID, GetSuzerain=INVALID, HasSuzerain=False, GetReligiousSuperior=INVALID,
            IsRuler=True, GetHomeCourt=INVALID, Custom=lambda key: {'GetCourtierPlural': 'cortesanos'}.get(key, 'Señorío feudal'), GetLocationDesc='',
            GetGovernment=Obj(GetName='Feudal', HasGovernmentFlag=lambda flag: False, GetDescription='Gobierno basado en vasallos.',
                              HasRule=lambda rule: False), GetGold=505,
            GetGoldTooltipWithBalance='oro', HasTreasury=False, GetTreasury=0, GetTreasuryTooltipWithBalance='',
            GetPrestige=1200, GetPrestigeTooltipWithBalance='', GetPiety=1400, GetPietyTooltipWithBalance='',
            GetDomicile=Obj(GetHerd=0, GetHerdBreakdown=''), GetInfluence=0, GetInfluenceTooltipWithBalance='',
            # 0.7.9: el tooltip completo de legitimidad (umbrales, efectos y expectativas de los vasallos).
            GetLegitimacyLevel=LEGITIMACY_LEVELS[3], GetLegitimacyType=Obj(
                GetLevels=[0] * 6, GetFlavorName=lambda level: FLAVORS[level], GetName='Rango de conde',
                GetMaxLegitimacy=lambda c: 1000), ShouldShowLegitimacy=True,
            GetMonthlyLegitimacy='+0,5/mes', HasVassals=True,
            GetAveragePowerfulVassalLegitimacyExpectation=LEGITIMACY_LEVELS[4],
            GetAverageVassalLegitimacyExpectation=LEGITIMACY_LEVELS[2],
            GetPrestigeLevel=2, GetPietyLevel=3, GetInfluenceLevel=0,
            HasBarterGoods=False, GetCurrency=lambda key: 0, GetBarterGoodsTooltipWithBalance='',
            GetDomainSize=5, GetDomainLimit=6, GetDomainLimitTooltip='', GetMaxSpouses=1, GetMaxConsorts=0, GetDefaultRealmFlagTooltipPrimaryTitleClickInfo='Reino de Noruega. Clic para ver',
            CalcUnusedSecondarySpouseSlots=0, IsAdult=True, GetLiege=INVALID,
            # 0.4.3: enfoque del elemento «Estilo de vida» de Identidad.
            GetFocus=Obj(IsValid=True, GetNameNoTooltip='Asuntos exteriores'), PlayerCanManageFocus=True,
            GetTotalPerkPoints=1, HasKillsKnownTo=lambda other: False, GetNumberOfKillsKnownTo=lambda other: 0,
            # 0.5.13: idiomas, legitimidad, cultura y «Encontrar cónyuge».
            GetKnownLanguages=['irlandés', 'latín'], GetKnownLanguagesString='irlandés, latín',
            MakeScope=Obj(ScriptValue=lambda key: {'current_extra_languages': 1, 'language_soft_cap': 2}[key]),
            GetLegitimacy=377,
            ShouldShowDreadEffectIconFor=lambda other: True, GetDreadEffectTooltipFor=lambda other: 'Temor: +5 de opinión',
            # 0.7.3: el icono de temor del recuadro de opinión del retrato principal.
            ShouldShowDreadEffectIcon=False, GetPlayerDreadEffectTooltip='',
            GetPlayerSuccessionResultTypeName='Primogenitura', GetPlayerSuccessionResultTypeDesc='Hereda el hijo mayor.',
            HasCustomFallbackSuccession=True, GetFallbackSuccessionTitle=Obj(IsValid=False, GetName=''),
            GetFallbackSuccessionCharacter=Obj(GetShortUIName='Magnús'),
            IsConcubine=False, IsPlayerInteractionValid=lambda key: True, IsPlayerInteractionShown=lambda key: True,
            GetPlayerInteractionTooltip=lambda key: 'Buscar cónyuge. Sin bloqueos.',
            OpenPlayerInteraction=lambda key: self.opened.append(key))

    def make_window(self):
        sheet = self
        return Recorder(_actions=('Close',), _calls=sheet.calls, GetCharacter=sheet.window_character, IsTabShown=lambda tab: tab == sheet.tab,
                   GetTabItemsCount=lambda tab: 10, GetSecondaryCharater=character(20, 'Ellisif', 40, opinion=-4),
                   GetSecondaryText='Cónyuge', ShouldShowSecondary=True, ShowMarriageIcon=True, GetMarriageIconTooltip='Matrimonio matrilineal', HasLiegeEvenWhenDead=False, GetCourtOwner=INVALID,
                   GetCachedMilitaryStrengthText='4728', GetMilitaryStrengthTooltip='Levas: 3000',
                   GetCurrentSoldiers=4200, GetMaxSoldiers=5000, GetMenAtArmsSubjectRecruitmentPotentialTooltip='',
                   GetTraitArrays=Obj(GetPersonalityTraits=sheet.lists['CharacterWindow.GetTraitArrays.GetPersonalityTraits'],
                                      GetTraits=sheet.lists['CharacterWindow.GetTraitArrays.GetTraits']),
                   GetSkills=[Obj(GetName='Diplomacia', GetValue=8, GetSkillBreakdownTooltip='base 8')],
                   GetTitles=sheet.lists['CharacterWindow.GetTitles'], GetClaims=sheet.lists['CharacterWindow.GetClaims'],
                   GetDiplomacyItems=sheet.lists['CharacterWindow.GetDiplomacyItems'],
                   GetTimedModifiers=sheet.lists['CharacterWindow.GetTimedModifiers'],
                   GetParents=sheet.lists['CharacterWindow.GetParents'], GetGrandparents=[],
                   GetSecondarySpouses=[], GetConcubines=[], GetChildren=sheet.children, GetSiblings=[],
                   GetRelationsOfType=lambda relation: [], CalcUnusedRelationSlots=lambda relation, n: 2,
                   GetCourt=Obj(GetList=[]), GetVassals=Obj(GetList=[]), GetReligiousSubordinates=Obj(GetList=[]),
                   CanClickFocusButton=True, GetFocusButtonTooltip='Clic para ver el estilo de vida')

    # --- utilidades del simulador ---
    def blocks(self, source):
        return {b.get('name'): b for b in parse(source).descendants() if b.get('name')}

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

    def state(self, blocks, name):
        return blocks[name]

    def claim(self):
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.window = self.blocks(cs.window_widgets(SESSION))
        self.hud = self.blocks(cs.hud_widgets(SESSION))
        # El _show nativo de character_window marca la apertura; el HUD toma el foco.
        self.e.values['aac_cs_open'] = 'yes'
        self.execute(self.hud['aac_cs_release_step'])
        self.assertTrue(self.evaluate(self.window['aac_character_sheet'].get('visible')))
        self.observe()

    def observe(self):
        """Un pulso del observador y uno del ciclo de categorías (ambos visibles con el foco)."""
        self.execute(self.window['aac_cs_observe_step'])
        self.assertTrue(self.evaluate(self.window['aac_cs_work'].get('visible')))
        self.execute(self.window['aac_cs_work_step'])

    def press(self, name, **modifiers):
        button = self.window[name]
        context = {'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False, **modifiers}
        self.assertTrue(self.evaluate(button.get('enabled'), **context), name)
        self.execute(button, 'onclick', **context)

    def rows(self, segment):
        widget = self.window[f'aac_cs_{segment}']
        model = self.lists.get(widget.get('datamodel')[1:-1], None)
        if model is None:
            model = self.evaluate(widget.get('datamodel'))
        return widget, model

    def row_context(self, segment, index):
        _, model = self.rows(segment)
        item = model[index]
        context = {'PdxGuiWidget': Obj(GetIndexInDataModel=index)}
        if segment.startswith('traits'):
            context.update(Trait=Obj(GetNameNoTooltipWithDefault=lambda c, name=item: name,
                                     GetFullDescription=lambda c, r, name=item: f'Descripción de {name}'),
                           Character=self.window_character)
        elif segment == 'skills_rows':
            context.update(SkillItem=item)
        elif segment == 'modifiers_rows':
            context.update(ModifierItem=Obj(GetName=item, GetStaticModifier=Obj(GetDescWithEffects=f'Efectos de {item}')))
        elif segment == 'titles_rows':
            context.update(TitleItem=Obj(GetTitle=item), Title=item)
        elif segment == 'claims_rows':
            context.update(Claim=Obj(GetTitle=Obj(GetNameNoTooltip='Condado de X', GetHolder=INVALID), GetTooltip='derecho'))
        elif segment == 'diplomacy_rows':
            clicks = self.opened

            class Item(Obj):
                @property
                def OnClick(self):
                    clicks.append('war-view')
            context.update(DiplomacyItem=Item(GetTooltip=item['tip'], GetInfo=item['info'], HasWarScore=item.get('war', False)),
                           Character=item['who'])
        else:
            context.update(Character=item)
        return context

    def press_row(self, segment, index, direction, **modifiers):
        context = {**self.row_context(segment, index), 'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False, **modifiers}
        button = self.window[f'aac_cs_{segment}_{direction}']
        self.assertTrue(self.evaluate(button.get('enabled'), **context))
        self.execute(button, 'onclick', **context)

    def publish(self):
        """Ejecuta el único productor visible y decodifica su mensaje."""
        live = []
        for name, block in self.window.items():
            if not (name.endswith('_publish') or name.startswith('aac_cs_empty_')) or block.kind != 'widget':
                continue
            # 0.6.5: la lista de cortesanos es anidada (tres líneas por personaje); se prueba en test_courtier_item.
            if name.startswith(('aac_cs_court_rows', 'aac_cs_filter_')):
                continue
            # 0.3.6: el detalle (Mayús+V) tiene su propio productor «…_detail_publish».
            segment = name[len('aac_cs_'):-len('_publish')].removesuffix('_detail')
            if segment in ROW_SEGMENTS:
                _, model = self.rows(segment)
                for index in range(len(model)):
                    context = self.row_context(segment, index)
                    if self.evaluate(block.get('visible'), **context):
                        live.append((block, context))
            elif self.evaluate(block.get('visible')):
                live.append((block, {}))
        self.assertLessEqual(len(live), 1, [b.get('name') for b, _ in live])
        if not live:
            return None
        block, context = live[0]
        step = next(b for b in block.children if (b.get('name') or '').endswith('_step'))
        before = self.e.values.get(cs.OUTBOX)
        self.execute(step, **context)
        wire = self.e.values.get(cs.OUTBOX)
        if wire == before:
            return None
        decoder = Decoder(SESSION, {}, character_sheet=CATEGORIES)
        items = decoder.feed(('Running console command: ' + wire).encode())
        self.assertEqual(decoder.errors, [])
        return items[0]

    # --- pruebas ---
    def test_claim_takes_focus_and_announces_sheet(self):
        self.claim()
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.assertEqual(self.e.values['aac_stack'], 'campaign>character_sheet')
        item = self.publish()
        self.assertIsInstance(item, CharacterSheetMessage)
        self.assertEqual(item.speech, 'Rey Haraldr IV «Hardrada» de Noruega. 51 años.')
        # Sin cambios no se repite.
        self.assertIsNone(self.publish())

    def test_down_skips_unavailable_and_alt_v_repeats(self):
        self.claim()
        self.publish()
        self.press('aac_cs_down')
        self.assertEqual(self.publish().text, 'Salud: buena')
        self.press('aac_cs_down')  # «death» no está disponible
        self.assertEqual(self.e.values['aac_cs_cursor'], 'relation')
        self.publish()
        self.assertIsNone(self.publish())
        self.press('aac_cs_repeat', IsAltDown=True)
        self.assertEqual(self.publish().speech, 'Sin relación contigo.')

    def test_house_and_dynasty_open_the_house_window_with_enter(self):
        # 0.5.7: Intro sobre «Casa» o «Dinastía» abre la ventana de casa y dinastía (el clic del escudo nativo).
        self.claim()
        self.publish()
        seen = {}
        while self.e.values['aac_cs_cursor'] != 'dynasty':
            self.press('aac_cs_down')
            item = self.publish()
            if item:
                seen[self.e.values['aac_cs_cursor']] = item.text
        self.assertEqual(seen['house'], 'Casa: Yngling, cabeza de la casa, cabeza de la dinastía. Intro para abrir')
        self.assertEqual(seen['dynasty'], 'Dinastía: Yngling. Intro para abrir')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'dynasty')
        clicked = []
        self.e.environment['DefaultOnHouseCoatOfArmsClick'] = clicked.append
        self.press('aac_cs_dynasty_open0')
        self.assertEqual(clicked, [77])

    def test_other_character_says_opinion_of_you_with_breakdown_and_dread(self):
        """0.7.3: el recuadro de opinión del retrato principal (Jarl Ivar, −29) en el primer elemento de Identidad."""
        ivar = self.window_character
        ivar.IsLocalPlayer = ivar.IsPlayer = False
        ivar.GetOpinionOf = lambda other: -29
        self.claim()
        self.assertEqual(self.publish().speech,
                         'Rey Haraldr IV «Hardrada» de Noruega. 51 años. Opinión hacia ti: -29.')
        self.press('aac_cs_detail', IsShiftDown=True)
        self.assertEqual(self.publish().speech, 'Nació en 1015. Opinión sobre ti: Amistad +10')
        ivar.ShouldShowDreadEffectIcon, ivar.GetPlayerDreadEffectTooltip = True, 'Te teme: +15 de opinión'
        self.assertEqual(self.read('identity', 'name', True).speech,
                         'Nació en 1015. Opinión sobre ti: Amistad +10. Te teme: +15 de opinión')
        # Muerto no tiene opinión, como el recuadro nativo.
        ivar.IsAlive, ivar.IsDeadAndValid = False, True
        self.assertEqual(self.read('identity', 'name').speech,
                         'Rey Haraldr IV «Hardrada» de Noruega. 51 años (muerto).')

    def test_shift_v_reads_detail(self):
        self.claim()
        self.publish()
        self.press('aac_cs_detail', IsShiftDown=True)
        item = self.publish()
        self.assertTrue(item.detail)
        self.assertEqual(item.speech, 'Nació en 1015')

    def test_lifestyle_element_and_ctrl_shift_l(self):
        """0.4.3: «Estilo de vida» en Identidad y Ctrl+Mayús+L hacen el clic del botón nativo."""
        self.claim()
        self.publish()
        self.e.values['aac_cs_cursor'] = 'focus'
        self.assertEqual(self.publish().speech, 'Estilo de vida: Asuntos exteriores, 1 don por desbloquear. Intro para abrir.')
        clicks = []
        window = self.e.environment['CharacterWindow']

        class Window(Obj):
            @property
            def OnClickFocusButton(self):
                clicks.append('focus')
        self.e.environment['CharacterWindow'] = Window(**window.__dict__)
        self.press('aac_cs_focus_key', IsCtrlDown=True, IsShiftDown=True)
        self.assertEqual(clicks, ['focus'])
        # Ctrl+L a secas es del modo de mapa de leyendas: la tecla de la hoja no actúa.
        context = {'IsAltDown': False, 'IsCtrlDown': True, 'IsShiftDown': False}
        self.assertFalse(self.evaluate(self.window['aac_cs_focus_key'].get('enabled'), **context))
        # Con el botón nativo deshabilitado se dice su motivo.
        self.e.environment['CharacterWindow'] = Window(**{**window.__dict__, 'CanClickFocusButton': False})
        self.press('aac_cs_focus_key_refused', IsCtrlDown=True, IsShiftDown=True)
        self.assertEqual(clicks, ['focus'])
        self.assertEqual(self.e.values['aac_cs_said'], 'Clic para ver el estilo de vida')

    def test_alt_d_toggles_the_native_diplomacy_view(self):
        """0.5.14: Alt+D hace los dos clics del botón «Diplomacia» y anuncia el estado previo; sin elementos dice el motivo."""
        self.claim()
        self.publish()
        state = {'expanded': False, 'toggles': 0, 'modes': []}
        window = self.e.environment['CharacterWindow']

        class Window(Obj):
            @property
            def AreDiplomacyExpanded(self):
                return state['expanded']

            @property
            def ToggleExpandedDiplomacy(self):
                state['expanded'] = not state['expanded']
                state['toggles'] += 1
        self.e.environment['CharacterWindow'] = Window(**window.__dict__)
        self.e.environment['SetMapMode'] = state['modes'].append
        context = {'IsAltDown': True, 'IsCtrlDown': False, 'IsShiftDown': False}
        # Sin elementos el botón nativo no existe: motivo, sin clics.
        self.press('aac_cs_diplomacy_key_refused', IsAltDown=True)
        self.assertEqual(self.e.values['aac_cs_said'], 'Este personaje no tiene elementos de diplomacia.')
        self.assertFalse(self.evaluate(self.window['aac_cs_diplomacy_key'].get('enabled'), **context))
        self.assertEqual(state['toggles'], 0)
        self.lists['CharacterWindow.GetDiplomacyItems'].extend([object(), object()])
        self.assertFalse(self.evaluate(self.window['aac_cs_diplomacy_key_refused'].get('enabled'), **context))
        self.press('aac_cs_diplomacy_key', IsAltDown=True)
        self.assertEqual((state['expanded'], state['modes']), (True, ['diplomatic_relations']))
        self.assertEqual(self.e.values['aac_cs_said'],
                         'Vista detallada de diplomacia abierta, 2 elementos. Mapa de relaciones diplomáticas. Alt+D la cierra.')
        self.press('aac_cs_diplomacy_key', IsAltDown=True)
        self.assertEqual((state['expanded'], state['modes']), (False, ['diplomatic_relations', 'realms']))
        self.assertEqual(self.e.values['aac_cs_said'], 'Vista detallada de diplomacia cerrada.')
        # Alt+D con otro modificador o sin el foco de F1 no actúa.
        for extra in ({'IsCtrlDown': True}, {'IsShiftDown': True}):
            self.assertFalse(self.evaluate(self.window['aac_cs_diplomacy_key'].get('enabled'), **{**context, **extra}))

    def test_hud_camp_button_cedes_alt_d_to_the_sheet(self):
        """0.5.14: el botón del campamento (atajo domicile, Alt+D) solo actúa fuera de F1."""
        adapted = cs.adapt_hud((GAME / 'game/gui/hud.gui').read_text(encoding='utf-8-sig'), SESSION)
        camp = next(b for b in parse(adapted).descendants() if b.get('name') == 'hud_camp_button')
        enabled = camp.get('enabled')
        self.assertEqual(camp.get('shortcut').strip('"'), 'domicile')
        self.assertFalse(self.evaluate(enabled, IsAltDown=True, IsCtrlDown=False, IsShiftDown=False,
                                       GetVariableSystem=Obj(HasValue=lambda key, value: True)))
        self.assertTrue(self.evaluate(enabled, IsAltDown=True, IsCtrlDown=False, IsShiftDown=False,
                                      GetVariableSystem=Obj(HasValue=lambda key, value: False)))

    def test_page_down_enters_rows_and_rows_cross_segments(self):
        self.claim()
        self.publish()
        # 0.5: «Modificadores y muertes» es la segunda categoría y siempre existe (vacía dice su aviso).
        self.press('aac_cs_next')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'empty:modifiers')
        self.assertEqual(self.publish().speech, 'Modificadores y muertes. Sin modificadores ni muertes.')
        self.press('aac_cs_next')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'traits_personality/0')
        self.assertEqual(self.publish().speech, 'Rasgos. Valiente. 1 de 2.')
        self.press_row('traits_personality', 0, 'down')
        self.assertEqual(self.publish().speech, 'Codicioso.')
        self.press_row('traits_personality', 1, 'down')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'traits_other/0')
        self.press_row('traits_other', 0, 'down')  # última fila: se queda
        self.assertEqual(self.e.values['aac_cs_cursor'], 'traits_other/0')
        self.press_row('traits_other', 0, 'up')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'traits_personality/1')
        self.press_row('traits_personality', 1, 'up')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'traits_personality/0')

    def test_modifiers_and_kills_share_the_second_category(self):
        """0.5: modificadores temporales y lista de muertes, entre Identidad y Rasgos."""
        self.assertEqual([c.key for c in cs.CATEGORIES[:3]], ['identity', 'modifiers', 'traits'])
        self.lists['CharacterWindow.GetTimedModifiers'].extend(['Resfriado', 'Bendecido'])
        self.window_character.HasKillsKnownTo = lambda other: True
        self.window_character.GetNumberOfKillsKnownTo = lambda other: 3
        self.claim()
        self.publish()
        self.press('aac_cs_next')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'modifiers_rows/0')
        self.assertEqual(self.publish().speech, 'Modificadores y muertes. Resfriado. 1 de 2.')
        self.press_row('modifiers_rows', 0, 'down')
        self.press_row('modifiers_rows', 1, 'down')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'kills')
        self.assertEqual(self.publish().text, 'Muertes: 3. Intro para abrir la lista')

    def test_page_skips_empty_categories_and_stops_at_edges(self):
        self.claim()
        self.press('aac_cs_previous')
        self.assertEqual(self.e.values['aac_cs_cursor'], 'name')
        self.assertEqual(self.publish().speech, 'Identidad. Rey Haraldr IV «Hardrada» de Noruega. 51 años.')
        for expected in ('modifiers', 'traits', 'skills', 'persons', 'realm', 'claims'):
            self.press('aac_cs_next')
            self.observe()
            self.assertEqual(self.e.values['aac_cs_cat'], expected)
        # Títulos y Diplomacia están vacíos; sin pestaña no hay más categorías.
        self.press('aac_cs_next')
        self.assertEqual(self.e.values['aac_cs_cat'], 'claims')
        self.assertEqual(self.publish().speech, 'Derechos. Condado de X. Título aún no creado. 1 de 1.')

    def read(self, category, cursor, detail=False):
        self.e.values['aac_cs_cat'], self.e.values['aac_cs_cursor'] = category, cursor
        self.e.values['aac_cs_detail'] = ''
        if detail:
            self.publish()
            self.press('aac_cs_detail', IsShiftDown=True)
        return self.publish()

    def test_location_publishes_map_tail_and_enter_goes_there(self):
        """0.7.5: la ubicación lleva la cola AACLOC para la compañera; Intro abre la propiedad y Ctrl+Intro cierra F1."""
        self.claim()
        item = self.read('identity', 'location')
        self.assertEqual(item.text, 'AACLOC~c~3300~3311~Ubicación: Niðaróss~Intro para ver la propiedad, Control Intro para ir al mapa')
        self.assertEqual(self.read('identity', 'location', True).speech,
                         'Niðaróss. Baronía título. Titular: tú. Intro para ver la propiedad.')
        self.press('aac_cs_location_open0')
        self.assertEqual(self.calls, ['PanCameraTo'])
        self.assertEqual(self.opened[-1][0], 'holding_view')
        self.assertEqual(self.e.values['aac_province_focus'], 'b_nidaros')
        self.assertNotEqual(self.e.values.get('aac_province_request'), 'locate')
        self.calls.clear()
        self.press('aac_cs_location_ctrl0', IsCtrlDown=True)
        self.assertEqual(self.calls, ['PanCameraTo', 'Close'])
        self.assertEqual(self.e.values['aac_province_request'], 'locate')

    def test_location_of_prisoner_without_capital_and_at_sea(self):
        """0.7.5: el encarcelado dice dónde está; sin capital el origen es tu ubicación; en el mar solo la cámara."""
        self.window_character.IsImprisoned = True
        self.window_character.GetImprisonedBy = character(40, 'Conde Ulf', 30)
        self.e.environment['GetPlayer'].GetCapitalLocation = INVALID
        self.claim()
        self.assertIsNone(self.read('identity', 'location'))
        self.assertEqual(self.read('identity', 'location_away').text,
                         'AACLOC~u~3300~3311~Encarcelamiento por Conde Ulf, en Niðaróss~'
                         'Intro para ver la propiedad, Control Intro para ir al mapa')
        self.window_character.GetCurrentLocation = location(self.calls, 9001, False, 'Mar del Norte')
        self.observe()
        self.assertEqual(self.read('identity', 'location_sea_away').text,
                         'AACLOC~u~3300~9001~Encarcelamiento por Conde Ulf, en Mar del Norte~Intro o Control Intro para mover la cámara')
        self.press('aac_cs_location_sea_away_ctrl0', IsCtrlDown=True)
        self.assertEqual(self.calls, ['PanCameraTo'])
        self.assertEqual(self.e.values['aac_cs_said'], 'En el mar: cámara movida')
        self.assertNotIn('holding_view', [o[0] for o in self.opened if isinstance(o, tuple)])

    def test_opinion_breakdown_succession_and_marriage_type(self):
        """0.5.13: Mayús+V da por qué tienen esa opinión, el tipo de heredero y el tipo de matrimonio."""
        self.claim()
        self.assertEqual(self.read('persons', 'spouse', True).speech,
                         'relación extendida. Opinión sobre ti: Amistad +10. Matrimonio matrilineal.')
        self.assertEqual(self.read('persons', 'player_heir', True).speech, 'relación extendida. Opinión sobre ti: Amistad +10.')
        self.window_character.GetPlayerHeir.GetRelationToStringExtended = lambda other: ''
        self.assertEqual(self.read('persons', 'player_heir', True).speech, 'Opinión sobre ti: Amistad +10.')
        self.assertEqual(self.read('realm', 'succession_player').text, 'Tipo de heredero jugable: Primogenitura')
        self.assertEqual(self.read('realm', 'succession_player', True).speech,
                         'Hereda el hijo mayor. Heredero de reserva: Magnús')
        self.assertEqual(self.read('realm', 'succession_title', True).speech,
                         'Se reparte entre los hijos. Heredero de reserva: Magnús')
        self.tab = 'family'
        self.observe()
        self.assertEqual(self.read('fam_children', 'fam_children_rows/0', True).speech,
                         'relación extendida. Opinión sobre ti: Amistad +10.')

    def test_status_icons_in_family_rows_and_key_persons(self):
        """0.8.2: los iconos de estado del retrato se dicen en la fila y su tooltip en Mayús+V."""
        self.children[0].__dict__.update(IsHostage=True, PlayerHasHooksOrHookableSecrets=True)
        self.e.environment['GetPlayer'].GetPlayerHeir = self.children[1]
        spouse = self.e.environment['CharacterWindow'].GetSecondaryCharater
        spouse.__dict__.update(IsAwayFromHome=True, GetPlayerDynastyRelationFrame=2)
        # El heredero de la fila «Heredero jugable» no repite su icono.
        self.e.environment['GetPlayer'].GetPlayerHeir = self.window_character.GetPlayerHeir
        self.claim()
        self.assertEqual(self.read('persons', 'spouse').text,
                         'Cónyuge: Ellisif, 40 años, pariente, lejos de casa. Opinión hacia ti: -4')
        self.assertEqual(self.read('persons', 'spouse', True).speech,
                         'relación extendida. Opinión sobre ti: Amistad +10. Matrimonio matrilineal. Miembro de tu dinastía. '
                         'Lejos de casa.')
        self.assertEqual(self.read('persons', 'player_heir').text, 'Heredero jugable: Magnús, 18 años. Opinión hacia ti: +100')
        self.e.environment['GetPlayer'].GetPlayerHeir = self.children[1]
        self.tab = 'family'
        self.observe()
        self.assertEqual(self.read('fam_children', 'fam_children_rows/0').text,
                         'Hijo 0, 20 años, rehén, con ganchos. Opinión hacia ti: +100')
        self.assertEqual(self.read('fam_children', 'fam_children_rows/0', True).speech,
                         'relación extendida. Opinión sobre ti: Amistad +10. Rehén: está en tu corte como rehén. '
                         'Tienes un gancho fuerte.')
        self.assertEqual(self.read('fam_children', 'fam_children_rows/1').text,
                         'Hijo 1, 21 años, heredero jugable. Opinión hacia ti: +99')
        # Los escalares con persona son perezosos: sin cónyuge no se evalúan sus iconos sobre un objeto nulo.
        names = {b.get('name') for b in parse(cs.window_widgets(SESSION)).descendants()}
        for key in ('spouse', 'player_heir', 'liege', 'jailer'):
            self.assertIn(f'aac_cs_{key}_lazy', names)

    def test_free_slots_open_their_interaction(self):
        """0.8.2: las casillas «+» de Cónyuges secundarios, Concubinato, Pupilos y Tutor son filas con Intro y tooltip."""
        self.window_character.__dict__.update(GetMaxSpouses=4, CalcUnusedSecondarySpouseSlots=3, GetMaxConsorts=3)
        self.e.environment['Localize'] = lambda key: {'marry_off_interaction': 'Encontrar cónyuge',
                                                      'find_concubine': 'Encontrar concubina/o',
                                                      'educate_child_interaction': 'Educar vástago',
                                                      'offer_ward_interaction': 'Ofrecer pupilo'}.get(key, key)
        self.claim()
        self.tab = 'family'
        self.observe()
        self.assertEqual(self.read('fam_secondary_spouses', 'fam_secondary_spouses_find').text,
                         'Casilla libre: Encontrar cónyuge. Huecos libres: 3. Intro para abrir')
        self.assertEqual(self.read('fam_secondary_spouses', 'fam_secondary_spouses_find', True).speech,
                         'Buscar cónyuge. Sin bloqueos.')
        self.press('aac_cs_fam_secondary_spouses_find_open0')
        self.assertEqual(self.opened, ['marry_off_interaction'])
        self.assertEqual(self.read('fam_concubines', 'fam_concubines_find').text,
                         'Casilla libre: Encontrar concubina/o. Intro para abrir')
        # Sin huecos no hay casilla, y con la interacción bloqueada Intro dice el motivo.
        self.window_character.CalcUnusedSecondarySpouseSlots = 0
        self.assertIsNone(self.read('fam_secondary_spouses', 'fam_secondary_spouses_find'))
        self.tab = 'relations'
        self.observe()
        self.assertEqual(self.read('rel_ward', 'rel_ward_educate').text,
                         'Casilla libre: Educar vástago. Huecos libres: 2. Intro para abrir')
        self.assertEqual(self.read('rel_ward', 'rel_ward_offer').text,
                         'Casilla libre: Ofrecer pupilo. Huecos libres: 2. Intro para abrir')
        self.window_character.IsPlayerInteractionValid = lambda key: False
        self.press('aac_cs_rel_ward_offer_open_refused')
        self.assertEqual(self.e.values['aac_cs_said'], 'Buscar cónyuge. Sin bloqueos.')
        # Otra persona: el juego no muestra la casilla y la sección vacía sigue diciendo los huecos.
        self.window_character.IsPlayerInteractionShown = lambda key: False
        self.assertIsNone(self.read('rel_ward', 'rel_ward_educate'))

    def test_faith_government_realm_and_titles(self):
        """0.5.13: detalle de fe y gobierno; el título del señorío y las filas de Títulos abren su ventana con Intro."""
        rite = Obj(GetAdjectiveNoTooltip='insular', Self='rito', GetNameNoTooltip='Rito insular', IsMain=True,
                   GetFaith=Obj(GetAdjective='cristiana'), GetHeadOfRite=Obj(IsValid=False, GetUINameNoTooltip=''),
                   GetDescription='Rito de las islas.')
        self.window_character.GetRite = rite
        self.e.environment['GetPlayer'].GetRite = rite
        title = Obj(GetID=901, GetNameNoTooltip='Condado de Desmond', GetCOADefaultTooltip='Condado. Clic para ver')
        self.lists['CharacterWindow.GetTitles'].append(title)
        self.window_character.GetPrimaryTitle.GetID = 900
        self.claim()
        self.assertEqual(self.read('skills', 'faith', True).speech,
                         'Rito insular. Rito principal de fe cristiana. Es tu rito. Cabeza del rito: nadie. Rito de las islas.')
        self.assertEqual(self.read('realm', 'government', True).speech, 'Gobierno basado en vasallos.')
        self.assertEqual(self.read('realm', 'realm_name').text, 'Reino de Noruega. Intro para abrir')
        self.assertEqual(self.read('realm', 'realm_name', True).speech, 'Reino de Noruega. Clic para ver')
        self.press('aac_cs_realm_name_open0')
        self.assertEqual(self.opened[-1], 900)
        self.assertNotIn('aún no tiene lectura', self.e.values.get('aac_cs_said', ''))
        self.assertEqual(self.read('titles', 'titles_rows/0', True).speech, 'Condado. Clic para ver')
        self.press('aac_cs_titles_rows_open0', **self.row_context('titles_rows', 0))
        self.assertEqual(self.opened[-1], 901)

    def test_stress_languages_legitimacy_culture_and_find_spouse(self):
        """0.5.13: lo que la ventana muestra con iconos y tooltips y F1 no leía."""
        self.window_character.GetCulture = Obj(
            GetNameNoTooltip='irlandesa', GetNumberOfCharacters=120, GetEthos=Obj(GetNameNoTooltip='Comunitario'),
            GetHeritage=Obj(GetNameNoTooltip='Gaélico'), GetLanguage=Obj(GetNameNoTooltip='Irlandés'),
            GetMartial=Obj(GetNameNoTooltip='Hombres de armas'))
        self.window_character.GetPrimaryTitle.HasFaction = False
        self.claim()
        self.assertEqual(self.read('identity', 'stress').text, 'Estrés: nivel 1, 60 de 100 puntos')
        self.assertEqual(self.read('identity', 'stress', True).speech, 'Faltan 40 puntos')
        self.assertEqual(self.read('identity', 'languages').text, 'Idiomas: irlandés, latín')
        self.assertEqual(self.read('identity', 'languages', True).speech,
                         'Idiomas conocidos: irlandés, latín. Límite de idiomas actual: 1 de 2.')
        self.bind_next_legitimacy_level()
        self.assertIn('Legítimo gobernante, 3 de 5.', self.read('realm', 'legitimacy', True).speech)
        self.assertIn('Etos: Comunitario. Herencia: Gaélico. Idioma: Irlandés. Tradición marcial: Hombres de armas',
                      self.read('skills', 'culture', True).speech)
        self.window_character.GetPlayerHeir = INVALID
        self.window_character.GetSecondaryCharater = INVALID
        self.e.environment['CharacterWindow'] = self.make_window()
        self.e.environment['CharacterWindow'].GetSecondaryCharater = INVALID
        self.assertEqual(self.read('persons', 'find_spouse').text, 'Encontrar cónyuge. Intro para buscar uno')
        self.assertEqual(self.read('persons', 'find_spouse', True).speech, 'Buscar cónyuge. Sin bloqueos.')
        self.press('aac_cs_find_spouse_open0')
        self.assertEqual(self.opened, ['marry_off_interaction'])

    def bind_next_legitimacy_level(self):
        """El datacontext_from_model del dato de legitimidad, como lo resolvería el motor: LegitimacyLevel es ese elemento."""
        tree = parse(cs.window_widgets(SESSION))
        [bound] = [b for b in tree.descendants() if b.kind == 'datacontext_from_model']
        self.assertEqual(bound.get('datamodel'), '[CharacterWindow.GetCharacter.GetLegitimacyType.GetLevels]')
        index = self.evaluate(bound.get('index'))
        self.e.environment['LegitimacyLevel'] = LEGITIMACY_LEVELS[index]
        return index

    def test_fame_devotion_legitimacy_and_soldiers(self):
        """0.7.9: nivel de fama y devoción (y su progreso para ti), tooltip completo de legitimidad y barra de soldados."""
        self.window_character.GetPrestigeTooltipWithBalance = 'Prestigio: 1200\n+1.1/mes\n\nNivel de fama: Distinguido'
        self.window_character.GetPietyTooltipWithBalance = 'Piedad: 1400'
        self.e.values['aac_level_prestige'] = '. Progreso a: Ilustre. Progreso: 600/1000 para el siguiente nivel de fama'
        self.e.values['aac_level_piety'] = ''
        self.claim()
        self.assertEqual(self.read('realm', 'prestige').text, 'Prestigio: 1200. Nivel de fama: Distinguido')
        self.assertEqual(self.read('realm', 'prestige', True).speech,
                         'Prestigio: 1200\n+1.1/mes\n\nNivel de fama: Distinguido. Progreso a: Ilustre. '
                         'Progreso: 600/1000 para el siguiente nivel de fama')
        self.assertEqual(self.read('realm', 'piety').text, 'Piedad: 1400. Nivel de devoción: Sirviente devoto')
        self.assertEqual(self.read('realm', 'piety', True).speech, 'Piedad: 1400')
        self.assertEqual(self.read('realm', 'military').text, 'Fuerza militar: 4728. Soldados: 4200 de 5000')
        self.assertEqual(self.read('realm', 'military', True).speech, 'Levas: 3000')
        self.assertEqual(self.read('realm', 'legitimacy').text, 'Legitimidad: nivel 3 de 5')
        self.assertEqual(self.bind_next_legitimacy_level(), 4)
        self.assertEqual(self.read('realm', 'legitimacy', True).speech,
                         'Legítimo gobernante, 3 de 5. Nivel de legitimidad para Rango de conde. Legitimidad: 377 de 1000. '
                         'Cambio mensual: +0,5/mes. Siguiente nivel: Auténtico, 4 de 5, necesita al menos 480 de legitimidad; '
                         'faltan 103. El nivel actual necesita al menos 240. Efectos: +3 % de impuestos. '
                         'Efectos del siguiente nivel: +4 % de impuestos. Legitimidad esperada media: vasallos poderosos: '
                         'Auténtico, 4 de 5; vasallos: Reconocido, 2 de 5. Por debajo de la legitimidad esperada por todos '
                         'los vasallos.')

    def test_other_character_without_progress_top_legitimacy_and_maa_potential(self):
        """0.7.9: el progreso es solo tuyo; en el nivel más alto no hay siguiente; sin vasallos no hay expectativas."""
        self.window_character.IsLocalPlayer = False
        self.window_character.GetPrestigeTooltipWithBalance = 'Prestigio: 1200'
        self.window_character.GetLegitimacyLevel = LEGITIMACY_LEVELS[5]
        self.window_character.HasVassals = False
        self.window_character.GetLegitimacy = 0
        self.e.values['aac_level_prestige'] = '. Progreso a: Ilustre'
        self.claim()
        self.assertEqual(self.read('realm', 'prestige', True).speech, 'Prestigio: 1200')
        self.assertEqual(self.bind_next_legitimacy_level(), 5)
        self.assertEqual(self.read('realm', 'legitimacy', True).speech,
                         'Ordenado gobernante, 5 de 5. Nivel de legitimidad para Rango de conde. Legitimidad: 0 de 1000. '
                         'Es el nivel más alto. El nivel actual necesita al menos 600. Efectos: +5 % de impuestos.')
        self.e.environment['CharacterWindow'].GetMenAtArmsSubjectRecruitmentPotentialTooltip = 'Arqueros nubios'
        self.e.environment['CharacterWindow'].GetMaxSoldiers = 0
        self.assertEqual(self.read('realm', 'military').text, 'Fuerza militar: 4728')
        self.assertEqual(self.read('realm', 'military', True).speech,
                         'Levas: 3000. Proporcionará acceso a hombres de armas nuevos si fuera tributario o vasallo tuyo: '
                         'Arqueros nubios')

    def test_allies_in_diplomacy_read_detail_and_open_sheet_with_enter(self):
        """0.5.13: Mayús+V da quién es el aliado e Intro abre su ficha; sin personaje (lucha), Intro no hace nada."""
        ally = character(55, 'Conde Richard', 48, opinion=12, GetMilitaryStrengthText='1200', HasLandedTitles=True,
                         GetPrimaryTitle=Obj(GetTierFrame=3, GetNameNoTooltip='Condado de Évreux'), HasDynasty=True,
                         GetHouse=Obj(GetBaseNameNoTooltip='Évreux'))
        ally.Self = ally
        struggle = Obj(IsValid=False)
        self.lists['CharacterWindow.GetDiplomacyItems'].extend([
            {'tip': 'Aliado con Conde Richard', 'info': 'Alianza por matrimonio', 'who': ally},
            {'tip': 'Lucha por la hegemonía', 'info': '', 'who': struggle}])
        self.e.environment['GetPlayer'] = Obj(MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), GetOpinionOf=lambda other: -3, **player_locations())
        self.claim()
        self.e.values['aac_cs_cat'], self.e.values['aac_cs_cursor'] = 'diplomacy', 'diplomacy_rows/0'
        self.assertEqual(self.publish().text, 'Aliado con Conde Richard')
        self.press_row('diplomacy_rows', 0, 'open')
        self.assertEqual(self.opened, [55])
        self.press('aac_cs_detail', IsShiftDown=True, **self.row_context('diplomacy_rows', 0))
        detail = self.publish().speech
        for part in ('Conde Richard, 48 años', 'Título principal: Condado de Évreux',
                     'Fuerza militar: 1200', 'Opinión hacia ti: +12', 'Tu opinión de esa persona: -3', 'Casa: Évreux',
                     'Intro para abrir su ficha'):
            self.assertIn(part, detail)
        context = {**self.row_context('diplomacy_rows', 1), 'IsAltDown': False, 'IsCtrlDown': False, 'IsShiftDown': False}
        self.assertFalse(self.evaluate(self.window['aac_cs_diplomacy_rows_open'].get('enabled'), **context))

    def test_war_in_diplomacy_opens_the_war_view_with_ctrl_enter_and_the_enemy_with_enter(self):
        """0.6: «Clic para ver» de una guerra es Ctrl+Intro (DiplomacyItem.OnClick); Intro sigue abriendo la ficha del otro bando."""
        more = dict(GetMilitaryStrengthText='1200', HasLandedTitles=True, GetPrimaryTitle=Obj(GetTierFrame=3, GetNameNoTooltip='Reino'),
                    HasDynasty=True, GetHouse=Obj(GetBaseNameNoTooltip='Casa'))
        enemy = character(77, 'Rey Harold II', 45, opinion=-66, **more)
        ally = character(55, 'Conde Richard', 48, **more)
        ally.Self, enemy.Self = ally, enemy
        self.lists['CharacterWindow.GetDiplomacyItems'].extend([
            {'tip': 'Atacando a Rey Harold II. Clic para ver', 'info': '', 'who': enemy, 'war': True},
            {'tip': 'Aliado con Conde Richard', 'info': '', 'who': ally}])
        self.e.environment['GetPlayer'] = Obj(MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), GetOpinionOf=lambda other: -3, **player_locations())
        self.claim()
        self.e.values['aac_cs_cat'], self.e.values['aac_cs_cursor'] = 'diplomacy', 'diplomacy_rows/0'
        self.assertEqual(self.publish().text, 'Atacando a Rey Harold II. Clic para ver. Ctrl+Intro: ver la guerra')
        self.press('aac_cs_detail', IsShiftDown=True, **self.row_context('diplomacy_rows', 0))
        detail = self.publish().speech
        self.assertIn('Intro para abrir su ficha. Ctrl+Intro: ver la guerra', detail)
        self.press_row('diplomacy_rows', 0, 'open')
        self.assertEqual(self.opened, [77])
        self.opened.clear()
        self.press_row('diplomacy_rows', 0, 'ctrl0', IsCtrlDown=True)
        self.assertEqual(self.opened, ['war-view'])
        # Con Ctrl no se abre la ficha, y sin Ctrl no se hace el clic de la guerra.
        context = {**self.row_context('diplomacy_rows', 0), 'IsAltDown': False, 'IsCtrlDown': True, 'IsShiftDown': False}
        self.assertFalse(self.evaluate(self.window['aac_cs_diplomacy_rows_open'].get('enabled'), **context))
        context['IsCtrlDown'] = False
        self.assertFalse(self.evaluate(self.window['aac_cs_diplomacy_rows_ctrl0'].get('enabled'), **context))
        # Una alianza no tiene vista de guerra: ni texto ni acción.
        self.e.values['aac_cs_cursor'] = 'diplomacy_rows/1'
        self.assertEqual(self.publish().text, 'Aliado con Conde Richard')
        context = {**self.row_context('diplomacy_rows', 1), 'IsAltDown': False, 'IsCtrlDown': True, 'IsShiftDown': False}
        self.assertFalse(self.evaluate(self.window['aac_cs_diplomacy_rows_ctrl0'].get('enabled'), **context))

    def test_persons_open_native_sheet_with_enter(self):
        self.claim()
        for _ in range(4):
            self.press('aac_cs_next')
            self.observe()
        self.assertEqual(self.e.values['aac_cs_cursor'], 'spouse')
        self.assertEqual(self.publish().speech, 'Personas clave. Cónyuge: Ellisif, 40 años. Opinión hacia ti: -4.')
        self.press('aac_cs_down')
        self.assertEqual(self.publish().text, 'Heredero jugable: Magnús, 18 años. Opinión hacia ti: +100')
        self.press('aac_cs_player_heir_open')
        self.assertEqual(self.opened, [30])

    def test_native_tab_change_moves_cursor_to_tab_and_rows_open(self):
        self.claim()
        self.publish()
        self.tab = 'family'
        self.observe()
        # Progenitores se muestra aunque esté vacío, como en el original.
        self.assertEqual(self.e.values['aac_cs_cursor'], 'empty:fam_parents')
        self.assertEqual(self.publish().speech, 'Pestaña Familia 10. Progenitores. Ninguno.')
        self.press('aac_cs_next')
        self.observe()
        self.assertEqual(self.e.values['aac_cs_cat'], 'fam_grandparents')
        # Cónyuges secundarios y Concubinato no se muestran con un solo cónyuge permitido.
        self.press('aac_cs_next')
        self.observe()
        self.assertEqual(self.e.values['aac_cs_cat'], 'fam_children')
        item = self.publish()
        self.assertEqual(item.speech, 'Hijos (3). Hijo 0, 20 años. Opinión hacia ti: +100. 1 de 3.')
        self.press_row('fam_children_rows', 0, 'down')
        self.assertEqual(self.publish().speech, 'Hijo 1, 21 años. Opinión hacia ti: +99.')
        self.press_row('fam_children_rows', 1, 'open')
        self.assertEqual(self.opened, [11])
        # Re Pág vuelve a la zona fija.
        for _ in range(3):
            self.press('aac_cs_previous')
            self.observe()
        self.assertEqual(self.e.values['aac_cs_cat'], 'claims')

    def test_new_character_resets_and_backspace_without_history(self):
        self.claim()
        self.publish()
        generation = self.e.values['aac_generation']
        self.window_character = self.make_character(99, 'Magnús')
        self.e.environment['CharacterWindow'] = self.make_window()
        self.observe()
        self.assertEqual(self.e.values['aac_generation'], generation + 'g')
        self.assertEqual(self.publish().speech, 'Magnús. 51 años.')
        self.press('aac_cs_no_history')
        self.assertEqual(self.publish().speech, 'No hay ninguna ficha anterior.')
        self.e.environment['HasViewHistory'] = True
        self.assertFalse(self.evaluate(self.window['aac_cs_no_history'].get('enabled')))

    def test_empty_category_heals_when_list_arrives(self):
        self.claim()
        self.tab = 'court'
        self.observe()
        self.assertEqual(self.e.values['aac_cs_cursor'], 'empty:court')
        self.assertEqual(self.publish().speech, 'Pestaña Cortesanos 10. Cortesanos. Ninguno.')
        court = [character(50, 'Dub-Lemna', 30, relation='Tu invitada')]
        self.lists['CharacterWindow.GetCourt.GetList'] = court
        self.e.environment['CharacterWindow'].GetCourt = Obj(GetList=court)
        self.observe()
        # 0.6.5: la lista de cortesanos es anidada: el cursor entra en la primera línea del primer cortesano.
        self.assertTrue(self.e.values['aac_cs_cursor'].startswith('court_rows/'), self.e.values['aac_cs_cursor'])

    def test_dead_characters_are_marked_in_name_and_rows(self):
        self.window_character = self.make_character(5, 'Halfdan Sigurdrsson Yngling')
        self.window_character.IsAlive = False
        self.e.environment['CharacterWindow'] = self.make_window()
        self.claim()
        self.assertEqual(self.publish().speech, 'Halfdan Sigurdrsson Yngling. 51 años (muerto).')
        self.children[0].IsAlive = False
        self.children[0].IsFemale = True
        self.tab = 'family'
        self.observe()
        for _ in range(2):
            self.press('aac_cs_next')
            self.observe()
        self.assertEqual(self.publish().speech, 'Hijos (3). Hijo 0, 20 años (muerta). 1 de 3.')

    def test_hud_releases_focus_when_window_closes(self):
        self.claim()
        hud = self.blocks(cs.hud_widgets(SESSION))
        step = hud['aac_cs_release_step']
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.e.values['aac_cs_open'] = ''
        generation = self.e.values['aac_generation']
        # Run 9394d473: dos pulsos sin ventana antes de soltar (margen para F2).
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.assertEqual(self.e.values['aac_event_sig'], '')
        self.assertEqual(self.e.values['aac_generation'], generation + 'g')
        # Un último latido del observador ya sin foco no sube la generación
        # (antes se anunciaba «Campaña» dos veces).
        self.execute(self.window['aac_cs_observe_step'])
        self.assertEqual(self.e.values['aac_generation'], generation + 'g')

    def test_hud_releases_after_two_missing_heartbeats(self):
        self.claim()
        step = self.blocks(cs.hud_widgets(SESSION))['aac_cs_release_step']
        self.execute(step)
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')

    def test_stalled_sheet_is_not_reclaimed_until_reopened(self):
        self.claim()
        step = self.hud['aac_cs_release_step']
        for _ in range(3):
            self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'campaign')
        self.e.values['aac_cs_open'] = ''
        self.execute(step)
        self.e.values['aac_cs_open'] = 'yes'
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')

    def test_pause_menu_does_not_release_and_event_focus_is_reclaimed(self):
        self.claim()
        step = self.hud['aac_cs_release_step']
        self.e.environment['IsPauseMenuShown'] = True
        for _ in range(4):
            self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.e.environment['IsPauseMenuShown'] = False
        self.e.values['aac_campaign_focus'] = 'event'
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'event')
        self.e.values['aac_campaign_focus'] = 'campaign'
        self.execute(step)
        self.assertEqual(self.e.values['aac_campaign_focus'], 'character')
        self.observe()
        self.assertEqual(self.publish().speech, 'Rey Haraldr IV «Hardrada» de Noruega. 51 años.')

    def test_keys_only_in_character_focus(self):
        self.claim()
        for focus in ('campaign', 'event'):
            self.e.values['aac_campaign_focus'] = focus
            self.assertFalse(self.evaluate(self.window['aac_cs_next'].get('enabled'), IsAltDown=False))
        self.e.values['aac_campaign_focus'] = 'character'
        self.assertFalse(self.evaluate(self.window['aac_cs_down'].get('enabled'), IsCtrlDown=True))


class SheetProtocolTests(unittest.TestCase):
    def test_rejects_unknown_category_and_rows_outside_model(self):
        base = f'{SESSION}|g|r||0|identity|scalar|-1|0|AAC_CATEGORY|Identidad|AAC_TAB||AAC_TEXT|Nombre'
        self.assertEqual(parse_sheet(base.encode(), SESSION, CATEGORIES).text, 'Nombre')
        with self.assertRaises(ValueError):
            parse_sheet(base.replace('identity', 'otra', 1).encode(), SESSION, CATEGORIES)
        with self.assertRaises(ValueError):
            parse_sheet(base.replace('scalar|-1|0', 'row|3|3').encode(), SESSION, CATEGORIES)
        decoder = Decoder(SESSION, {})
        decoder.feed(f'Running console command: help help AACF1|{base}|AAC_END| x'.encode())
        self.assertTrue(decoder.errors[0].startswith('AACF1:'))

    def test_real_payloads_with_uncatalogued_format_codes(self):
        """Run 7ee7ae27: salud y diplomacia fallaban por códigos de formato no catalogados."""
        head = f'{SESSION}|g|r||0|'
        health = (head + 'identity|scalar|-1|0|AAC_CATEGORY|Identidad|AAC_TAB|Familia 10|AAC_TEXT|'
                  '\x15E; \x15TOOLTIP:GAME_CONCEPT,health Salud\x15!\x15!: \x15Z Normal\x15!\nTe encuentras bien\nFuentes:\n'
                  '\x15P +\x15TOOLTIP:GAME_TRAIT,lifestyle_traveler,31280 \x15L; Viajero experimentado\x15!\x15!\x15!')
        self.assertEqual(parse_sheet(health.encode(), SESSION, CATEGORIES).text,
                         'Salud: Normal\nTe encuentras bien\nFuentes:\n+Viajero experimentado')
        war = (head + 'diplomacy|row|0|2|AAC_CATEGORY|Diplomacia|AAC_TAB|Familia 10|AAC_TEXT|'
               '\x15tooltip_subheading \x15attacker_color Atacando\x15! a \x15ONCLICK:CHARACTER,32399 \x15TOOLTIP:CHARACTER,32399 '
               '\x15L \x15high Rey\x15! \x15high Harold II\x15!\x15!\x15! en la \x15V; Invasión noruega de Inglaterra\x15!\x15!\n'
               '\x15E; \x15TOOLTIP:GAME_CONCEPT,war_score Puntuación bélica\x15!\x15!: \x15zero_value 0.0%\x15!\x15indent_newline:3 \n'
               '\x15indent_newline:6 \xa0\xa0•\xa0\x15V Tú\x15!\x15!\n\x15I Clic para ver\x15!')
        text = parse_sheet(war.encode(), SESSION, CATEGORIES).text
        self.assertTrue(text.startswith('Atacando a Rey Harold II en la Invasión noruega de Inglaterra'), text)
        self.assertIn('Puntuación bélica: 0.0%', text)
        self.assertNotIn('\x15', text)
        court = (f'{SESSION}|g|r|tab|0|court|row|0|17|AAC_CATEGORY|cortesanos|AAC_TAB|cortesanos 17|AAC_TEXT|'
                 '\x15high Alfríðr\x15!, 25 años')
        self.assertEqual(parse_sheet(court.encode(), SESSION, CATEGORIES).speech,
                         'Pestaña Cortesanos 17. Cortesanos. Alfríðr, 25 años. 1 de 17.')

    def test_real_tooltips_with_faith_and_level_icons(self):
        """Run d3e9cc6f: Mayús+V en Ferviente, Prestigio o un derecho rechazaba el texto por sus iconos."""
        head = f'{SESSION}|g|r||1|'
        piety = (head + 'realm|scalar|-1|0|AAC_CATEGORY|Señorío y recursos|AAC_TAB|Familia 10|AAC_TEXT|'
                 'Piedad: 1400\n+3.5/mes\n\x15E; \x15TOOLTIP:GAME_CONCEPT,piety_level Nivel de devoción\x15!\x15!: '
                 '\x15!\x16piety_level_1_icon_christian! \x15L; Obediente\x15!')
        self.assertEqual(parse_sheet(piety.encode(), SESSION, CATEGORIES).text,
                         'Piedad: 1400\n+3.5/mes\nNivel de devoción: Obediente')
        trait = (head + 'traits|row|0|3|AAC_CATEGORY|Rasgos|AAC_TAB|Familia 10|AAC_TEXT|Ferviente. '
                 '\x15E; \x15TOOLTIP:GAME_CONCEPT,piety Piedad\x15!\x15! mensual: \x15TOOLTIP:GAME_CONCEPT,piety_i '
                 '\x16piety_icon_christian!\x15!\x15P +20%\x15!')
        self.assertEqual(parse_sheet(trait.encode(), SESSION, CATEGORIES).text, 'Ferviente. Piedad mensual: Piedad. +20%')
        # 0.7.9, sesión 57eedcc7: el icono de nivel precede a su nombre y no se dice («Progreso a: Nivel de fama. Distinguido»).
        progress = (head + 'realm|scalar|-1|0|AAC_CATEGORY|Señorío y recursos|AAC_TAB|Familia 5|AAC_TEXT|Prestigio: 905. '
                    'Progreso a: \x16prestige_level_2_icon! \x15L; \x15TOOLTIP:STATIC_MODIFIER,prestige_level_2 \x15V \x15L; '
                    'Distinguido\x15!\x15!\x15!\x15!. Progreso: \x15V; 685\x15!/1000 para el siguiente nivel de fama')
        csm.unknown_icons.clear()
        self.assertEqual(parse_sheet(progress.encode(), SESSION, CATEGORIES).text,
                         'Prestigio: 905. Progreso a: Distinguido. Progreso: 685/1000 para el siguiente nivel de fama')
        self.assertEqual(csm.unknown_icons, set())
        army = (head + 'realm|scalar|-1|0|AAC_CATEGORY|Señorío y recursos|AAC_TAB|Familia 10|AAC_TEXT|'
                '\x16danish_huskarls_icon!\x15TOOLTIP:MEN_AT_ARMS_TYPE,huscarl \x15L; Huscarles\x15!\x15!: \x15V; 300\x15!')
        self.assertEqual(parse_sheet(army.encode(), SESSION, CATEGORIES).text, 'Huscarles: 300')
        self.assertIn('danish_huskarls_icon', csm.unknown_icons)

    def test_person_relation_detail_is_read_with_commas(self):
        """Run 8ab339ae: «heredero jugable / hijo / Administrador / Caballero» sin pausas claras."""
        head = f'{SESSION}|g|r||1|'
        heir = head + 'persons|scalar|-1|0|AAC_CATEGORY|Personas clave|AAC_TAB||AAC_TEXT|heredero jugable\nhijo\nAdministrador\nCaballero'
        self.assertEqual(parse_sheet(heir.encode(), SESSION, CATEGORIES).speech,
                         'heredero jugable, hijo, Administrador, Caballero.')
        sibling = head + 'fam_siblings|row|0|1|AAC_CATEGORY|Hermanos (1)|AAC_TAB||AAC_TEXT|hermano\nMariscal de Earl Diarmait'
        self.assertEqual(parse_sheet(sibling.encode(), SESSION, CATEGORIES).speech, 'hermano, Mariscal de Earl Diarmait.')
        skill = head + 'skills|row|0|5|AAC_CATEGORY|Habilidades|AAC_TAB||AAC_TEXT|Diplomacia: 4 (Horrible)\nBase: 3'
        self.assertEqual(parse_sheet(skill.encode(), SESSION, CATEGORIES).speech, 'Diplomacia: 4 (Horrible)\nBase: 3')

    def test_link_metadata_is_removed_but_label_kept(self):
        text = f'{SESSION}|g|r||0|identity|scalar|-1|0|AAC_CATEGORY|Identidad|AAC_TAB||AAC_TEXT|Rey \x15TOOLTIP:NICKNAME,nick_hardrada,1066 Hardrada'
        self.assertEqual(parse_sheet(text.encode(), SESSION, CATEGORIES).text, 'Rey Hardrada')


class SheetOpenWatchTests(unittest.TestCase):
    def test_marker_split_across_chunks_expires_once_and_aacf1_confirms(self):
        watch = SheetOpenWatch()
        line = b"[18:02:59][I][character_window.cpp:1040]: Open character 'Haraldr'\n"
        self.assertFalse(watch.feed(line[:30], 0.0))
        self.assertTrue(watch.feed(line[30:], 0.1))
        self.assertFalse(watch.feed(b'otra linea\n', 0.2))
        self.assertFalse(watch.expire(2.0))
        self.assertTrue(watch.expire(3.2))
        self.assertFalse(watch.expire(9.0))
        watch.feed(line, 10.0)
        watch.confirm()
        self.assertFalse(watch.expire(20.0))


class SheetGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = (GAME / cs.SOURCE).read_text(encoding='utf-8-sig')
        cls.adapted = cs.adapt_window(cls.native, SESSION)

    def test_native_window_keeps_callbacks_and_records_open_state(self):
        before = parse(self.native)
        after = parse(self.adapted)
        relevant = {'onclick', 'shortcut', 'enabled'}
        native = [(p.key, p.value) for b in before.descendants() for p in b.properties if p.key in relevant]
        # 0.4: Escape y Retroceso nativos ceden mientras el menú de vecinos está abierto (enabled añadido).
        import neighbors_sheet
        cedes = {c.split(' = ', 1)[1].strip('"') for c in (neighbors_sheet.CEDE, neighbors_sheet.CEDE_BACK)}
        own = [(p.key, p.value) for b in after.descendants()
               # 0.4: el menú de vecinos del señorío (Ctrl+Mayús+G) también es del mod.
               if not any((a.get('name') or '').startswith(('aac_c', 'aac_neighbors_menu', 'aac_nb_')) for a in self._ancestors(b))
               for p in b.properties if p.key in relevant and not (p.key == 'enabled' and p.value in cedes)]
        self.assertEqual(own, native)
        root = next(b for b in after.children if b.get('name') == 'character_window')
        states = {s.get('name'): s for s in root.children if s.kind == 'state'}
        self.assertIn("GetVariableSystem.Set('aac_cs_open', 'yes')", self.adapted[states['_show'].opening:states['_show'].closing])
        self.assertIn("GetVariableSystem.Set('aac_cs_open', '')", self.adapted[states['_hide'].opening:states['_hide'].closing])

    @staticmethod
    def _ancestors(block):
        while block is not None:
            yield block
            block = block.parent

    def test_only_campaign_emitter_calls_console_and_outbox_is_registered(self):
        self.assertNotIn('ExecuteConsoleCommand', self.adapted[len(self.native) - 10:])
        self.assertIn(('character', cs.OUTBOX), OUTBOXES)
        self.assertIn(cs.OUTBOX, campaign_emitter())

    def test_returning_to_menu_clears_sheet_state(self):
        source = (GAME / 'game/gui/frontend_main.gui').read_text(encoding='utf-8-sig')
        cleared = frontend(source)
        for name in ('aac_cs_cursor', 'aac_cs_open', cs.OUTBOX):
            self.assertIn(f"GetVariableSystem.Clear('{name}')", cleared)

    def test_installer_ships_every_companion_module(self):
        """La compañera instalada no arranca si falta un módulo importado (run 57452cd1)."""
        companion = ROOT / 'companion'
        local = {p.stem for p in companion.glob('*.py')}
        pending, needed = ['main'], set()
        while pending:
            module = pending.pop()
            if module in needed:
                continue
            needed.add(module)
            source = (companion / f'{module}.py').read_text(encoding='utf-8')
            imported = re.findall(r'^\s*(?:from|import)\s+(\w+)', source, re.MULTILINE)
            pending.extend(name for name in imported if name in local)
        inventory = (ROOT / 'tools/dev-common.ps1').read_text(encoding='utf-8-sig')
        shipped = set(re.findall(r'aac-runtime/companion/(\w+)\.py', inventory))
        self.assertEqual(sorted(needed - shipped), [])

    def test_no_work_depends_on_a_child_show(self):
        """Run ca4deb83: el _show de un hijo de character_window no se disparó y la ficha calló."""
        tree = parse(cs.window_widgets(SESSION))
        for block in tree.descendants():
            if block.kind == 'state' and block.get('name') == '_show':
                text = cs.window_widgets(SESSION)[block.opening:block.closing]
                self.assertNotIn('aac_cs_cursor', text.split('next =')[0] if 'next =' in text else text)

    def test_prowess_uses_the_native_term_and_pulse_stays_light(self):
        """Destreza es el término del desglose nativo; el pulso no repite el cálculo completo (run 8ab339ae)."""
        prowess = next(s for c in cs.CATEGORIES for s in c.segments if s.key == 'prowess')
        self.assertIn("'Destreza: '", prowess.text)
        self.assertNotIn('Proeza', cs.window_widgets(SESSION))
        step = next(b for b in parse(cs.window_widgets(SESSION)).descendants() if b.get('name') == 'aac_cs_observe_step')
        # 0.5: la categoría «Modificadores y muertes» suma sus variables al encadenado (8250 bytes); sigue lejos de los 49 KB del run 8ab339ae.
        # 0.7.5: las cuatro variantes perezosas de la ubicación (capital o no, tierra o mar) suben a 9369 bytes.
        self.assertLess(step.closing - step.opening, 9728)

    def test_member_names_exist_in_engine_or_native_gui(self):
        """Cada función usada existe en data_types o en las GUI/localización nativas."""
        sheet = cs.window_widgets(SESSION) + cs.hud_widgets(SESSION)
        names = set(re.findall(r'\.(Get\w+|Is\w+|Has\w+|Calc\w+|Should\w+|Custom|RealmSize|Self)\b', sheet))
        dumps = ROOT / 'runtime/probe/logs/data_types'
        known = ''
        if dumps.exists():
            known += ''.join(p.read_text(encoding='utf-8', errors='replace') for p in dumps.glob('*.txt'))
        for relative in ('game/gui/window_character.gui', 'game/gui/shared/lists.gui', 'game/gui/shared/portraits.gui',
                         'game/gui/shared/cooltip.gui'):
            known += (GAME / relative).read_text(encoding='utf-8-sig')
        known += ''.join(p.read_text(encoding='utf-8-sig') for p in (GAME / 'game/localization/spanish').rglob('character*_l_spanish.yml'))
        # 0.5.13: las funciones de sucesión solo aparecen en el tooltip del juego.
        known += (GAME / 'game/localization/spanish/succession_laws_l_spanish.yml').read_text(encoding='utf-8-sig')
        missing = sorted(n for n in names if not re.search(r'\b' + n + r'\b', known))
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
