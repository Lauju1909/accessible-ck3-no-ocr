"""Inventario tecnico para la sonda de colecciones de Nueva partida.

Las claves se extraen de los archivos de la version verificada. Los nombres
localizados nunca participan en la identidad.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import NewType

from gui_source import Block, parse


TechnicalKey = NewType("TechnicalKey", str)

KEY = re.compile(r"[A-Za-z0-9_-]+")


@dataclass(frozen=True)
class BookmarkCharacterDefinition:
    title: TechnicalKey
    visible_in_definition: bool


@dataclass(frozen=True)
class BookmarkDefinition:
    key: TechnicalKey
    group: TechnicalKey | None
    characters: tuple[BookmarkCharacterDefinition, ...]

    @property
    def visible_titles(self) -> tuple[TechnicalKey, ...]:
        return tuple(character.title for character in self.characters
                     if character.visible_in_definition)


@dataclass(frozen=True)
class BookmarkInventory:
    groups: tuple[TechnicalKey, ...]
    bookmarks: tuple[BookmarkDefinition, ...]

    @property
    def bookmark_keys(self) -> tuple[TechnicalKey, ...]:
        return tuple(bookmark.key for bookmark in self.bookmarks)

    @property
    def title_keys(self) -> tuple[TechnicalKey, ...]:
        return tuple(dict.fromkeys(
            title
            for bookmark in self.bookmarks
            for title in bookmark.visible_titles
        ))

    @property
    def visible_character_pairs(self) -> tuple[tuple[TechnicalKey, TechnicalKey], ...]:
        return tuple(
            (bookmark.key, title)
            for bookmark in self.bookmarks
            for title in bookmark.visible_titles
        )

    @property
    def maximum_grouped_bookmarks(self) -> int:
        counts = {
            group: sum(bookmark.group == group for bookmark in self.bookmarks)
            for group in self.groups
        }
        return max(counts.values(), default=0)

    @property
    def maximum_characters(self) -> int:
        return max((len(bookmark.characters) for bookmark in self.bookmarks), default=0)


@dataclass(frozen=True)
class IdentityExpression:
    value: str
    status: str
    known: str


def _technical_key(raw: str, *, context: str) -> TechnicalKey:
    if not KEY.fullmatch(raw):
        raise ValueError(f"Clave tecnica no admitida en {context}: {raw!r}")
    return TechnicalKey(raw)


def _top_level_blocks(path: Path) -> list[Block]:
    try:
        source = path.read_text(encoding="utf-8-sig")
    except OSError as err:
        raise ValueError(f"No se pudo leer {path}: {err}") from err
    return parse(source).children


def load_inventory(groups_path: Path, bookmarks_path: Path) -> BookmarkInventory:
    groups = tuple(
        _technical_key(block.kind, context=str(groups_path))
        for block in _top_level_blocks(groups_path)
        if block.kind.startswith("bm_group_")
    )
    if not groups or len(set(groups)) != len(groups):
        raise ValueError("Inventario de grupos vacio o con claves duplicadas.")

    bookmarks: list[BookmarkDefinition] = []
    for block in _top_level_blocks(bookmarks_path):
        if not block.kind.startswith("bm_"):
            continue
        key = _technical_key(block.kind, context=str(bookmarks_path))
        raw_group = block.get("group")
        group = _technical_key(raw_group, context=block.kind) if raw_group else None
        if group is not None and group not in groups:
            raise ValueError(f"Grupo desconocido {group!r} en {key!r}.")
        characters: list[BookmarkCharacterDefinition] = []
        for character in (child for child in block.children if child.kind == "character"):
            raw_title = character.get("title")
            if raw_title is None:
                raise ValueError(f"Personaje superior sin title en {key!r}.")
            display = character.get("display")
            if display not in (None, "yes", "no"):
                raise ValueError(f"display no reconocido en {key!r}: {display!r}")
            characters.append(BookmarkCharacterDefinition(
                _technical_key(raw_title, context=block.kind),
                display != "no",
            ))
        bookmarks.append(BookmarkDefinition(key, group, tuple(characters)))

    keys = tuple(bookmark.key for bookmark in bookmarks)
    if not bookmarks or len(set(keys)) != len(keys):
        raise ValueError("Inventario de escenarios vacio o con claves duplicadas.")
    for bookmark in bookmarks:
        visible = bookmark.visible_titles
        if len(set(visible)) != len(visible):
            raise ValueError(f"Titulos visibles ambiguos en {bookmark.key!r}.")
    return BookmarkInventory(groups, tuple(bookmarks))


def _sum(matches: tuple[str, ...]) -> str:
    if not matches:
        return "'(int32)0'"
    values = [f"Select_int32({match}, '(int32)1', '(int32)0')" for match in matches]
    result = values[-1]
    for value in reversed(values[:-1]):
        result = f"Add_int32({value}, {result})"
    return result


def _or(expressions: tuple[str, ...]) -> str:
    if not expressions:
        return "'(bool)no'"
    result = expressions[-1]
    for expression in reversed(expressions[:-1]):
        result = f"Or({expression}, {result})"
    return result


def resolve_identity(subject: str, getter: str,
                     keys: tuple[TechnicalKey, ...]) -> IdentityExpression:
    """Genera valor y estado; cero coincidencias es unknown y mas de una ambiguous."""
    if not keys:
        raise ValueError("No se puede resolver una identidad sin candidatos.")
    matches = tuple(f"ObjectsEqual({subject}, {getter}('{key}'))" for key in keys)
    count = _sum(matches)
    known = f"EqualTo_int32({count}, '(int32)1')"
    value = "'unknown'"
    for key, match in reversed(tuple(zip(keys, matches, strict=True))):
        value = f"Select_CString({match}, '{key}', {value})"
    status = (
        f"Select_CString(EqualTo_int32({count}, '(int32)0'), 'unknown', "
        f"Select_CString({known}, 'known', 'ambiguous'))"
    )
    return IdentityExpression(value, status, known)


def character_identity(inventory: BookmarkInventory) -> IdentityExpression:
    scenario = resolve_identity(
        "BookmarkCharacter.GetBookmark", "GetBookmark", inventory.bookmark_keys)
    branches: list[tuple[str, IdentityExpression]] = []
    for bookmark in inventory.bookmarks:
        if not bookmark.visible_titles:
            continue
        scenario_match = (
            "ObjectsEqual(BookmarkCharacter.GetBookmark, "
            f"GetBookmark('{bookmark.key}'))"
        )
        title = resolve_identity(
            # El volcado declara GetLandedTitleTemplate solo como Promote.
            # ObjectsEqual necesita una Function terminal; el tipo destino expone Self.
            "BookmarkCharacter.GetLandedTitleTemplate.Self",
            "GetLandedTitpleTemplate",
            bookmark.visible_titles,
        )
        branches.append((scenario_match, title))

    title_value = "'unknown'"
    title_status = "'unknown'"
    for scenario_match, title in reversed(branches):
        title_value = f"Select_CString({scenario_match}, {title.value}, {title_value})"
        title_status = f"Select_CString({scenario_match}, {title.status}, {title_status})"
    title_known = _or(tuple(
        f"And({scenario_match}, {title.known})"
        for scenario_match, title in branches
    ))
    known = (
        "And(BookmarkCharacter.ShouldDisplay, "
        f"And({scenario.known}, {title_known}))"
    )
    value = f"Concatenate({scenario.value}, Concatenate(':', {title_value}))"
    status = (
        "Select_CString(Not(BookmarkCharacter.ShouldDisplay), 'not_visible', "
        f"Select_CString({known}, 'known', "
        f"Select_CString(Not({scenario.known}), Concatenate('scenario_', {scenario.status}), "
        f"Concatenate('title_', {title_status}))))"
    )
    return IdentityExpression(value, status, known)
