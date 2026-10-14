"""Vista de un regimiento de hombres de armas (menatarms_view) con el motor de hojas (0.4.4, AACRG1).

Se abre con Intro sobre un regimiento de F3 (Regiment.ToggleMaaView). Hasta 0.4.4 era una
«ventana del juego sin lectura». Orden de la vista nativa: el regimiento (soldados y
tamaño), su acantonamiento, aumentar y reducir el tamaño, destruirlo y el coste.

Teclas (decisiones del jugador: Intro es de la hoja; lo que gasta o destruye, Ctrl+Intro):
- Intro sobre «Acantonado en …» entra en el modo de acantonar (botón nativo
  OpenOriginProvinceSelect; la lista la lee station_probe); Ctrl+Intro quita el
  acantonamiento (RemoveOriginProvince, el clic secundario del mismo botón).
- Ctrl+Intro sobre «Aumentar tamaño», «Reducir tamaño» o «Destruir regimiento» hace el clic
  del botón nativo; si no se puede, dice el motivo del juego (GetIncreaseSizeBlockers,
  GetReduceSizeBlockers).
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from gui_expr import num
from maa_stats import stats
from sheet_engine import Act, Category, Scalar, Sheet, sheet_options
from shortcut_diagnostics import join

SPEC = campaign_sheets.spec('regiment')
SOURCE = 'game/gui/window_menatarms.gui'
ROOT = 'menatarms_view'
NOTICES = ('', 'open', 'category', 'native', 'nativekey')
W = 'MenAtArmsView'
R = 'Regiment'
ORIGIN = f'{R}.GetOriginProvince'
CHUNKS = f'{R}.GetMAAChunkCount'
MAX = f'{R}.CalcMaxMAAChunkCount'
AT_MAX = f'EqualTo_int32({CHUNKS}, {MAX})'
TITLE = join([f'{R}.GetNameNoTooltip', "': '", f'{R}.BuildCurrentRegimentCountString', "', tamaño '", num(CHUNKS),
              "' de '", num(MAX)])
# Con el regimiento sin acantonar el nombre de una provincia nula se evalúa igual y sale vacío (run 08f148ef).
STATION = join([f"Select_CString({ORIGIN}.IsValid, Concatenate(Localize('game_concept_stationed'), "
                f"Concatenate(' en ', {ORIGIN}.GetBaronyNameExplicitlyNoTooltip)), Localize('MAA_UNSTATIONED'))",
                f"Select_CString({W}.CanChangeOriginProvince, '. Intro: elegir dónde acantonarlo', '')",
                f"Select_CString({ORIGIN}.IsValid, '. Ctrl+Intro: quitar el acantonamiento', '')"])
INCREASE = join(["'Aumentar tamaño a '", num(f"Add_int32({CHUNKS}, '(int32)1')"),
                 f"Select_CString({W}.CanBuyMaa, ': Ctrl+Intro', Concatenate('. No disponible: ', {W}.GetIncreaseSizeBlockers))"])
DECREASE = join(["'Reducir tamaño a '", num(f"Subtract_int32({CHUNKS}, '(int32)1')"),
                 f"Select_CString({W}.CanSellMaa, ': Ctrl+Intro', Concatenate('. No disponible: ', {W}.GetReduceSizeBlockers))"])
DESTROY = join(["'Destruir regimiento'",
                f"Select_CString({W}.CanDestroyMaa, ': Ctrl+Intro', Concatenate('. No disponible: ', {W}.GetReduceSizeBlockers))"])
NAME = f'{R}.GetNameNoTooltip'
CATEGORIES = (
    Category('regiment', NAME, (
        Scalar('title', TITLE, detail=stats(f'{R}.GetMAAType', f'{ORIGIN}.Self', f'{R}.GetOwningTitle.Self')),
        Scalar('station', STATION, 'GetPlayer.HasDomainProvincesForMAAOrigin', detail=f'{W}.GetCanChangeOriginProvinceTooltip',
               action=Act(f'{W}.OpenOriginProvinceSelect', enabled=f'{W}.CanChangeOriginProvince',
                          reason=f'{W}.GetCanChangeOriginProvinceTooltip', reread=False),
               ctrl=(Act(f'{W}.RemoveOriginProvince', enabled=f'{ORIGIN}.IsValid',
                         said=join(["'Acantonamiento quitado: '", NAME])),)),
        Scalar('increase', INCREASE, f'Not({AT_MAX})', detail=f'{W}.GetIncreaseSizeTooltip',
               ctrl=(Act(f'{W}.BuyMaa', enabled=f'{W}.CanBuyMaa', reason=f'{W}.GetIncreaseSizeBlockers'),)),
        Scalar('max', "Localize('MAA_AT_MAX_SIZE')", AT_MAX),
        Scalar('decrease', DECREASE, f"GreaterThan_int32({CHUNKS}, '(int32)1')", detail=f'{W}.GetDecreaseSizeTooltip',
               ctrl=(Act(f'{W}.SellMaa', enabled=f'{W}.CanSellMaa', reason=f'{W}.GetReduceSizeBlockers'),)),
        Scalar('destroy', DESTROY,
               ctrl=(Act(f'{W}.DestroyMaaRegiment', enabled=f'{W}.CanDestroyMaa', reason=f'{W}.GetReduceSizeBlockers',
                         said=join(["'Destruyendo: '", NAME])),)),
        Scalar('cost', join(["'Coste mensual: '", f'{R}.GetTotalCostString'])),
    )),
)
SHEET = Sheet(
    **sheet_options(SPEC), root=W, root_widget='aac_regiment_sheet', identity=NAME,
    categories=CATEGORIES, tabs=(), fixed_count=1, notices=NOTICES,
    ceded=('[MenAtArmsView.BuyMaa]', '[MenAtArmsView.SellMaa]', '[MenAtArmsView.DestroyMaaRegiment]',
           '[MenAtArmsView.OpenOriginProvinceSelect]'))
VARIABLES = SHEET.variables()
MARKERS = ('onclick = "[MenAtArmsView.BuyMaa]"', 'onclick = "[MenAtArmsView.SellMaa]"',
           'onclick = "[MenAtArmsView.DestroyMaaRegiment]"', 'onclick = "[MenAtArmsView.OpenOriginProvinceSelect]"',
           'onrightclick = "[MenAtArmsView.RemoveOriginProvince]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None,
                                   shortcuts={'station': 'Intro (acantonar) y Ctrl+Intro (quitar)',
                                              'confirm': 'Ctrl+Intro (aumentar, reducir, destruir)'})
