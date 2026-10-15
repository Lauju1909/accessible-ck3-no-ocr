"""Ajustes de los ejércitos automáticos (army_automation_options_view, AACAU1) con el motor de hojas (0.5).

CK3 ofrece desde la 1.15 que la IA reclute, mueva y combata con tus ejércitos
(GetToggleCompanionAICommand, la casilla de la cabecera de F3). Mientras no hay control manual
del ejército es la forma de hacer guerras, así que el mod lo expone entero reutilizando lo del juego:

- F3 (military_sheet): «Ejércitos automáticos: activados/desactivados» (Intro cambia el estado,
  como el refuerzo mensual) y «Ajustes de los ejércitos automáticos» (Intro abre esta ventana).
- Esta hoja: el interruptor general, un elemento por grupo de la ventana nativa con la opción
  marcada (comandantes, asaltos, trueque y contratar tropas; asaltos y trueque solo si el juego
  los muestra), «Restablecer» y «Aplicar». Ctrl+Intro pasa a la opción siguiente (la hoja anuncia
  a la que pasa: el juego aplica el cambio después del onclick) y Mayús+V lee el tooltip de la
  opción marcada. Los cambios no valen hasta «Aplicar» (Ctrl+Intro: aplica y cierra; el botón nativo, que hereda
  Intro y Alt+C, las cede); Escape cierra sin guardar.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('army_automation')
SOURCE = 'game/gui/window_army_automation_options.gui'
ROOT = 'army_automation_options_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'ArmyAutomationOptionsView'
FEATURE = "Localize('ARMY_AUTOMATION_FEATURE_NAME')"
ON = 'GetPlayer.HasCompanionAI'
# Intro en F3 y en esta hoja. Se anuncia el estado al que pasa (el juego lo aplica tras el onclick).
TOGGLE = Act('PostCommand( GetToggleCompanionAICommand )',
             said=join([FEATURE, f"Select_CString({ON}, ': desactivados', ': activados')"]))
STATUS = join([FEATURE, f"Select_CString({ON}, ': activados', ': desactivados')"])
STATUS_DETAIL = "Localize('MV_AUTOMATION_TOGGLE_TT')"
HINT = "'. Ctrl+Intro: cambiar'"


def loc(key: str) -> str:
    return f"Localize('{key}')"


def cycle(group: str, options: tuple[tuple[str, str, str, str], ...]) -> tuple[str, str, tuple[Act, ...]]:
    """Opciones excluyentes de la ventana, recorridas en círculo por Ctrl+Intro.

    Cada opción es (condición de marcada, onclick que la marca, nombre localizado, tooltip).
    Devuelve el texto del elemento, el tooltip de la marcada y un Act por opción que marca la siguiente.
    """
    shown = loc(options[-1][2])
    tooltip = f"'{options[-1][3]}'"
    for condition, _, name, detail in reversed(options[:-1]):
        shown = f'Select_CString({condition}, {loc(name)}, {shown})'
        tooltip = f"SelectLocalization({condition}, '{detail}', {tooltip})"
    acts = tuple(
        Act(f'{W}.{options[(i + 1) % len(options)][1]}', enabled=condition,
            said=join([loc(group), "': '", loc(options[(i + 1) % len(options)][2])]))
        for i, (condition, _, _, _) in enumerate(options))
    return join([loc(group), "': '", shown, HINT]), tooltip, acts


COMMANDERS = cycle('AOV_OPT_COMMANDERS', (
    (f'{W}.IsCommanderAutomated', 'SetCommanderAutomated', 'AOV_AUTOMATED', 'AOV_OPT_COMMANDERS_AUTOMATED_TT'),
    (f'{W}.IsCommanderAutomatedNoPlayer', 'SetCommanderAutomatedNoPlayer', 'AOV_OPT_COMMANDERS_NOT_PLAYERS',
     'AOV_OPT_COMMANDERS_NOT_PLAYERS_TT'),
    (f'{W}.IsCommanderManual', 'SetCommanderManual', 'AOV_MANUAL', 'AOV_OPT_COMMANDERS_MANUAL_TT')))
HIRING = cycle('AOV_OPT_HIRING', (
    (f'{W}.IsHiringFullyAutomated', 'SetHiringFullyAutomated', 'AOV_OPT_HIRING_FULL', 'AOV_OPT_HIRING_FULL_TT'),
    (f'{W}.IsExtendingAutomated', 'SetExtendingAutomated', 'AOV_OPT_HIRING_EXTEND', 'AOV_OPT_HIRING_EXTEND_TT'),
    (f'{W}.IsHiringManual', 'SetHiringManual', 'AOV_MANUAL', 'AOV_OPT_HIRING_MANUAL_TT')))


def flag(group: str, name: str) -> tuple[str, str, tuple[Act, ...]]:
    """Asaltos o trueque: automático o manual con SetSettingFlag y UnsetSettingFlag."""
    on = f"{W}.GetSettingFlag('{name}')"
    text = join([loc(group), "': '", f"Select_CString({on}, {loc('AOV_AUTOMATED')}, {loc('AOV_MANUAL')})", HINT])
    tooltip = f"SelectLocalization({on}, '{group}_AUTOMATED_TT', '{group}_MANUAL_TT')"
    acts = (Act(f"{W}.UnsetSettingFlag('{name}')", enabled=on, said=join([loc(group), "': '", loc('AOV_MANUAL')])),
            Act(f"{W}.SetSettingFlag('{name}')", enabled=f'Not({on})',
                said=join([loc(group), "': '", loc('AOV_AUTOMATED')])))
    return text, tooltip, acts


RAIDING = flag('AOV_OPT_RAIDING', 'raiding')
BARTERING = flag('AOV_OPT_BARTERING', 'bartering')
DEFAULTS = f'{W}.AreDisplayedSettingsDefault'
RESET = Act(f'{W}.ResetDisplayedToDefault', enabled=f'Not({DEFAULTS})', reason="'Ya son los ajustes por defecto'",
            said="'Ajustes por defecto, sin aplicar todavía'")
APPLY = Act(f'{W}.ApplySettings', then=(f'{W}.Close',), said=join(["'Ajustes aplicados. '", STATUS]))
CATEGORIES = (
    Category('automation', loc('AOV_HEADING'), (
        Scalar('status', STATUS, detail=STATUS_DETAIL, action=TOGGLE),
        Scalar('warning', join(["'Estos ajustes no tienen efecto mientras '", FEATURE, "' esté desactivado'"]), f'Not({ON})'),
        Scalar('commanders', COMMANDERS[0], detail=COMMANDERS[1], ctrl=COMMANDERS[2]),
        Scalar('raiding', RAIDING[0], 'GetPlayer.CanRaid', RAIDING[1], ctrl=RAIDING[2]),
        Scalar('bartering', BARTERING[0], 'GetPlayer.HasBarterGoods', BARTERING[1], ctrl=BARTERING[2]),
        Scalar('hiring', HIRING[0], detail=HIRING[1], ctrl=HIRING[2]),
        Scalar('reset', join([loc('AOV_SET_TO_DEFAULT'),
                              f"Select_CString({DEFAULTS}, ': ya son los ajustes por defecto', ': Ctrl+Intro')"]), ctrl=(RESET,)),
        Scalar('apply', join([loc('AOV_APPLY'), "': Ctrl+Intro'"]), ctrl=(APPLY,)),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_army_automation_sheet', identity="'army_automation'",
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES, ceded=(f'[{W}.ApplySettings]',))
VARIABLES = SHEET.variables()
MARKERS = (f'onclick = "[{W}.ApplySettings]"', f'onclick = "[{W}.ResetDisplayedToDefault]"',
           f'onclick = "[{W}.SetCommanderAutomated]"', f"onclick = \"[{W}.SetSettingFlag('raiding')]\"",
           f'onclick = "[{W}.SetHiringManual]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'open': 'Intro (activar o desactivar los ejércitos automáticos)',
                                              'confirm': 'Ctrl+Intro (siguiente opción; Aplicar; Restablecer)'})
