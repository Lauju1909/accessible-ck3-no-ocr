"""Mansión: cabecera, pestaña, controles, escena y paneles nativos. Mayús+V: detalle.

El orden de las zonas sigue la ventana; las colecciones conservan el orden del modelo
nativo. No se infieren edificios de la imagen. Mayús+Intro queda libre.
"""
from __future__ import annotations

from pathlib import Path

import campaign_sheets
import main_tab_sheet
from domicile_common import (B, CHOICES, D, DETAIL, EDIT, HIDDEN, NESTED, NOTICES, OVERVIEW,
                             PANEL, PREFIX, S, SCENE, SLOT, W, go, put, resource_balance)
from domicile_detail import BD, categories as detail_categories
from domicile_guard import ScopedSheet, conditions, guarded
from gui_expr import PLAIN, chain
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Sheet, Variant, sheet_options
from shortcut_diagnostics import get, join, set_value

SPEC = campaign_sheets.spec('domicile')
SOURCE = 'game/gui/window_domicile.gui'
ROOT = 'domicile_window'
CLEAR_BOOKMARKS = tuple(f"GetVariableSystem.Clear('{key}')" for key in
                        ('bookmark_overview', 'bookmark_patrons', 'bookmark_followers', 'bookmark_disciples'))
OPEN_OVERVIEW = Act("GetVariableSystem.Toggle('bookmark_overview')", reread=False,
    then=("GetVariableSystem.Clear('show_building_panel')", *CLEAR_BOOKMARKS[1:],
          *go('overview', "'overview_heading'")))
OPEN_SLOT = Act(put('scene_cursor', get(PREFIX + 'cursor')), enabled=f'{S}.IsUnlocked',
    reason="'Casilla bloqueada. El nivel del edificio principal es demasiado bajo.'", reread=False,
    then=("GetVariableSystem.Set('show_building_panel', 'true')", *CLEAR_BOOKMARKS,
          f'{W}.SelectBuildingSlot({S}.Self)', f'{W}.PlayBuildingSfx({S}.Self)',
          f'{W}.ClearNewBuildingEffectFor({S}.Self)', f'{W}.ClearConstructionStartedNotification',
          *go('building', "'selected'")))
IDLE = f'Not({S}.IsUnderConstruction)'
SLOTS = Rows('slots', f'{W}.GetBuildingSlots', "''", available=f'And({SCENE}, And({EDIT}, Not({HIDDEN})))', lazy=True,
    variants=(
        Variant(f'{S}.IsUnderConstruction', join([f'{S}.GetName', "', en construcción. '",
                f'{S}.GetConstructionDaysLeft', "' restantes. Intro: ver detalles'"]), f'{S}.GetSlotModifierDesc', OPEN_SLOT),
        Variant(f'And({IDLE}, Not({S}.IsFree))',
                join([f'{S}.GetName', "', '", f'{S}.GetLevelText', "'. Intro: ver detalles'"]), f'{S}.GetSlotModifierDesc', OPEN_SLOT),
        Variant(f'And({IDLE}, And({S}.IsFree, {EDIT}))',
                join(["'Casilla vacía'", f"Select_CString({S}.IsUnlocked, '. Intro: elegir edificio', ', bloqueada')"]),
                "Select_CString(DomicileBuildingSlot.IsUnlocked, Localize('DOMICILE_WINDOW_CONSTRUCT_BUILDING_TT'), "
                "Concatenate('El nivel del edificio principal es demasiado bajo: ', Domicile.GetMainBuilding.GetName))", OPEN_SLOT),
    ))
# Las casillas vacías ajenas no son visibles ni forman parte de la navegación, como en la escena.
SCENE_SLOTS = NestedRows('scene_slots', f'{W}.GetBuildingSlots',
    join([f'{S}.GetName', "', '", f'{S}.GetLevelText', "'. Intro: ver detalles'"]), None,
    detail=f'{S}.GetSlotModifierDesc',
    visible=f'Or({S}.IsUnderConstruction, Not({S}.IsFree))', action=OPEN_SLOT, numbered=False,
    available=f'And({SCENE}, And(Not({EDIT}), Not({HIDDEN})))')


