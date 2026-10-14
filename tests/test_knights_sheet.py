"""0.4.4: caballeros (knight_view, AACKN1): lista y permisos con Ctrl+Intro."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'companion'), str(ROOT / 'tests')]
from build_mod import GAME  # noqa: E402
import knights_sheet as kn  # noqa: E402
from sheet_engine import key_bindings  # noqa: E402
from sheet_harness import Obj  # noqa: E402
from test_main_tab_sheets import environment, harness  # noqa: E402

GUI = GAME / 'game/gui'
BINDINGS = key_bindings((GUI / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
LOC = {'KNIGHTS_VIEW_FORCE': 'Obligar', 'KNIGHTS_VIEW_ALLOW': 'Permitir', 'KNIGHTS_VIEW_FORBID': 'Prohibir',
       'KV_HEADER': 'Caballeros', 'CANNOT_FORBID_ACCLAIMED_KNIGHT': 'No puedes prohibirle a un caballero aclamado'}


def knight(name, ident, state='default', acclaimed=False, guest=False):
    return Obj(GetNameNoTooltip=name, GetUINameNoTooltip=name, GetID=ident, GetRelationToString=lambda other: 'Tu cortesano',
               GetSkill=lambda skill: 12, IsAcclaimedKnight=acclaimed, IsGuest=guest, IsKnightForced=state == 'forced',
               IsKnightDefault=state == 'default', IsKnightDisallowed=state == 'disallowed',
               IsPlayerInteractionValid=lambda key: True, GetPlayerInteractionName=lambda key: 'Reclutar',
               GetPlayerInteractionTooltip=lambda key: 'Emplear en la corte')


class KnightsTests(unittest.TestCase):
    CONTEXTS = {'MilitaryView.GetKnights': 'Character'}

    def setUp(self):
        self.log = []
        self.knights = [knight('Bjorn', 2), knight('Ulf', 3, 'forced', acclaimed=True)]
        log = self.log
        view = Obj(GetKnights=self.knights, GetCharacter=Obj(Custom=lambda key: 'Caballeros válidos'),
                   SetKnightForced=lambda c: log.append(('forced', c.GetNameNoTooltip)),
                   SetKnightDisallowed=lambda c: log.append(('disallowed', c.GetNameNoTooltip)),
                   SetKnightDefault=lambda c: log.append(('default', c.GetNameNoTooltip)))
        self.opened = []
        env = environment((), self.opened, MilitaryView=view, KnightsView=Obj(), GetKnightCount=lambda c: 2,
                          GetKnightLimit=lambda c: 6, GetDataModelSize=len)
        env['Localize'] = lambda key: LOC.get(key, key)
        env['SelectLocalization'] = lambda condition, yes, no: yes if condition else no
        self.h = harness(self, kn, self.CONTEXTS, **env)
        self.h.e.values['aac_kn_open'] = 'yes'

    def test_list_and_permissions(self):
        h = self.h
        h.claim()
        self.assertEqual(h.e.values['aac_campaign_focus'], 'knights')
        self.assertEqual(h.speak(), 'Caballeros válidos: 2. Caballeros: 2 de 6.')
        self.assertEqual(h.speak('_down'), 'Bjorn, Tu cortesano, proeza 12, Permitir marcado.')
        # Mayús+V: el tooltip del botón del permiso marcado.
        self.assertEqual(h.speak('_shift_v', IsShiftDown=True), 'KNIGHTS_VIEW_TITLE_BY_PROWESS_TT')
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log, [('forced', 'Bjorn')])
        self.assertEqual(h.announce(), 'Obligar: Bjorn.')
        self.assertEqual(h.speak('_down'), 'Ulf, Tu cortesano, proeza 12, caballero aclamado, Obligar marcado.')
        # Aclamado: no se le puede prohibir; de Obligar vuelve a Permitir.
        h.press('_ctrl_return', IsCtrlDown=True)
        self.assertEqual(self.log[-1], ('default', 'Ulf'))
        h.press('confirm')
        self.assertEqual(self.opened, [3])

    def test_audit(self):
        source = kn.SHEET.announce_native((GAME / kn.SOURCE).read_text(encoding='utf-8-sig'), GUI, BINDINGS)
        self.assertEqual(kn.SHEET.audit(source, GUI, BINDINGS), [])


if __name__ == '__main__':
    unittest.main()
