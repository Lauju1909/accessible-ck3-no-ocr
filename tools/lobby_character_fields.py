"""Campos del Character vivo del lobby y texto del tooltip nativo sin diagnóstico."""
from __future__ import annotations

from character_details import Field
from shortcut_diagnostics import join
import lobby_traits

SOURCE = 'game/gui/multiplayer_lobby.gui'
TOOLTIP_SOURCE = 'game/gui/shared/cooltip.gui:835'
# Compartir los getters entre la ficha navegable y la lectura general.
SEXUALITY = 'Character.GetSexuality'
GENDER = "Select_CString(Character.IsFemale, 'femenino', 'masculino')"
LOCATION = "Select_CString(Character.IsImprisoned, Concatenate('Encarcelamiento por ', Character.GetImprisonedBy.GetUINameNoTooltip), Concatenate('Ubicación: ', Character.GetCurrentLocation.GetName))"
BIRTH_NAME = 'Character.GetOriginalFirstName'
OBSCURED = 'Character.GetObscuredText'
FIELDS = (
    Field('name', 'Identidad', 'Nombre', 'Character.GetUINameNoTooltip', SOURCE + ':456'),
    Field('age', 'Identidad', 'Edad', "Concatenate(IntToString(Character.GetAge), ' años')", SOURCE + ':456'),
    Field('gender', 'Identidad', 'Género', GENDER, TOOLTIP_SOURCE),
    Field('sexuality', 'Identidad', 'Orientación sexual', SEXUALITY, TOOLTIP_SOURCE),
    Field('birth_name', 'Identidad', 'Nombre de nacimiento', BIRTH_NAME, TOOLTIP_SOURCE,
          'Character.HasRegnalName', 'Sin nombre de nacimiento distinto indicado.'),
    Field('personality', 'Identidad', 'Personalidad', 'Character.GetAIPersonalityNoTooltip', TOOLTIP_SOURCE),
    Field('difficulty', 'Identidad', 'Dificultad', "AccessGameRules.AccessNamedGameRule('difficulty').GetSetting.GetName", 'game/gui/game_rules.gui:271'),
    Field('difficulty_info', 'Identidad', 'Dificultades del personaje', 'Character.GetDifficultyInfoText', SOURCE + ':781',
          'Character.HasDifficultyInfo', 'Sin dificultades adicionales indicadas.'),
    Field('dlc_recommendation', 'Identidad', 'DLC recomendado', "Localize('pdi_better_with_tgp')",
          'game/gui/multiplayer_types.gui:2071', 'IsBetterPlayedWithTGP(Character)',
          'Sin DLC recomendado en esta ficha.'),
    Field('traits', 'Rasgos de personalidad', 'Rasgos', lobby_traits.value(), SOURCE + ':486'),
    Field('trait_descriptions', 'Rasgos de personalidad', 'Descripción de rasgos', lobby_traits.value(True), 'game/gui/shared/cooltip.gui:203'),
    Field('culture', 'Cultura, rito y gobierno', 'Cultura', 'Character.GetCulture.GetNameNoTooltip', SOURCE + ':543'),
    Field('rite', 'Cultura, rito y gobierno', 'Rito', 'Character.GetRite.GetAdjectiveNoTooltip', SOURCE + ':531'),
    Field('government', 'Cultura, rito y gobierno', 'Gobierno', 'Character.GetGovernment.GetName', SOURCE + ':688'),
    Field('dynasty', 'Linaje y títulos', 'Dinastía', 'Character.GetDynasty.GetBaseNameNoTooltip', SOURCE + ':580', 'Character.HasDynasty', 'Sin dinastía.'),
    Field('house', 'Linaje y títulos', 'Casa', 'Character.GetHouse.GetBaseNameNoTooltip', SOURCE + ':635', 'Character.HasDynasty', 'Sin casa.'),
    Field('house_motto', 'Linaje y títulos', 'Lema de casa', 'Character.GetHouse.GetMotto', SOURCE + ':580',
          'Character.HasDynasty', 'Sin casa.'),
    Field('title', 'Linaje y títulos', 'Título principal', 'Character.GetPrimaryTitle.GetNameNoTooltip', SOURCE + ':670'),
    Field('liege', 'Señor y sucesión', 'Señor', 'Character.GetLiege.GetUINameNoTooltip', SOURCE + ':313',
          'And(Character.GetLiege.IsValid, Not(Character.GetLiege.IsSelected))', 'Sin señor.'),
    Field('spouse', 'Señor y sucesión', 'Cónyuge', "Character.Custom('CooltipSpouseListing')", TOOLTIP_SOURCE),
    Field('heir', 'Señor y sucesión', 'Heredero', 'Character.GetPlayerHeir.GetUINameNoTooltip', SOURCE + ':365',
          'Character.GetPlayerHeir.IsValid', 'Sin heredero disponible.'),
    Field('inheritance', 'Señor y sucesión', 'Herencia', 'Character.GetHeirToDesc', TOOLTIP_SOURCE),
    Field('location', 'Situación', 'Ubicación o encarcelamiento', LOCATION, TOOLTIP_SOURCE),
    Field('obscured', 'Situación', 'Información adicional', OBSCURED, TOOLTIP_SOURCE,
          'Character.HasObscuredText', 'Sin información adicional indicada.'),
)


def destination(key: str, direction: str) -> str:
    field = next(f for f in FIELDS if f.key == key)
    categories = tuple(dict.fromkeys(f.category for f in FIELDS))
    if direction in ('previous', 'next'):
        index = categories.index(field.category) + (-1 if direction == 'previous' else 1)
        category = categories[max(0, min(len(categories) - 1, index))]
        return next(f.key for f in FIELDS if f.category == category)
    if direction == 'repeat':
        return key
    fields = [f.key for f in FIELDS if f.category == field.category]
    index = fields.index(key) + (-1 if direction == 'up' else 1)
    return fields[max(0, min(len(fields) - 1, index))]


def tooltip() -> str:
    """Bloques de texto del cooltip, evaluados en el contexto de su Character.

    Las líneas dependen de las mismas condiciones del original. Se omiten las
    utilidades de debug/DNA; no se imita un GetTooltip inexistente en Character.
    """
    parts = ['Character.GetUINameNoTooltip', "'. '", 'IntToString(Character.GetAge)', "' años. '",
        'Character.GetAIPersonalityNoTooltip', "'. Orientación sexual: '", SEXUALITY,
        "'. Género: '", GENDER, "'. '",
        "Character.Custom('CooltipSpouseListing')", "'. '",
        LOCATION, "'. '",
        f"Select_CString(Character.HasRegnalName, Concatenate('Nombre de nacimiento: ', {BIRTH_NAME}), '')", "'. Cultura: '",
        'Character.GetCulture.GetNameNoTooltip', "'. Rito: '", 'Character.GetRite.GetAdjectiveNoTooltip',
        "'. Casa: '", 'Character.GetHouse.GetBaseNameNoTooltip',
        "'. Título principal: '", 'Character.GetPrimaryTitle.GetNameNoTooltip',
        "'. Gobierno: '", 'Character.GetGovernment.GetName', "'. '", 'Character.GetHeirToDesc',
        f"Select_CString(Character.HasObscuredText, {OBSCURED}, '')", "'. Rasgos: '", lobby_traits.value(True)]
    return join(parts)