def resources() -> tuple[Scalar, ...]:
    return tuple(Scalar('resource_' + key.lower(), join([f"'{label}: '", resource_balance(f'{D}.Get{key}Resource')]),
                        f'And({OVERVIEW}, {shown})', f'{D}.Get{key}ResourceTooltip', lazy=True)
                 for key, label, shown in (
                     ('Gold', 'Oro', "'(bool)yes'"),
                     ('Prestige', 'Prestigio', f'IsLandlessAdventurer({W}.GetCharacter)'),
                     ('Piety', 'Piedad', "'(bool)yes'"),
                     ('Influence', 'Influencia', f'IsAdministrativeRuler({W}.GetCharacter)'),
                     ('Herd', 'Rebaño', f'IsNomad({W}.GetCharacter)')))


CATEGORIES = (
    Category('header', "'Mansión'", (
        Scalar('name', f'{D}.GetName', detail=f'{D}.GetMapPinTooltip(GetPlayer.Self)'),
        Scalar('rename', "'Cambiar nombre. Intro: abrir'", f'And({EDIT}, {W}.HasRenameWindow)',
               "Localize('DOMICILE_WINDOW_CUSTOMIZE_NAME')", action=Act(f'{W}.OpenRenameWindow', reread=False)),
    ), available=SCENE),
    Category('tabs', "'Pestaña lateral'", (
        Scalar('overview_tab', "'Detalles del domicilio. Intro: abrir'",
               detail=join(["'Ver un resumen de los edificios de '", f'{W}.GetCharacter.GetShortUINameNoTooltip']), action=OPEN_OVERVIEW),
    ), available=f'And({SCENE}, Not({HIDDEN}))'),
    Category('controls', "'Controles superiores'", (
        Scalar('hide', "Select_CString(GetVariableSystem.Exists('hide_ui'), 'Mostrar interfaz', 'Ocultar interfaz')",
               detail="'Mostrar u ocultar los controles de la escena.'", action=Act("GetVariableSystem.Toggle('hide_ui')")),
        Scalar('location', "'Ir a la ubicación'", detail=f'{W}.GetGoToLocationTooltip',
               action=Act(f'{D}.GetLocation.PanCameraTo', said="'Cámara desplazada a la ubicación de la mansión.'")),
        Scalar('close', "'Cerrar la mansión'", detail="Localize('CLOSE_TOOLTIP')", action=Act(f'{W}.Close', reread=False)),
    ), available=SCENE),
    Category('scene', "'Edificios de la mansión'", (SLOTS, SCENE_SLOTS),
             available=f'And({SCENE}, Not({HIDDEN}))', empty="'No hay edificios visibles.'"),
    Category('overview', "'Detalles del domicilio'", (
        Scalar('overview_heading', join([f'{D}.GetName', "'. '", f'{D}.GetMainLevelText'])),
        Scalar('overview_close', "'Cerrar el resumen'", action=Act("GetVariableSystem.Clear('bookmark_overview')", reread=False,
               then=go('tabs', "'overview_tab'"))),
        *resources(),
        NestedRows('overview_buildings', f'{W}.GetOverviewBuildings',
            join([f'{B}.GetNameNoTooltip', "', nivel '", 'IntToString(DomicileOverviewBuildingItem.GetTier)']),
            'DomicileOverviewBuildingItem.GetInternalOverviewBuildings',
            join([f'{B}.GetNameNoTooltip', "', nivel '", 'IntToString(DomicileOverviewBuildingItem.GetTier)']),
            context='DomicileOverviewBuildingItem.GetBuilding', child_context='DomicileOverviewBuildingItem.GetBuilding',
            detail=f'{B}.GetModifierDesc', child_detail=f'{B}.GetModifierDesc', numbered=False),
    ), available=OVERVIEW),
    *detail_categories(),
    Category('move', "'Trasladar domicilio'", (
        Scalar('move_domicile', "'Trasladar domicilio. Intro: abrir planificación'",
               detail=f'{D}.GetType.GetMoveTooltip(Character.Self)',
               action=Act("OpenGameView('move_domicile_planner')", enabled=f'{D}.CanMove',
                          reason=f'{D}.GetMoveTooltip', reread=False, then=(f'{W}.Close',))),
    ), available=f'And({SCENE}, And({W}.CanMoveManually(), And({EDIT}, Not({HIDDEN}))))'),
)
MODE = get(PREFIX + 'mode')



