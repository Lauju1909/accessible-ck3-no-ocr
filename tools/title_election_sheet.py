"""Elección del heredero del título: resumen, candidatos y electores nativos (0.5.9)."""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import character_list
import character_list_controls as controls
import main_tab_sheet
from sheet_engine import Act, Category, Rows, Scalar, Sheet, Tab, Variant, sheet_options
from gui_expr import num, signed
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('title_election')
SOURCE = 'game/gui/window_title_election.gui'
ROOT = 'title_election'
W = 'SuccessionElectionWindow'
T = f'{W}.GetTitle'
NOMINEE = f'{T}.GetPlayerNominee'
C = 'SuccessionElectionWindowCandidate'
E = 'SuccessionElectionElector'
CANDIDATES = f'{W}.GetCandidates'
ELECTORS = f'{W}.GetElectors'
SHOW_ELECTORS = "GetVariableSystem.Exists('election_view_candidates')"
SHOW_CANDIDATES = f'Not({SHOW_ELECTORS})'
CAN_VOTE = f'And({T}.IsPlayerElector, {T}.CanCharacterControlVote(GetPlayer))'
SAME = f'ObjectsEqual({NOMINEE}, Character.Self)'
VOTE_REASON = f'{T}.GetCanCharacterControlVoteReason(GetPlayer)'
NOMINATE_DETAIL = join([VOTE_REASON,
    "Select_CString(ObjectsEqual(Character.GetDynasty, GetPlayer.GetDynasty), '', '. No es parte de tu dinastía.')"])
NOMINATE = Act('Title.OnPlayerNominatesSuccessor(Character.Self)', enabled=f'And({CAN_VOTE}, Not({SAME}))',
               reason=join([VOTE_REASON, f"Select_CString({SAME}, '. Ya es tu candidatura.', '')"]),
               said=join(["'Nominando a '", 'Character.GetUINameNoTooltip']))
SCORE_DETAIL = join(["'Puntos totales: '", f'UIntToString({C}.GetScore)', "'. Electores a favor: '",
                     f'{C}.GetVotesInFavor'])
NOMINEE_C = f'{W}.GetCandidateFromCharacter({NOMINEE})'
# GetScore es uint32 (la GUI original lo compara con NotEqualTo_uint32).
# IntToString sobre él silenciaba toda la fila y también el resumen de tu candidatura.
CANDIDATE_TEXT = join([character_list.text(), "'. Puntos: '", f'UIntToString({C}.GetScore)',
                       f"Select_CString({SAME}, '. Tu candidatura', '')"])
CANDIDATE_DETAIL = character_list.detail(join(["'Grado: '", num(f'{C}.GetElectionRank'), "'. '",
                                               SCORE_DETAIL, "'. '", NOMINATE_DETAIL]))
CANDIDATE_ROWS = Rows(
    'candidate_rows', f'{CANDIDATES}.GetList', CANDIDATE_TEXT, CANDIDATE_DETAIL,
    context=(f'{W}.GetTitle', 'CharacterListItem.GetCharacter', f'{W}.GetCandidateFromCharacter(Character.Self)'),
    available=f'Not({CANDIDATES}.IsBuildingList)', ctrl=(NOMINATE,), person=True, person_then=(f'{W}.Close',))
ELECTOR_CANDIDATE = f'{E}.GetElectorCandidate.GetCandidate'
ELECTOR_SCORE = f'{W}.GetCandidateFromCharacter({ELECTOR_CANDIDATE})'
HAS_CANDIDATE = f'{ELECTOR_CANDIDATE}.IsValid'
AI_REASONS = f'And(And({NOMINEE}.IsValid, Not(Character.IsPlayer)), {T}.CanCharacterControlVote(Character.Self))'
ELECTOR_STRENGTH = join(["'Fuerza de voto: '", num(f'{E}.GetVoteStrength')])
ELECTOR_BASE_DETAIL = character_list.detail(join([ELECTOR_STRENGTH, "'. '", f'{E}.GetVoteStrengthBreakdown']))
SUPPORTED_DETAIL = join(["'. Candidatura: '", f'{ELECTOR_CANDIDATE}.GetUINameNoTooltip',
                         "'. Grado: '", num(f'{ELECTOR_SCORE}.GetElectionRank'),
                         "'. Puntos: '", f'UIntToString({ELECTOR_SCORE}.GetScore)'])
REASONS_DETAIL = join(["'. Preferencia hacia tu candidatura: '", signed(f'{E}.GetScoreDiff'),
                       "'. '", f'{E}.GetElectorCandidateVoteReasonBreakdown',
                       "'. Tu candidatura: '", f'{E}.GetPlayerCandidateVoteReasonBreakdown'])
OPEN_ELECTOR = Act('DefaultOnCharacterClick(Character.GetID)', then=(f'{W}.Close',), reread=False)
FORCE_VISIBLE = f"And(And(Not({T}.HasElectionType('theocratic_elective')), {T}.CanCharacterControlVote(Character.Self)), And({T}.IsPlayerElector, Character.IsPlayerInteractionShown('force_vote_in_succession_election_interaction')))"
FORCE = Act("Character.OpenPlayerInteraction('force_vote_in_succession_election_interaction')",
            enabled=f"And({FORCE_VISIBLE}, Character.IsPlayerInteractionValid('force_vote_in_succession_election_interaction'))",
            reason="Character.GetPlayerInteractionTooltip('force_vote_in_succession_election_interaction')", reread=False)
