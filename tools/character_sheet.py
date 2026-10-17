"""Ficha de personaje de la campaña (F1, character_window) navegable por categorías.

Zona fija: la parte de la ficha que no cambia con la pestaña. Zona de pestaña:
los subgrupos de la pestaña activa (Familia, Relación, Cortesanos, Súbditos,
Subordinados), con las mismas condiciones de visibilidad del original. Las
pestañas se cambian con los atajos nativos Ctrl+1…4; el mod solo observa el
cambio y lleva el cursor a la pestaña. Retroceso es el botón nativo
button_back (OpenFromViewHistory); el mod solo avisa cuando no hay historial.

El foco «character» sustituye a «campaign» mientras la ventana está abierta.
La ficha publica AACF1 en un buzón; solo el emisor único de la partida llama
a la consola. Todas las expresiones de la raíz usan CharacterWindow.GetCharacter
de forma explícita: dentro de las filas, «Character» es la persona de la fila.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import campaign_sheets
import neighbors_sheet
from gui_expr import ONE, ZERO, years
from gui_source import apply_edits, parse
from sheet_engine import (ACTIVE, PLAIN, YES, Act, Category, Rows, Scalar, Sheet, Tab, fixed, labelled, num, sheet_options,
                          signed, window_output)
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('character')
OUTBOX = SPEC.outbox
SOURCE = 'game/gui/window_character.gui'
W = 'CharacterWindow.GetCharacter'
FOCUS = "GetVariableSystem.HasValue('aac_campaign_focus', 'character')"
LIVE = f'And({ACTIVE}, And({FOCUS}, Not(IsPauseMenuShown)))'
CHAR_ID = f'UIntToString({W}.GetID)'
TABS = (('family', 'CV_TAB_FAMILY'), ('relations', 'CV_TAB_RELATIONS'), ('court', 'CV_TAB_COURT'),
        ('subjects', 'CV_TAB_SUBJECTS'), ('subordinates', 'CV_TAB_SUBORDINATES'))
NOTICES = ('', 'open', 'category', 'tab', 'nohistory', 'native', 'nativekey')


def opinion(text: str, value: str, condition: str) -> str:
    return f"Select_CString({condition}, Concatenate('. {text}: ', {signed(value)}), '')"


ROW_RELATION = 'Character.GetRelationToStringExtended(GetPlayer)'


def dead(character: str) -> str:
    """« (muerto)» o « (muerta)» tras la edad de un personaje fallecido (petición del jugador)."""
    return f"Select_CString({character}.IsAlive, '', Select_CString({character}.IsFemale, ' (muerta)', ' (muerto)'))"


def person(label: str, character: str, extra: str = "''") -> str:
    """Persona como en el retrato nativo: nombre, edad y opinión hacia ti."""
    default = opinion('Opinión hacia ti', f'{character}.GetOpinionOf(GetPlayer)',
                      f'And({character}.IsAlive, Not({character}.IsLocalPlayer))')
    return join([label, "': '", f'{character}.GetUINameNoTooltip', "', '", years(f'{character}.GetAge'), dead(character),
                 extra, default])


def row_person(extra: list[str] | None = None) -> str:
    """Fila de un modelo de personajes; el contexto de la fila es Character."""
    default = opinion('Opinión hacia ti', 'Character.GetOpinionOf(GetPlayer)',
                      'And(Character.IsAlive, Not(Character.IsLocalPlayer))')
    return join(['Character.GetUINameNoTooltip', "', '", years('Character.GetAge'), dead('Character'),
                 *(extra or []), default])


def relation(key: str, label: str, available: str = YES, empty: str = "'Ninguno.'") -> Category:
    model = f"CharacterWindow.GetRelationsOfType(GetRelation('{key}'))"
    heading = counted(COUNTED[label], model) if label in COUNTED else f"Localize('{label}')"
    return Category('rel_' + key, heading,
                    (Rows('rel_' + key + '_rows', model, row_person(), ROW_RELATION, person=True),),
                    available, empty, 'relations')


# Cabeceras nativas que incluyen una cuenta evaluada en su propio contexto.
COUNTED = {'CV_CHILDREN_HEADING': 'Hijos', 'CV_SIBLINGS_HEADING': 'Hermanos',
           'CV_CONCUBINES_HEADING': 'Concubinato', 'DISCIPLE_LABEL': 'Discípulos'}
# CV_TAB_COURT es [Character.Custom('GetCourtierPlural')|U]; Localize pierde Character.
COURT_LABEL = "CharacterWindow.GetCharacter.Custom('GetCourtierPlural')"


def counted(label: str, model: str) -> str:
    """Cabecera con cuenta propia: Localize de CV_CHILDREN_HEADING pierde el modelo (run 7ee7ae27)."""
    return join([f"'{label} ('", num(f'GetDataModelSize({model})'), "')'"])


def family(key: str, label: str, model: str, available: str = YES, empty: str = "'Ninguno.'") -> Category:
    heading = counted(COUNTED[label], model) if label in COUNTED else f"Localize('{label}')"
    return Category('fam_' + key, heading,
                    (Rows('fam_' + key + '_rows', model, row_person(), ROW_RELATION, person=True),),
                    available, empty, 'family')


def subject_rows(key: str, model: str) -> Rows:
    relation_text = "Select_CString(Or(Character.GetLiege.IsLocalPlayer, Character.GetSuzerain.IsLocalPlayer), Concatenate('. ', Character.GetRelationToString(GetPlayer)), '')"
    powerful = "Select_CString(Character.IsPowerfulVassal, '. Vasallo poderoso', '')"
    size = f"Select_CString(NotEqualTo_int32(Character.GetPrimaryTitle.GetTierFrame, '(int32)2'), Concatenate('. Tamaño del señorío: ', {num('Character.RealmSize')}), '')"
    return Rows(key, model, row_person([relation_text, powerful, size]),
                'Character.GetRelationToStringExtended(GetPlayer)', 'CharacterListItem.GetCharacter', True)


GENDER = f"Select_CString({W}.IsFemale, 'femenino', 'masculino')"
LOCATION = (f"Select_CString({W}.IsImprisoned, Concatenate('Encarcelamiento por ', {W}.GetImprisonedBy.GetUINameNoTooltip), "
            f"Concatenate('Ubicación: ', {W}.GetCurrentLocation.GetName))")
RELATION = f'{W}.GetRelationToString(GetPlayer)'
LIEGE_OPINION = f'And({W}.GetLiege.IsValid, And({W}.IsAlive, Not({W}.IsLocalPlayer)))'
PERSONS = (
    Scalar('spouse', person('CharacterWindow.GetSecondaryText', 'CharacterWindow.GetSecondaryCharater'),
           'CharacterWindow.GetSecondaryCharater.IsValid', person='CharacterWindow.GetSecondaryCharater'),
    Scalar('player_heir', person("'Heredero jugable'", f'{W}.GetPlayerHeir'),
           f'And({W}.GetPlayerHeir.IsValid, {W}.IsLocalPlayer)', person=f'{W}.GetPlayerHeir'),
    Scalar('primary_heir', person("'Heredero principal'", f'{W}.GetPrimaryTitle.GetHeir'),
           f'And(And({W}.GetPrimaryTitle.GetHeir.IsValid, Not({W}.IsLocalPlayer)), {W}.IsAlive)',
           person=f'{W}.GetPrimaryTitle.GetHeir'),
    Scalar('liege', person(f"Select_CString({W}.IsHostage, 'Tutor', 'Señor feudal')", f'{W}.GetLiegeEvenWhenDead',
                           opinion('Opinión del personaje hacia su señor', f'{W}.GetOpinionOf({W}.GetLiege)', LIEGE_OPINION)),
           'CharacterWindow.HasLiegeEvenWhenDead', person=f'{W}.GetLiegeEvenWhenDead'),
    Scalar('suzerain', person(f"Select_CString({W}.IsHostage, 'Tutor', 'Soberano')", f'{W}.GetSuzerain',
                              opinion('Opinión del personaje hacia su soberano', f'{W}.GetOpinionOf({W}.GetSuzerain)',
                                      f'And({W}.GetSuzerain.IsValid, And({W}.IsAlive, Not({W}.IsLocalPlayer)))')),
           f'{W}.HasSuzerain', person=f'{W}.GetSuzerain'),
    Scalar('superior', person("'Superior religioso'", f'{W}.GetReligiousSuperior'),
           f'And({W}.GetReligiousSuperior.IsValid, Not(ObjectsEqual({W}.GetReligiousSuperior.Self, {W})))',
           person=f'{W}.GetReligiousSuperior'),
    Scalar('host', person("'Anfitrión'", 'CharacterWindow.GetCourtOwner',
                          opinion('Opinión del personaje hacia su anfitrión', f'{W}.GetOpinionOf(CharacterWindow.GetCourtOwner)',
                                  f'And({W}.IsAlive, Not({W}.IsLocalPlayer))')),
           f'And(Not(CharacterWindow.HasLiegeEvenWhenDead), And(CharacterWindow.GetCourtOwner.IsValid, Not({W}.IsRuler)))',
           person='CharacterWindow.GetCourtOwner'),
    Scalar('jailer', person("'Carcelero'", f'{W}.GetImprisonedBy'), f'{W}.GetImprisonedBy.IsValid',
           person=f'{W}.GetImprisonedBy'),
    Scalar('home_court', person("'Corte de origen'", f'{W}.GetHomeCourt'), f'{W}.GetHomeCourt.IsValid',
           person=f'{W}.GetHomeCourt'),
)
# Mayús+V sobre una persona: su relación detallada contigo (tooltip EXTENDED_RELATIONS_TOOLTIP).
PERSONS = tuple(replace(s, detail=f'{s.person}.GetRelationToStringExtended(GetPlayer)') for s in PERSONS)
INFLUENCE = f"{W}.GetGovernment.HasGovernmentFlag('government_has_influence')"
WARD_SLOTS = "CharacterWindow.CalcUnusedRelationSlots(GetRelation('ward'), '(int32)2')"
# 0.4.3: botón de estilo de vida de la cabecera (open_focus_button). El juego decide qué abre:
# el estilo de vida de un adulto o el enfoque de educación de un niño (lifestyle_sheet y
# education_focus_sheet). Decisión del jugador: elemento de Identidad y Ctrl+Mayús+L.
FOCUS_SHOWN = f'Or({W}.GetFocus.IsValid, {W}.PlayerCanManageFocus)'
FOCUS_OPEN = f'And({FOCUS_SHOWN}, CharacterWindow.CanClickFocusButton)'
FOCUS_REFUSAL = ("Select_CString(" + FOCUS_SHOWN + ", CharacterWindow.GetFocusButtonTooltip, "
                 "'Este personaje no tiene estilo de vida ni enfoque.')")
OPEN_FOCUS = Act('CharacterWindow.OnClickFocusButton', enabled='CharacterWindow.CanClickFocusButton',
                 reason='CharacterWindow.GetFocusButtonTooltip', reread=False)
PERK_POINTS = f'{W}.GetTotalPerkPoints'
UNSPENT = (f"Select_CString(And({W}.IsLocalPlayer, GreaterThan_int32({PERK_POINTS}, {ZERO})), Concatenate(', ', "
           f"Concatenate(IntToString({PERK_POINTS}), Select_CString(EqualTo_int32({PERK_POINTS}, {ONE}), "
           f"' don por desbloquear', ' dones por desbloquear'))), '')")
FOCUS_LABEL = f"Select_CString({W}.IsAdult, 'Estilo de vida', 'Educación')"
OPEN_HOUSE = Act(f'DefaultOnHouseCoatOfArmsClick({W}.GetHouse.GetID)', reread=False)
# Relación entre la casa del personaje y la del jugador (el icono bajo el escudo); sin casa propia o de otra casa, nada.
HOUSE_DETAIL = (f"Select_CString(And({W}.GetHouse.IsPlayerMember, {W}.IsLocalPlayer), 'Es tu casa.', "
                f"Select_CString(And(GetPlayer.GetHouse.IsValid, {W}.GetHouse.HasHouseRelationWith(GetPlayer.GetHouse)), "
                f"Concatenate('Relación con tu casa: ', {W}.GetHouse.GetHouseRelationWith(GetPlayer.GetHouse).GetLevel.GetName), ''))")
TRAIT_TEXT = 'Trait.GetNameNoTooltipWithDefault(Character.Self)'
MODIFIER_DETAIL = 'ModifierItem.GetStaticModifier.GetDescWithEffects'
TRAIT_DETAIL = join([TRAIT_TEXT, "'. '", 'Trait.GetFullDescription(Character.Self, Character.GetRite.Self)'])

FIXED = (
    Category('identity', "'Identidad'", (
        # El jugador pidió nombre y edad juntos al abrir: «Rey Haraldr IV «Hardrada» de Noruega. 51 años».
        Scalar('name', join([f'{W}.GetUINameNotMeNoTooltip', "'. '", years(f'{W}.GetAge'), dead(W)]),
               detail=f'{W}.GetDeathOrBirthDateInfo'),
        Scalar('health', f'{W}.GetHealthInfo', f'Not({W}.IsDeadAndValid)'),
        Scalar('death', f'{W}.GetDeathOrBirthDateInfo', f'{W}.IsDeadAndValid'),
        Scalar('relation', join([f"Select_CString(EqualTo_string({RELATION}, ''), 'Sin relación contigo', {RELATION})",
                                 f"Select_CString(And({W}.IsPlayer, Not({W}.IsLocalPlayer)), Concatenate('. Jugador: ', {W}.GetHumanName), '')",
                                 f"Select_CString(Not({W}.IsPlayer), Concatenate('. Personalidad: ', {W}.GetAIPersonalityNoTooltip), '')"]),
               detail=f'{W}.GetRelationToStringExtended(GetPlayer)'),
        Scalar('sexuality', join(["'Orientación sexual: '", f'{W}.GetSexuality', "'. Género: '", GENDER])),
        # 0.5.7: Intro abre la ventana de casa y dinastía (el clic del escudo nativo, hoja house_sheet). La fila gana lo que
        # el juego solo muestra con iconos junto al escudo: bastardo (CV_TT_BASTARD) y cabeza de la dinastía
        # (GetDynastyHeadTooltip); Mayús+V da la relación entre la casa del personaje y la tuya.
        Scalar('house', join(["'Casa: '", f'{W}.GetHouse.GetBaseNameNoTooltip',
                              f"Select_CString({W}.IsHouseHead, ', cabeza de la casa', '')",
                              f"Select_CString({W}.IsDynast, ', cabeza de la dinastía', '')",
                              f"Select_CString({W}.IsLegitimateMemberOfHouse, '', ', no es miembro legítimo')",
                              "'. Intro para abrir'"]), f'{W}.HasDynasty', HOUSE_DETAIL, lazy=True,
               action=OPEN_HOUSE),
        Scalar('dynasty', join(["'Dinastía: '", f'{W}.GetDynasty.GetBaseNameNoTooltip', "'. Intro para abrir'"]),
               f'{W}.HasDynasty', f'{W}.GetDynasty.GetPrestigeLevelProgressTooltip', lazy=True, action=OPEN_HOUSE),
        Scalar('location', LOCATION, f'{W}.IsAlive'),
        # 0.3.9: el botón de memorias de la cabecera (open_memories, solo con el ratón sobre el
        # retrato). Decisión del jugador: un elemento de F1; la ventana tiene su hoja (memories_sheet).
        Scalar('memories', "'Memorias: Intro para abrir'", detail="Localize('OPEN_MEMORIES_TOOLTIP')",
               action=Act(f"ToggleGameViewData('memories', {W}.GetID)", reread=False)),
        # 0.4.3: «Estilo de vida: Asuntos exteriores, 1 don por desbloquear»; sin enfoque, otro elemento
        # (Select_CString no cortocircuita: el nombre de un enfoque inexistente daría errores de script).
        Scalar('focus', join([FOCUS_LABEL, "': '", f'{W}.GetFocus.GetNameNoTooltip', UNSPENT, "'. Intro para abrir'"]),
               f'And({FOCUS_SHOWN}, {W}.GetFocus.IsValid)', 'CharacterWindow.GetFocusButtonTooltip', action=OPEN_FOCUS),
        Scalar('no_focus', join([FOCUS_LABEL, "': sin enfoque'", UNSPENT, "'. Intro para abrir'"]),
               f'And({FOCUS_SHOWN}, Not({W}.GetFocus.IsValid))', 'CharacterWindow.GetFocusButtonTooltip',
               action=OPEN_FOCUS),
    )),
    # 0.5 (petición del jugador): los modificadores del cuadro de la cabecera (GetTimedModifiers) y el botón de la
    # lista de muertes (open_kill_list, solo con muertes conocidas por el jugador) en una categoría propia, segunda
    # tras Identidad. La ventana de la lista de muertes aún no tiene hoja: Intro la abre.
    Category('modifiers', "'Modificadores y muertes'", (
        Rows('modifiers_rows', 'CharacterWindow.GetTimedModifiers', 'ModifierItem.GetName', MODIFIER_DETAIL),
        Scalar('kills', join(["'Muertes: '", num(f'{W}.GetNumberOfKillsKnownTo(GetPlayer)'), "'. Intro para abrir la lista'"]),
               f'{W}.HasKillsKnownTo(GetPlayer)', detail="'Ver todos los personajes que este personaje ha matado y que tú conoces.'",
               action=Act(f"ToggleGameViewData('kill_list', {W}.GetID)", reread=False)),
    ), empty="'Sin modificadores ni muertes.'"),
    Category('traits', "'Rasgos'", (
        Rows('traits_personality', 'CharacterWindow.GetTraitArrays.GetPersonalityTraits', TRAIT_TEXT, TRAIT_DETAIL, W),
        Rows('traits_other', 'CharacterWindow.GetTraitArrays.GetTraits', TRAIT_TEXT, TRAIT_DETAIL, W),
    ), empty="'Sin rasgos.'"),
    Category('skills', "'Habilidades, fe y cultura'", (
        Rows('skills_rows', 'CharacterWindow.GetSkills', join(['SkillItem.GetName', "': '", num('SkillItem.GetValue')]),
             'SkillItem.GetSkillBreakdownTooltip'),
        Scalar('prowess', labelled('Destreza', num(f'{W}.GetProwess')), detail=f'{W}.GetProwessBreakdown'),
        Scalar('dread', labelled('Temor', fixed(f'{W}.GetDread')), f'{W}.HasLandedTitles', f'{W}.GetDreadBreakdown'),
        Scalar('faith', labelled('Fe', f'{W}.GetRite.GetAdjectiveNoTooltip')),
        Scalar('culture', labelled('Cultura', f'{W}.GetCulture.GetNameNoTooltip')),
    )),
    Category('persons', "'Personas clave'", PERSONS, empty="'Sin personas clave.'"),
    Category('realm', "'Señorío y recursos'", (
        # Run 9394d473: Custom('GetRealmOrDomicileTooltip') acaba en GOVERNMENT_ADJECTIVE_ICON, que
        # pierde Character: llenaba error.log en cada pulso y solo decía «Señorío». El gobierno ya
        # tiene su propia línea.
        Scalar('realm_name', f'{W}.GetPrimaryTitle.GetNameNoTooltip',
               f'{W}.HasLandedTitles'),
        Scalar('unlanded', join(["'Sin tierras. '", f'{W}.GetLocationDesc']), f'Not({W}.HasLandedTitles)'),
        Scalar('government', labelled('Gobierno', f'{W}.GetGovernment.GetName')),
        Scalar('gold', labelled('Oro', fixed(f'{W}.GetGold')), f'{W}.IsAlive', f'{W}.GetGoldTooltipWithBalance'),
        Scalar('treasury', labelled('Tesoro', fixed(f'{W}.GetTreasury')), f'{W}.HasTreasury',
               f'{W}.GetTreasuryTooltipWithBalance'),
        Scalar('prestige', labelled('Prestigio', fixed(f'{W}.GetPrestige')), f'{W}.IsAlive',
               f'{W}.GetPrestigeTooltipWithBalance'),
        Scalar('piety', labelled('Piedad', fixed(f'{W}.GetPiety')), f'{W}.IsAlive', f'{W}.GetPietyTooltipWithBalance'),
        Scalar('herd', labelled('Rebaño', fixed(f'{W}.GetDomicile.GetHerd')), f'And({W}.IsAlive, IsNomad({W}))',
               f'{W}.GetDomicile.GetHerdBreakdown'),
        Scalar('influence', labelled('Influencia', fixed(f'{W}.GetInfluence')), f'And({W}.IsAlive, {INFLUENCE})',
               f'{W}.GetInfluenceTooltipWithBalance'),
        Scalar('legitimacy', join(["'Legitimidad: nivel '", num(f'{W}.GetLegitimacyLevel.GetIndex'), "' de '",
                                   num(f"Subtract_int32(GetDataModelSize({W}.GetLegitimacyType.GetLevels), '(int32)1')")]),
               f'And({W}.IsAlive, {W}.ShouldShowLegitimacy)'),
        Scalar('barter', labelled('Bienes de trueque', fixed(f"{W}.GetCurrency('barter_goods')")),
               f'And({W}.IsAlive, {W}.HasBarterGoods)', f'{W}.GetBarterGoodsTooltipWithBalance'),
        Scalar('military', labelled('Fuerza militar', 'CharacterWindow.GetCachedMilitaryStrengthText'),
               f'And({W}.IsAlive, {W}.HasLandedTitles)', 'CharacterWindow.GetMilitaryStrengthTooltip'),
        Scalar('domain', join(["'Límite de dominio: '", num(f'{W}.GetDomainSize'), "' de '", num(f'{W}.GetDomainLimit')]),
               f'And(Not({W}.GetPrimaryTitle.HasFaction), And({W}.HasLandedTitles, {W}.IsAlive))',
               f'{W}.GetDomainLimitTooltip'),
    )),
    Category('titles', "'Títulos'", (Rows('titles_rows', 'CharacterWindow.GetTitles', 'TitleItem.GetTitle.GetNameNoTooltip'),),
             "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetTitles), '(int32)0')"),
    Category('claims', "'Derechos'", (Rows('claims_rows', 'CharacterWindow.GetClaims', join([
        'Claim.GetTitle.GetNameNoTooltip',
        "Select_CString(Claim.GetTitle.GetHolder.IsValid, Concatenate('. Titular actual: ', Claim.GetTitle.GetHolder.GetUINameNoTooltip), '. Título aún no creado')"]),
        'Claim.GetTooltip'),), "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetClaims), '(int32)0')"),
    Category('diplomacy', "Localize('CV_DIPLOMACY')", (Rows('diplomacy_rows', 'CharacterWindow.GetDiplomacyItems', 'DiplomacyItem.GetTooltip'),),
             "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetDiplomacyItems), '(int32)0')"),
)

TAB = (
    family('parents', 'PARENTS', 'CharacterWindow.GetParents'),
    family('grandparents', 'GRANDPARENTS', 'CharacterWindow.GetGrandparents'),
    family('secondary_spouses', 'SECONDARY_SPOUSES', 'CharacterWindow.GetSecondarySpouses',
           f"GreaterThan_int32({W}.GetMaxSpouses, '(int32)1')",
           f"Concatenate('Ninguno. Huecos libres: ', {num(f'{W}.CalcUnusedSecondarySpouseSlots')})"),
    family('concubines', 'CV_CONCUBINES_HEADING', 'CharacterWindow.GetConcubines',
           f"GreaterThan_int32({W}.GetMaxConsorts, '(int32)0')"),
    family('children', 'CV_CHILDREN_HEADING', 'CharacterWindow.GetChildren'),
    family('siblings', 'CV_SIBLINGS_HEADING', 'CharacterWindow.GetSiblings'),
    relation('ward', 'WARDS_LABEL', f'{W}.IsAdult',
             f"Concatenate('Ninguno. Huecos libres: ', {num(WARD_SLOTS)})"),
    relation('lover', 'LOVERS_LABEL', f'{W}.IsAdult'),
    relation('guardian', 'GUARDIAN_LABEL', f'Not({W}.IsAdult)'),
    relation('crush', 'CRUSHES_LABEL', f'Not({W}.IsAdult)'),
    relation('elder', 'ELDER_LABEL', "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('elder'))), '(int32)0')"),
    relation('friend', 'FRIENDS_LABEL'),
    relation('disciple', 'DISCIPLE_LABEL', "GreaterThan_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('disciple'))), '(int32)0')"),
    relation('rival', 'RIVALS_LABEL'),
    relation('bully', 'BULLIES_LABEL', f'Not({W}.IsAdult)'),
    relation('victim', 'VICTIMS_LABEL', f'Not({W}.IsAdult)'),
    relation('grudge', 'GRUDGES_LABEL', "GreaterThanOrEqualTo_int32(GetDataModelSize(CharacterWindow.GetRelationsOfType(GetRelation('grudge'))), '(int32)1')"),
    Category('court', COURT_LABEL, (Rows('court_rows', 'CharacterWindow.GetCourt.GetList', row_person([
        "Select_CString(Character.IsHostage, '', Concatenate('. ', Character.GetRelationToString(CharacterWindow.GetCourtOwner)))",
        "'. '", 'Character.GetCulture.GetNameNoTooltip', "', '", 'Character.GetRite.GetAdjectiveNoTooltip']),
        'Character.GetRelationToStringExtended(GetPlayer)', 'CharacterListItem.GetCharacter', True),), tab='court'),
    Category('subjects', "Localize('CV_TAB_SUBJECTS')", (subject_rows('subjects_rows', 'CharacterWindow.GetVassals.GetList'),),
             tab='subjects'),
    Category('subordinates', "Localize('CV_TAB_SUBORDINATES')",
             (subject_rows('subordinates_rows', 'CharacterWindow.GetReligiousSubordinates.GetList'),), tab='subordinates'),
)
CATEGORIES = FIXED + TAB


class CharacterSheet(Sheet):
    def extra_keys(self) -> str:
        # Con historial, Retroceso pertenece al botón nativo button_back.
        return self.button('aac_cs_no_history', 'go_back_2', f'And({LIVE}, And({PLAIN}, Not(HasViewHistory)))',
                           [('aac_cs_notice', "'nohistory'"), ('aac_cs_detail', "''"), ('aac_cs_sig', "''")]) + self.focus_key()

    def focus_key(self) -> str:
        """0.4.3: Ctrl+Mayús+L abre el estilo de vida (o el enfoque de educación) con el clic del botón nativo.

        Decisión del jugador: Ctrl+L es el modo de mapa de leyendas del juego. Sin botón, o con el
        botón deshabilitado, se dice el motivo.
        """
        keys = f'And({LIVE}, {neighbors_sheet.CTRL_SHIFT})'
        return f'''button = {{ name = aac_cs_focus_key size = {{ 1 1 }} alpha = 0
        shortcut = _ctrl_shift_l enabled = "[And({keys}, {FOCUS_OPEN})]"
        onclick = "[CharacterWindow.OnClickFocusButton]"
    }}
    button = {{ name = aac_cs_focus_key_refused size = {{ 1 1 }} alpha = 0
        shortcut = _ctrl_shift_l enabled = "[And({keys}, Not({FOCUS_OPEN}))]"
        {set_value('aac_cs_said', FOCUS_REFUSAL, 'onclick')}
    }}'''


def _tab_label(tab: str, key: str) -> str:
    label = COURT_LABEL if tab == 'court' else f"Localize('{key}')"
    return f"Concatenate({label}, Concatenate(' ', IntToString(CharacterWindow.GetTabItemsCount('{tab}'))))"


SHEET = CharacterSheet(
    # El _show nativo de la ventana fija aac_cs_open (adapt_window); el HUD lo observa.
    **sheet_options(SPEC), root=W, root_widget='aac_character_sheet', identity=CHAR_ID,
    categories=CATEGORIES, tabs=tuple(Tab(tab, f"CharacterWindow.IsTabShown('{tab}')", _tab_label(tab, key)) for tab, key in TABS),
    # Retroceso es del botón nativo button_back con historial; la hoja solo avisa sin él.
    fixed_count=len(FIXED), notices=NOTICES, shared_keys=('go_back_2',),
    # 0.3.8: Mayús+Intro abre el menú de interacciones del personaje mostrado (o de la persona enfocada).
    menu=W)
VARIABLES = SHEET.variables()


def window_widgets(session: str) -> str:
    return SHEET.window_widgets(session)


def hud_widgets(session: str) -> str:
    # 0.3.9: el elemento «Memorias» es una acción anunciada (aviso nativekey): el HUD necesita la sesión.
    return SHEET.hud_widgets(session)


def adapt_window(source: str, session: str) -> str:
    tree = parse(source)
    roots = [b for b in tree.children if b.kind == 'window' and b.get('name') == 'character_window']
    if len(roots) != 1:
        raise ValueError('Ventana nativa character_window no reconocida.')
    root = roots[0]
    edits: list[tuple[int, int, str]] = []
    for state in root.children:
        if state.kind == 'state' and state.get('name') in ('_show', '_hide'):
            value = "'yes'" if state.get('name') == '_show' else "''"
            # 0.4: abrir o cerrar F1 cierra el menú de vecinos que hubiera quedado pedido.
            lifecycle = '\n' + set_value('aac_cs_open', value, 'on_start') + '\n' + set_value(neighbors_sheet.ON, "''", 'on_start')
            if state.get('name') == '_hide':
                lifecycle += '\n' + set_value('aac_mg_inspecting', "''", 'on_start')
            edits.append((state.closing, state.closing, lifecycle))
    if len(edits) != 2:
        raise ValueError('Ciclo de vida de character_window no reconocido.')
    back = [b for b in root.descendants() if b.kind == '"button_back"']
    if len(back) != 1 or '[OpenFromViewHistory]' not in source[back[0].opening:back[0].closing]:
        raise ValueError('Botón nativo de retroceso no reconocido.')
    for tab, _ in TABS:
        if f"CharacterWindow.SetTab('{tab}')" not in source:
            raise ValueError(f'Pestaña nativa no reconocida: {tab}')
    SHEET.check_shortcuts(tree)
    # 0.4: vecinos del señorío (Ctrl+Mayús+G): menú encima de F1 en el contexto de la ficha; F1 cede
    # su Escape y su Retroceso mientras está abierto.
    edits += neighbors_sheet.native_edits(source)
    edits.append((root.closing, root.closing,
                  '\n' + window_widgets(session) + '\n' + neighbors_sheet.window_widgets(session)))
    return apply_edits(source, edits)


def adapt_hud(source: str, session: str) -> str:
    root = next(b for b in parse(source).children if b.get('name') == 'meta_info')
    return apply_edits(source, [(root.closing, root.closing, '\n' + hud_widgets(session))])


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Generación de la hoja para build_mod: HUD y ventana adaptada y auditada."""
    return adapt_hud(hud, session), window_output(SHEET, game, SOURCE, adapt_window, session, bindings)


def contract() -> dict[str, object]:
    return dict(enabled=True, protocol='AACF1', window='character_window', focus='character',
                categories={c.key: c.tab or 'fixed' for c in CATEGORIES}, notices=list(NOTICES),
                shortcuts={'lifestyle': 'Ctrl+Mayús+L (estilo de vida o enfoque de educación)', 'items': 'Arriba/Abajo', 'categories': 'Re Pág/Av Pág', 'tabs': 'Ctrl+1…4 (nativo)',
                           'open': 'Intro (retratos)', 'back': 'Retroceso (nativo)', 'repeat': 'Alt+V',
                           'detail': 'Shift+V', 'close': 'Escape (nativo)'},
                native_back='button_back/OpenFromViewHistory', script_effects=False, human_validation=False)
