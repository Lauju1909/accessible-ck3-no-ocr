"""Cortesanos en tres líneas (0.6.5): la tarjeta de widget_courtier_item leída como los candidatos de matrimonio."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
import court_sheet as ct  # noqa: E402
import courtier_item  # noqa: E402
from sheet_harness import Obj, number  # noqa: E402
from test_main_tab_sheets import environment, harness, person, player  # noqa: E402

PREFIX = 'aac_ct_cr'
SKILL_NAMES = ('Diplomacia', 'Marcial', 'Administración', 'Intriga', 'Saber')


def skill(name, value):
    return Obj(GetName=name, GetValue=value, GetSkillBreakdownTooltip=f'Base de {name}', GetSkillEffects=f'Efecto de {name}')


def trait(name, description):
    return Obj(IsValid=True, GetNameNoTooltipWithDefault=lambda c: name, GetFullDescription=lambda c, r: description)


def courtier(name, ident, **values):
    base = dict(GetAge=28, IsAlive=True, IsFemale=False, HasDynasty=True, IsDeadAndValid=False,
                GetPlayerDynastyRelationFrame=9, IsTraveling=False, IsPuppetOf=lambda other: False, IsIncapable=False,
                CanBePunished=False, PlayerHasHooksOrHookableSecrets=False, IsMyPowerfulVassal=False,
                IsTributaryOf=lambda other: False, IsAcclaimedKnight=False, IsHouseHead=False,
                IsVassalOf=lambda other: False, GetDynastyHeadRelationFrame=lambda flag: 9, IsImprisoned=False,
                ShouldShowDreadEffectIcon=False, CourtierWantsToLeaveCourt=False, IsGuest=False, GetRelationAndGuestDesc='', IsAdult=True, HasGuardian=True,
                GetHouse=Obj(GetBaseNameNoTooltip='Carthaigh', IsPowerful=False, IsDominant=False, IsPlayerMember=False,
                             HasHouseRelationWith=lambda other: False),
                GetRite=Obj(Self='rito', GetAdjectiveNoTooltip='católica', IsMain=True, GetFaith=Obj(GetAdjective='católica'),
                            GetNameNoTooltip='Rito católico', GetDescription='Ritos de la Iglesia',
                            GetHeadOfRite=Obj(IsValid=True, GetUINameNoTooltip='Papa Pío')),
                GetCulture=Obj(GetNameNoTooltip='irlandesa', GetEthos=Obj(GetNameNoTooltip='Comunitario'),
                               GetHeritage=Obj(GetNameNoTooltip='Celta'), GetLanguage=Obj(GetNameNoTooltip='Gaélico'),
                               GetMartial=Obj(GetNameNoTooltip='Guerreros')),
                GetImprisonedBy=Obj(GetUINameNoTooltip=''), GetPrimaryTitle=Obj(GetNameNoTooltip=''),
                GetOpinionHeadingText=lambda other: 'Opinión sobre ti:', GetOpinionBreakdownText=lambda other: 'Amistad +10',
                GetHostageTooltip='Rehén de otra corte', PunishmentTooltip='', HookTooltip='', GetPowerfulVassalTooltip='',
                GetPlayerDynastyRelationTooltip='Miembro de tu dinastía', GetDynastyHeadRelationTooltip='',
                GetPlayableFrameTooltip='', GetPlayerDreadEffectTooltip='Temor +5', GetCourtierLeaveDescription='Se va por falta de sueldo')
    return person(name, ident, **{**base, **values})


def item(character, traits=(), claims=0, skills=(10, 8, 19, 1, 10)):
    names = dict(zip(('Diplomacy', 'Martial', 'Stewardship', 'Intrigue', 'Learning'), zip(SKILL_NAMES, skills)))
    values = {f'Get{key}Skill': skill(*pair) for key, pair in names.items()}
    return Obj(GetCharacter=character, GetText=lambda key: '', GetTraits=list(traits), HasTitleItems=bool(claims),
               GetTitleItemCount=claims, ListTitleItems='Condado de Oriel', **values)


class CourtierTests(unittest.TestCase):
    CONTEXTS = {'CourtWindow.GetCourt.GetList': 'CharacterListItem', 'CourtWindow.GetPrisoners.GetList': 'CharacterListItem',
                'CharacterListItem.GetTraits': 'Trait', "GetNullCharacterDataModel('(int32)2')": 'Character'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character',
                    **{f"GetDecisionWithKey('{key}')": 'Decision' for key in ('invite_knights_decision', 'invite_claimants_decision')}}

    def setUp(self):
        self.opened = []
        self.sethna = courtier('Sétna', 5, GetOpinionOf=lambda other: -10, GetRelationToString=lambda other: 'Tu invitado',
                                IsGuest=True, GetRelationAndGuestDesc='Tu invitado, busca un puesto de caballero')
        self.ronchu = courtier('Rónchú', 6, IsHostage=True, GetRelationToString=lambda other: 'Rehén', CourtierWantsToLeaveCourt=True,
                               IsAdult=False, HasGuardian=False, HasDynasty=False)
        owner = Obj(Custom=lambda key: {'GetCourtierPlural': 'cortesanos', 'GetCourtPositionPlural': 'puestos',
                                        'GetNoGuestsOrNot': 'No hay cortesanos'}[key])
        self.court = [item(self.sethna, [trait('Valiente', 'Pierde menos estrés'), trait('Codicioso', 'Quiere oro')], claims=1),
                      item(self.ronchu)]
        self.window = Obj(IsShowPositions=False, IsShowCourt=True, IsShowPrison=False, GetCourtOwner=owner,
                          GetCourt=Obj(GetList=self.court),
                          GetPrisoners=Obj(GetList=[], GetTotalNumber=0),
                          AccessCourtPositionWindow=Obj(GetCourtOrCouncilPositionItems=[], GetDeniedCourtPositions=[], HasEmployedPositions=False))
        heir = person('Otro', 99)
        self.h = harness(self, ct, self.CONTEXTS, self.DATACONTEXTS, CourtWindow=self.window, IsDataModelEmpty=lambda model: not model,
                         GetNullCharacterDataModel=lambda n: [None] * min(5, number(n)), ObjectsEqual=lambda a, b: a is b,
                         **environment(('court_window',), self.opened,
                                       GetPlayer=player(GetPlayerHeir=heir, GetHouse=Obj(IsValid=False))))

    def read_traits(self):
        """Un pase del lector de rasgos: reinicio, un elemento tras otro y cierre."""
        for stage in ('_reset', '_row', '_complete'):
            for block, context in self.h.live():
                for state in block.children:
                    if state.kind == 'state' and (state.get('name') or '') == PREFIX + stage:
                        self.h.execute(state, **context)

    def speak(self, shortcut=None, **modifiers):
        """Como speak, pero deja trabajar al lector de rasgos hasta que la línea se publica."""
        if shortcut:
            self.h.press(shortcut, **modifiers)
        for _ in range(4):
            published = self.h.publish()
            if published:
                return published.speech
            self.read_traits()
        return None

    def test_three_lines_per_courtier_in_the_order_of_the_window(self):
        self.h.claim()
        self.assertEqual(self.speak(), 'Pestaña Tus cortesanos. Sétna, 28 años, Tu invitado, busca un puesto de caballero, opinión -10.')
        self.assertEqual(self.speak('_down'), 'Diplomacia 10, Marcial 8, Administración 19, Intriga 1, Saber 10.')
        self.assertEqual(self.speak('_down'), 'Casa Carthaigh. Rasgos: Valiente, Codicioso. Reclamaciones: 1. Fe: católica. Cultura: irlandesa.')
        # Rehén sin dinastía, aviso de salida y sin tutor (niño): todo en la primera línea.
        self.assertEqual(self.speak('_down'), 'Rónchú, 28 años, Rehén, opinión +5, rehén. Quiere abandonar la corte. COURT_WINDOW_NO_GUARDIAN.')
        self.assertEqual(self.speak('_down'), 'Diplomacia 10, Marcial 8, Administración 19, Intriga 1, Saber 10.')
        self.assertEqual(self.speak('_down'), 'Rasgos: ninguno. Fe: católica. Cultura: irlandesa.')
        self.assertEqual(self.speak('_up'), 'Diplomacia 10, Marcial 8, Administración 19, Intriga 1, Saber 10.')

    def test_shift_v_concatenates_the_tooltips_of_each_line(self):
        self.h.claim()
        self.speak()
        line_one = self.speak('_shift_v', IsShiftDown=True)
        self.assertEqual(line_one, 'Cortesano tuyo. Opinión sobre ti: Amistad +10')
        self.speak('_down', IsShiftDown=False)
        line_two = self.speak('_shift_v', IsShiftDown=True)
        self.assertEqual(line_two, 'Diplomacia 10: Base de Diplomacia. Efectos: Efecto de Diplomacia. '
                                   'Marcial 8: Base de Marcial. Efectos: Efecto de Marcial. '
                                   'Administración 19: Base de Administración. Efectos: Efecto de Administración. '
                                   'Intriga 1: Base de Intriga. Efectos: Efecto de Intriga. '
                                   'Saber 10: Base de Saber. Efectos: Efecto de Saber')
        self.speak('_down', IsShiftDown=False)
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True),
                         'Carthaigh. Rasgos: Valiente. Pierde menos estrés. Codicioso. Quiere oro. Condado de Oriel. Rito católico. '
                         'Rito principal de fe católica. Cabeza del rito: Papa Pío. Ritos de la Iglesia. Cultura: irlandesa. '
                         'Etos: Comunitario. Herencia: Celta. Idioma: Gaélico. Tradición marcial: Guerreros')

    def test_status_icons_are_read_in_line_one_and_their_tooltips_in_shift_v(self):
        self.sethna.__dict__.update(IsTraveling=True, IsImprisoned=True, GetImprisonedBy=Obj(GetUINameNoTooltip='Muirchertach'),
                                    ShouldShowDreadEffectIcon=True)
        self.h.claim()
        self.assertEqual(self.speak(), 'Pestaña Tus cortesanos. Sétna, 28 años, Tu invitado, busca un puesto de caballero, opinión -10, viajando, encarcelado, temor.')
        detail = self.speak('_shift_v', IsShiftDown=True)
        self.assertEqual(detail, 'Cortesano tuyo. Opinión sobre ti: Amistad +10. Viajando: está de viaje. '
                                 'Encarcelado por Muirchertach. Temor +5')

    def test_intro_opens_the_sheet_from_any_line(self):
        self.h.claim()
        self.speak()
        self.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.opened, [5])
        # El hijo de la línea 3 también abre la ficha.
        self.speak('_down')
        self.h.press('confirm')
        self.assertEqual(self.opened, [5, 5])

    def test_returning_from_another_sheet_keeps_the_cursor(self):
        """Run 8311c665: tras cerrar un diálogo, la hoja de debajo empezaba de nuevo."""
        h = self.h
        h.claim()
        self.speak()
        self.assertEqual(self.speak('_down'), 'Diplomacia 10, Marcial 8, Administración 19, Intriga 1, Saber 10.')
        # Un diálogo toma el foco (p. ej. nombrar un puesto) y después lo devuelve.
        h.e.values['aac_campaign_focus'] = 'court_appoint'
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'court')
        self.assertEqual(self.speak(), 'Diplomacia 10, Marcial 8, Administración 19, Intriga 1, Saber 10.')
        # Desde Campaña, una apertura nueva.
        h.e.values['aac_campaign_focus'] = 'campaign'
        h.claim()
        self.assertTrue(self.speak().startswith('Pestaña Tus cortesanos. Sétna'))

    def test_sorting_and_filters_follow_the_list(self):
        """0.6.5: la barra de la ventana (invertir, cinco habilidades) y sus filtros, en Av Pág tras la lista."""
        keys = [c.key for c in ct.CATEGORIES]
        self.assertEqual(keys[keys.index('courtiers') + 1], 'courtiers_sort')
        category = ct.CATEGORIES[keys.index('courtiers_sort')]
        self.assertEqual(category.tab, 'court')
        names = [s.key for s in category.segments]
        self.assertEqual(names[:6], ['sort_reverse', 'sort_diplomacy', 'sort_martial', 'sort_stewardship', 'sort_intrigue',
                                     'sort_learning'])
        self.assertEqual([n for n in names if n.startswith('filter_')], ['filter_' + k for k in courtier_item.COURT_FILTERS])
        self.assertEqual(names[-1], 'reset_filters')
        import character_sheet
        f1 = [c.key for c in character_sheet.CATEGORIES]
        self.assertEqual(f1[f1.index('court') + 1], 'court_sort')

    def test_invite_decisions_precede_the_courtiers_and_open_their_detail(self):
        """0.7.8: los botones de la cabecera de la pestaña (window_court.gui), solo con corte y con la decisión mostrada."""
        log = []
        knights = Obj(IsShownForPlayer=True, IsPossibleForPlayer=True, GetTitleForPlayer='Invitar a Campeones',
                      GetDescriptionForPlayer='Invita a guerreros a tu corte', Self='knights')
        claimants = Obj(IsShownForPlayer=True, IsPossibleForPlayer=False, GetTitleForPlayer='Invitar a pretendientes',
                        GetDescriptionForPlayer='Invita a pretendientes', Self='claimants')
        decisions = {'invite_knights_decision': knights, 'invite_claimants_decision': claimants}
        env = self.h.e.environment
        env.update(GetDecisionWithKey=lambda key: decisions.get(key, Obj(IsShownForPlayer=False)), OpenGameViewData=lambda view, data: log.append((view, data)))
        env['GetPlayer'].GetCourt = self.court
        self.h.claim()
        self.assertEqual(self.speak(), 'Pestaña Tus cortesanos. Invitar a Campeones.')
        self.assertEqual(self.speak('_shift_v', IsShiftDown=True), 'Invita a guerreros a tu corte')
        self.assertEqual(self.speak('_down', IsShiftDown=False), 'Invitar a pretendientes, no disponible.')
        self.h.press('confirm')
        self.assertEqual(log, [('decision_detail', 'claimants')])
        self.assertTrue(self.speak('_down').startswith('Sétna, 28 años'))
        # Sin decisión mostrada, la pestaña empieza por los cortesanos (setUp).
        knights.IsShownForPlayer = claimants.IsShownForPlayer = False
        self.h.e.values['aac_campaign_focus'] = 'campaign'
        self.h.claim()
        self.assertTrue(self.speak().startswith('Pestaña Tus cortesanos. Sétna'))

    def test_one_reader_per_sheet_with_its_own_prefix(self):
        self.assertIn(f'{PREFIX}_state', ct.VARIABLES)
        import character_sheet
        self.assertIn('aac_cs_cr_state', character_sheet.VARIABLES)
        self.assertEqual(courtier_item.SKILLS, ('Diplomacy', 'Martial', 'Stewardship', 'Intrigue', 'Learning'))


if __name__ == '__main__':
    unittest.main()
