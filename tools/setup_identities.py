"""Identidades de reglas y DLC: claves de versión, nunca etiquetas o índices."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from bookmark_inventory import IdentityExpression
from gui_source import Block, parse

RULE_SOURCES = (
    "game/common/game_rules/00_game_rules.txt",
    "game/common/game_rules/01_empire_faith_gate_rules.txt",
)


def rule_definitions(game: Path) -> tuple[tuple[str, Block], ...]:
    actual = {p.relative_to(game).as_posix() for p in (game / "game/common/game_rules").glob("*.txt")}
    if actual != set(RULE_SOURCES):
        raise ValueError(f"Archivos de reglas fuera del contrato: {sorted(actual ^ set(RULE_SOURCES))}")
    return tuple((source, block) for source in RULE_SOURCES
                 for block in parse((game / source).read_text(encoding="utf-8-sig")).children)


@dataclass(frozen=True)
class IdentityFamily:
    name: str
    window: str
    model: str
    subject: str
    candidates: tuple[tuple[str, str], ...]
    source: str

    def expression(self) -> IdentityExpression:
        # Cada comparación cuenta: dos coincidencias no eligen la primera.
        matches = [(key, f'ObjectsEqual({self.subject}, {getter})') for key, getter in self.candidates]
        count = "'(int32)0'"
        value = "'unknown'"
        for key, match in reversed(matches):
            count = f"Add_int32(Select_int32({match}, '(int32)1', '(int32)0'), {count})"
            value = f"Select_CString({match}, '{key}', {value})"
        known = f"EqualTo_int32({count}, '(int32)1')"
        status = f"Select_CString({known}, 'known', Select_CString(EqualTo_int32({count}, '(int32)0'), 'unknown', 'ambiguous'))"
        return IdentityExpression(f"Select_CString({known}, {value}, 'unknown')", status, known)

    def contract(self) -> dict[str, object]:
        return dict(window=self.window, label='Reglas de juego' if self.name == 'rules' else 'DLC',
            identities=[key for key, _ in self.candidates], contexts=[self.name],
            source=self.source, sources=list(RULE_SOURCES) if self.name == 'rules' else [self.source], model=self.model, instruction='Lectura; activación de esta colección pendiente.',
            identity_status='implemented-unvalidated', activation=False)


def load_families(game: Path) -> tuple[IdentityFamily, ...]:
    result = []
    for name, relative, window, model, subject in (
        ('rules', 'game/common/game_rules/00_game_rules.txt', 'rules',
         'JominiGameRules.GetVisibleSettings', 'GuiGameRule.GetRule.Self'),
        ('dlcs', 'game/dlc_metadata/00_dlc_metadata.txt', 'dlc',
         'DlcCollection.GetDlcs', 'DlcItem.GetDlc.Self'),
    ):
        candidates = []
        blocks = ([block for _, block in rule_definitions(game)] if name == 'rules' else
                  parse((game / relative).read_text(encoding='utf-8-sig')).children)
        for block in blocks:
            key = block.kind
            if not re.fullmatch('[A-Za-z0-9_]+', key):
                raise ValueError(f'Clave técnica no representable en {relative}: {key}')
            getter = (f"JominiGameRules.AccessNamedGameRule('{key}').GetRule.Self" if name == 'rules'
                      else f"GetDlc('{key}').Self")
            candidates.append((key, getter))
        if not candidates or len({key for key, _ in candidates}) != len(candidates):
            raise ValueError(f'Inventario vacío o duplicado: {relative}')
        result.append(IdentityFamily(name, window, model, subject, tuple(candidates), relative))
    return tuple(result)
