"""Panel derecho de edificios: casillas internas, árbol, efectos, costes y acciones."""
from __future__ import annotations

from breakdown_parts import Breakdowns
from domicile_common import (B, CHOICES, D, DETAIL, EDIT, INTERNAL_EMPTY, NESTED, P, PANEL,
                             PREFIX, PREVIEW, S, SLOT, TREE, W, build_action, close_panel, command_action,
                             go, selected_label)
from sheet_engine import Act, Category, NestedRows, Rows, Scalar, Variant
from shortcut_diagnostics import join

RESOURCES = (('gold', 'Oro', 'Gold'), ('treasury', 'Tesoro', 'Treasury'),
             ('prestige', 'Prestigio', 'Prestige'), ('piety', 'Piedad', 'Piety'),
             ('influence', 'Influencia', 'Influence'), ('herd', 'Rebaño', 'Herd'),
             ('time', 'Duración', 'ConstructionTime'))
BD = Breakdowns(PREFIX + 'ex_', tuple(key for key, _, _ in RESOURCES))
COST_SOURCE = f'{W}.GetPreviewCostBreakdown'
NEXT_COST = f'{W}.GetNextUpgradeCostBreakdown'


def costs(mode: str) -> tuple:
    result = []
    # Vista previa y siguiente mejora son objetos diferentes. La barra de acciones usa el segundo.
    for source in (COST_SOURCE if mode == 'preview' else NEXT_COST,):
        for key, label, suffix in RESOURCES:
            shown = f'And({DETAIL}, And({EDIT}, {W}.IsSelectedUpgradeValid))' if mode == 'next' else (
                f'And({DETAIL}, And({EDIT}, Not({D}.HasBuildingOrHigherTier({PREVIEW}))))')
            if key != 'time':
                shown = f'And({shown}, {source}.Has{suffix}Cost)'
            value = f'{source}.GetConstructionTime' if key == 'time' else f'{source}.Get{suffix}Cost'
            result.append(Scalar(f'{mode}_{key}', join([f"'{label} ({'siguiente mejora' if mode == 'next' else 'vista previa'}): '",
                                                      'ValueBreakdown.GetValue', BD.hint(key)]),
                                 shown, detail=join(['ValueBreakdown.GetName', "': '", 'ValueBreakdown.GetValue', BD.hint(key)]),
                                 action=BD.act(key), context=value, lazy=True))
            result.append(BD.rows(key, value, shown) if mode == 'preview' else
                          # Claves distintas, aunque se comparte el estado de desplegado del recurso.
                          NestedRows(f'next_{key}_parts', f'{value}.GetSubValues',
                                     "Concatenate(ValueBreakdown.GetName, Concatenate(': ', ValueBreakdown.GetValue))",
                                     'ValueBreakdown.GetSubValues',
                                     "Concatenate(ValueBreakdown.GetName, Concatenate(': ', ValueBreakdown.GetValue))",
                                     available=f'And({shown}, {BD.open(key)})', numbered=False))
    return tuple(result)


INTERNAL = Rows('internal_slots', f'{SLOT}.GetInternalSlots', "''", available=DETAIL, context=SLOT, lazy=True,
    variants=(
        Variant(f'Or(Not(DomicileInternalGuiSlot.IsUnlocked), {S}.IsUnderConstruction)', "'Casilla interna bloqueada'",
                f'{S}.GetInternalSlotTooltip(DomicileInternalGuiSlot.Self)'),
        Variant(f'And(DomicileInternalGuiSlot.IsUnlocked, And(DomicileInternalGuiSlot.IsFree, And(Not({S}.IsUnderConstruction), Not({S}.IsInternalSlotUnderConstruction(DomicileInternalGuiSlot.GetSlotIndex)))))',
                "'Casilla interna vacía. Intro: seleccionar'", "Localize('DOMICILE_WINDOW_INTERNAL_SLOT_UNLOCKED_TT')",
                Act(f'{S}.SelectInternalSlot(DomicileInternalGuiSlot.GetSlotIndex)', enabled=EDIT,
                    reason="'Este domicilio solo permite consulta.'", reread=False,
                    then=go('choices', "'choose_heading'"))),
        Variant(f'And(Not({S}.IsUnderConstruction), And(DomicileInternalGuiSlot.IsUnlocked, And(DomicileInternalGuiSlot.IsFree, {S}.IsInternalSlotUnderConstruction(DomicileInternalGuiSlot.GetSlotIndex))))',
                "'Casilla interna en construcción. Intro: seleccionar'", f'{S}.GetInternalSlotTooltip(DomicileInternalGuiSlot.Self)',
                Act(f'{S}.SelectInternalSlot(DomicileInternalGuiSlot.GetSlotIndex)', reread=False,
                    then=go('building', "'selected'"))),
        Variant(f'And(Not({S}.IsUnderConstruction), And(DomicileInternalGuiSlot.IsUnlocked, Not(DomicileInternalGuiSlot.IsFree)))',
                join(['DomicileInternalGuiSlot.GetBuilding.GetNameAndLevel', "'. Intro: seleccionar'"]), f'{S}.GetInternalSlotTooltip(DomicileInternalGuiSlot.Self)',
                Act(f'{S}.SelectInternalSlot(DomicileInternalGuiSlot.GetSlotIndex)', reread=False,
                    then=go('building', "'selected'"))),
    ))