class DomicileSheet(ScopedSheet):
    # Abrir y cerrar el resumen y volver del panel a la escena se hacen con go(), que ya fija y anuncia categoría y
    # cursor: el salto solo corrige la entrada en un panel (casilla vacía o edificio).
    jump_unless = f"Or(EqualTo_string({MODE}, 'scene'), EqualTo_string({MODE}, 'overview'))"

    def g(self, name: str) -> str:
        # go() fija la categoría sin tocar cat_label: la etiqueta se deriva siempre de la categoría vigente.
        if name == 'cat_label':
            return chain([(f"EqualTo_string({get(self.p + 'cat')}, '{c.key}')", c.label) for c in self.categories], "''")
        return super().g(name)

    def opening(self) -> tuple[str, str, str]:
        # La cabecera existe siempre; no anunciar una colección vacía al primer fotograma.
        return "'header'", "'name'", "'open'"

    def scope(self, category: Category) -> tuple[str, ...]:
        # La variable nativa precede siempre a cualquier consulta de la selección.
        if category.key in ('choices', 'building', 'internals', 'tree', 'effects_costs', 'actions'):
            return (PANEL, *conditions(category.available))
        return conditions(category.available)

    def segment_widgets(self, session: str) -> str:
        # MODE también se calcula en ámbitos separados; nunca con Select_CString(PANEL, CHOICES, ...).
        scene = self.writer('mode_scene', set_value(self.v('mode'),
                            f"Select_CString({OVERVIEW}, 'overview', 'scene')"))
        panel = self.writer('mode_panel', set_value(self.v('mode'),
                            f"Select_CString({CHOICES}, 'choices', 'building')"))
        nested_choices = self.writer('nested_choices', set_value(self.v('nested'),
            f"Select_CString(Or({W}.IsInspectLineTreeBuilding, {SLOT}.HasSelectedFreeInternalSlot), 'yes', '')"))
        nested_detail = self.writer('nested_detail', set_value(self.v('nested'),
            f"Select_CString({NESTED}, 'yes', '')"))
        panel += guarded(self.p + 'nested_guard', conditions(CHOICES), nested_choices, nested_detail)
        scene += self.writer('nested_off', set_value(self.v('nested'), "''"))
        mode = guarded(self.p + 'mode_guard', (PANEL,), panel, scene)
        return super().segment_widgets(session) + f'''widget = {{ size = {{ 1 1 }} alwaystransparent = yes
            visible = "[{self.live}]" {mode}
        }}'''

    def variables(self) -> tuple[str, ...]:
        return super().variables() + (self.v('scene_cursor'), self.v('mode'), self.v('nested'), *BD.variables)

    def extra_keys(self) -> str:
        result = ''
        # Se cede el cierre nativo mientras la hoja tiene foco. Una pulsación vuelve un nivel.
        for key in ('close_window', '_backspace'):
            plain = f'And({self.live}, {PLAIN})'
            panel_branches = (
                (self.has('nested', 'yes'), f'{W}.NavigateBack', go('building', "'selected'")),
                (f"Not({self.has('nested', 'yes')})", "GetVariableSystem.Clear('show_building_panel')",
                 go('scene', f"Select_CString(EqualTo_string({get(self.v('scene_cursor'))}, ''), 'empty:scene', {get(self.v('scene_cursor'))})")),
            )
            scene_branches = (
                (OVERVIEW, "GetVariableSystem.Clear('bookmark_overview')", go('tabs', "'overview_tab'")),
                (f'Not({OVERVIEW})', f'{W}.Close', ()),
            )
            for kind, guard, branches in (('panel', PANEL, panel_branches), ('scene', f'Not({PANEL})', scene_branches)):
                buttons = ''
                for index, (condition, action, after) in enumerate(branches):
                    click = '\n'.join(f'onclick = "[{a}]"' for a in (action, *after))
                    buttons += self.button(f'{self.p}back_{key}_{kind}_{index}', key,
                                           f'And({plain}, {condition})', [], click)
                result += guarded(f'{self.p}back_guard_{key}_{kind}', (guard,), buttons)
        # Las flechas horizontales recorren las zonas igual que Re/Av Pág; no cambian una compra.
        for key, direction in (('_left', 'previous'), ('_right', 'next')):
            result += self.button(f'{self.p}zone_{direction}', key, f'And({self.live}, {PLAIN})',
                                  self.move(self.page(direction), notice="'category'"), before=self.precompute('onclick'))
        return result


