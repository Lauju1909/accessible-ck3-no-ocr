"""Mansión: navegación, contexto y callbacks contrastados con la GUI instalada."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
import domicile_sheet as dm
from domicile_common import W
from build_mod import GAME
from sheet_engine import key_bindings
from sheet_harness import Obj
from test_main_tab_sheets import environment, harness

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class Window(Obj):
    OPTIONAL = frozenset(('GetSelectedBuildingSlot', 'GetSelectedTreePreview', 'GetNextUpgrade',
                          'GetPotentialBuildings', 'GetDomicileLineTree', 'GetConstructedBuildingInSelectedSlot',
                          'GetPreviewCostBreakdown', 'GetNextUpgradeCostBreakdown', 'IsSelectedUpgradeValid'))

    def __getattribute__(self, name):
        if name in Window.OPTIONAL and not object.__getattribute__(self, '__dict__').get('selection_ready', False):
            raise AssertionError(f'Consulta de selección inexistente: {name}')
        data = object.__getattribute__(self, '__dict__')
        if name in ('GetSelectedTreePreview', 'GetNextUpgrade', 'GetPreviewCostBreakdown', 'GetNextUpgradeCostBreakdown'):
            slot = data.get('slot')
            if slot.IsFree and not slot.IsUnderConstruction and not data.get('IsInspectLineTreeBuilding', False):
                raise AssertionError(f'Consulta de vista previa inexistente: {name}')
        if name in ('GetNextUpgrade', 'GetNextUpgradeCostBreakdown') and not data.get('IsSelectedUpgradeValid', False):
            raise AssertionError(f'Consulta de mejora inexistente: {name}')
        return super().__getattribute__(name)

    @property
    def Close(self):
        self.log.append('close')

    @property
    def GetSelectedBuildingSlot(self):
        return self.slot

    @property
    def GetSelectedTreePreview(self):
        return self.preview

    @property
    def GetNextUpgrade(self):
        return self.next


class DomicileTests(unittest.TestCase):
    def setUp(self):
        self.log = []
        self.valid = True
        self.building = Obj(GetNameNoTooltip='Villa', GetNameAndLevel='Villa, nivel 1', GetModifierDesc='Efectos actuales',
                            IsInternal=False, IsMain=True, GetBuildTooltip=lambda character: 'Coste y requisitos de construir',
                            GetUpgradeTooltip=lambda character: 'Necesitas 100 de oro', GetDemolishTooltip='Demoler y reembolso')
        self.next = Obj(**{k: v for k, v in self.building.__dict__.items() if k != 'Self'})
        self.next.GetNameAndLevel = 'Residencia, nivel 2'
        self.breakdown = Obj(GetValue='100 de oro', GetName='Coste', GetSubValues=[], ShouldShowValue=True)
        self.cost = Obj(**{f'Has{key}Cost': False for key in ('Gold', 'Treasury', 'Prestige', 'Piety', 'Influence', 'Herd')},
                        GetConstructionTime=self.breakdown)
        self.cost.HasGoldCost = True
        self.cost.GetGoldCost = self.breakdown
        for key in ('Treasury', 'Prestige', 'Piety', 'Influence', 'Herd'):
            setattr(self.cost, f'Get{key}Cost', Obj(GetSubValues=[]))
        self.slot = Obj(GetName='Villa', GetLevelText='Nivel 1', IsUnderConstruction=False, IsFree=False, IsUnlocked=True,
                        GetSlotModifierDesc='Efectos actuales', HasBaseBuilding=True, HasSelectedFreeInternalSlot=False,
                        HasSelectedInternalSlotUnderConstruction=False, GetInternalSlots=[], GetPotentialInternalUpgrades=[],
                        GetInternalSlotTooltip=lambda slot: 'Casilla interna', GetConstructionDaysLeft='60 días',
                        IsInternalSlotUnderConstruction=lambda index: False,
                        SelectInternalSlot=lambda index: self.log.append(('internal', index)))
        character = Obj(GetID=7, GetShortUINameNoTooltip='Kiyohara', GetHouse=Obj())
        self.domicile = Obj(GetName='Kiyohara Mansión', GetMainLevelText='Mansión, nivel 1',
                            GetMapPinTooltip=lambda player: 'Situada en Heiankyō',
                            GetLocation=Obj(PanCameraTo=lambda: self.log.append('camera')),
                            GetGoldResource=2, GetGoldResourceTooltip='Oro: desglose', GetPietyResource=0,
                            GetPietyResourceTooltip='Piedad: desglose', GetPrestigeResource=0,
                            GetPrestigeResourceTooltip='', GetInfluenceResource=0, GetInfluenceResourceTooltip='',
                            GetHerdResource=0, GetHerdResourceTooltip='', HasBuildingOrHigherTier=lambda b: b is self.building,
                            BuildBuilding=lambda b, window: ('build', b), UpgradeBuilding=lambda b, window: ('upgrade', b),
                            DemolishBuilding=lambda b: ('demolish', b), CancelConstruction=('cancel',),
                            GetConstructionStatusText='Construyendo', GetType=Obj(GetMoveTooltip=lambda c: 'Traslado'),
                            CanMove=False, GetMoveTooltip='En enfriamiento', GetMainBuilding=self.building)
        self.window = Window(log=self.log, GetCharacter=character, GetDomicile=self.domicile, IsEditMode=False, HasRenameWindow=False,
                             CanMoveManually=lambda: True, IsInspectLineTreeBuilding=False,
                             slot=self.slot, preview=self.building, next=self.next,
                             GetBuildingSlots=[self.slot], GetPotentialBuildings=[], GetDomicileLineTree=Obj(GetItems=[]),
                             GetOverviewBuildings=[], GetConstructedBuildingInSelectedSlot=self.building,
                             IsSelectedUpgradeValid=True, GetPreviewCostBreakdown=self.cost,
                             GetNextUpgradeCostBreakdown=self.cost, GetGoToLocationTooltip='Ir a Heiankyō',
                             GetCancelConstructionTooltip='Cancelar la obra',
                             Close=lambda: self.log.append('close'), NavigateBack=lambda: self.log.append('back'),
                             SelectBuildingSlot=lambda slot: (setattr(self.window, 'selection_ready', True), self.log.append(('slot', slot))),
                             PlayBuildingSfx=lambda slot: None, ClearNewBuildingEffectFor=lambda slot: None,
                             ClearConstructionStartedNotification=lambda: None,
                             ClearInternalBuildingSelected=lambda: None, ResetLineTreeToSelectedSlot=lambda: None,
                             SetShowConstructionStartedNotification=lambda index: None, GetSelectedSlotIndex=0,
                             PlayConstructionSfx=lambda b: None)
        contexts = {f'{W}.GetBuildingSlots': 'DomicileBuildingSlot', f'{W}.GetPotentialBuildings': 'PotentialBuildingItem',
                    f'{W}.GetDomicileLineTree.GetItems': 'DomicileLineItem',
                    f'{W}.GetSelectedBuildingSlot.GetInternalSlots': 'DomicileInternalGuiSlot',
                    f'{W}.GetSelectedBuildingSlot.GetPotentialInternalUpgrades': 'PotentialBuildingItem',
                    f'{W}.GetOverviewBuildings': 'DomicileOverviewBuildingItem'}
        datacontexts = {'DomicileLineItem.GetItem': 'DomicileTreeNode',
                        'DomicileTreeNode.GetBuilding': 'DomicileBuilding',
                        'PotentialBuildingItem.GetBuilding': 'DomicileBuilding',f'{W}.GetSelectedTreePreview': 'DomicileBuilding', f'{W}.GetNextUpgrade': 'DomicileBuilding',
                        f'{W}.GetConstructedBuildingInSelectedSlot': 'DomicileBuilding',
                        f'{W}.GetSelectedBuildingSlot': 'DomicileBuildingSlot'}
        for mode in ('GetPreviewCostBreakdown', 'GetNextUpgradeCostBreakdown'):
            for suffix in ('GoldCost', 'TreasuryCost', 'PrestigeCost', 'PietyCost', 'InfluenceCost', 'HerdCost', 'ConstructionTime'):
                datacontexts[f'{W}.{mode}.Get{suffix}'] = 'ValueBreakdown'
        contexts['ValueBreakdown.GetSubValues'] = 'ValueBreakdown'
        for mode in ('GetPreviewCostBreakdown', 'GetNextUpgradeCostBreakdown'):
            for suffix in ('GoldCost', 'TreasuryCost', 'PrestigeCost', 'PietyCost', 'InfluenceCost', 'HerdCost', 'ConstructionTime'):
                contexts[f'{W}.{mode}.Get{suffix}.GetSubValues'] = 'ValueBreakdown'
        self.h = harness(self, dm, contexts, datacontexts,
            DomicileWindow=self.window, Domicile=self.domicile, Character=character,
            **environment((), [], IsLandlessAdventurer=lambda c: False, IsAdministrativeRuler=lambda c: False,
                          IsNomad=lambda c: False, IsValidCommand=lambda cmd: self.valid,
                          GetCommandDesc=lambda cmd: 'Sin oro',
                          PostCommand=lambda cmd: self.log.append(cmd), CreateCommandPopup=lambda cmd: self.log.append(('popup', cmd))))
        # El motor común del simulador no conoce estos nuevos lectores por ámbitos.
        # Se pulsan exclusivamente los widgets creados y visibles, como los demás lectores.
        settle = self.h.settle
        def scoped_settle():
            for _ in range(2):
                for block, context in self.h.live():
                    if (block.get('name') or '').startswith('aac_dm_scope_'):
                        self.h.step(block, context)
                settle()
        self.h.settle = scoped_settle
        self.h.e.values['aac_dm_open'] = 'yes' 
        self.h.e.environment['GetVariableSystem'].Toggle = lambda key: (self.h.e.values.pop(key, None) if self.h.e.values.get(key) else self.h.e.values.update({key: 'yes'}))

    def select(self, category, cursor):
        self.h.e.values.update(aac_dm_cat=category, aac_dm_cursor=cursor, aac_dm_sig='', aac_dm_detail='')
        self.h.settle()

    def test_header_tabs_controls_and_scene_follow_the_window(self):
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Kiyohara Mansión.')
        self.assertIn('Detalles del domicilio', h.speak('zoom_in'))
        self.assertIn('Ocultar interfaz', h.speak('zoom_in'))
        self.assertIn('Ir a la ubicación', h.speak('_down'))
        self.assertIn('Cerrar la mansión', h.speak('_down'))
        self.assertIn('Villa', h.speak('zoom_in'))

    def test_scene_intro_opens_native_slot_and_shift_v_reads_effects(self):
        h = self.h
        h.claim()
        for _ in range(3):
            h.speak('zoom_in')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Efectos actuales')
        h.press('confirm')
        self.assertIn(('slot', self.slot), self.log)
        self.assertIn('Examinando: Villa', h.speak())
        self.assertTrue(h.e.values.get('show_building_panel'))

    def test_backspace_from_building_returns_to_same_scene_row_without_closing(self):
        h = self.h
        h.claim()
        for _ in range(3):
            h.speak('zoom_in')
        cursor = h.e.values['aac_dm_cursor']
        h.press('confirm')
        h.press('_backspace')
        self.assertEqual(h.e.values['aac_dm_cursor'], cursor)
        self.assertNotIn('close', self.log)
        self.assertFalse(h.e.values.get('show_building_panel'))

    def test_escape_closes_only_the_overview_then_the_window(self):
        h = self.h
        h.claim()
        h.speak('zoom_in')
        h.press('confirm')
        self.assertIn('Mansión, nivel 1', h.speak())
        h.press('close_window')
        self.assertNotIn('close', self.log)
        h.press('close_window')
        self.assertEqual(self.log.count('close'), 1)

    def test_category_label_follows_the_category_when_opening_and_closing_the_overview(self):
        h = self.h
        h.claim()
        h.speak('zoom_in')
        h.press('confirm')
        self.assertTrue(h.speak().startswith('Detalles del domicilio.'))
        h.press('close_window')
        said = h.speak()
        self.assertTrue(said.startswith('Pestaña lateral. Detalles del domicilio. Intro: abrir'), said)

    def test_jump_does_not_repeat_what_go_already_announced(self):
        # Volver del panel a la escena y abrir o cerrar el resumen ya anuncian con go(); el salto no los repite.
        statements = dm.SHEET.jump_statements()
        self.assertIn("Not(Or(EqualTo_string(GetVariableSystem.Get('aac_dm_mode'), 'scene'), "
                      "EqualTo_string(GetVariableSystem.Get('aac_dm_mode'), 'overview')))", statements)

    def test_upgrade_uses_next_upgrade_and_revalidates_native_command(self):
        h = self.h
        self.window.IsEditMode = True
        h.claim()
        self.window.selection_ready = True
        h.e.values['show_building_panel'] = 'true'
        h.settle()
        self.select('actions', 'upgrade')
        self.assertIn('Mejorar. Ctrl+Intro', h.speak())
        self.valid = False
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertNotIn(('upgrade', self.next), self.log)
        self.valid = True
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertIn(('upgrade', self.next), self.log)

    def test_empty_slot_does_not_read_a_nonexistent_building(self):
        self.window.IsEditMode = True
        self.slot.IsFree = True
        del self.slot.GetName
        del self.slot.GetLevelText
        del self.slot.GetSlotModifierDesc
        h = self.h
        h.claim()
        for _ in range(3):
            said = h.speak('zoom_in')
        self.assertIn('Casilla vacía', said)
        h.press('confirm')
        self.assertEqual(h.e.values['aac_dm_cat'], 'choices')
        self.assertIn('Elegir un edificio', h.speak())

    def test_locked_internal_slot_is_read_with_its_reason(self):
        self.window.IsEditMode = True
        self.slot.GetInternalSlots = [Obj(IsUnlocked=False, IsFree=True, GetSlotIndex=0)]
        h = self.h
        h.claim()
        self.window.selection_ready = True
        h.e.values['show_building_panel'] = 'true'
        h.settle()
        self.select('internals', 'internal_slots/0')
        self.assertIn('Casilla interna bloqueada', h.speak())
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Casilla interna')

    def test_cancel_uses_native_confirmation_and_never_posts_directly(self):
        self.window.IsEditMode = True
        self.slot.IsUnderConstruction = True
        h = self.h
        h.claim()
        self.window.selection_ready = True
        h.e.values['show_building_panel'] = 'true'
        h.settle()
        self.select('actions', 'cancel')
        h.press('confirm')
        self.assertIn(('popup', ('cancel',)), self.log)
        self.assertNotIn(('cancel',), self.log)

    def test_cost_breakdown_preserves_its_parts_and_optional_costs_are_not_read(self):
        self.window.IsEditMode = True
        self.breakdown.GetSubValues = [Obj(GetName='Base', GetValue='100', GetSubValues=[], ShouldShowValue=True)]
        h = self.h
        h.claim()
        self.window.selection_ready = True
        h.e.values['show_building_panel'] = 'true'
        h.settle()
        self.select('actions', 'next_gold')
        self.assertIn('100 de oro', h.speak())
        h.press('confirm')
        self.assertIn('Base: 100', h.speak('_down'))

    def test_open_and_navigate_without_any_selected_object(self):
        # Todos los getters opcionales lanzan, aunque los datos de prueba existan detrás.
        h = self.h
        h.claim()
        self.assertEqual(h.speak(), 'Kiyohara Mansión.')
        for key in ('_down', '_up', '_right', '_left', 'zoom_in', 'zoom_out'):
            h.speak(key)
        h.speak('_shift_v', IsShiftDown=True)
        h.press('_backspace')
        self.assertFalse(self.window.__dict__.get('selection_ready', False))
        self.assertEqual(self.log.count('close'), 1)

    def test_closing_panel_stops_every_selection_query(self):
        h = self.h
        h.claim()
        for _ in range(3):
            h.speak('zoom_in')
        h.press('confirm')
        h.press('_backspace')
        self.window.selection_ready = False
        h.settle()
        h.speak('_up')
        h.speak('_right')
        h.speak('_left')
        self.assertFalse(h.e.values.get('show_building_panel'))

    def test_navigation_expressions_only_use_cached_metadata(self):
        expressions = dm.SHEET.precompute() + dm.SHEET.root_moves('up') + dm.SHEET.root_moves('down')
        for field in Window.OPTIONAL:
            self.assertNotIn(f'DomicileWindow.{field}', expressions)

    def test_no_next_upgrade_is_never_evaluated(self):
        h = self.h
        self.window.IsEditMode = True
        self.window.IsSelectedUpgradeValid = False
        h.claim()
        self.window.selection_ready = True
        h.e.values['show_building_panel'] = 'true'
        h.settle()
        for _ in range(8):
            h.speak('zoom_in')
        self.assertFalse(h.e.values.get('aac_dm_present_upgrade'))

    def test_audit_registration_and_exact_native_callbacks(self):
        source = (GAME / dm.SOURCE).read_text(encoding='utf-8-sig')
        self.assertEqual(dm.SHEET.audit(source, GUI, BINDINGS), [])
        generated = dm.SHEET.announce_native(dm.adapt_window(source, 'test'), GUI, BINDINGS)
        self.assertEqual(dm.SHEET.audit(generated, GUI, BINDINGS), [])
        self.assertNotIn('_shift_return', dm.SHEET.own_shortcuts())
        self.assertIn('_shift_v', dm.SHEET.own_shortcuts())
        self.assertIn('_backspace', dm.SHEET.own_shortcuts())
        self.assertIn('close_window', dm.SHEET.own_shortcuts())
        for native in ('DomicileWindow.SelectBuildingSlot', 'DomicileTreeNode.OnClick', 'Domicile.CancelConstruction'):
            self.assertIn(native, source)
            self.assertIn(native, generated)

    def test_no_cycle_with_selection_queries_starts_on_creation(self):
        # Un widget oculto ejecuta su ciclo al crearse: el arranque de los ciclos de la hoja depende de un predicado de variables.
        import re
        generated = dm.adapt_window((GAME / dm.SOURCE).read_text(encoding='utf-8-sig'), 'test')
        risky = ('GetSelectedBuildingSlot', 'GetDomicileLineTree', 'GetSelectedTreePreview', 'HasSelectedFreeInternalSlot')
        checked = 0
        for match in re.finditer(r'state = \{ name = (aac_dm_\w+?)_wait ([^\n]*)', generated):
            step = generated.index(f'name = {match.group(1)}_step ')
            body = generated[step:].split('\n', 3)[0]
            if any(name in body for name in risky):
                checked += 1
                self.assertNotIn('trigger_on_create', match.group(2), match.group(1))
        self.assertGreater(checked, 0)


if __name__ == '__main__':
    unittest.main()