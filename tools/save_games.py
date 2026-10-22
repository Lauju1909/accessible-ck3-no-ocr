"""Lectura de una partida guardada (SaveGameItem) común a las hojas de guardar y cargar (0.6.2).

Los textos de SaveGameItem son CUTF8String: Concatenate y las comparaciones esperan CString y el juego
descarta la expresión sin registrar nada (sonda 0.3.2 de la rama retirada del menú de pausa, docs/sonda-menu-pausa-0.3.2.md),
de modo que pasan por GetString_CUTF8String. Las claves de localización de la ventana (LOAD_SAVE_ITEM_DATE…) son plantillas
con SaveGameItem y se montan aquí con sus funciones, como las de Ver guerra (docs/guerras-diplomacia-0.6.md).
"""
from __future__ import annotations

from shortcut_diagnostics import join

ITEM = 'SaveGameItem'


def cut(expression: str) -> str:
    return f'GetString_CUTF8String({expression})'


def optional(condition: str, text: str) -> str:
    return f"Select_CString({condition}, {text}, '')"


def flags(item: str = ITEM) -> str:
    """Marcas de la partida, cada una tras una coma: Ironman, nube, multijugador y lo que impide cargarla."""
    return join([
        optional(f'{item}.IsIronmanSave', "', Ironman'"),
        optional(f'{item}.IsCloudSave', "', en la nube'"),
        optional(f'{item}.IsMultiplayer', "', multijugador'"),
        optional(f'Not({item}.IsValid)', "', no válida'"),
        optional(f'{item}.HasMissingDLCs', "', faltan DLC'"),
        optional(f'{item}.HasMissingMods', "', faltan mods'"),
        optional(f'{item}.IsDifferentVersion', "', otra versión del juego'")])


def row(item: str = ITEM, selected: bool = False) -> str:
    """«Nombre del archivo, jugador, marcas»; con «selected», «, elegida»."""
    parts = [cut(f'{item}.GetName'), "', '", cut(f'{item}.GetPlayerName')]
    if selected:
        parts.append(optional(f'{item}.IsSelected', "', elegida'"))
    parts.append(flags(item))
    return join(parts)


def detail(item: str = ITEM) -> str:
    """Lo que enseña la ventana de cargar de la partida elegida: personaje, título, casa, fechas y versión."""
    return join([
        "'Jugador: '", cut(f'{item}.GetPlayerName'),
        optional(f'{item}.HasValidCharacterToShow', join(["'. Casa: '", cut(f'{item}.GetHouseName')])),
        "'. Título: '", cut(f'{item}.GetTitleName'),
        "'. Fecha: '", f'{item}.GetDate.GetString',
        "'. Última vez jugada: '", f'{item}.GetLastPlayed',
        "'. Versión: '", cut(f'{item}.GetVersionName'),
        optional(f'{item}.HasMissingDLCs', join(["'. '", f'{item}.GetMissingDLCInfo'])),
        optional(f'{item}.HasMissingMods', join(["'. '", f'{item}.GetMissingMods'])),
        optional(f'Not({item}.CanGetAchievements)', "'. Sin logros'"),
        "'.'"])