SHEET = DomicileSheet(
    **sheet_options(SPEC), root=W, root_widget='aac_domicile_sheet', identity=f'UIntToString({W}.GetCharacter.GetID)',
    categories=CATEGORIES, tabs=(), fixed_count=len(CATEGORIES), notices=NOTICES,
    jumps=((MODE, chain([(f"EqualTo_string({MODE}, 'choices')", "'choose_heading'"),
                         (f"EqualTo_string({MODE}, 'building')", "'selected'"),
                         (f"EqualTo_string({MODE}, 'overview')", "'overview_heading'")],
                        f"Select_CString(EqualTo_string({get(PREFIX + 'scene_cursor')}, ''), 'name', {get(PREFIX + 'scene_cursor')})"),
            f"Select_CString(EqualTo_string({MODE}, 'scene'), Select_CString(EqualTo_string({get(PREFIX + 'scene_cursor')}, ''), 'header', 'scene'), {MODE})"),),
    ceded=(f'[{W}.Close]', f'[PostCommand( {D}.BuildBuilding( {B}.Self, {W}.Self ) )]',
           f'[PostCommand( {D}.UpgradeBuilding( {B}.Self, {W}.Self ) )]'))
VARIABLES = SHEET.variables()
MARKERS = ('datacontext = "[DomicileWindow.GetDomicile]"', 'name = "domicile_window"',
           'datamodel = "[DomicileWindow.GetBuildingSlots]"', 'onclick = "[DomicileWindow.Close]"',
           'datamodel = "[DomicileLineTree.GetItems]"')


def adapt_window(source: str, session: str) -> str:
    return main_tab_sheet.adapt_dialog(source, SHEET, ROOT, MARKERS, session)


def build(game: Path, hud: str, session: str, bindings: dict[str, str]) -> tuple[str, dict[str, str]]:
    return main_tab_sheet.build(SHEET, SOURCE, adapt_window, game, hud, session, bindings)


def contract() -> dict[str, object]:
    return main_tab_sheet.contract(SPEC, SHEET, tab_source=None, shortcuts={
        'open': 'Intro sobre Residencia en Casa', 'items': 'Arriba/Abajo',
        'categories': 'Re Pág/Av Pág o Izquierda/Derecha', 'detail': 'Mayús+V',
        'activate': 'Intro: abrir o examinar', 'confirm': 'Ctrl+Intro: construir o mejorar',
        'close': 'Escape o Retroceso: volver un nivel; desde la escena, cerrar', 'shift_enter': 'Libre'})