"""Hojas de pestaña principal 0.3.5: Ejército (F3), Consejo (F4), Corte (F5), Intriga (F6), Decisiones (F8) y su detalle."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import council_sheet as cn  # noqa: E402
import court_sheet as ct  # noqa: E402
import decision_detail_sheet as dd  # noqa: E402
import decisions_sheet as dc  # noqa: E402
from gui_expr import years  # noqa: E402
from gui_source import parse  # noqa: E402
import intrigue_sheet as ig  # noqa: E402
import military_sheet as mv  # noqa: E402
from protocol import Decoder  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj, SheetHarness, number  # noqa: E402
from test_gui_diagnostics import GuiEvaluator  # noqa: E402

SESSION = 'main-tab-test'
GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
MODULES = (mv, cn, ct, ig, dc, dd)
# Localización mínima para leer las pruebas; una clave ausente se lee tal cual.
LOC = {
    'COUNCIL_WINDOW_PLAYER_COUNCIL': 'Tu consejo', 'INTRIGUE_WINDOW_PRISONERS': 'Prisioneros',
    'MASS_PRISONER_ACTIONS': 'Acciones masivas', 'MASS_PRISONER_ACTION_RANSOM': 'Rescate en masa',
    'MASS_PRISONER_ACTION_RELEASE': 'Liberación en masa', 'MASS_PRISONER_ACTION_EXECUTE': 'Ejecución en masa',
    'PRISON_EMPTY': 'Tus mazmorras no contienen prisioneros importantes', 'OPEN_SCHEMES_TAB': 'Conjuras',
    'OPEN_HOOKS_AND_SECRETS_TAB': 'Anzuelos y secretos', 'SCHEME_WINDOW_KNOWN_SCHEMES_TITLE': 'Conjuras secretas descubiertas',
    'INTRIGUE_WINDOW_MY_HOOKS_TITLE': 'Anzuelos que posees', 'INTRIGUE_WINDOW_HOOKS_ON_ME_TITLE': 'Anzuelos sobre ti',
    'INTRIGUE_WINDOW_MY_SECRETS_TITLE': 'Tus secretos', 'INTRIGUE_WINDOW_SECRETS_KNOWN_TO_ME_TITLE': 'Secretos conocidos por mí',
    'DECISIONS_VIEW_DECISIONS': 'Decisiones', 'GREAT_PROJECTS_TAB': 'Grandes proyectos',
    'DECISION_DETAIL_EFFECTS': 'Efectos', 'DECISION_DETAIL_REQUIREMENTS': 'Requisitos', 'BANNER_TROOPS_TAB': 'Tus tropas',
    'MV_TOTAL_SOLDIERS': 'Soldados totales', 'MV_UNRAISED_SOLDIERS': 'Soldados no reclutados', 'LEVIES_LABEL': 'Levas',
    'MV_KNIGHTS': 'Caballeros', 'game_concept_men_at_arms': 'Hombres de armas', 'RAISE_ALL': 'Reclutar ejércitos',
    'MONTHLY_MAINTENANCE_LABEL': 'Mantenimiento mensual:', 'MONTHLY_MAX_MAINTENANCE_LABEL': 'Máximo:',
    'COST_RESULT_NOTHING': 'Sin coste', 'MONTHLY_REINFORCEMENT_COST_LABEL': 'Refuerzo mensual', 'MAA_UNRAISED': 'No reclutados',
    'MAA_UNSTATIONED': 'Desacantonado', 'MV_MERCENARIES_SELECTION_MERCENARIES': 'Mercenarios',
    'MV_MERCENARIES_SELECTION_HIREABLE_RULERS': 'Mercenarios especiales', 'MV_HOLY_ORDERS': 'Órdenes militares',
    'MV_MERCENARIES_STATUS_COMMANDED': 'Bajo tu mando', 'MV_MERCENARIES_STATUS_AVAILABLE': 'Disponibles',
    'HIRED_TROOPS_VIEW_NOT_AVAILABLE': 'Ya contratadas', 'MILITARY_VIEW_HIRED_TROOPS': 'Mercenarios y órdenes militares',
}


def player(**values) -> Obj:
    base = dict(GetID=1, MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), Custom=lambda key: key,
                GetLiege=Obj(Custom=lambda key: 'Reino'), GetTopLiege=Obj(Custom=lambda key: 'Imperio'))
    return Obj(**{**base, **values})


def environment(views: tuple[str, ...], opened: list, **values) -> dict:
    base = dict(IsGameViewOpen=lambda view: view in views, DefaultOnCharacterClick=opened.append,
                Localize=lambda key: LOC.get(key, key), GetPlayer=player(), EqualTo_int32=lambda a, b: number(a) == number(b),
                LessThan_int32=lambda a, b: number(a) < number(b))
    return {**base, **values}


def harness(test, module, contexts=None, datacontexts=None, **env) -> SheetHarness:
    sheet = module.SHEET
    decoder = {'sheets': {sheet.window: campaign_sheets.manifest_entry(module.SPEC, module.contract())}}
    return SheetHarness(test, sheet, SESSION, contexts or {}, datacontexts or {}, environment=env, decoder=decoder)


def with_toggle(h: SheetHarness) -> None:
    """GetVariableSystem.Toggle crea o borra la variable, como en las GUI nativas."""
    system = h.e.environment['GetVariableSystem']
    system.Toggle = lambda key: h.e.values.pop(key) if key in h.e.values else h.e.values.__setitem__(key, 'true')


def person(name: str, ident: int, **values) -> Obj:
    base = dict(GetUINameNoTooltip=name, GetID=ident, IsValid=True, IsHostage=False, IsLocalPlayer=False,
                GetOpinionOf=lambda other: 5, GetRelationToString=lambda other: 'Cortesano',
                GetRelationToStringExtended=lambda other: 'Cortesano tuyo')
    return Obj(**{**base, **values})


NOBODY = person('', 0, IsValid=False)


# --- Consejo (F4) ---
def task(position: str, name: str, who: Obj = NOBODY, target: str = '', eta: str = '', main: bool = True) -> Obj:
    return Obj(GetPositionName=position, GetCouncillor=who, HasMainSkill=main, GetTaskTarget=target, GetETA=eta,
               GetScopes=None, GetTaskTypeOrDefault=Obj(GetName=name, GetEffectDesc=lambda scopes: f'Efecto de {name}'))


def post(active: Obj, skill: tuple[str, int] = ('Diplomacia', 12)) -> Obj:
    return Obj(GetActiveCouncilTask=active, GetMainSkillItem=Obj(GetName=skill[0], GetValue=skill[1]))


class CouncilTests(unittest.TestCase):
    def setUp(self):
        self.opened = []
        names = {'councillor_vizier': 'Visir', 'councillor_court_chaplain': 'Capellán', 'councillor_marshal': 'Mariscal',
                 'councillor_spymaster': 'Maestro espía'}
        self.posts = {
            'councillor_spouse': post(task('Cónyuge', 'Ayudar al gobernante', person('Ylva', 8), main=False)),
            'councillor_chancellor': post(task('Canciller', 'Gestionar asuntos exteriores', person('Ragnar', 7),
                                               'Reino de Noruega', '3 meses')),
            'councillor_steward': post(task('Mayordomo', 'Sin tarea')),
        }
        self.window = Obj(GetCouncillor=lambda key: self.posts.get(key) or post(task(names.get(key, key), 'Sin tarea')),
                          IsPlayerCouncilShown=True,
                          IsLiegeCouncilShown=False, IsTopLiegeCouncilShown=False, GetPositionAtLiege='Consejero',
                          GetPositionAtTopLiege='Súbdito',
                          GetCharacter=Obj(GetGovernment=Obj(HasGovernmentFlag=lambda flag: False)))
        self.h = harness(self, cn, CouncilWindow=self.window, HasAccessToMinistry=lambda character: False,
                         **environment(('council_window',), self.opened))

    def test_opens_in_the_tab_and_reads_positions_in_native_order(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'council')
        self.assertEqual(h.speak(), 'Pestaña Tu consejo. Cónyuge: Ylva. Tarea: Ayudar al gobernante.')
        self.assertEqual(h.speak('_down'), 'Capellán: sin nombrar.')
        self.assertEqual(h.speak('_down'), 'Canciller: Ragnar, Diplomacia 12. Tarea: Gestionar asuntos exteriores, '
                                           'Reino de Noruega, 3 meses.')
        self.assertEqual(h.speak('_down'), 'Mayordomo: sin nombrar.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efecto de Sin tarea')

    def test_intro_opens_the_councillor_and_not_an_empty_post(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        h.speak('_down')
        h.press('confirm')
        self.assertEqual(self.opened, [7])
        h.speak('_down')
        buttons = [b for b, c in h.live() if b.kind == 'button' and any(p.value == 'confirm' for p in b.properties)
                   and h.evaluate(b.get('enabled'), **c, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False)]
        self.assertEqual(buttons, [])

    def test_reopening_is_announced_once_even_if_the_slow_cycle_runs_first(self):
        """Run 2f0b0095: F4, F5 y F6 decían la apertura dos veces (ciclo de 0,2 s antes que el observador)."""
        h = self.h
        h.e.values.update(aac_campaign_focus='campaign', aac_cn_tab='liege')   # pestaña de la apertura anterior
        h.hud_pulse()
        work = h.named('aac_cn_work')
        h.step(*work[0])
        self.assertIsNone(h.publish())
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Tu consejo. Cónyuge: Ylva. Tarea: Ayudar al gobernante.')
        for _ in range(3):
            h.step(*h.named('aac_cn_work')[0])
            self.assertIsNone(h.publish())
        # Un cambio de pestaña real sí se anuncia.
        self.window.IsPlayerCouncilShown, self.window.IsLiegeCouncilShown = False, True
        h.settle()
        self.assertTrue(h.speak().startswith('Pestaña Consejero de Reino del señor.'))

    def test_vizier_replaces_spouse_and_tab_change_is_announced(self):
        h = self.h
        self.posts['councillor_vizier'] = post(task('Visir', 'Gobernar', person('Halfdan', 9)))
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Tu consejo. Visir: Halfdan, Diplomacia 12. Tarea: Gobernar.')
        self.window.IsPlayerCouncilShown, self.window.IsLiegeCouncilShown = False, True
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Consejero de Reino del señor. Visir: Halfdan, Diplomacia 12. Tarea: Gobernar.')


# --- Corte (F5) ---
def listed(character: Obj, **texts) -> Obj:
    return Obj(GetCharacter=character, GetText=lambda key: texts.get(key, ''))


class CourtTests(unittest.TestCase):
    CONTEXTS = {'CourtWindow.GetCourt.GetList': 'CharacterListItem', 'CourtWindow.GetPrisoners.GetList': 'CharacterListItem'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.opened, self.actions = [], []
        owner = Obj(Custom=lambda key: {'GetCourtierPlural': 'cortesanos', 'GetCourtPositionPlural': 'puestos de la corte',
                                        'GetNoGuestsOrNot': 'No hay cortesanos'}[key])
        prisoners = [listed(person('Sven', 11), tooltip='En la mazmorra', imprisoned_time='2 años')]
        self.window = Obj(IsShowPositions=True, IsShowCourt=False, IsShowPrison=False, GetCourtOwner=owner,
                          GetCourt=Obj(GetList=[listed(person('Ragnar', 7)), listed(person('Ylva', 8, IsHostage=True))]),
                          GetPrisoners=Obj(GetList=prisoners, GetTotalNumber=len(prisoners)),
                          GetMassPrisonerActionTooltip=lambda key: f'Tooltip {key}',
                          MassPrisonerAction=self.actions.append)
        self.h = harness(self, ct, self.CONTEXTS, self.DATACONTEXTS, CourtWindow=self.window,
                         **environment(('court_window',), self.opened))

    def test_positions_pending_then_courtiers_open_their_sheet(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Puestos de la corte. Lectura pendiente.')
        self.window.IsShowPositions, self.window.IsShowCourt = False, True
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Tus cortesanos. Ragnar, Cortesano, opinión +5. 1 de 2.')
        # Rehén: sin parentesco con el dueño de la corte, como la fila nativa.
        self.assertEqual(h.speak('_down'), 'Ylva, opinión +5.')
        h.press('confirm')
        self.assertEqual(self.opened, [8])

    def test_prison_reminds_mass_actions_and_announces_them(self):
        h = self.h
        self.window.IsShowPositions, self.window.IsShowPrison = False, True
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Prisioneros. Acciones masivas: Alt+1 Rescate en masa, Alt+2 Liberación en masa, '
                                    'Alt+3 Ejecución en masa.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tooltip ransom. Tooltip release. Tooltip execute')
        self.assertEqual(h.speak('_down'), 'Sven, En la mazmorra, 2 años.')
        source = ct.SHEET.announce_native((GAME / ct.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        execute = next(b for b in parse(source).descendants()
                       if any(p.key == 'onclick' and p.value == "[CourtWindow.MassPrisonerAction('execute')]" for p in b.properties))
        self.assertIn("aac_campaign_focus', 'character'", execute.get('enabled'))
        h.execute(execute, 'onclick')
        self.assertEqual(self.actions, ['execute'])
        announcer = next(b for b in h.hud.children if b.get('name') == 'aac_ct_announcer')
        h.step(announcer)
        item = h.decode(h.e.values[ct.SPEC.outbox])
        self.assertEqual((item.notice, item.speech), ('nativekey', 'Ejecución en masa.'))

    def test_empty_prison_uses_native_text(self):
        h = self.h
        self.window.GetPrisoners.GetList.clear()
        self.window.GetPrisoners.GetTotalNumber = 0
        self.window.IsShowPositions, self.window.IsShowPrison = False, True
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Prisioneros. Tus mazmorras no contienen prisioneros importantes.')


# --- Intriga (F6) ---
def scheme(action: str, target: Obj, success: int = 45, secrecy: int = 80, secret: bool = True, **values) -> Obj:
    base = dict(GetFullActionName=action, GetSuccessChance=success, GetSecrecy=secrecy, IsSecret=secret, IsExposed=False,
                IsFrozen=False, GetFrozenReason='', GetProgressGoal=100, GetProgress=40, GetSchemeType=Obj(IsBasic=False),
                GetTooltip=f'Tooltip de {action}', GetTargetCharacter=target, GetOwner=person('Bjorn', 4))
    return Obj(GetScheme=Obj(**{**base, **values}))


def hook(name: str, strength: str, expires: str | None = None) -> Obj:
    return Obj(GetName=name, GetHookStrengthState=strength, HasExpirationDate=expires is not None,
               GetExpirationDate=Obj(GetString=expires or ''))


def secret_item(desc: str, strong: bool = False) -> Obj:
    return Obj(GetSecret=Obj(GetDesc=desc, IsValid=True, GetTooltipDesc=f'Conocido por: Bjorn ({desc})'), IsSpent=False,
               IsStrongHook=lambda character: strong, IsWeakHook=lambda character: not strong)


class IntrigueTests(unittest.TestCase):
    CONTEXTS = {**{f'IntrigueWindow.Get{g}Schemes.GetSchemes': 'SchemeItem' for g in ig.GROUPS},
                'IntrigueWindow.GetKnownSchemes': 'SchemeItem', 'IntrigueWindow.GetMyHooks': 'IntrigueWindowHookItem',
                'IntrigueWindow.GetHooksOnMe': 'IntrigueWindowHookItem', 'IntrigueWindow.GetMySecrets': 'IntrigueWindowSecretItem',
                'IntrigueWindow.GetSecretsKnownToMe': 'IntrigueWindowSecretGroup',
                'IntrigueWindowSecretGroup.GetSecrets': 'IntrigueWindowSecretItem'}
    DATACONTEXTS = {'SchemeItem.GetScheme.GetOwner': 'Character', 'IntrigueWindowHookItem.GetCharacter': 'Character',
                    'IntrigueWindowSecretGroup.GetCharacter': 'Character'}

    def setUp(self):
        self.opened = []
        self.tab = 'schemes'
        group = lambda *items: Obj(GetSchemes=list(items))
        self.window = Obj(
            IsTabShown=lambda tab: tab == self.tab,
            GetContractSchemes=group(), GetHostileSchemes=group(scheme('Asesinar a Ylva', person('Ylva', 8))),
            GetPersonalSchemes=group(scheme('Seducir a Astrid', person('Astrid', 12), success=60, secret=False,
                                            GetSchemeType=Obj(IsBasic=True))),
            GetPoliticalSchemes=group(scheme('Reclamar el condado', NOBODY, IsFrozen=True, GetFrozenReason='Guerra')),
            GetKnownSchemes=[scheme('Asesinarte', person('Tú', 1), success=20)],
            GetMyHooks=[Obj(GetCharacter=person('Ragnar', 7), GetHook=hook('Anzuelo de favor', 'Débil'))],
            GetHooksOnMe=[Obj(GetCharacter=person('Halfdan', 9), GetHook=hook('Anzuelo de chantaje', 'Fuerte', '1 de mayo de 1070'))],
            GetMySecrets=[secret_item('Eres un asesino')],
            GetSecretsKnownToMe=[Obj(GetCharacter=person('Ylva', 8), GetSecrets=[secret_item('Es adúltera', True),
                                                                              secret_item('Es hereje')])])
        self.h = harness(self, ig, self.CONTEXTS, self.DATACONTEXTS, IntrigueWindow=self.window,
                         GetGameTimeDurationDays=lambda days: f'{number(days)} días',
                         **environment(('intrigue_window',), self.opened))

    def test_own_schemes_in_native_order_with_success_and_secrecy(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Conjuras. Tus conjuras. Asesinar a Ylva, éxito 45 %, secreto 80 %. '
                                    '60 días hasta la fase siguiente. 1 de 1.')
        self.assertEqual(h.speak('_down'), 'Seducir a Astrid, éxito 60 %. 60 días hasta su finalización.')
        self.assertEqual(h.speak('_down'), 'Reclamar el condado, éxito 45 %, secreto 80 %. En pausa: Guerra.')
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.opened, [12])
        self.assertEqual(h.speak('zoom_in'), 'Conjuras secretas descubiertas. Bjorn: Asesinarte, éxito 20 %. 1 de 1.')
        h.press('confirm')
        self.assertEqual(self.opened, [12, 4])

    def test_hooks_and_secrets_in_accepted_order(self):
        h = self.h
        self.tab = 'hooks_and_secrets'
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Anzuelos y secretos. Anzuelos que posees. Ragnar: Anzuelo de favor, Débil. 1 de 1.')
        self.assertEqual(h.speak('zoom_in'), 'Anzuelos sobre ti. Halfdan: Anzuelo de chantaje, Fuerte, expira el 1 de mayo de 1070. 1 de 1.')
        self.assertEqual(h.speak('zoom_in'), 'Tus secretos. Eres un asesino. 1 de 1.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Conocido por: Bjorn (Eres un asesino)')
        self.assertEqual(h.speak('zoom_in'), 'Secretos conocidos por mí. Ylva, 2 secretos. 1 de 1.')
        self.assertEqual(h.speak('_down'), 'Es adúltera, anzuelo fuerte.')
        self.assertEqual(h.speak('_down'), 'Es hereje, anzuelo débil.')
        h.speak('_up')
        h.speak('_up')
        h.press('confirm')
        self.assertEqual(self.opened, [8])


# --- Decisiones (F8) ---
class Item(Obj):
    def __init__(self, log, title, possible=True):
        super().__init__(GetDecision=Obj(GetTitleForPlayer=title, GetDescriptionForPlayer=f'Descripción de {title}'),
                         IsPossibleForPlayer=possible)
        self.__dict__['log'] = log

    @property
    def OnSelect(self):
        self.log.append(self.GetDecision.GetTitleForPlayer)


class DecisionsTests(unittest.TestCase):
    CONTEXTS = {'DecisionsView.GetDecisionGroupItems': 'DecisionGroupItem', 'DecisionGroupItem.GetDecisions': 'DecisionsViewItem'}

    def setUp(self):
        self.opened, self.selected = [], []
        log = self.selected
        groups = [Obj(GetGroupTitle='Decisiones importantes', GetDecisions=[Item(log, 'Formar Noruega', False)]),
                  Obj(GetGroupTitle='Decisiones personales', GetDecisions=[Item(log, 'Convocar fiesta'), Item(log, 'Ir de caza')])]
        self.h = harness(self, dc, self.CONTEXTS, DecisionsView=Obj(GetDecisionGroupItems=groups),
                         **environment(('decisions',), self.opened))
        with_toggle(self.h)
        self.h.e.values['decision'] = 'true'

    def test_groups_and_decisions_are_linear_and_intro_opens_the_detail(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Decisiones. Decisiones importantes. 1 de 2.')
        self.assertEqual(h.speak('_down'), 'Formar Noruega, no disponible.')
        self.assertEqual(h.speak('_down'), 'Decisiones personales.')
        self.assertEqual(h.speak('_down'), 'Convocar fiesta.')
        h.press('confirm')
        self.assertEqual(self.selected, ['Convocar fiesta'])
        self.assertEqual(h.speak('_down'), 'Ir de caza.')

    def test_groups_fold_with_intro(self):
        h = self.h
        h.claim()
        h.publish()
        self.assertEqual(h.speak('confirm'), 'Plegado.')
        self.assertEqual(h.speak('_down'), 'Decisiones personales.')
        self.assertEqual(h.speak('_up'), 'Decisiones importantes.')
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        self.assertEqual(h.speak('_down'), 'Formar Noruega, no disponible.')
        self.assertIn('aac_dc_fold_0', dc.VARIABLES)


# --- Detalle de la decisión ---
class Detail(Obj):
    def __init__(self, log, **values):
        base = dict(GetTitle='Convocar fiesta', GetDescription='Reúne a tu corte.', IsDefaultWidgetShown=True, HasEffect=True,
                    GetEffectDescription='Empieza una fiesta', HasRequirements=False, GetRequirementsDescription='',
                    HasCost=True, GetCostDescription='Coste: 100 de oro', HasNextStep=False, GetNextStepButtonLabel='Siguiente',
                    GetConfirmText='Tomar decisión', CanConfirm=True, GetConfirmTooltip='Se puede tomar',
                    GetDecision=Obj(GetKey='host_feast', IsValid=True))
        super().__init__(**{**base, **values})
        self.__dict__['log'] = log

    @property
    def Confirm(self):
        self.log.append('confirm')


class DecisionDetailTests(unittest.TestCase):
    def setUp(self):
        self.opened, self.log = [], []
        self.detail = Detail(self.log)
        self.h = harness(self, dd, DecisionDetailView=self.detail, **environment((), self.opened))
        self.h.e.values['aac_dd_open'] = 'yes'

    def test_reads_title_description_effects_cost_and_button(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'decision_detail')
        self.assertEqual(h.speak(), 'Convocar fiesta.')
        self.assertEqual([h.speak('_down') for _ in range(4)],
                         ['Reúne a tu corte.', 'Efectos: Empieza una fiesta.', 'Coste: 100 de oro.', 'Tomar decisión: Intro.'])
        self.detail.CanConfirm = False
        self.detail.GetConfirmTooltip = 'Necesitas 100 de oro'
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), 'Tomar decisión. No disponible. Necesitas 100 de oro.')

    def test_decision_with_its_own_options_warns_and_reads_the_next_step(self):
        h = self.h
        self.detail.IsDefaultWidgetShown, self.detail.HasNextStep = False, True
        h.claim()
        h.publish()
        self.assertEqual([h.speak('_down') for _ in range(3)],
                         ['Esta decisión tiene opciones sin lectura todavía.', 'Coste: 100 de oro.', 'Siguiente: Intro.'])

    def test_confirm_is_announced_after_the_window_closes(self):
        h = self.h
        h.claim()
        h.publish()
        source = dd.adapt_window((GAME / dd.SOURCE).read_text(encoding='utf-8-sig'), SESSION)
        source = dd.SHEET.announce_native(source, GUI, BINDINGS)
        confirm = next(b for b in parse(source).descendants()
                       if any(p.key == 'onclick' and p.value == '[DecisionDetailView.Confirm]' for p in b.properties))
        self.assertTrue(confirm.get('enabled').startswith('[And(DecisionDetailView.CanConfirm, '))
        h.execute(confirm, 'onclick')
        self.assertEqual(self.log, ['confirm'])
        # Tomar la decisión cierra el detalle: su hoja deja de latir, el aviso sale del HUD.
        h.e.values['aac_dd_open'] = ''
        announcer = next(b for b in h.hud.children if b.get('name') == 'aac_dd_announcer')
        h.step(announcer)
        item = h.decode(h.e.values[dd.SPEC.outbox])
        self.assertEqual((item.notice, item.speech), ('nativekey', 'Decisión tomada: Convocar fiesta.'))

    def test_sheet_stops_evaluating_when_the_window_loses_its_decision(self):
        """Run 40fddfa9: CK3 falló al cerrar el detalle con Escape; sin decisión no late nada."""
        h = self.h
        h.claim()
        h.publish()
        self.assertTrue(h.live())
        self.detail.GetDecision.IsValid = False
        self.assertEqual(h.live(), [])
        self.assertNotIn('IsGameViewOpen', dd.SPEC.raw)

    def test_requirement_marks_are_read(self):
        from character_sheet_model import clean_sheet_text
        text = clean_sheet_text('Requisitos: @trigger_fail! Fama alta\n @trigger_pass_inactive! Opción B\n @trigger_pass! Fe')
        self.assertEqual(text, 'Requisitos: No cumple. Fama alta\n Cumple. Opción B\n Cumple. Fe')

    def test_root_lifecycle_sets_the_open_flag(self):
        source = dd.adapt_window((GAME / dd.SOURCE).read_text(encoding='utf-8-sig'), SESSION)
        root = next(b for b in parse(source).children if b.get('name') == dd.ROOT)
        states = {s.get('name'): s for s in root.children if s.kind == 'state'}
        e = GuiEvaluator()
        e.run(states['_show'], 'on_start')
        self.assertEqual(e.values['aac_dd_open'], 'yes')
        e.run(states['_hide'], 'on_start')
        self.assertEqual(e.values['aac_dd_open'], '')


# --- Ejército (F3) ---
def breakdown(value: float) -> Obj:
    return Obj(GetFixedPointValue=value)


def regiment(name: str, raised: bool = True, stationed: bool = True) -> Obj:
    return Obj(GetMAAType=Obj(GetNameNoTooltip=name), BuildCurrentRegimentCountString='500', IsRaised=raised,
               GetMAAChunkCount=3, CalcMaxMAAChunkCount=5, GetTotalCostString='2,5', GetOriginProvince=Obj(IsValid=stationed),
               GetMAATooltip=f'Tooltip de {name}')


def hired(name: str, soldiers: int, by_player: bool = False, by_other: bool = False) -> Obj:
    return Obj(GetNameNoTooltip=name, GetCurrentSoldiers=soldiers, IsHiredByPlayer=by_player, IsHired=by_player or by_other,
               GetHireTooltip=f'Contratar {name}', GetHireableRulerCost='120 de oro')


class MilitaryTests(unittest.TestCase):
    CONTEXTS = {'MilitaryView.GetMilitaryItem.GetOwnedMaa': 'Regiment', 'MilitaryView.GetEventTroops': 'MilitaryViewEventTroop',
                **{f'MilitaryView.{m}': 'HiredTroopItem' for m in ('GetHiredMercenaries', 'GetHiredHolyOrders', 'GetAllMercenaries',
                                                                   'GetAllHireableRulers', 'GetAllHolyOrders')}}

    def setUp(self):
        self.opened = []
        self.tab = 'owned_armies'
        resources = ('Gold', 'Treasury', 'Prestige', 'Piety', 'BarterGoods')
        costs = {'Gold': 4.25, 'Treasury': 0, 'Prestige': 0, 'Piety': 0.5, 'BarterGoods': 0}
        self.view = Obj(
            IsTabActive=lambda tab: tab == self.tab,
            GetComposition=Obj(GetSoldierCountString='1.250', HasRaisedSoldiers=False, GetUnraisedNumberOfSoldiers=0,
                               GetArmyCompositionTooltip='Composición', GetLeviesCountString='900'),
            UsesTreasuryForLevies=False, UsesBarterGoodsForLevies=False, GetLevyGoldExpense=1.5, GetLevyTreasuryExpense=0,
            GetLevyBarterGoodsExpense=0, GetMAACountAndCapString='2/4', GetMAACountAndCapTooltip='Límite',
            HasAnyRaisedMilitaryExpenses=True, IsMilitaryReinforcementsEnabled=True, GetMilitaryReinforcementCostTooltip='Refuerzo',
            GetMilitaryItem=Obj(GetOwnedMaa=[regiment('Lanceros'), regiment('Arqueros', stationed=False)]),
            GetEventTroops=[], GetHiredMercenaries=[hired('Compañía Varega', 800, by_player=True)], GetHiredHolyOrders=[],
            GetAllMercenaries=[hired('Compañía Varega', 800, by_player=True), hired('Banda Negra', 1200)],
            GetAllHireableRulers=[], GetAllHolyOrders=[hired('Templarios', 3000, by_other=True)],
            **{f'Get{r}MilitaryExpenses': breakdown(costs[r]) for r in resources},
            **{f'HasAllRaised{r}MilitaryExpenses': r == 'Gold' for r in resources},
            **{f'GetAllRaised{r}MilitaryExpenses': breakdown(9 if r == 'Gold' else 0) for r in resources})
        game_player = player(IsLandlessRuler=False, IsAtWar=False, HasDomainProvincesForMAAOrigin=True,
                             GetGovernment=Obj(HasRule=lambda rule: False))
        env = environment(('military',), self.opened, GetPlayer=game_player)
        env.update(MilitaryView=self.view, PlayerCanRaiseAnyRallyPoint=False, GetPlayerRaiseAllTooltip='No estás en guerra',
                   GetKnightCount=lambda character: 3, GetKnightLimit=lambda character: 6,
                   IsLandlessAdventurer=lambda character: False, IsNomad=lambda character: False)
        self.h = harness(self, mv, self.CONTEXTS, **env)

    def test_summary_opens_with_soldiers_and_reminds_the_raise_key(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'military')
        self.assertEqual(h.speak(), 'Soldados totales: 1.250.')
        self.assertEqual([h.speak('_down') for _ in range(6)], [
            'Levas: 900. Mantenimiento: 1,5 de oro.', 'Caballeros: 3 de 6.', 'Hombres de armas: 2/4.',
            'Mantenimiento mensual: 4,3 de oro, 0,5 de piedad. Máximo: 9,0 de oro.',
            'Refuerzo mensual: activado.', 'Reclutar ejércitos: no disponible ahora.'])
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'No estás en guerra')

    def test_troops_tab_lists_men_at_arms_and_hired_companies(self):
        h = self.h
        h.claim()
        h.publish()
        self.assertEqual(h.speak('zoom_in'), 'Hombres de armas. Lanceros: 500, tamaño 3 de 5. Coste mensual: 2,5. 1 de 2.')
        self.assertEqual(h.speak('_down'), 'Arqueros: 500, tamaño 3 de 5, Desacantonado. Coste mensual: 2,5.')
        # Sin tropas especiales: Av Pág las salta.
        self.assertEqual(h.speak('zoom_in'), 'Mercenarios y órdenes militares. Compañía Varega, 800 soldados, Bajo tu mando. 1 de 1.')

    def test_mercenary_subtabs_are_tabs(self):
        h = self.h
        h.claim()
        h.publish()
        self.tab = 'mercenary'
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Mercenarios. Compañía Varega, 800 soldados, Bajo tu mando. 1 de 2.')
        self.assertEqual(h.speak('_down'), 'Banda Negra, 1200 soldados, Disponibles.')
        h.e.values['military_view_mercenaries'] = 'holy_orders'
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Órdenes militares. Templarios, 3000 soldados, Ya contratadas. 1 de 1.')

    def test_no_row_has_its_own_intro(self):
        self.assertNotIn('confirm', mv.SHEET.own_shortcuts())
        source = mv.SHEET.announce_native((GAME / mv.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        raise_all = next(b for b in parse(source).descendants() if b.get('name') == 'tutorial_highlight_raise_troops_button')
        self.assertTrue(raise_all.get('enabled').startswith('[And(PlayerCanRaiseAnyRallyPoint, '))
        clicks = [p.value for p in raise_all.properties if p.key == 'onclick']
        self.assertEqual(clicks[-1], '[PlayerRaiseAllRegiments]')


# --- Ventanas reales, manifiesto y compañera ---
class RealWindowTests(unittest.TestCase):
    def test_real_windows_adapt_audit_and_parse(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                source = (GAME / module.SOURCE).read_text(encoding='utf-8-sig')
                self.assertEqual(module.SHEET.audit(source, GUI, BINDINGS), [])
                hud, windows = module.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
                self.assertEqual(list(windows), [module.SOURCE.removeprefix('game/')])
                tree = parse(next(iter(windows.values())))
                root = next(b for b in tree.children if b.get('name') == module.ROOT)
                self.assertTrue(any(b.get('name') == module.SHEET.root_widget for b in root.descendants()))
                self.assertIn(f'{module.SHEET.root_widget}_release', hud)

    def test_generated_windows_are_in_the_installer_inventory(self):
        """Run 71ff5cda: el detalle de decisión no se instaló porque faltaba en dev-common.ps1."""
        import json
        events = set(json.loads((ROOT / 'tools/event_contract.json').read_text(encoding='utf-8'))['outputs'])
        installer = (ROOT / 'tools/dev-common.ps1').read_text(encoding='utf-8-sig')
        hud = (GUI / 'hud.gui').read_text(encoding='utf-8-sig')
        for spec in campaign_sheets.SHEETS:
            _, windows = spec.load().build(GAME, hud, SESSION, BINDINGS)
            for relative in windows:
                with self.subTest(sheet=spec.focus, file=relative):
                    self.assertTrue(relative in events or f"'{relative}'" in installer, relative)

    def test_council_location_window_is_another_window(self):
        source = (GAME / cn.SOURCE).read_text(encoding='utf-8-sig')
        self.assertEqual(cn.SHEET.audit(source, GUI, BINDINGS), [])
        bare = cn.Sheet(**{**cn.sheet_options(cn.SPEC), 'root': 'CouncilWindow', 'root_widget': 'aac_council_sheet',
                           'identity': "'x'", 'categories': cn.CATEGORIES, 'tabs': cn.TABS, 'fixed_count': 0,
                           'notices': cn.NOTICES})
        self.assertTrue(any('close_assignment_window' in p for p in bare.audit(source, GUI, BINDINGS)))

    def test_manifest_entries_are_decoded_without_companion_code(self):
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
                self.assertEqual((item.surface, item.speech), (module.SHEET.window, 'Categoría. Dato.'))

    def test_variables_are_cleared_on_return_to_menu(self):
        names = campaign_sheets.variables()
        for module in MODULES:
            self.assertIn(module.SPEC.outbox, names)
        self.assertIn('aac_dd_open', names)
        self.assertIn('aac_dc_fold_63', names)


class SmallFixesTests(unittest.TestCase):
    def test_one_year_is_singular(self):
        e = GuiEvaluator()
        e.environment.update(IntToString=lambda v: str(number(v)), EqualTo_int32=lambda a, b: number(a) == number(b))
        for age, text in ((1, '1 año'), (2, '2 años'), (40, '40 años')):
            e.environment['Age'] = age
            self.assertEqual(eval(years('Age'), {'__builtins__': {}}, e.environment), text)

    def test_detail_about_oneself_has_a_single_stop(self):
        from character_sheet_model import CharacterSheetMessage
        message = CharacterSheetMessage('s', 1, 1, '', True, 'persons', 'scalar', -1, 0, 'Personas', '', 'Eres tú.')
        self.assertEqual(message.speech, 'Eres tú.')
        message = CharacterSheetMessage('s', 1, 1, '', True, 'persons', 'scalar', -1, 0, 'Personas', '', 'heredero\nhijo')
        self.assertEqual(message.speech, 'heredero, hijo.')


if __name__ == '__main__':
    unittest.main()
