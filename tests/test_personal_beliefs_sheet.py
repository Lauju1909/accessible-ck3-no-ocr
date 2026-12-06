"""0.7.2: creencias personales (personal_beliefs, AACPB1)."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import campaign_sheets  # noqa: E402
import personal_beliefs_sheet as pb  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import number  # noqa: E402
from test_faith_culture_sheets import Loose  # noqa: E402
from test_main_tab_sheets import environment, harness, with_toggle  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))


class PersonalBeliefsTests(unittest.TestCase):
    CONTEXTS = {'PersonalBeliefsWindow.GetPersonalTenets': 'TenetItem', 'PersonalBeliefsWindow.GetComplexBar.GetItems': 'ComplexBarItem',
                'PersonalBeliefsWindow.GetTenetGroupItems': 'TenetGroupItem', 'TenetGroupItem.GetTenets': 'TenetItem',
                'PersonalBeliefsWindow.GetDoctrines': 'DoctrineCategoryItem',
                'DoctrineCategoryItem.GetDoctrineGroupItems': 'DoctrineGroupItem',
                "GetNullCharacterDataModel('(int32)0')": 'Nobody', "GetNullCharacterDataModel('(int32)1')": 'Nobody',
                'TenetSortController.GetOrderByOptions': 'TenetSortOption'}
    DATACONTEXTS = {'TenetItem.GetTenet': 'TenetType', 'TenetItem.GetFaith': 'Faith', 'TenetItem.GetRite': 'Rite',
                    'Rite.GetHeadOfRite': 'Character', 'PersonalBeliefsWindow.GetCharacter.GetSpiritualFulfillmentLevel': 'SpiritualFulfillmentLevel',
                    pb.MARK: 'SpiritualFulfillmentLevel', 'PersonalBeliefsWindow.GetTenetSortController': 'TenetSortController',
                    'PersonalBeliefsWindow.GetTenetBeingSwapped': 'TenetType',
                    'DoctrineGroupItem.GetSelectedDoctrineItem.GetDoctrine': 'DoctrineType'}

    def setUp(self):
        self.log = []
        log = self.log
        self.state = state = {'tab': 'tab_tenets', 'adding': False, 'swapping': False, 'swapped': None, 'order': True}

        class Window(Loose):
            @property
            def StartAddPersonalTenet(self):
                log.append('add')

            @property
            def StopPickingTenet(self):
                log.append('stop')

            @property
            def IsAddingPersonalTenet(self):
                return state['adding']

            @property
            def IsSwappingPersonalTenet(self):
                return state['swapping']

            @property
            def GetTenetBeingSwapped(self):
                return state['swapped'] or Loose(IsValid=False)

        class Sorter(Loose):
            @property
            def RevertSortOrder(self):
                log.append('revert')

            @property
            def GetSortOrder(self):
                return state['order']

        def tenet(name, short, **values):
            return Loose(IsValid=True, GetBaseNameNoTooltip=name, GetNameNoTooltip=lambda rite: name,
                         GetPersonalTenetDescriptionShort=lambda who: short, GetPersonalTenetDescription=lambda who: 'Larga ' + name,
                         GetHistoricalGlossary=lambda rite: '', GetFaithEffectsDescription=lambda rite: 'Rito ' + name,
                         GetDescription=lambda rite: 'Sobre ' + name, **values)

        self.pastoral = tenet('Aislamiento pastoral', 'Diplomacia: -2')
        self.adaptability = tenet('Adaptabilidad', 'Experiencia diplomática: +20%')
        self.faith = Loose(GetNameNoTooltip='Calcedonia', GetAdjectiveNoTooltip='calcedonia',
                           GetReligion=Loose(GetAdjectiveNoTooltip='cristiana'), HasTenetStatus=lambda tenet, status: False,
                           GetTenetPopularityScore=lambda tenet: 62)
        self.rite = Loose(GetNameNoTooltip='Insularismo', IsMain=False, GetFaith=self.faith, GetDescription='El rito de Irlanda',
                          GetHeadOfRite=Loose(IsValid=False), HasDoctrine=lambda doctrine: True)
        self.faith.__dict__['GetMainRite'] = Loose(HasDoctrine=lambda doctrine: False)
        level = Loose(GetName='En gracia', GetSpiritualFulfillmentLevelEffects='Más piedad', GetThreshold=65, GetIndex=1)
        levels = {0: Loose(GetName='Condenado', GetSpiritualFulfillmentLevelEffects='Menos piedad', GetThreshold=-95), 1: level}

        class Character(Loose):
            @property
            def IsPersonalTenetChangeOnCooldown(self):
                return state.get('cooldown', False)

        self.character = Character(
            GetSpiritualFulfillmentLevel=level, GetPersonalTenetSlotsBreakdown='Base: 2', GetRite=self.rite,
            GetSpiritualFulfillmentLevelByIndex=lambda index: levels[number(index)],
            IsSpiritualFulfillmentLevelIndexActive=lambda index: number(index) == 1,
            CanPickAsPersonalTenet=lambda tenet: tenet is self.adaptability,
            GetCannotPickAsPersonalTenetReason=lambda tenet: '' if tenet is self.adaptability else 'No lo conoces',
            GetPersonalTenetChangeCooldownEnd=Loose(GetTimeToDate='3 años'))
        slot = Loose(IsEmpty=False, GetTenet=self.pastoral, GetFaith=self.faith, GetRite=self.rite, GetSpiritualFulfillmentCurrent='+25',
                     GetSpiritualFulfillmentOnLoss='-25', IsPersonalTenet=True)
        empty = Loose(IsEmpty=True, GetTenet=Loose(IsValid=False), GetFaith=self.faith, GetRite=self.rite)
        known = [Loose(GetTenet=self.adaptability, GetSpiritualFulfillmentCurrent='+62', IsPersonalTenet=False),
                 Loose(GetTenet=self.pastoral, GetSpiritualFulfillmentCurrent='+25', IsPersonalTenet=True)]
        self.groups = [Loose(GetGroupTitle='Dogmas conocidos', GetTenets=known, CanPick=True),
                       Loose(GetGroupTitle='Dogmas desconocidos', GetTenets=[], CanPick=False)]
        self.doctrine = Loose(GetNameNoTooltip=lambda faith: 'Monogamia', GetDescriptiveNameNoTooltip=lambda faith: 'Matrimonio monógamo',
                              GetHistoricalGlossary=lambda faith: '', GetEffectsDescription=lambda rite: 'Una esposa',
                              GetDescription=lambda faith: 'Solo una')
        self.player = Loose(GetRite=self.rite, GetFaith=self.faith, GetID=1, KnowsDoctrine=lambda doctrine: True,
                            MakeScope=Loose(Var=lambda key: Loose(GetValue=0)))
        for obj in (self.player, self.rite, self.faith, self.pastoral, self.adaptability, self.doctrine, self.character):
            obj.__dict__['Self'] = obj
        category = Loose(GetCategoryType=Loose(GetName='Matrimonio', IsVisible=True, HasTag=lambda tag: tag == 'main'),
                         GetDoctrineGroupItems=[Loose(GetGroupType=Loose(GetName=lambda faith: 'Matrimonio'),
                                                      GetSelectedDoctrineItem=Loose(GetDoctrine=self.doctrine))])
        self.window = Window(
            GetCharacter=self.character, GetPersonalTenets=[slot, empty], GetPersonalTenetsTitle='(1/2)', GetCurrentSpiritualFulfillment=100,
            GetComplexBar=Loose(GetItems=[Loose(GetIndex=0, IsVisible=True), Loose(GetIndex=1, IsVisible=True)]),
            GetTenetGroupItems=self.groups, GetDoctrines=[category],
            GetTenetSortController=Sorter(GetOrderByOptions=[Loose(GetName='Nombre'), Loose(GetName='Popularidad')],
                                          GetOrderBySelectedIndex=0),
            IsActiveTab=lambda tab: tab == state['tab'], SetActiveTab=lambda tab: state.__setitem__('tab', tab),
            RemovePersonalTenet=lambda tenet: log.append(('remove', tenet.GetBaseNameNoTooltip)),
            StartSwapPersonalTenet=lambda tenet: log.append(('swap', tenet.GetBaseNameNoTooltip)),
            SelectNewPersonalTenet=lambda tenet: log.append(('select', tenet.GetBaseNameNoTooltip)))
        tiers = dict(TenetPopularityIsVeryPopular=lambda t, f: False, TenetPopularityIsPopular=lambda t, f: True,
                     TenetPopularityIsNeutral=lambda t, f: False, TenetPopularityIsUnpopular=lambda t, f: False)
        self.h = harness(
            self, pb, self.CONTEXTS, self.DATACONTEXTS, **environment(
                (), [], PersonalBeliefsWindow=self.window, Rite=self.rite, Faith=self.faith, GetPlayer=self.player,
                ObjectsEqual=lambda a, b: a is b, StringIsEmpty=lambda v: v == '', CalcDivergenceScore=lambda rite: 0.37,
                IsUsingTenetPopularity=lambda faith: True, GetY_CVector2i=lambda v: v, LessThan_int32=lambda a, b: number(a) < number(b),
                NOP=None, **tiers))
        with_toggle(self.h)
        self.h.e.values['aac_pb_open'] = 'yes'

    def test_reads_the_rite_and_the_faith_in_the_order_of_the_window(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'personal_beliefs')
        self.assertEqual(h.speak(), 'Sigues el Insularismo.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Insularismo. Rito de fe calcedonia. Tu rito. Divergencia: 0,4. El rito de Irlanda. Cabeza del rito: nadie')
        self.assertEqual(h.speak('_down'), 'Parte de la fe calcedonia.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Calcedonia. Familia cristiana')

    def test_personal_tenets_with_their_buttons_and_the_empty_slot(self):
        h = self.h
        h.claim()
        h.speak()
        self.assertEqual(h.speak('zoom_in'), 'Tus dogmas personales. Casillas de dogmas personales (1/2).')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Base: 2')
        self.assertEqual(h.speak('_down'), 'Aislamiento pastoral. Realización espiritual +25. Popular. Diplomacia: -2.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Aislamiento pastoral. Dogma personal. Popularidad dogmática: Popular (62). Larga Aislamiento pastoral. '
                         'Efectos como dogma de rito: Rito Aislamiento pastoral. Sobre Aislamiento pastoral')
        self.assertEqual(h.speak('_down'), 'Rechazar dogma personal. Control Intro: rechazar.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True),
                         'Rechazar dogma personal. Cambio de realización espiritual: -25. Haz clic para rechazar Aislamiento pastoral')
        # Intro no rechaza: lo irreversible va con Ctrl+Intro (decisión del jugador).
        h.press('confirm')
        self.assertEqual(self.log, [])
        self.assertEqual(h.announce(), 'Control Intro para rechazar.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('remove', 'Aislamiento pastoral'), 'stop'])
        self.assertEqual(h.speak('_down'), 'Cambiar dogma personal. Intro: elegir otro.')
        h.press('confirm')
        self.assertEqual(self.log[-1], ('swap', 'Aislamiento pastoral'))
        self.assertEqual(h.speak('_down'), 'PERSONAL_BELIEFS_VIEW_TENETS_ADD_LABEL. Intro: ver dogmas.')
        self.state['tab'] = 'tab_doctrines'
        h.press('confirm')
        self.assertEqual(self.log[-1], 'add')
        self.assertEqual(self.state['tab'], 'tab_tenets')

    def test_removing_empties_the_slot_without_reading_its_null_tenet(self):
        """Tras rechazar, la casilla enfocada queda vacía: sus filas Rechazar y Cambiar no se crean (TenetType nulo)."""
        from sheet_harness import Obj
        slots = self.window.GetPersonalTenets
        title = ['(1/2)']
        self.window.__dict__['GetPersonalTenetsTitle'] = property(lambda w: title[0])
        self.window.__dict__.pop('GetPersonalTenetsTitle')
        type(self.window).GetPersonalTenetsTitle = property(lambda w: title[0])
        null = Obj(IsValid=False)

        def remove(tenet):
            self.log.append(('remove', tenet.GetBaseNameNoTooltip))
            slots[0] = Obj(IsEmpty=True, GetTenet=null, GetFaith=self.faith, GetRite=self.rite)
            title[0] = '(0/2)'
        self.window.__dict__['RemovePersonalTenet'] = remove
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        h.speak('_down')
        h.speak('_down')
        h.press('_ctrl_return', IsCtrlDown=True)
        h.settle()
        self.assertEqual(h.named('aac_pb_slots_unfolded'), [])
        self.assertEqual(h.speak(), 'Tus dogmas personales. Casillas de dogmas personales (0/2).')
        self.assertEqual(h.speak('_down'), 'PERSONAL_BELIEFS_VIEW_TENETS_ADD_LABEL. Intro: ver dogmas.')

    def test_cooldown_blocks_remove_and_swap_with_the_date(self):
        self.state['cooldown'] = True
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Rechazar dogma personal. No disponible.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [])
        self.assertEqual(h.announce(), 'Puedes cambiar tus dogmas personales de nuevo en 3 años.')

    def test_spiritual_fulfillment_and_the_marks_of_the_bar(self):
        h = self.h
        h.claim()
        h.speak()
        h.speak('zoom_in')
        self.assertEqual(h.speak('zoom_in'), 'Game_concept_spiritual_fulfillment. Realización espiritual: 100.')
        self.assertEqual(h.speak('_down'), 'Eres: En gracia.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'En gracia. Más piedad')
        self.assertEqual(h.speak('_down'), '-95, Condenado.')
        self.assertEqual(h.speak('_down'), '65, En gracia, activo, tu nivel.')

    def test_tenets_tab_groups_sort_and_tab_switch(self):
        h = self.h
        h.claim()
        h.speak()
        for _ in range(3):
            said = h.speak('zoom_in')
        self.assertEqual(said, 'PERSONAL_BELIEFS_VIEW_TAB_TENETS. Ir a la pestaña Doctrinas: Intro o Control 2.')
        self.assertEqual(h.speak('_down'), 'Ordenar por: Nombre.')
        self.assertEqual(h.speak('_down'), 'Orden: ascendente. Intro: cambiar.')
        h.press('confirm')
        self.assertEqual(self.log, ['revert'])
        self.assertEqual(h.speak('_down'), 'Dogmas conocidos (2).')
        self.assertEqual(h.speak('_down'), 'Adaptabilidad. Realización espiritual +62. Popular. Experiencia diplomática: +20%.')
        # Fuera del modo de selección ni Intro ni Ctrl+Intro eligen: dicen cómo empezar (run 18e48e80).
        h.press('confirm')
        self.assertTrue(h.announce().startswith('Para adoptar un dogma'))
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, ['revert'])
        self.assertTrue(h.announce().startswith('Para adoptar un dogma'))
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Dogmas desconocidos (0).')
        # Intro en la primera fila cambia a Doctrinas; la hoja sigue a la pestaña del juego.
        h.press('_ctrl_home', IsCtrlDown=True)
        h.press('confirm')
        self.assertEqual(self.state['tab'], 'tab_doctrines')
        h.settle()
        self.assertEqual(h.speak(), 'Pestaña PERSONAL_BELIEFS_VIEW_TAB_DOCTRINES. Ir a la pestaña Dogmas: Intro o Control 1.')
        self.assertEqual(h.speak('_down'), 'Doctrinas del Insularismo. Tu conocimiento religioso.')
        self.assertEqual(h.speak('_down'), 'Matrimonio.')
        self.assertEqual(h.speak('_down'), 'Matrimonio: Monogamia, doctrine_status_rite.')
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'Matrimonio monógamo. Una esposa. Solo una')

    def test_picking_mode_jumps_to_the_list_and_chooses_with_control_enter(self):
        h = self.h
        h.claim()
        h.speak()
        self.state['adding'] = True
        h.settle()
        self.assertEqual(h.speak(), 'PERSONAL_BELIEFS_VIEW_TAB_TENETS. Elige un dogma personal que adoptar.')
        self.assertEqual(h.speak('_down'), 'Dejar de seleccionar.')
        h.speak('_down')
        h.speak('_down')
        self.assertEqual(h.speak('_down'), 'Dogmas conocidos (2).')
        self.assertEqual(h.speak('_down'),
                         'Adaptabilidad. Realización espiritual +62. Popular. Experiencia diplomática: +20%. Control Intro: adoptar.')
        self.assertTrue(h.speak('_shift_v', IsShiftDown=True).endswith('Haz clic para adoptar'))
        h.press('confirm')
        self.assertEqual(self.log, [])
        self.assertEqual(h.announce(), 'Control Intro para adoptar.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('select', 'Adaptabilidad')])
        # Ya practicado: no se puede elegir y Ctrl+Intro dice por qué.
        self.assertEqual(h.speak('_down'), 'Aislamiento pastoral. Realización espiritual +25. Popular. Diplomacia: -2. No disponible.')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(h.announce(), 'No se puede elegir. Advertencia. Ya practicas este dogma central. No lo conoces.')
        # Al salir del modo de selección el cursor vuelve a las casillas.
        self.state['adding'] = False
        h.settle()
        self.assertEqual(h.speak(), 'Tus dogmas personales. Casillas de dogmas personales (1/2).')

    def test_swap_mode_names_the_tenet_and_stops(self):
        h = self.h
        h.claim()
        h.speak()
        self.state.update(swapping=True, swapped=self.pastoral)
        h.settle()
        self.assertEqual(h.speak(), 'PERSONAL_BELIEFS_VIEW_TAB_TENETS. Elige un dogma personal para sustituir el Aislamiento pastoral.')
        h.press('_down')
        h.press('confirm')
        self.assertEqual(self.log, ['stop'])
        self.assertEqual(h.announce(), 'Selección cancelada.')

    def test_adapts_the_real_window_and_announces_escape_while_swapping(self):
        source = (GAME / pb.SOURCE).read_text(encoding='utf-8-sig')
        adapted = pb.adapt_window(source, 'sesion')
        self.assertIn('aac_personal_beliefs_sheet', adapted)
        self.assertEqual(adapted.count("GetVariableSystem.Set('aac_pb_open'"), 2)
        self.assertEqual(pb.SHEET.audit(source, GUI, BINDINGS), [])
        output = pb.SHEET.announce_native(adapted, GUI, BINDINGS)
        self.assertEqual(output.count("'Selección cancelada'"), 1 + pb.SHEET.window_widgets('sesion').count("'Selección cancelada'"))
        with self.assertRaises(ValueError):
            pb.adapt_window(source.replace('[PersonalBeliefsWindow.Close]', '[NOP]'), 'sesion')

    def test_uses_only_gui_functions(self):
        """Cada función de datos figura en la GUI, la localización o los data_binding del juego (lección de 0.6.12)."""
        game = GAME / 'game'
        known = ''.join(p.read_text(encoding='utf-8-sig') for p in GUI.rglob('*.gui'))
        known += ''.join(p.read_text(encoding='utf-8-sig') for p in (game / 'localization/spanish').rglob('*.yml'))
        known += ''.join(p.read_text(encoding='utf-8-sig') for p in (game / 'data_binding').rglob('*.txt'))
        types = ('PersonalBeliefsWindow', 'TenetType', 'TenetItem', 'TenetGroupItem', 'TenetSortController', 'TenetSortOption',
                 'SpiritualFulfillmentLevel', 'ComplexBarItem', 'Faith', 'Rite', 'DoctrineType', 'DoctrineGroupItem',
                 'DoctrineCategoryItem', 'Character')
        pattern = r'\b((?:' + '|'.join(types) + r')\.\w+)'
        missing = {name for name in re.findall(pattern, pb.SHEET.window_widgets('x')) if name not in known}
        self.assertEqual(sorted(missing), [])
        for name in ('IsUsingTenetPopularity', 'TenetPopularityIsPopular', 'GetY_CVector2i'):
            self.assertIn(name, pb.SHEET.window_widgets('x'))

    def test_no_localize_with_data_functions(self):
        """Localize pierde el contexto: solo claves sin funciones de datos (lección de 0.6.22)."""
        loc = {}
        for path in (GAME / 'game/localization/spanish').rglob('*.yml'):
            for line in path.read_text(encoding='utf-8-sig').splitlines():
                match = re.match(r'\s*([\w.]+):\d*\s*"(.*)"', line)
                if match:
                    loc[match.group(1)] = match.group(2)
        # Los textos propios del mod (0.9.2, gui_text) son fijos por construcción (gui_text.check).
        keys = {k for k in re.findall(r"Localize\('(\w+)'\)", pb.SHEET.window_widgets('x')) if not k.startswith('AAC_')}
        self.assertTrue(keys)
        for key in keys:
            self.assertIn(key, loc)
            self.assertNotRegex(re.sub(r"\[(?:Concept\([^]]*\)|\w+)\|\w+\]", '', loc[key]), r'\[[A-Z]\w*\.', key)

    def test_registry_and_contract(self):
        spec = campaign_sheets.spec('personal_beliefs')
        self.assertEqual((spec.protocol, spec.prefix, spec.layer), ('AACPB1', 'aac_pb_', 'dialog'))
        self.assertTrue(spec.gui_mode)
        self.assertEqual(pb.contract()['categories'], {'beliefs': 'fixed', 'personal': 'fixed', 'fulfillment': 'fixed',
                                                      'tenets': 'tenets', 'doctrines': 'doctrines'})
        order = [s.focus for s in campaign_sheets.layer('dialog')]
        self.assertLess(order.index('personal_beliefs'), order.index('faith'))


if __name__ == '__main__':
    unittest.main()