# Variantes con carga diferida: un elector sin candidatura nunca consulta sus datos inexistentes.
ELECTOR_DETAILS = Rows(
    'elector_details', f'{ELECTORS}.GetList', "''",
    context=('CharacterListItem.GetCharacter', f'{W}.GetElectorFromCharacter(Character.Self)'),
    available=f'Not({ELECTORS}.IsBuildingList)', ctrl=(FORCE,), lazy=True,
    variants=tuple(Variant(
        f'And({HAS_CANDIDATE if has_candidate else f"Not({HAS_CANDIDATE})"}, {AI_REASONS if reasons else f"Not({AI_REASONS})"})',
        character_list.text(ELECTOR_STRENGTH),
        join([ELECTOR_BASE_DETAIL, SUPPORTED_DETAIL if has_candidate else "'. Ninguna candidatura.'",
              REASONS_DETAIL if reasons else "''"]), action=OPEN_ELECTOR,
    ) for has_candidate in (True, False) for reasons in (True, False)))
FILTER_KEYS = ('range_filter', 'ruler_filter', 'adult_filter', 'gender_filter', 'married_filter',
               'imprisoned_filter', 'hook_filter', 'religion_filter', 'culture_filter', 'dynasty_filter')
CATEGORIES = (
    Category('summary', "'Elección del heredero del título'", (
        Scalar('heading', join([f'{T}.GetNameNoTooltip', "'. Elección del heredero del título. Ctrl+1: Candidatos. Ctrl+2: Electores.'"])),
        Scalar('law', join(["'Ley de sucesión: '", f'{W}.GetSuccessionLaw.GetName'])),
        Scalar('electors_rule', join(["'Electores: '", f'{W}.GetElectorsGrouping']), detail=f'{W}.GetElectorsGroupingTooltip'),
        Scalar('candidates_rule', join(["'Candidatos: '", f'{W}.GetCandidatesGrouping']), detail=f'{W}.GetCandidatesGroupingTooltip'),
        Scalar('nominee', join(["'Tu candidatura: '", f'{NOMINEE}.GetUINameNoTooltip',
               f"Select_CString(EqualTo_int32({NOMINEE_C}.GetElectionRank, '(int32)1'), '. Siguiente en la línea de sucesión', '. No siguiente en la línea de sucesión')",
               "'. Grado: '", num(f'{NOMINEE_C}.GetElectionRank'), "'. Puntos: '", f'UIntToString({NOMINEE_C}.GetScore)']),
               available=f'{NOMINEE}.IsValid', lazy=True,
               detail=f'{NOMINEE_C}.GetVotesInFavor'),
        Scalar('no_nominee', "'Ningún candidato elegido.'", f'And(Not({NOMINEE}.IsValid), {T}.IsPlayerElector)'),
        Scalar('not_elector', "'No formas parte del electorado y no puedes votar.'", f'Not({T}.IsPlayerElector)'),
        Scalar('my_strength', join(["'Tu fuerza de voto: '", num(f'{W}.GetVoteStrength(GetPlayer)')]),
               available=f'{T}.IsPlayerElector', detail=f'{W}.GetElectorVoteStrengthBreakdown(GetPlayer)'),
    )),
    Category('candidates', "'Candidatos'", (
        Scalar('candidate_count', join(["'Candidatos: '", num(f'GetDataModelSize({CANDIDATES}.GetList)')])),
        *controls.sorting(CANDIDATES),
        Scalar('building_candidates', "'Cargando candidatos.'", f'{CANDIDATES}.IsBuildingList'),
        Scalar('no_candidates', "'Ningún candidato.'", f'And(Not({CANDIDATES}.IsBuildingList), IsDataModelEmpty({CANDIDATES}.GetList))'),
        CANDIDATE_ROWS,
    ), tab='candidates'),
    Category('filters', "'Filtros de candidatos'", (
        Scalar('filter_heading', "'Filtros de candidatos. Intro: seleccionar una opción.'"),
        *controls.filters(CANDIDATES, FILTER_KEYS, SPEC.prefix),
        controls.reset_filters(CANDIDATES),
    ), tab='candidates', edges=True, reset=controls.reset_key(CANDIDATES)),
    Category('electors', "'Electores'", (
        Scalar('elector_count', join(["'Electores: '", num(f'GetDataModelSize({ELECTORS}.GetList)')])),
        Scalar('building_electors', "'Cargando electores.'", f'{ELECTORS}.IsBuildingList'),
        Scalar('no_electors', "'Ningún elector.'", f'And(Not({ELECTORS}.IsBuildingList), IsDataModelEmpty({ELECTORS}.GetList))'),
        ELECTOR_DETAILS,
    ), tab='electors'),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_title_election_sheet', identity=f'UIntToString({T}.GetID)',
    categories=CATEGORIES, tabs=(Tab('candidates', SHOW_CANDIDATES, "'Candidatos'"),
                                 Tab('electors', SHOW_ELECTORS, "'Electores'")), fixed_count=1,
    notices=('', 'open', 'category', 'tab', 'native', 'nativekey'), shared_keys=('tab_1', 'tab_2'))
VARIABLES = SHEET.variables() + (main_tab_sheet.seen(SHEET), controls.open_variable(SPEC.prefix))
MARKERS = (f'onclick = "[{W}.Close]"', f'datacontext = "[{CANDIDATES}]"',
           f'datacontext = "[{ELECTORS}]"', 'on_finish = "[Title.OnPlayerNominatesSuccessor(Character.Self)]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_beating(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings, beating=True, fresh=True)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source='election_view_candidates', shortcuts={
        'tabs': 'Ctrl+1 (Candidatos), Ctrl+2 (Electores)', 'open': 'Intro (ficha del personaje; ordenación)',
        'detail': 'Mayús+V (habilidades y desgloses electorales)',
        'confirm': 'Ctrl+Intro (nominar candidato u obligar al elector cuando el juego lo permite)', 'close': 'Escape (nativo)'})
