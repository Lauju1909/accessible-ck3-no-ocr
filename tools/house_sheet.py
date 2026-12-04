"""Casa y dinastía (dynasty_house_view, window_dynasty_house.gui) con el motor de hojas (0.5.7, AACHO1).

Fase 1 (diseño del 17 de octubre de 2026). Se abre con Intro sobre «Casa» o «Dinastía» en la categoría
Identidad de F1 (DefaultOnHouseCoatOfArmsClick, el clic del escudo nativo), y también desde el botón de casa
del HUD o la lista de casas: la hoja toma el foco con la ventana, sea cual sea la vía. La ventana nativa tiene
tres pestañas (Dinastía, Unidad de la casa y Relaciones de casa) que se alternan con tab_1…3; la hoja lee los
modelos de DynastyHouseView directamente y no cambia la pestaña nativa.

Cinco categorías con Re Pág/Av Pág: Casa, Dinastía, Casas de la dinastía, Unidad de la casa (solo con
HasHouseUnity: gobiernos de clan) y Relaciones de casa. Arriba/Abajo recorren los elementos, Mayús+V lee el tooltip
del juego, Intro sobre una persona abre su ficha (y cierra la ventana: la hoja está sobre F1 y se quedaría con el
foco, run 724e1864), Intro sobre «Miembros vivos» abre la lista de miembros (house_members_sheet) e Intro sobre
una casa de la dinastía cambia a ella. Escape cierra (nativo) y vuelve a F1.

Fase 2 (0.5.8): Intro sobre «Aspiración de casa», «Coste del siguiente legado» o una relación abre su ventana
(house_aspiration_sheet, legacy_sheet, house_relation_history_sheet). Pendiente: árbol dinástico, personalización,
casa confederada, orden de la lista de casas y filtros de miembros. La mansión tiene su hoja en 0.5.10 (domicile_sheet).

Los widgets de la hoja cuelgan de la raíz, cuyo contexto es DynastyHouse (la casa mostrada) y Dynasty. Dentro de una
fila, DynastyHouse es la casa de la fila.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from character_sheet import person
from gui_expr import num, whole
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('house')
SOURCE = 'game/gui/window_dynasty_house.gui'
ROOT = 'dynasty_house_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'DynastyHouseView'
H = 'DynastyHouse'
D = 'Dynasty'
HEAD = f'{H}.GetHeadOfHouse'
HEIR = f'{H}.GetHeirOfHouse'
DYNAST = f'{D}.GetDynast'
STAGE = f'{W}.GetCurrentHouseUnityStage'
MODIFIER_DETAIL = 'ModifierItem.GetStaticModifier.GetDescWithEffects'
# Intro sobre una persona abre su ficha y cierra la ventana (y la lista de miembros, si está abierta).
CLOSE = (f'{W}.Close', f'{W}.CloseMembersWindow')
PLAYER_HOUSE = 'GetPlayer.GetHouse'
RELATION = f'{H}.GetHouseRelationWith({PLAYER_HOUSE})'


def not_empty(value: str) -> str:
    return f"Not(EqualTo_string({value}, ''))"


def after(prefix: str, value: str) -> str:
    return f"Select_CString(EqualTo_string({value}, ''), '', Concatenate('{prefix}', {value}))"


def plural(count: str, one: str, many: str) -> str:
    return f"Select_CString(EqualTo_int32({count}, '(int32)1'), '{one}', '{many}')"


# --- Casa ---
HOUSE_TITLE = join(["'Casa '", f'{H}.GetBaseNameNoTooltip'])
FOUNDED = join(["'Fundada en '", num(f'{H}.GetFoundYear'), "' por '", f'{H}.GetFounder.GetUINameNoTooltip'])
MEMBERS = f'{H}.GetNumberOfMembers'
HOUSE_HEADING = join([
    HOUSE_TITLE, f"Select_CString({H}.IsFoundingHouse, ', casa fundadora', ', rama cadete')",
    f"Select_CString({H}.IsPlayerMember, '. Es tu casa', '')",
    f"Select_CString({H}.HasBeenFounded, Concatenate('. ', {FOUNDED}), '')"])
HOUSE_DETAIL = join(["'Dinastía '", f'{D}.GetBaseNameNoTooltip', "'. '", num(MEMBERS), "' '",
                     plural(MEMBERS, 'miembro vivo', 'miembros vivos')])
STRENGTH = join(["'Fuerza militar máxima del jefe: '", num(f'{HEAD}.GetMaxMilitaryStrengthWithoutHires'), "' soldados'"])
# Tooltip de la relación entre casas (house_relation_item_tooltip): nivel, con quién y último cambio.
RELATION_DETAIL = f'{RELATION}.GetTooltip'
HOUSE = (
    Scalar('house_name', HOUSE_HEADING, detail=HOUSE_DETAIL),
    Scalar('dead', "Localize('DYNASTY_TT_DEAD_HOUSE')", f'Not({H}.HasHeadOfHouse)'),
    Scalar('motto', join(["'Lema: '", f'{H}.GetMotto']), not_empty(f'{H}.GetMotto')),
    Scalar('head', person("'Jefe de la casa'", HEAD), f'{H}.HasHeadOfHouse', f'{HEAD}.GetRelationToStringExtended(GetPlayer)',
           person=HEAD, person_then=CLOSE),
    Scalar('strength', STRENGTH, f'{H}.HasHeadOfHouse',
           "Localize('HOUSE_LIST_MILITARY_STRENGTH_TT')"),
    Scalar('heir', person("'Heredero del jefe'", HEIR), f'{H}.HasHeirOfHouse', f'{HEIR}.GetRelationToStringExtended(GetPlayer)',
           person=HEIR, person_then=CLOSE),
    # La relación con tu casa solo existe si ambas la tienen: el dato se evalúa solo entonces (lazy).
    Scalar('relation', join(["'Relación con tu casa: '", f'{RELATION}.GetLevel.GetName']),
           f'And(Not({H}.IsPlayerMember), And({PLAYER_HOUSE}.IsValid, {H}.HasHouseRelationWith({PLAYER_HOUSE})))',
           RELATION_DETAIL, lazy=True),
    Scalar('members', join([num(MEMBERS), "' '", plural(MEMBERS, 'miembro vivo', 'miembros vivos'),
                            "'. Intro: ver la lista'"]), detail=join(["'Ver todos los miembros de la casa '", f'{H}.GetBaseNameNoTooltip']),
           action=Act(f"{W}.ToggleMembersWindow('house')", reread=False)),
    Scalar('domicile', join(["'Residencia: '", 'Domicile.GetName', "'. Ubicación: '",
                             'Domicile.GetLocation.GetBaronyNameExplicitly', "'. Intro: abrir'"]),
           f'{HEAD}.HasDomicile', 'Domicile.GetMapPinTooltip(GetPlayer.Self)', lazy=True,
           context=f'{HEAD}.GetDomicile',
           action=Act("ToggleGameViewData('domicile', Domicile.Self)", reread=False)),
    Rows('house_modifiers', f'{W}.GetHouseModifiers', join(["'Modificador de casa: '", 'ModifierItem.GetName']),
         MODIFIER_DETAIL),
    Scalar('aspiration', join(["'Aspiración de casa: '", f'{H}.GetHouseAspirationFlavorNameNoTooltip',
                               "', nivel '", num(f'{H}.GetHouseAspirationLevelIndex'), "'. Intro: abrir'"]),
           f'{H}.UsesHouseAspirations', f'{H}.GetHouseAspirationBonusTooltip', lazy=True,
           action=Act(f"ToggleGameViewData('house_aspiration_window', {H}.Self)", enabled=f'ObjectsEqual({HEAD}, GetPlayer)',
                      reason="'Solo el jefe de la casa puede cambiar su aspiración.'", reread=False)),
)

# --- Dinastía ---
LEGACY = 'DynastyLegacyItem'
DYNAST_NOTE = (f"Select_CString(EqualTo_int32({D}.GetFoundedDynastyHousesCount, '(int32)1'), "
               "'Solo hay una casa en la dinastía: su jefe es también el dinasta.', "
               f"Concatenate('Otro jefe de casa lo reemplazará si supera su fuerza militar máxima por un margen significativo: "
               f"necesita ', Concatenate({num(f'{D}.GetRequiredPowerToReplaceDynast')}, ' soldados.')))")
# DYNASTY_VIEW_LEGACY_EXPLANATION usa Dynasty como contexto: no puede pasar por Localize (error de datos en error.log).
LEGACY_NOTE = join(["'Todos los miembros de la dinastía '", f'{D}.GetBaseNameNoTooltip',
                    "' reciben los efectos de los legados. Conseguir uno nuevo cuesta más renombre cada vez. "
                    "Solo el dinasta puede gastar renombre para desbloquear legados.'"])
DYNASTY = (
    Scalar('dynasty_name', join(["'Dinastía '", f'{D}.GetBaseNameNoTooltip', "', casa de '", f'{H}.GetBaseNameNoTooltip']),
           detail=join([num(f'{D}.GetNumberOfLivingMembers'), "' '", plural(f'{D}.GetNumberOfLivingMembers', 'miembro vivo', 'miembros vivos'),
                        "' en '", num(f'{D}.GetFoundedDynastyHousesCount'), "' '",
                        plural(f'{D}.GetFoundedDynastyHousesCount', 'casa', 'casas')])),
    Scalar('dead_dynasty', "Localize('DYNASTY_TT_DEAD_DYNASTY')", f'Not({DYNAST}.IsValid)'),
    Scalar('dynast', person("'Dinasta'", DYNAST), f'{DYNAST}.IsValid', join([f'{DYNAST}.GetRelationToStringExtended(GetPlayer)',
                                                                          "'. '", DYNAST_NOTE]),
           person=DYNAST, person_then=CLOSE),
    Scalar('splendor', join(["'Esplendor de dinastía: '", f'{D}.GetPrestigeLevelName']),
           detail=f'{D}.GetPrestigeLevelProgressTooltip'),
    Scalar('renown', join(["'Renombre: '", whole(f'{D}.GetPrestige')]), detail="Localize('DYNASTY_VIEW_DYNASTY_PRESTIGE_TOOLTIP')"),
    Scalar('living', join([num(f'{D}.GetNumberOfLivingMembers'), "' '",
                           plural(f'{D}.GetNumberOfLivingMembers', 'miembro vivo', 'miembros vivos'),
                           "' en la dinastía. Intro: ver la lista'"]), detail=join(["'Ver todos los miembros de la dinastía '", f'{D}.GetBaseNameNoTooltip']),
           action=Act(f"{W}.ToggleMembersWindow('dynasty')", reread=False)),
    Scalar('houses_count', join([num(f'{D}.GetFoundedDynastyHousesCount'), "' '",
                                 plural(f'{D}.GetFoundedDynastyHousesCount', 'casa', 'casas'),
                                 "'. Página abajo: ver las casas'"])),
    Rows('dynasty_modifiers', f'{W}.GetDynastyModifiers', join(["'Modificador de dinastía: '", 'ModifierItem.GetName']),
         MODIFIER_DETAIL),
    Scalar('perk_cost', join(["'Coste del siguiente legado: '", num(f'{D}.GetNextPerkCost'), "' de renombre. Intro: abrir los legados'"]),
           detail=LEGACY_NOTE, action=Act(f"OpenGameViewData('dynasty_legacy_window', {D}.GetID)", reread=False)),
    Rows('legacies', f'{W}.GetLegacies',
         join([f'{LEGACY}.GetLegacy.GetName', "': '", num(f'{LEGACY}.GetUnlockedPerksCount'), "' de '",
               num(f'{LEGACY}.GetTotalPerksCount'), "' legados'"]), f'{LEGACY}.GetTooltip'),
)

# --- Casas de la dinastía ---
HOUSE_ROW = join([
    f'{H}.GetBaseNameNoTooltip', f"Select_CString({H}.IsFoundingHouse, ', casa fundadora', ', rama cadete')",
    f"Select_CString({H}.IsPlayerMember, '. Es tu casa', '')",
    f"Select_CString({H}.HasHeadOfHouse, Concatenate('. Jefe: ', {HEAD}.GetUINameNoTooltip), '. Sin jefe')",
    "'. '", num(f'{H}.GetNumberOfMembers'), "' '", plural(f'{H}.GetNumberOfMembers', 'miembro vivo', 'miembros vivos'),
    "'. Intro: ver la casa'"])
HOUSE_ROW_DETAIL = join([FOUNDED, f"Select_CString({H}.HasHeadOfHouse, Concatenate('. ', "
                                  f"Concatenate('Fuerza militar máxima del jefe: ', "
                                  f"{num(f'{HEAD}.GetMaxMilitaryStrengthWithoutHires')})), '')"])
HOUSES = (
    # Las casas aún sin fundar están en el modelo pero el juego no las muestra (HasBeenFounded): no se numeran.
    NestedRows('dynasty_houses', f'{W}.GetDynastyHouses', HOUSE_ROW, None, detail=HOUSE_ROW_DETAIL, visible=f'{H}.HasBeenFounded',
               numbered=False, action=Act(f'DefaultOnHouseCoatOfArmsClick({H}.GetID)', reread=False)),
)

# --- Unidad de la casa ---
UNITY = (
    Scalar('unity_value', join(["'Unidad de la casa: '", num(f'{H}.GetHouseUnityValue'), "'. Etapa: '", f'{STAGE}.GetNameNoTooltip']),
           detail=f'{STAGE}.GetDescription'),
    Scalar('effects', join(["'Efectos: '", f'{STAGE}.GetModifierDesc']), not_empty(f'{STAGE}.GetModifierDesc')),
    Scalar('not_applied', "'No se te aplica: no tienes un gobierno de clan.'", f'Not({W}.IsPlayerEffectedByHouseUnity)'),
    # 0.9.0: CK3 1.21 quitó de la ventana el texto de instrucciones (HOUSE_UNITY_ACTIONS_INSTRUCTIONS).
    Rows('unity_modifiers', f'{W}.GetHouseUnityModifiers', join(["'Modificador: '", 'ModifierItem.GetName']), MODIFIER_DETAIL),
    Rows('unity_stages', f'{W}.GetHouseUnityStages',
         join(["'Etapa: '", 'GUIHouseUnityStage.GetHouseUnityStage.GetNameNoTooltip',
               "Select_CString(GUIHouseUnityStage.IsActive, ', la actual', '')", "'. Desde '",
               num('GUIHouseUnityStage.GetValue')]),
         join(['GUIHouseUnityStage.GetHouseUnityStage.GetDescription', "'. '", 'GUIHouseUnityStage.GetModifierDesc',
               "'. '", 'GUIHouseUnityStage.GetHouseUnityStage.GetAffectHouseUnityDesc(GetPlayer)'])),
    Rows('unity_decisions', f'{W}.GetDecisions({STAGE})',
         join(['Decision.GetTitleForPlayer', "Select_CString(Decision.IsPossibleForPlayer, '', ', no disponible')",
               "'. Intro: abrir'"]), 'Decision.GetDescriptionForPlayer',
         action=Act(f'{W}.OnDecisionClick(Decision.Self)', reread=False)),
    Rows('unity_changes', f'DataModelFirst({H}.GetChangelog, \'(int32)13\')',
         join(['HouseUnityChangelogEntry.GetDate.GetString', "': '", 'HouseUnityChangelogEntry.GetDescription'])),
)

# --- Relaciones de casa ---
ITEM = 'HouseRelationItem'
R = 'HouseRelation'
CTX = (f'{ITEM}.GetOppositeHouse', f'{ITEM}.GetRelation')
# Prueba del 17 de octubre de 2026 (filas de diagnóstico): nivel, nombre de la casa, opinión y tooltip se leen; HouseRelation.
# GetLatestChangeDescription no (con ella la fila entera quedaba muda en el juego): el último cambio se lee en la historia.
RELATIONS = (
    Rows('house_relations', f'{W}.GetHouseRelations',
         join([f'{R}.GetLevel.GetName', "' con la casa '", f'{H}.GetBaseNameNoTooltip',
               "'. Opinión: '", f"IntToString({ITEM}.GetOpinion)", "'. Intro: ver la historia'"]),
         f'{R}.GetTooltip', context=CTX,
         action=Act(f"ToggleGameViewData('house_relation_history_window', {R}.Self)", reread=False)),
)

CATEGORIES = (
    Category('house', HOUSE_TITLE, HOUSE),
    Category('dynasty', join(["'Dinastía '", f'{D}.GetBaseNameNoTooltip']), DYNASTY),
    Category('houses', join(["'Casas de la dinastía '", f'{D}.GetBaseNameNoTooltip']), HOUSES, empty="'Ninguna casa fundada.'"),
    Category('unity', "'Unidad de la casa'", UNITY, available=f'{W}.HasHouseUnity'),
    Category('relations', "'Relaciones de casa'", RELATIONS,
             empty=join(["'La casa '", f'{H}.GetBaseNameNoTooltip', "' no tiene relaciones con ninguna otra casa.'"])),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_house_sheet', identity=f'UIntToString({H}.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES)
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[DynastyHouseView.GetDynastyHouse]"', 'datacontext = "[DynastyHouse.GetDynasty]"',
           'text = "HOUSE_VIEW_NAME_WITH_HOUSE"', 'onclick = "[DynastyHouseView.Close]"',
           "onclick = \"[DynastyHouseView.ToggleMembersWindow('house')]\"",
           "onclick = \"[DynastyHouseView.ToggleMembersWindow('dynasty')]\"",
           'datamodel = "[DynastyHouseView.GetHouseModifiers]"', 'datamodel = "[DynastyHouseView.GetDynastyHouses]"',
           'datamodel = "[DynastyHouseView.GetHouseRelations]"', 'name = house_unity_panel_widget')


def adapt_window(source: str, session: str) -> str:
    """Apertura por los _show/_hide de la raíz y hoja al final de ella; la lista de casas es otra ventana del archivo."""
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro en F1 sobre «Casa» o «Dinastía» (Identidad)',
                                              'activate': 'Intro (persona, miembros, casa o decisión de unidad)',
                                              'close': 'Escape (nativo, vuelve a F1)'})
