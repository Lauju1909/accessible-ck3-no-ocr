"""Hojas de pestaña principal 0.3.5: Ejército (F3), Consejo (F4), Corte (F5), Intriga (F6), Decisiones (F8) y su detalle."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import council_choice_sheet as pc  # noqa: E402
import council_sheet as cn  # noqa: E402
import court_appoint_sheet as ap  # noqa: E402
import court_sheet as ct  # noqa: E402
import decision_detail_sheet as dd  # noqa: E402
import game_dialog_sheet as gd  # noqa: E402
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
MODULES = (mv, cn, ct, ig, dc, dd, pc, ap)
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
    'MAA_UNSTATIONED': 'Desacantonado', 'game_concept_stationed': 'Acantonado', 'MV_MERCENARIES_SELECTION_MERCENARIES': 'Mercenarios',
    'MV_MERCENARIES_SELECTION_HIREABLE_RULERS': 'Mercenarios especiales', 'MV_HOLY_ORDERS': 'Órdenes militares',
    'MV_MERCENARIES_STATUS_COMMANDED': 'Bajo tu mando', 'MV_MERCENARIES_STATUS_AVAILABLE': 'Disponibles',
    'task_promote_culture': 'Promover cultura', 'task_fabricate_claim': 'Fabricar derecho',
    'HIRED_TROOPS_VIEW_NOT_AVAILABLE': 'Ya contratadas', 'APPOINT_COURT_POSITION_VIEW_appoint_button': 'Nombrar', 'MILITARY_VIEW_HIRED_TROOPS': 'Mercenarios y órdenes militares',
}


def player(**values) -> Obj:
    base = dict(GetID=1, HasCompanionAI=False, HasActiveCompanionAISetting=lambda key: False, MakeScope=Obj(Var=lambda key: Obj(GetValue=0)), Custom=lambda key: key,
                GetLiege=Obj(Custom=lambda key: 'Reino'), GetTopLiege=Obj(Custom=lambda key: 'Imperio'), GetCourt=[])
    return Obj(**{**base, **values})


def environment(views: tuple[str, ...], opened: list, **values) -> dict:
    hidden = Obj(IsShownForPlayer=False, GetTitleForPlayer='', Self=None)
    base = dict(IsGameViewOpen=lambda view: view in views, DefaultOnCharacterClick=opened.append,
                GetDecisionWithKey=lambda key: hidden,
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
    base = dict(GetUINameNoTooltip=name, GetID=ident, IsValid=True, IsHostage=False, IsTraveling=False, IsLocalPlayer=False,
                GetOpinionOf=lambda other: 5, GetRelationToString=lambda other: 'Cortesano',
                GetRelationToStringExtended=lambda other: 'Cortesano tuyo',
                # 0.5.5: tarjeta del consejero (opinión, parentesco, obispo, tierras).
                GetLiege=Obj(), HasRelationTo=lambda other: False, GetPlayerDynastyRelationFrame=9,
                GetPlayerDynastyRelationTooltip='Miembro de tu dinastía', IsTheocraticLesseeOf=lambda other: False,
                TheocraticLesseeHasApprovalStatus=True, TheocraticLesseeApprovesOfLiege=True,
                GetTheocraticLesseeApprovalTooltip='El obispo respalda a su señor', HasLandedTitles=False,
                GetOpinionHeadingText=lambda other: 'Opinión', GetOpinionBreakdownText=lambda other: '+5 Amistad')
    return Obj(**{**base, **values})


NOBODY = person('', 0, IsValid=False)


# --- Consejo (F4) ---
def task(position: str, name: str, who: Obj = NOBODY, target: str = '', eta: str = '', main: bool = True) -> Obj:
    return Obj(GetPositionName=position, GetCouncillor=who, HasMainSkill=main, GetTaskTarget=target, GetETA=eta,
               GetScopes=None, GetTaskTypeOrDefault=Obj(GetName=name, GetEffectDesc=lambda scopes: f'Efecto de {name}'))


class Logged(Obj):
    """Acción nativa sin argumentos: leerla la registra (como un onclick)."""

    def __getattr__(self, name):
        actions = self.__dict__.get('actions', {})
        if name in actions:
            self.log.append(actions[name])
            return None
        raise AttributeError(f'Atributo no simulado: {name}')


def post(active: Obj, skill: tuple[str, int] = ('Diplomacia', 12), tasks=(), log=None, selectable=True,
         potential=True) -> Obj:
    return Logged(GetActiveCouncilTask=active, GetMainSkillItem=Obj(GetName=skill[0], GetValue=skill[1], GetSkillBreakdownTooltip='Base 10, educación +2'),
                  GetSkillItemForTask=lambda kind: Obj(GetName='Diplomacia'), GetSkillModifierForTask=lambda kind: kind.modifier,
                  GetPotentialCouncilTasks=list(tasks), CanSelectCouncillor=selectable,
                  CanPotentiallySelectCouncillor=potential, GetSelectCouncillorTooltip='No puedes cambiarlo ahora',
                  log=log if log is not None else [], actions={'SelectCouncillor': ('choose', active.GetPositionName)})


def potential(name: str, log: list, active=False, selectable=True, county=False, visible=True, modifier=None) -> Obj:
    kind = Obj(GetName=name, GetEffectDesc=lambda scopes: f'Efecto de {name}', IsCountyTask=county, IsCourtTask=False,
               HasMainSkill=modifier is not None, modifier=modifier or 0)
    return Logged(GetCouncilTaskType=kind, IsActive=active, CanSelect=selectable, IsVisible=visible,
                  GetCannotSelectTooltip='Requisitos sin cumplir', log=log, actions={'SelectTaskType': ('task', name)})


class CouncilTests(unittest.TestCase):
    def setUp(self):
        self.opened, self.log = [], []
        log = self.log
        names = {'councillor_vizier': 'Visir', 'councillor_court_chaplain': 'Capellán', 'councillor_marshal': 'Mariscal',
                 'councillor_spymaster': 'Maestro espía'}
        self.posts = {
            'councillor_spouse': post(task('Cónyuge', 'Ayudar al gobernante', person('Ylva', 8), main=False)),
            'councillor_chancellor': post(task('Canciller', 'Gestionar asuntos exteriores', person('Ragnar', 7),
                                               'Reino de Noruega', '3 meses'), log=log, tasks=(
                potential('Gestionar asuntos exteriores', log, active=True), potential('Oculta', log, visible=False),
                potential('Integrar título', log, modifier=3), potential('Fabricar derecho', log, selectable=False),
                potential('Promover cultura', log, county=True))),
            'councillor_steward': post(task('Mayordomo', 'Sin tarea')),
        }
        self.window = Obj(GetCouncillor=lambda key: self.posts.get(key) or post(task(names.get(key, key), 'Sin tarea')),
                          IsPlayerCouncilShown=True, CanShowTopLiegeTab=False,
                          IsLiegeCouncilShown=False, IsTopLiegeCouncilShown=False, GetPositionAtLiege='Consejero',
                          GetPositionAtTopLiege='Súbdito',
                          GetCharacter=Obj(GetGovernment=Obj(HasGovernmentFlag=lambda flag: False)))
        contexts = {**{posts.model: 'Character' for posts in cn.PLAYER_POSTS},
                    'GuiCouncilPosition.GetPotentialCouncilTasks': 'GuiPotentialCouncilTask'}
        datacontexts = {posts.context: 'GuiCouncilPosition' for posts in cn.PLAYER_POSTS}
        self.valid = {}
        focus = Obj(GetCounty=Obj(GetCapital='capital_oriel', GetTitle=Obj(GetNameNoTooltip='Condado de Oriel')))
        council_player = player(
            GetCapitalLocation=Obj(GetTitle=Obj(GetKey='c_ulster')), IsIndependentRuler=False,
            IsCouncilTaskValid=lambda key, province: self.valid.get(key, True),
            GetStartCouncilTaskInTooltip=lambda key, province: 'No es posible aquí',
            StartCouncilTaskIn=lambda key, province: log.append(('county', key, province)))
        for key in ('councillor_spouse', 'councillor_chancellor'):
            self.posts[key].GetActiveCouncilTask.GetCouncillor.GetLiege = council_player
        self.h = harness(self, cn, contexts, datacontexts, CouncilWindow=self.window, GetTitleByKey=lambda key: Obj(GetProvince=focus),
                         HasAccessToMinistry=lambda character: False, ObjectsEqual=lambda a, b: a is b,
                         # Run dd93601f: el modelo vacío del juego no da más de cinco elementos.
                         GetNullCharacterDataModel=lambda n: [None] * min(5, number(n)),
                         **environment(('council_window',), self.opened, GetPlayer=council_player))
        with_toggle(self.h)

    def test_county_task_keys_exist_in_the_game(self):
        """0.5.4: las claves de tarea de condado deducidas por nombre existen en el juego y son de condado."""
        import re
        game = Path(GAME) / 'game'
        tasks = ''.join(f.read_text(encoding='utf-8-sig') for f in (game / 'common/council_tasks').glob('0*.txt'))
        names = (game / 'localization/spanish/council_tasks_l_spanish.yml').read_text(encoding='utf-8-sig')
        for key in cn.COUNTY_TASKS:
            body = re.search(rf'^{key} = \{{(.*?)(?=^task_\w+ = \{{|\Z)', tasks, re.S | re.M).group(1)
            self.assertIn('task_type_county', body[:600], key)
            self.assertRegex(names, rf'(?m)^ {key}: "')

    def test_opens_in_the_tab_and_reads_positions_in_native_order(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'council')
        self.assertEqual(h.speak(), 'Pestaña Tu consejo. Ctrl+2: consejo del señor. Cónyuge: Ylva, opinión +5. Tarea: Ayudar al gobernante.')
        self.assertEqual(h.speak('_down'), 'Capellán: sin nombrar.')
        self.assertEqual(h.speak('_down'), 'Canciller: Ragnar, Diplomacia 12, opinión +5. Tarea: Gestionar asuntos exteriores, '
                                           'Reino de Noruega, 3 meses.')
        self.assertEqual(h.speak('_down'), 'Mayordomo: sin nombrar.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efecto de Sin tarea')
        # Run dd93601f: la lista no pasaba del canciller (modelo vacío de cinco elementos).
        self.assertEqual(h.speak('_down'), 'Mariscal: sin nombrar.')
        self.assertEqual(h.speak('_down'), 'Maestro espía: sin nombrar.')
        self.assertEqual(h.speak('_down'), 'Maestro espía: sin nombrar.')
        self.assertEqual(h.speak('_up'), 'Mariscal: sin nombrar.')
        self.assertEqual(h.speak('_up'), 'Mayordomo: sin nombrar.')
        self.assertTrue(h.speak('_up').startswith('Canciller: Ragnar'))

    def test_intro_unfolds_the_post_with_its_sheet_appointment_and_tasks(self):
        """0.3.6: Intro despliega el puesto; Ficha, Cambiar consejero y las tareas son sus hijos."""
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        h.speak('_down')
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        self.assertEqual(h.speak('_down'), 'Ficha de Ragnar.')
        h.press('confirm')
        self.assertEqual(self.opened, [7])
        self.assertEqual(h.speak('_down'), 'Cambiar consejero.')
        h.press('confirm')
        self.assertEqual(self.log, [('choose', 'Canciller')])
        # 0.5.5: datos de la tarjeta, solo lectura (parentesco y obispo se saltan si no aplican).
        self.assertEqual(h.speak('_down'), 'Opinión de Ragnar hacia ti: +5.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Opinión +5 Amistad')
        self.assertEqual(h.speak('_down'), 'Habilidad: Diplomacia 12.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Base 10, educación +2')
        self.assertEqual(h.speak('_down'), 'Gestionar asuntos exteriores, activa.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efecto de Gestionar asuntos exteriores')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Ya es la tarea activa.')
        # La tarea oculta se salta.
        self.assertEqual(h.speak('_down'), 'Integrar título.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('task', 'Integrar título'))
        self.assertEqual(h.announce(), 'Tarea elegida: Integrar título.')
        self.assertEqual(h.speak('_down'), 'Fabricar derecho, no disponible.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Requisitos sin cumplir.')
        self.assertEqual(h.speak('_down'), 'Promover cultura, en Condado de Oriel.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efecto de Promover cultura')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('county', 'task_promote_culture', 'capital_oriel'))
        self.assertEqual(h.announce(), 'Tarea elegida: Promover cultura en Condado de Oriel.')
        # Sin cumplir los requisitos: el motivo del juego, y la fila lo dice.
        self.valid['task_promote_culture'] = False
        self.assertEqual(h.speak('_up'), 'Fabricar derecho, no disponible.')
        self.assertEqual(h.speak('_down'), 'Promover cultura, en Condado de Oriel, no disponible aquí.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efecto de Promover cultura. No es posible aquí')
        before = len(self.log)
        h.press('confirm')
        self.assertEqual(h.announce(), 'No es posible aquí.')
        self.assertEqual(len(self.log), before)
        # Tras la última tarea, el puesto siguiente; hacia arriba se vuelve por las tareas y las acciones.
        self.assertEqual(h.speak('_down'), 'Mayordomo: sin nombrar.')
        self.assertEqual(h.speak('_up'), 'Promover cultura, en Condado de Oriel, no disponible aquí.')
        for _ in range(2):
            h.speak('_up')
        # La tarea oculta también se salta hacia arriba.
        self.assertEqual(h.speak('_up'), 'Gestionar asuntos exteriores, activa.')
        self.assertEqual(h.speak('_up'), 'Habilidad: Diplomacia 12.')
        self.assertEqual(h.speak('_up'), 'Opinión de Ragnar hacia ti: +5.')
        self.assertEqual(h.speak('_up'), 'Cambiar consejero.')
        self.assertEqual(h.speak('_up'), 'Ficha de Ragnar.')
        self.assertTrue(h.speak('_up').startswith('Canciller: Ragnar'))
        self.assertEqual(h.speak('confirm'), 'Plegado.')
        self.assertEqual(h.speak('_down'), 'Mayordomo: sin nombrar.')

    def test_councillor_card_reads_opinion_kinship_bishop_and_lands(self):
        """0.5.5: opinión, parentesco, aprobación del obispo y tierras, que el juego solo muestra como iconos."""
        h = self.h
        ragnar = self.posts['councillor_chancellor'].GetActiveCouncilTask.GetCouncillor
        ragnar.GetOpinionOf = lambda other: -9
        ragnar.GetPlayerDynastyRelationFrame = 2
        ragnar.GetPlayerDynastyRelationTooltip = 'Miembro de tu familia y dinastía'
        ragnar.IsTheocraticLesseeOf = lambda other: True
        ragnar.TheocraticLesseeApprovesOfLiege = False
        ragnar.HasLandedTitles = True
        ragnar.HasRelationTo = lambda other: True
        h.claim()
        h.publish()
        h.speak('_down')
        # Fila: solo cifra y marcas que aplican.
        self.assertEqual(h.speak('_down'), 'Canciller: Ragnar, Diplomacia 12, opinión -9, Cortesano, pariente, desaprueba a su señor, '
                                           'con tierras. Tarea: Gestionar asuntos exteriores, Reino de Noruega, 3 meses.')
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        h.speak('_down')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Opinión de Ragnar hacia ti: -9.')
        self.assertEqual(h.speak('_down'), 'Parentesco: Miembro de tu familia y dinastía.')
        self.assertEqual(h.speak('_down'), 'Aprobación del obispo: desaprueba a su señor.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'El obispo respalda a su señor')
        ragnar.TheocraticLesseeApprovesOfLiege = True
        self.assertEqual(h.speak('_down'), 'Habilidad: Diplomacia 12.')
        h.speak('_up')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'El obispo respalda a su señor')
        self.assertEqual(h.speak('_down'), 'Habilidad: Diplomacia 12.')

    def test_vacant_spouse_post_reads_the_game_name_of_the_position(self):
        """Run 4fefe219: sin cónyuge el puesto no trae nombre de tarea y se leía «: sin nombrar»."""
        h = self.h
        self.posts['councillor_spouse'] = post(task('', 'Sin tarea'))
        h.claim()
        self.assertEqual(h.speak(), 'Pestaña Tu consejo. Ctrl+2: consejo del señor. councillor_spouse: sin nombrar.')

    def test_empty_post_offers_appointment_and_refusal_reads_the_reason(self):
        h = self.h
        steward = post(task('Mayordomo', 'Sin tarea'), log=self.log, selectable=False)
        self.posts['councillor_steward'] = steward
        h.claim()
        h.publish()
        for _ in range(3):
            h.speak('_down')
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        # Sin consejero no hay ficha.
        self.assertEqual(h.speak('_down'), 'Nombrar consejero. No disponible.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'No puedes cambiarlo ahora.')
        self.assertEqual(self.log, [])

    def test_liege_council_is_read_only_and_intro_opens_the_councillor(self):
        h = self.h
        h.claim()
        h.publish()
        self.window.IsPlayerCouncilShown, self.window.IsLiegeCouncilShown = False, True
        h.settle()
        h.publish()
        h.speak('_down')
        h.speak('_down')
        h.press('confirm')
        self.assertEqual(self.opened, [7])

    def test_reopening_is_announced_once_even_if_the_slow_cycle_runs_first(self):
        """Run 2f0b0095: F4, F5 y F6 decían la apertura dos veces (ciclo de 0,2 s antes que el observador)."""
        h = self.h
        h.e.values.update(aac_campaign_focus='campaign', aac_cn_tab='liege')   # pestaña de la apertura anterior
        h.hud_pulse()
        work = h.named('aac_cn_work')
        h.step(*work[0])
        self.assertIsNone(h.publish())
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Tu consejo. Ctrl+2: consejo del señor. Cónyuge: Ylva, opinión +5. Tarea: Ayudar al gobernante.')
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
        self.assertEqual(h.speak(), 'Pestaña Tu consejo. Ctrl+2: consejo del señor. Visir: Halfdan, Diplomacia 12, opinión hacia su señor +5. Tarea: Gobernar.')
        self.window.IsPlayerCouncilShown, self.window.IsLiegeCouncilShown = False, True
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Consejero de Reino del señor. Visir: Halfdan, Diplomacia 12, opinión hacia su señor +5. Tarea: Gobernar.')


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
                          AccessCourtPositionWindow=Obj(GetCourtOrCouncilPositionItems=[], GetDeniedCourtPositions=[], HasEmployedPositions=False),
                          GetMassPrisonerActionTooltip=lambda key: f'Tooltip {key}',
                          MassPrisonerAction=self.actions.append)
        self.h = harness(self, ct, self.CONTEXTS, self.DATACONTEXTS, CourtWindow=self.window, IsDataModelEmpty=lambda model: not model,
                         **environment(('court_window',), self.opened))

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
                    GetDecision=Choice(log))
        super().__init__(**{**base, **values})
        self.__dict__['log'] = log

    @property
    def Confirm(self):
        self.log.append('confirm')

    @property
    def ToggleCustomWidgetState(self):
        self.log.append('toggle')
        self.IsDefaultWidgetShown = not self.IsDefaultWidgetShown


class Choice(Obj):
    """La decisión del detalle (Decision): su casilla «Notificar cuando esté disponible»."""

    def __init__(self, log):
        super().__init__(GetKey='host_feast', IsValid=True, IsImportantForPlayer=False)
        self.__dict__['log'] = log

    @property
    def OnToggleImportantForPlayer(self):
        self.log.append('important')
        self.IsImportantForPlayer = not self.IsImportantForPlayer


class OptionList(Obj):
    """DecisionViewWidgetOptionList: OnSelect marca la entrada elegida, como el juego."""

    def __init__(self, log, entries):
        super().__init__(GetEntries=entries)
        self.__dict__['log'] = log

    def OnSelect(self, entry):
        self.log.append(('select', entry.GetName))
        for other in self.GetEntries:
            other.IsSelected = other is entry


def entry(name: str, enabled: bool = True, tooltip: str = '') -> Obj:
    return Obj(GetName=name, IsEnabled=enabled, IsSelected=False, GetTooltip=tooltip or f'Tooltip de {name}')


class DecisionDetailTests(unittest.TestCase):
    def setUp(self):
        self.opened, self.log = [], []
        self.detail = Detail(self.log)
        self.h = harness(self, dd, {dd.ENTRIES: 'Entry'}, {'DecisionDetailView.GetDecision': 'Decision'},
                         DecisionDetailView=self.detail, **environment((), self.opened))
        self.h.e.values['aac_dd_open'] = 'yes'

    def with_options(self, name: str, entries: list) -> None:
        """El widget de opciones dentro de custom_widgets_container (visible solo en la vista propia)."""
        label, view = dd.OPTION_WIDGETS[name]
        self.h.e.environment['DecisionViewWidgetOptionList'] = OptionList(self.log, entries)
        widget = parse(f'''widget = {{ name = aac_test_custom visible = "[Not(DecisionDetailView.IsDefaultWidgetShown)]"
            {dd.mirror(label, view)}
            {dd.OPTION_LIST.file_widgets(dd.SHEET, SESSION)}
        }}''')
        self.h.window.children.extend(widget.children)
        self.mirror()

    def mirror(self) -> None:
        for block, context in self.h.named('aac_dd_options_mirror'):
            self.h.step(block, context)

    def test_reads_title_description_effects_cost_and_button(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'decision_detail')
        self.assertEqual(h.speak(), 'Convocar fiesta.')
        self.assertEqual([h.speak('_down') for _ in range(5)],
                         ['Reúne a tu corte.', 'Efectos: Empieza una fiesta.', 'Coste: 100 de oro.',
                          'Tomar decisión, Control Intro.', 'DECISIONS_VIEW_MAJOR_TOGGLE: sin marcar.'])
        h.press('confirm')
        self.assertEqual((self.log, h.announce()), (['important'], 'Marcada.'))
        h.press('_up')
        self.detail.CanConfirm = False
        self.detail.GetConfirmTooltip = 'Necesitas 100 de oro'
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), 'Tomar decisión. No disponible. Necesitas 100 de oro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual((self.log, h.announce()), (['important'], 'No se puede tomar la decisión. Necesitas 100 de oro.'))

    def test_decision_with_unread_widget_warns_and_reads_the_next_step(self):
        h = self.h
        self.detail.IsDefaultWidgetShown, self.detail.HasNextStep = False, True
        h.claim()
        h.publish()
        self.assertEqual([h.speak('_down') for _ in range(3)],
                         ['Esta decisión tiene opciones sin lectura todavía.', 'Coste: 100 de oro.', 'Siguiente, Control Intro.'])

    def test_isolate_capital_options_are_chosen_with_intro_and_ctrl_intro_takes_the_steps(self):
        """Pedido del jugador (7 de noviembre de 2026): Aislar capital con una peste cerca."""
        h, d = self.h, self.detail
        d.GetTitle, d.GetDescription = 'Aislar capital', 'Cuando una peste se cierne sobre nuestra capital.'
        d.IsDefaultWidgetShown, d.HasNextStep, d.HasEffect, d.HasCost = False, True, False, False
        d.GetNextStepButtonLabel, d.GetConfirmText = 'Elegir una acción', 'Aislar capital'
        h.e.environment['Localize'] = lambda key: {**LOC, 'SELECT_VALID_OPTION': 'Seleccionar una opción válida',
                                                   'BACK_LABEL': 'Atrás'}.get(key, key)
        self.with_options('decision_view_widget_option_list_generic.gui', [
            entry('Aislar capital', tooltip='Debe haber una epidemia en tu señorío'),
            entry('Fin del aislamiento de la capital', False, 'Tu capital debe encontrarse en aislamiento')])
        h.claim()
        self.assertEqual(h.speak(), 'Aislar capital.')
        self.assertEqual([h.speak('_down') for _ in range(5)],
                         ['Cuando una peste se cierne sobre nuestra capital.', 'Seleccionar una opción válida.',
                          'Aislar capital.', 'Fin del aislamiento de la capital, no disponible.',
                          'Elegir una acción, Control Intro.'])
        self.assertEqual(h.speak('_up'), 'Fin del aislamiento de la capital, no disponible.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Tu capital debe encontrarse en aislamiento')
        h.press('confirm')
        self.assertEqual((self.log, h.announce()), ([], 'No disponible. Tu capital debe encontrarse en aislamiento.'))
        h.press('_up')
        h.press('confirm')
        self.assertEqual((self.log, h.announce()), ([('select', 'Aislar capital')], 'Seleccionada: Aislar capital.'))
        self.assertEqual(h.speak('_alt_v', IsAltDown=True), 'Aislar capital, seleccionada.')
        # Ctrl+Intro desde la opción: «Elegir una acción»; la vista por defecto lee los efectos de la opción elegida.
        d.HasEffect, d.GetEffectDescription, d.HasCost = True, 'Pierdes legitimidad', True
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], 'toggle')
        self.assertEqual(h.speak(), 'Efectos: Pierdes legitimidad.')
        self.assertEqual([h.speak('_down') for _ in range(3)],
                         ['Coste: 100 de oro.', 'Atrás.', 'Aislar capital, Control Intro.'])
        # Atrás (Intro) vuelve a las opciones, con la elegida marcada.
        h.press('_up')
        h.press('confirm')
        self.assertEqual(self.log[-1], 'toggle')
        self.mirror()
        self.assertEqual(h.speak(), 'Aislar capital, seleccionada.')
        h.press('_ctrl_return', IsCtrlDown=True)
        h.publish()
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], 'confirm')
        self.assertEqual(h.announce(), 'Decisión tomada: Aislar capital.')

    def test_multichoice_widget_reads_effects_before_its_options(self):
        h, d = self.h, self.detail
        d.IsDefaultWidgetShown, d.HasNextStep, d.HasCost = False, True, False
        self.with_options('decision_view_widget_generic_multichoice_with_effects.gui', [entry('Oro'), entry('Prestigio')])
        h.claim()
        h.publish()
        self.assertEqual([h.speak('_down') for _ in range(3)],
                         ['Efectos: Empieza una fiesta.', 'GENERIC_CHOOSE_OPTION.', 'Oro.'])

    def test_option_widget_of_another_decision_is_not_read(self):
        """El espejo anota el título: un widget de opciones de otra decisión no deja la lista presente."""
        h, d = self.h, self.detail
        d.IsDefaultWidgetShown, d.HasNextStep = False, True
        self.with_options('decision_view_widget_pay_tribute.gui', [entry('Oro')])
        d.GetTitle = 'Elegir heredero'
        h.claim()
        h.publish()
        self.assertEqual(h.speak('_down'), 'Esta decisión tiene opciones sin lectura todavía.')

    def test_native_buttons_are_ceded_and_option_widgets_have_no_native_keys(self):
        source = dd.adapt_window((GAME / dd.SOURCE).read_text(encoding='utf-8-sig'), SESSION)
        source = dd.SHEET.announce_native(source, GUI, BINDINGS)
        guard = dd.SHEET.ceded_guard()
        clicks = [b for b in parse(source).descendants() if not (b.get('name') or '').startswith('aac_')
                  and any(p.key == 'onclick' and p.value in (dd.CONFIRM, dd.TOGGLE) for p in b.properties)]
        self.assertEqual(len(clicks), 3)   # siguiente paso, Atrás y el tipo del botón de confirmar
        for block in clicks:
            self.assertIn(guard, block.get('enabled'))
        self.assertTrue(next(b for b in clicks if b.get('onclick') == dd.CONFIRM).get('enabled')
                        .startswith('[And(DecisionDetailView.CanConfirm, '))
        _, windows = dd.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        self.assertEqual(sorted(k.rsplit('/', 1)[-1] for k in windows if 'decision_view_widgets' in k), sorted(dd.OPTION_WIDGETS))
        for relative, text in windows.items():
            if 'decision_view_widgets' in relative:
                with self.subTest(file=relative):
                    original = (GAME / 'game' / relative).read_text(encoding='utf-8-sig')
                    self.assertNotIn('shortcut', original)
                    self.assertIn('aac_dd_options_mirror', text)
                    self.assertIn(f'name = {dd.SHEET.p}options_first', text)

    def test_confirm_is_announced_after_the_window_closes(self):
        h = self.h
        h.claim()
        h.publish()
        h.press('_ctrl_return', IsCtrlDown=True)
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
               GetMAAChunkCount=3, CalcMaxMAAChunkCount=5, GetTotalCostString='2,5', GetOriginProvince=Obj(IsValid=stationed, GetBaronyNameExplicitlyNoTooltip='Dover' if stationed else ''),
               GetMAATooltip=f'Tooltip de {name}')


def hired(name: str, soldiers: int, by_player: bool = False, by_other: bool = False) -> Obj:
    return Obj(GetNameNoTooltip=name, GetCurrentSoldiers=soldiers, IsHiredByPlayer=by_player, IsHired=by_player or by_other,
               GetHireTooltip=f'Contratar {name}', GetHireableRulerCost='120 de oro',
               GetMercenaryCompany=Obj(IsHiredByLocalPlayer=by_player, GetHiredTimeLeft='2 años', GetCostDesc='150 de oro'),
               GetHolyOrder=Obj(GetCostDescForPlayer='300 de oro'))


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
                   IsLandlessAdventurer=lambda character: False, IsNomad=lambda character: False,
                   IsDataModelEmpty=lambda model: not model, PlayerCanRaiseAnyMenAtArmsRallyPoint=False,
                   GetPlayerRaiseAllMenAtArmsTooltip='Sin hombres de armas', PlayerCanDisbandAll=False,
                   GetDisbandAllTooltip='Nada que disolver')
        self.game_player = game_player
        self.h = harness(self, mv, self.CONTEXTS, **env)

    def test_raise_says_why_with_automation_on(self):
        # 0.5: con los ejércitos automáticos el juego no deja reclutar; la fila usa su propio texto.
        self.game_player.HasActiveCompanionAISetting = lambda key: key == 'raise_armies'
        h = self.h
        h.claim()
        for _ in range(7):
            h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Reclutar ejércitos: RP_ARMY_AUTOMATION_RAISES_INSTEAD.')
        self.assertEqual(h.speak('_up'), 'AOV_HEADING. Intro: abrir.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'MV_AUTOMATION_SETTINGS_TT')

    def test_summary_opens_with_soldiers_and_reminds_the_raise_key(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'military')
        self.assertEqual(h.speak(), 'Soldados totales: 1.250.')
        self.assertEqual([h.speak('_down') for _ in range(8)], [
            'Levas: 900. Mantenimiento: 1,5 de oro.', 'Caballeros: 3 de 6.', 'Hombres de armas: 2/4.',
            'Mantenimiento mensual: 4,3 de oro, 0,5 de piedad. Máximo: 9,0 de oro.',
            'Refuerzo mensual: activado.', 'ARMY_AUTOMATION_FEATURE_NAME: desactivados.',
            'AOV_HEADING. Intro: abrir.', 'Reclutar ejércitos: no disponible ahora.'])
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'No estás en guerra')
        # 0.4.4: reclutar solo hombres de armas y disolver todos (Ctrl+Intro).
        self.assertEqual([h.speak('_down') for _ in range(2)], ['RAISE_ALL_MEN_AT_ARMS: no disponible ahora.',
                                                                'DISBAND_ALL: no disponible ahora.'])

    def test_troops_tab_lists_men_at_arms_and_hired_companies(self):
        h = self.h
        h.claim()
        h.publish()
        self.assertEqual(h.speak('zoom_in'), 'Hombres de armas. Lanceros: 500, tamaño 3 de 5, Acantonado en Dover. Coste mensual: 2,5. 1 de 2.')
        self.assertEqual(h.speak('_down'), 'Arqueros: 500, tamaño 3 de 5, Desacantonado. Coste mensual: 2,5.')
        # Sin tropas especiales: Av Pág las salta.
        self.assertEqual(h.speak('zoom_in'), 'Mercenarios y órdenes militares. Compañía Varega, 800 soldados, quedan 2 años, Bajo tu mando. 1 de 1.')

    def test_mercenary_subtabs_are_tabs(self):
        h = self.h
        h.claim()
        h.publish()
        self.tab = 'mercenary'
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Mercenarios. Compañía Varega, 800 soldados, quedan 2 años, Bajo tu mando. 1 de 2.')
        self.assertEqual(h.speak('_down'), 'Banda Negra, 1200 soldados, coste 150 de oro, Disponibles.')
        h.e.values['military_view_mercenaries'] = 'holy_orders'
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña Órdenes militares. Templarios, 3000 soldados, coste 300 de oro, Ya contratadas. 1 de 1.')

    def test_raise_is_ctrl_enter_and_rows_open_the_regiment(self):
        # 0.4.4 (decisión del jugador del 15 de octubre de 2026): reclutar con Ctrl+Intro sobre su fila;
        # el botón nativo cede Intro y Alt+C, e Intro sobre un regimiento abre su vista.
        h = self.h
        opened = []

        class Regiment(Obj):
            @property
            def ToggleMaaView(self):
                opened.append(self.GetMAAType.GetNameNoTooltip)

        self.view.GetMilitaryItem.GetOwnedMaa[0] = Regiment(**regiment('Lanceros').__dict__)
        h.claim()
        for _ in range(8):
            h.speak('_down')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'No estás en guerra.')
        h.publish()
        h.speak('zoom_in')
        # Run 88c65d4c: tras Mayús+V, abrir la vista dejaba la marca del detalle y al volver se
        # releía el tooltip en vez de la fila. Abrir no relee nada y borra la marca.
        h.speak('_shift_v', IsShiftDown=True)
        h.press('confirm')
        self.assertEqual(opened, ['Lanceros'])
        self.assertEqual(h.e.values.get('aac_mv_detail'), '')
        self.assertIsNone(h.publish())
        h.e.values['aac_mv_sig'] = ''                                  # al recuperar el foco
        self.assertTrue(h.speak().startswith('Lanceros: 500'))
        source = mv.SHEET.announce_native((GAME / mv.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        raise_all = next(b for b in parse(source).descendants() if b.get('name') == 'tutorial_highlight_raise_troops_button')
        enabled = raise_all.get('enabled')
        self.assertTrue(enabled.startswith('[And(PlayerCanRaiseAnyRallyPoint, '))
        self.assertIn("HasValue('aac_campaign_focus', 'military')", enabled)
        # 0.4.4: en el modo de acantonar, Intro es de su lista y no recluta.
        self.assertIn("HasValue('aac_sp_mode', 'yes')", enabled)
        self.assertEqual([p.value for p in raise_all.properties if p.key == 'onclick'], ['[PlayerRaiseAllRegiments]'])
        self.assertIn('[PlayerRaiseAllRegiments]', mv.SHEET.window_widgets('audit'))


# --- Puestos de la corte (F5, 0.3.6) ---
class CourtPositionTests(unittest.TestCase):
    # 0.9.0: CK3 1.21 lista los puestos con GetCourtOrCouncilPositionItems (corte o consejo del cónyuge).
    CONTEXTS = {f'{ct.POSITIONS}.GetCourtOrCouncilPositionItems': 'CourtOrCouncilPositionItem', f'{ct.POSITIONS}.GetDeniedCourtPositions': 'CourtPositionItem',
                'CourtPositionItem.GetTasks': 'CourtPositionTaskItem', 'CourtWindow.GetCourt.GetList': 'CharacterListItem',
                'CourtWindow.GetPrisoners.GetList': 'CharacterListItem'}
    DATACONTEXTS = {ct.POSITIONS: 'CourtPositionsWindow', 'CourtOrCouncilPositionItem.GetCourtPositionItem': 'CourtPositionItem',
                    'CourtPositionItem.GetType': 'CourtPositionType',
                    'CourtPositionItem.GetPosition': 'CourtPosition', 'CourtPositionTaskItem.GetTask': 'CourtPositionTaskType',
                    'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.log = log = []
        owner = Obj(Custom=lambda key: {'GetCourtPositionPlural': 'puestos de la corte'}.get(key, key))
        kind = lambda name: Logged(GetNameNoTooltip=name, GetDescription=f'Descripción de {name}', OpenAppointWindow=lambda court: log.append(('appoint', name)),
                                   ToggleAutomationCmd=('automation', name), HasAutomationNone=lambda c: True,
                                   HasAutomationShowEvent=lambda c: False, HasAutomationAssignBest=lambda c: False,
                                   HasAutomationAssignBestOrEvent=lambda c: False, log=log, actions={})
        work = lambda name, valid=True: Obj(GetName=name, GetDescription=f'Descripción de {name}',
                                            GetEmployerModifierDescription=lambda position: '+1 de salud',
                                            GetEmployerCostText=lambda employer: '1 de oro', valid=valid)
        tasks = [work('Tratar heridas'), work('Mezclar pociones', valid=False)]
        doctor = Logged(GetEmployee=person('Wulfmær', 21), GetAptitudeText='Buena', GetEmployerSalaryTextShort='0.12',
                        GetDescription='Cuida de la salud', GetEmployer=Obj(), IsValid=True,
                        ToggleTaskCmd=lambda task: ('toggle', task.GetName) if task.valid else None,
                        GetIsValidTaskDesc=lambda task: 'Faltan medicinas', log=log,
                        actions={'OpenReplaceWindow': ('replace',), 'OpenRevokeConfirmation': ('revoke',)})
        vacant = Logged(IsValid=False, GetDescription='', GetEmployee=NOBODY, GetAptitudeText='', GetEmployerSalaryTextShort='',
                        log=log, actions={})

        def item(name, position, employed, tasks=(), allowed=True):
            return Obj(GetNameNoTooltip=name, IsEmployed=employed, IsAllowed=allowed, IsEnabled=True, GetType=kind(name),
                       GetPosition=position, GetRequirementsTooltip=f'Requisitos de {name}',
                       GetTasks=[Obj(IsShown=True, IsActive=False, GetTask=t, GetCourtPosition=position) for t in tasks])
        court = lambda position: Obj(IsCouncilPosition=False, GetCourtPositionItem=position)
        self.positions = Obj(GetCourtOrCouncilPositionItems=[court(item('Médico personal', doctor, True, tasks)),
                                                             court(item('Jefe de la caravana', vacant, False)),
                                                             # Consejo del cónyuge: oculto (la hoja aún no lo lee).
                                                             Obj(IsCouncilPosition=True, GetCourtPositionItem=item('Consorte', vacant, False))],
                             GetDeniedCourtPositions=[item('Anticuario', vacant, False, allowed=False)], CourtOwner=Obj(),
                             HasEmployedPositions=True, TotalPaidSalaries='0.3')
        self.window = Obj(IsShowPositions=True, IsShowCourt=False, IsShowPrison=False, GetCourtOwner=owner,
                          AccessCourtPositionWindow=self.positions, GetCourt=Obj(GetList=[]),
                          GetPrisoners=Obj(GetList=[], GetTotalNumber=0))
        env = environment(('court_window',), [])
        self.recruit = Obj(IsShownForPlayer=True, GetTitleForPlayer='Reclutar un puesto en la corte', Self='recruit')
        env.update(GetDecisionWithKey=lambda key: self.recruit if key == 'recruit_court_position_decision' else Obj(IsShownForPlayer=False),
                   OpenGameViewData=lambda view, data: log.append((view, data)))
        self.h = harness(self, ct, self.CONTEXTS, self.DATACONTEXTS, CourtWindow=self.window, IsDataModelEmpty=lambda model: not model,
                         PostCommand=log.append, IsValidCommand=lambda command: command is not None, **env)
        with_toggle(self.h)

    def test_positions_unfold_with_appointment_automation_and_tasks(self):
        h = self.h
        h.claim()
        # 0.9.0: sin «N de M»: la lista incluye el puesto de consejo del cónyuge, que la hoja aún no lee.
        self.assertEqual(h.speak(), 'Pestaña Puestos de la corte. Médico personal: Wulfmær, aptitud Buena, salario 0.12.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Cuida de la salud')
        self.assertEqual(h.speak('_down'), 'Jefe de la caravana: vacante.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Descripción de Jefe de la caravana. Requisitos de Jefe de la caravana')
        # Run dd93601f: tras Mayús+V, Intro decía otra vez el detalle.
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        self.assertEqual(h.speak('_down'), 'Nombrar.')
        h.press('confirm')
        self.assertEqual(self.log, [('appoint', 'Jefe de la caravana')])
        self.assertEqual(h.speak('_down'), 'Automatización si queda vacante: sin automatización.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('automation', 'Jefe de la caravana'))
        self.assertEqual(h.announce(), 'Automatización cambiada. Alt+V la repite.')
        # Sin tareas (vacante): los puestos no disponibles.
        self.assertEqual(h.speak('_down'), 'Anticuario, no disponible.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Requisitos de Anticuario')
        # 0.3.7: salarios y la decisión de reclutar, que abre su detalle.
        self.assertEqual(h.speak('_down'), 'COURT_POSITIONS_WINDOW_MONTHLY_SALARY 0.3.')
        self.assertEqual(h.speak('_down'), 'Reclutar un puesto en la corte.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('decision_detail', 'recruit'))

    def test_held_position_replaces_and_toggles_its_tasks(self):
        h = self.h
        h.claim()
        h.publish()
        self.assertEqual(h.speak('confirm'), 'Desplegado.')
        self.assertEqual(h.speak('_down'), 'Sustituir a Wulfmær.')
        h.press('confirm')
        self.assertEqual(self.log, [('replace',)])
        # 0.3.7: despedir abre la confirmación del juego (game_dialog_sheet).
        self.assertEqual(h.speak('_down'), 'Despedir a Wulfmær.')
        h.press('confirm')
        self.assertEqual(self.log, [('replace',), ('revoke',)])
        # Run 7cfbfa4b: aceptado el despido, el puesto queda vacante y la acción desaparece.
        doctor = self.positions.GetCourtOrCouncilPositionItems[0].GetCourtPositionItem
        doctor.__dict__['IsEmployed'] = False
        h.settle()
        self.assertEqual(h.publish().speech, 'Automatización si queda vacante: sin automatización.')
        doctor.__dict__['IsEmployed'] = True
        self.assertEqual(h.speak('_down'), 'Tratar heridas, inactiva.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Descripción de Tratar heridas. Efecto sobre el señor: +1 de salud. Coste: 1 de oro')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('toggle', 'Tratar heridas'))
        self.assertEqual(h.announce(), 'Activada: Tratar heridas.')
        self.assertEqual(h.speak('_down'), 'Mezclar pociones, inactiva.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Faltan medicinas.')
        self.assertEqual(self.log[-1], ('toggle', 'Tratar heridas'))
        self.assertEqual(h.speak('_down'), 'Jefe de la caravana: vacante.')


# --- Diálogos: nombrar consejero y nombrar un puesto de la corte (0.3.6) ---
def candidate(name: str, ident: int, **values) -> Obj:
    skills = {'diplomacy': 12, 'martial': 9, 'stewardship': 1, 'intrigue': 5, 'learning': 15, 'prowess': 3}
    base = dict(GetAge=28, HasRelationTo=lambda other: True, GetSkill=lambda key: skills[key], IsCouncillor=False,
                IsGuest=False, IsPlayerInteractionShown=lambda key: True, IsPlayerInteractionValid=lambda key: True,
                GetPlayerInteractionName=lambda key: 'Reclutar', GetPlayerInteractionTooltip=lambda key: 'No puedes reclutarlo')
    return person(name, ident, **{**base, **values})


class Listed(Logged):
    pass


def listed_candidate(character: Obj, log: list, **values) -> Obj:
    base = dict(GetCharacter=character, GetBool=lambda key: False, GetText=lambda key: '', IsSelectable=True,
                GetUnselectableReason='No cumple los requisitos', log=log,
                actions={'_': None})
    item = Listed(**{**base, **values})
    item.__dict__['OnClick'] = lambda what: log.append((what, character.GetUINameNoTooltip))
    return item


class CouncilChoiceTests(unittest.TestCase):
    CONTEXTS = {'CharacterSelectionList.GetList': 'CharacterListItem'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.log, self.opened = [], []
        log = self.log
        self.items = [listed_candidate(candidate('Ragnar', 7), log), listed_candidate(candidate('Sven', 8, IsCouncillor=True), log,
                                                                                   GetBool=lambda key: key == 'can_swap'),
                      listed_candidate(candidate('Hereweard', 9, IsGuest=True), log)]
        self.window = Logged(GetCouncilPositionType=Obj(GetNameForPlayer='Canciller', GetName='Canciller'), HasCouncillor=True,
                             GetCouncillor=candidate('Bjorn', 6), CanFireCouncillor=True, GetFireCouncillorTooltip='Perderá opinión',
                             CanReassignCouncillor=True, HasMainSkill=True, GetCouncilPositionSkillItem=Obj(GetName='Diplomacia'),
                             HasPendingInteraction=lambda character: False, log=log, actions={'FireCouncillor': ('fire',)})
        loc = {**LOC, 'diplomacy': 'Diplomacia', 'game_concept_diplomacy': 'Diplomacia', 'game_concept_martial': 'Marcial',
               'POTENTIAL_COUNCILLOR_ASSIGN': 'Asignar', 'POTENTIAL_COUNCILLOR_SWAP': 'Intercambiar',
               'COUNCIL_WINDOW_CURRENTLY_APPOINTED': 'Consejero recientemente nombrado', 'CONFIRM_FIRE_COUNCILLOR_ACCEPT': 'Despedir'}
        env = environment((), self.opened)
        env['Localize'] = lambda key: loc.get(key, key)
        self.h = harness(self, pc, self.CONTEXTS, self.DATACONTEXTS, PotentialCouncillorWindow=self.window,
                         CharacterSelectionList=Obj(GetList=self.items), **env)
        self.h.e.values['aac_pc_open'] = 'yes'

    def test_candidates_open_their_sheet_and_ctrl_enter_assigns(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'council_choice')
        self.assertEqual(h.speak(), 'Nombrar: Canciller.')
        self.assertEqual(h.speak('_down'), 'Consejero recientemente nombrado: Bjorn, Cortesano.')
        self.assertEqual(h.speak('_down'), 'Despedir: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Ragnar, 28 años, Cortesano, opinión +5, Diplomacia 12.')
        self.assertTrue(h.speak('_shift_v', IsShiftDown=True).startswith('Diplomacia 12, Marcial 9, '))
        h.press('confirm')
        self.assertEqual(self.opened, [7])
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('set_position', 'Ragnar')])
        self.assertEqual(h.announce(), 'Asignando: Ragnar.')
        h.speak('_down')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('swap_position', 'Sven'))
        self.assertEqual(h.announce(), 'Intercambiando: Sven.')

    def test_fire_needs_ctrl_enter_and_reads_the_refusal(self):
        h = self.h
        h.claim()
        h.publish()
        h.speak('_down')
        h.speak('_down')
        # Intro solo no despide.
        self.assertEqual([b for b, c in h.live() if b.kind == 'button' and any(p.value == 'confirm' for p in b.properties)
                          and h.evaluate(b.get('enabled'), **c, IsAltDown=False, IsCtrlDown=False, IsShiftDown=False)], [])
        self.window.CanFireCouncillor = False
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Perderá opinión.')
        self.window.CanFireCouncillor = True
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('fire',)])
        self.assertEqual(h.announce(), 'Despidiendo: Bjorn.')


class CourtAppointTests(unittest.TestCase):
    CONTEXTS = {'AppointCourtPositionView.GetCourt.GetList': 'CharacterListItem'}
    DATACONTEXTS = {'CharacterListItem.GetCharacter': 'Character'}

    def setUp(self):
        self.log = log = []
        self.selected = None
        self.items = [listed_candidate(candidate('Wulfmær', 21), log), listed_candidate(candidate('Cristina', 22), log, IsSelectable=False)]
        for item in self.items:
            item.__dict__['OnClick'] = lambda what, item=item: setattr(self, 'selected', item.GetCharacter)
        test = self

        class View(Logged):
            @property
            def HasSelectedCharacter(self):
                return test.selected is not None

            @property
            def GetSelectedCharacter(self):
                return test.selected

        self.window = View(IsReplacingPosition=False, GetPositionNameNoTooltip='Médico personal',
                           GetCourtPositionType=Obj(GetEmployerSalaryTextFor=lambda owner: '0.12 de oro', GetKey='physician',
                                                    CalcTriggeredDescription=lambda owner: 'Cuida de la corte'),
                           GetCourt=Obj(GetList=self.items), GetAptitudeTextFor=lambda character: 'Mala',
                           IsItemSelected=lambda item: item.GetCharacter is test.selected, log=log,
                           actions={'AppointSelectedCourtier': ('appoint',)})
        loc = {**LOC, 'APPOINT_COURT_POSITION_VIEW_NO_SELECTED_COURTIER': 'Elegir un personaje para desempeñar ese papel'}
        env = environment((), [])
        env['Localize'] = lambda key: loc.get(key, key)
        self.h = harness(self, ap, self.CONTEXTS, self.DATACONTEXTS, AppointCourtPositionView=self.window, **env)
        self.h.e.values['aac_ap_open'] = 'yes'

    def test_intro_chooses_and_ctrl_enter_appoints(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Nombrar: Médico personal, salario 0.12 de oro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'Elige antes un personaje con Intro.')
        self.assertEqual(h.speak('_down'), 'Wulfmær, 28 años, Cortesano, opinión +5, aptitud Mala.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'Elegido: Wulfmær.')
        self.assertEqual(h.speak('_down'), 'Cristina, 28 años, Cortesano, opinión +5, aptitud Mala.')
        h.press('confirm')
        self.assertEqual(h.announce(), 'No cumple los requisitos.')
        self.assertEqual(h.speak('_up'), 'Wulfmær, 28 años, Cortesano, opinión +5, aptitud Mala, elegido.')
        self.assertEqual(h.speak('_down'), 'Cristina, 28 años, Cortesano, opinión +5, aptitud Mala.')
        self.assertEqual(h.speak('_down'), 'Nombrar a Wulfmær: Ctrl+Intro.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('appoint',)])
        self.assertEqual(h.announce(), 'Nombrado: Wulfmær.')

    def test_native_appoint_button_cedes_intro_while_the_sheet_has_focus(self):
        source = ap.SHEET.announce_native((GAME / ap.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        button = next(b for b in parse(source).descendants()
                      if any(p.key == 'onclick' and p.value == ap.APPOINT for p in b.properties))
        enabled = button.get('enabled')
        self.assertTrue(enabled.startswith('[And(AppointCourtPositionView.HasSelectedCharacter, '))
        self.assertIn("aac_campaign_focus', 'court_appoint'", enabled)
        self.assertIn("aac_campaign_focus', 'event'", enabled)
        h = self.h
        for focus, allowed in (('court_appoint', False), ('council', False), ('campaign', True), ('native', True)):
            self.selected = self.items[0].GetCharacter
            h.e.values['aac_campaign_focus'] = focus
            self.assertEqual(h.evaluate(enabled), allowed, focus)

    def test_own_ctrl_enter_is_not_ceded_in_the_generated_window(self):
        """Run 8311c665: el Ctrl+Intro de la hoja tiene el mismo onclick y quedaba deshabilitado."""
        _, windows = ap.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        tree = parse(windows[ap.SOURCE.removeprefix('game/')])
        own = next(b for b in tree.descendants() if b.get('name') == 'aac_ap_confirm0')
        native = [b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                  and any(p.key == 'onclick' and p.value == ap.APPOINT for p in b.properties)]
        self.assertEqual(len(native), 1)
        h = self.h
        self.selected = self.items[0].GetCharacter
        h.e.values['aac_campaign_focus'] = 'court_appoint'
        keys = dict(IsCtrlDown=True, IsAltDown=False, IsShiftDown=False)
        self.assertTrue(h.evaluate(own.get('enabled'), **keys))
        self.assertFalse(h.evaluate(native[0].get('enabled'), **keys))


# --- Confirmaciones del juego (0.3.6, run 8311c665) ---
class GameDialogTests(unittest.TestCase):
    def setUp(self):
        self.log = []
        self.dialog = Logged(GetTitle='Despedir consejero', GetDescription='Morcar perderá su puesto.',
                             GetAcceptText='Despedir', CanAccept=True, GetCanAcceptBlocker='', log=self.log,
                             actions={'Accept': ('accept',)})
        self.h = harness(self, gd, GameDialog=self.dialog, **environment((), []))
        self.h.e.values.update(aac_gd_open='yes', aac_gd_seen='yes')

    def test_dialog_is_read_and_accepted_only_with_ctrl_enter(self):
        h = self.h
        h.e.values['aac_campaign_focus'] = 'council_choice'
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'game_dialog')
        self.assertEqual(h.speak(), 'Despedir consejero.')
        self.assertEqual(h.speak('_down'), 'Morcar perderá su puesto.')
        self.assertEqual(h.speak('_down'), 'Despedir: Ctrl+Intro.')
        self.assertEqual(h.speak('_down'), 'Escape cancela.')
        self.assertNotIn('confirm', gd.SHEET.own_shortcuts())
        self.dialog.CanAccept, self.dialog.GetCanAcceptBlocker = False, 'No tienes oro'
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'No tienes oro.')
        self.dialog.CanAccept = True
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('accept',)])
        self.assertEqual(h.announce(), 'Aceptado: Despedir consejero.')

    def test_heartbeat_marks_the_dialog_open_and_its_absence_closes_it(self):
        """Run 8311c665 → 0.3.6: «Despedir consejero» se abrió sin que se fijara la marca de _show."""
        h = self.h
        beat, watch = parse(gd.beat()).children[0], parse(gd.watch()).children[0]
        h.e.values.update(aac_gd_open='', aac_gd_seen='')
        h.step(beat)
        self.assertEqual(h.e.values['aac_gd_open'], 'yes')
        h.step(watch)
        self.assertEqual(h.e.values['aac_gd_open'], 'yes')
        h.step(watch)                    # 0.4.2: un pulso sin latido no cierra (fotograma atascado)
        self.assertEqual(h.e.values['aac_gd_open'], 'yes')
        h.step(watch)                    # dos pulsos seguidos sin latido: cerrado
        self.assertEqual(h.e.values['aac_gd_open'], '')

    def test_generated_dialogs_mark_their_opening_and_cede_intro(self):
        _, windows = gd.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
        tree = parse(windows['gui/shared/dialogs.gui'])
        kind = gd.dialog_type(windows['gui/shared/dialogs.gui'])
        states = {s.get('name'): s for s in kind.children if s.kind == 'state'}
        self.assertIn("aac_gd_open', 'yes'", states['_show'].get('on_start'))
        self.assertTrue(any(b.get('name') == 'aac_gd_beat' for b in kind.descendants()))
        self.assertEqual(states['_show'].get('using'), 'Animation_FadeIn_Standard')
        accepts = [b for b in tree.descendants() if not (b.get('name') or '').startswith('aac_')
                   and any(p.key == 'onclick' and p.value == gd.ACCEPT for p in b.properties)]
        self.assertGreaterEqual(len(accepts), 3)
        for button in accepts:
            self.assertIn("aac_campaign_focus', 'game_dialog'", button.get('enabled'))
        self.assertEqual(gd.SHEET.audit((GAME / gd.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS), [])


# --- Ventanas reales, manifiesto y compañera ---
class RealWindowTests(unittest.TestCase):
    def test_real_windows_adapt_audit_and_parse(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                source = (GAME / module.SOURCE).read_text(encoding='utf-8-sig')
                self.assertEqual(module.SHEET.audit(source, GUI, BINDINGS), [])
                hud, windows = module.build(GAME, (GUI / 'hud.gui').read_text(encoding='utf-8-sig'), SESSION, BINDINGS)
                # 0.7.6: el detalle de decisión adapta también los widgets de opciones (se prueban en DecisionDetailTests).
                extra = [f'gui/decision_view_widgets/{n}' for n in dd.OPTION_WIDGETS] if module is dd else []
                self.assertEqual(list(windows), [module.SOURCE.removeprefix('game/'), *extra])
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
    def test_candidate_aptitude_and_salary_are_read(self):
        """Run dd93601f: la aptitud (icono con parámetros) dejaba un carácter de control y la fila callaba."""
        from character_sheet_model import clean_sheet_text
        row = ('\x15high Stigand\x15! de Canterbury, 71 años, Tu \x15E; \x15TOOLTIP:GAME_CONCEPT,vassal Vasallo\x15!\x15!, '
               'aptitud \x15aptitude_good \x16aptitude:4:inherit_color!Buena\x15!')
        self.assertEqual(clean_sheet_text(row), 'Stigand de Canterbury, 71 años, Tu Vasallo, aptitud Buena')
        salary = 'salario 0.16 \x15TOOLTIP:GAME_CONCEPT,gold_i \x16gold_icon!\x15!/mes'
        self.assertEqual(clean_sheet_text(salary), 'salario 0.16 Oro al mes')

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