# Intro examina el nodo. No ejecuta su construcción ni deduce requisitos de su color.
NODES = Rows('tree_nodes', f'{TREE}.GetItems',
    join([f'{B}.GetNameAndLevel',
          "Select_CString(DomicileTreeNode.IsUnlocked, ', desbloqueado', Select_CString(DomicileTreeNode.IsUnAvailable, ', no disponible', ', disponible'))",
          "'. Intro: examinar'"]), 'DomicileTreeNode.GetNodeTooltip',
    context=('DomicileLineItem.GetItem', 'DomicileTreeNode.GetBuilding'), available=DETAIL,
    action=Act(f'{W}.ClearInternalBuildingSelected', reread=False,
               then=('DomicileTreeNode.OnClick', *go('building', "'selected'"))))

BUILD = build_action()
UPGRADE_TT = f'{B}.GetUpgradeTooltip(Character.Self)'
UPGRADE = command_action(f'{D}.UpgradeBuilding({B}.Self, {W}.Self)', UPGRADE_TT)
DEMOLISH = command_action(f'{D}.DemolishBuilding({B}.Self)', f'{B}.GetDemolishTooltip', popup=True,
                         before=(f'{W}.ClearInternalBuildingSelected', f'{W}.ResetLineTreeToSelectedSlot'))
CANCEL = command_action(f'{D}.CancelConstruction', f'{W}.GetCancelConstructionTooltip', popup=True,
                       before=("GetVariableSystem.Clear('show_building_panel')",))


def categories() -> tuple[Category, ...]:
    choices = NestedRows('potential', f'{W}.GetPotentialBuildings',
        join([f'{B}.GetNameNoTooltip', "'. Intro: vista previa'"]), None,
        context=f'{P}.GetBuilding', detail=f'{B}.GetModifierDesc', numbered=False,
        action=Act(f'{W}.InspectLineTreeBuilding({B}.Self)', reread=False,
                   then=go('building', "'selected'")))
    internals = NestedRows('potential_internal', f'{SLOT}.GetPotentialInternalUpgrades',
        join([f'{B}.GetNameNoTooltip', "'. Intro: vista previa'"]), None,
        context=f'{P}.GetBuilding', detail=f'{B}.GetModifierDesc', numbered=False,
        action=Act(f'{W}.InspectLineTreeBuilding({B}.Self)', reread=False,
                   then=go('building', "'selected'")))
    # La disponibilidad de los modelos mantiene separados los dos paneles nativos.
    choices.available = f'And({CHOICES}, Not({INTERNAL_EMPTY}))'
    internals.available = f'And({CHOICES}, {INTERNAL_EMPTY})'
    building = (
        Scalar('selected', selected_label(), DETAIL, f'{B}.GetModifierDesc', context=PREVIEW, lazy=True),
        Scalar('building_back', "'Volver'", f'And({PANEL}, {NESTED})',
               action=Act(f'{W}.NavigateBack', reread=False, then=go('building', "'selected'"))),
        Scalar('building_close', "'Cerrar el panel del edificio'", PANEL, action=close_panel()),
        Scalar('effects', join(["'Efectos: '", f'{B}.GetModifierDesc']), DETAIL,
               f'{B}.GetModifierDesc', context=PREVIEW, lazy=True),
        Scalar('construct', "'Construir. Ctrl+Intro'",
               f'And({W}.IsSelectedUpgradeValid, And(Not({SLOT}.IsUnderConstruction), And({DETAIL}, And({EDIT}, Or({W}.IsInspectLineTreeBuilding, {SLOT}.HasSelectedFreeInternalSlot)))))',
               f'{B}.GetBuildTooltip(Character.Self)', ctrl=(BUILD,), context=f'{W}.GetNextUpgrade', lazy=True),
        Scalar('upgrade', "'Mejorar. Ctrl+Intro'",
               f'And({W}.IsSelectedUpgradeValid, And(Not({SLOT}.IsUnderConstruction), And({DETAIL}, And({EDIT}, And(Not({W}.IsInspectLineTreeBuilding), Not({SLOT}.HasSelectedFreeInternalSlot))))))',
               UPGRADE_TT, ctrl=(UPGRADE,), context=f'{W}.GetNextUpgrade', lazy=True),
        Scalar('demolish', "'Demoler. Intro: abrir confirmación'",
               f'And(Not({SLOT}.IsUnderConstruction), And({DETAIL}, And({EDIT}, And(Not({W}.IsInspectLineTreeBuilding), And(Not({SLOT}.HasSelectedFreeInternalSlot), Not({W}.GetConstructedBuildingInSelectedSlot.IsMain))))))',
               f'{B}.GetDemolishTooltip', action=DEMOLISH, context=f'{W}.GetConstructedBuildingInSelectedSlot', lazy=True),
        Scalar('construction', join([f'{D}.GetConstructionStatusText', "'. Tiempo restante: '",
                                     f'{S}.GetConstructionDaysLeft']), f'And({PANEL}, {SLOT}.IsUnderConstruction)',
               context=SLOT, lazy=True),
        Scalar('cancel', "'Cancelar construcción. Intro: abrir confirmación'",
               f'And({PANEL}, And({EDIT}, {SLOT}.IsUnderConstruction))', f'{W}.GetCancelConstructionTooltip', action=CANCEL),
    )
    return (
        Category('choices', "'Elegir edificio'", (Scalar('choose_heading', "'Elegir un edificio que construir'"),
                 Scalar('choices_back', "'Volver a la mansión'", action=close_panel()), choices, internals), available=CHOICES),
        Category('building', "'Detalle del edificio'", building[:3], available=DETAIL),
        Category('internals', "'Casillas internas'", (INTERNAL,), available=DETAIL),
        Category('tree', "'Árbol de mejoras'", (NODES,), available=DETAIL),
        Category('effects_costs', "'Efectos y costes'", (*costs('preview'), building[3]), available=DETAIL),
        Category('actions', "'Acciones y construcción'", (*costs('next'), *building[4:]), available=DETAIL),
    )