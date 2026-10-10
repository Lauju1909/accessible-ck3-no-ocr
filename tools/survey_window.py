"""Ficha de reconocimiento de una ventana de CK3 para adaptarla con el motor de hojas.

Uso: python tools/survey_window.py window_military.gui [raíz] [--game RUTA]

Responde a la lista de comprobación de docs/evaluacion-reutilizacion-2026-10-10.md
sin repetir la investigación a mano: raíz y contextos (tipo o global según
data_types), cómo la abre el HUD (IsGameViewOpen), ciclo de vida, pestañas y su
fuente, receptores nativos de atajos con su tecla física (también los heredados
de tipos, como Intro en button_primary) y los que chocan con las teclas de las
hojas, modelos con su anidamiento y, por modelo, los textos, tooltips y acciones
de su fila siguiendo las plantillas, y claves de localización con contexto
(que no pueden pasar por Localize). Solo lee archivos del juego.
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from gui_source import Block, parse  # noqa: E402
from sheet_engine import gui_types, key_bindings, native_receivers  # noqa: E402

GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III')
DATA_TYPES = ROOT / 'runtime/probe/logs/data_types/data_types_uncategorized.txt'
# Teclas de cualquier hoja: Arriba/Abajo, Re/Av Pág, Alt+V, Mayús+V, Intro y Alt+C.
SHEET_KEYS = ('_up', '_down', 'zoom_out', 'zoom_in', '_alt_v', '_shift_v', 'confirm', 'confirm_2')
TABS = re.compile(r"SetActiveTab|SetTab\(|SetShow|GetVariableSystem\.(?:Set|Clear)\(\s*'[a-z_]+'")
LOCALIZATION = re.compile(r'^\s*([A-Za-z0-9_.]+):\d*\s*"(.*)"\s*$', re.MULTILINE)


def line_of(text: str, position: int) -> int:
    return text.count('\n', 0, position) + 1


def data_type_names() -> set[str]:
    if not DATA_TYPES.exists():
        return set()
    return {line.strip() for line in DATA_TYPES.read_text(encoding='utf-8', errors='replace').splitlines()
            if re.fullmatch(r'[A-Z]\w*', line.strip())}


def hud_views(gui: Path, bindings: dict[str, str]) -> list[tuple[str, str, str]]:
    """(atajo, tecla, vista) de los botones del HUD que abren vistas del juego."""
    tree = parse((gui / 'hud.gui').read_text(encoding='utf-8-sig'))
    result = []
    for block in tree.descendants():
        down, shortcut = block.get('down') or '', [p.value for p in block.properties if p.key == 'shortcut']
        view = re.search(r"IsGameViewOpen\(\s*'(\w+)'\s*\)", down)
        if view and shortcut and (shortcut[0], bindings.get(shortcut[0], '?'), view.group(1)) not in result:
            result.append((shortcut[0], bindings.get(shortcut[0], '?'), view.group(1)))
    return result


def row_content(block: Block, types: dict[str, tuple[str, str]], depth: int = 0) -> tuple[list[str], list[str], list[str]]:
    """Textos, tooltips y acciones de una fila, siguiendo plantillas (hasta tres niveles)."""
    texts, tips, actions = [], [], []

    def add(target: list[str], value: str) -> None:
        if value not in target:
            target.append(value)

    nodes = [block, *block.descendants()]
    for node in nodes:
        for prop in node.properties:
            if prop.key in ('text', 'raw_text'):
                add(texts, prop.value)
            elif prop.key == 'tooltip':
                add(tips, prop.value)
            elif prop.key == 'onclick':
                add(actions, prop.value)
        if node.kind in types and depth < 3:
            body = types[node.kind][1]
            try:
                inner = parse(body[:-1] if body.endswith('}') else body)
            except ValueError:
                continue
            for value_list, target in zip(row_content(inner, types, depth + 1), (texts, tips, actions)):
                for value in value_list:
                    add(target, value)
    return texts, tips, actions


def localization_with_context(game: Path, keys: set[str]) -> dict[str, str]:
    """Claves usadas como texto literal cuya localización española lleva expresiones."""
    found = {}
    for path in (game / 'game/localization/spanish').rglob('*.yml'):
        for key, value in LOCALIZATION.findall(path.read_text(encoding='utf-8-sig', errors='replace')):
            if key in keys and '[' in value:
                found[key] = value[:120]
    return found


def survey(game: Path, relative: str, root_name: str | None = None) -> str:
    gui = game / 'game/gui'
    source = (gui / relative).read_text(encoding='utf-8-sig')
    tree = parse(source)
    types = gui_types(gui)
    bindings = key_bindings((gui / 'shortcuts.shortcuts').read_text(encoding='utf-8-sig'))
    windows = [b for b in tree.children if b.kind == 'window']
    root = next((b for b in tree.descendants() if b.get('name') == root_name), None) if root_name else windows[0]
    if root is None:
        raise ValueError(f'Raíz no encontrada: {root_name}')
    out = [f'# {relative} ({line_of(source, len(source))} líneas)',
           f'Raíz: {root.get("name")} (línea {line_of(source, root.opening)}); otras ventanas del archivo: '
           f'{[b.get("name") for b in windows if b is not root]}']
    known = data_type_names()
    objects = Counter(re.findall(r'\b([A-Z][A-Za-z]+(?:Window|View|Handler|Data))\.', source))
    out.append('Contextos: ' + ', '.join(f'{name} ×{count} ({"tipo" if name in known else "¿global?"})'
                                        for name, count in objects.most_common(6)))
    out.append('Contextos de la raíz: ' + str([p.value for p in root.properties if p.key == 'datacontext']))
    out.append('Vistas que abre el HUD: ' + '; '.join(f'{v} con {s} ({k})' for s, k, v in hud_views(gui, bindings)))
    for state in (b for b in root.children if b.kind == 'state' and b.get('name') in ('_show', '_hide')):
        out.append(f'{state.get("name")}: ' + str([p.value for p in state.properties if p.key in ('on_start', 'on_finish')]))
    out.append('\n## Pestañas y su fuente')
    for block in tree.descendants():
        clicks = [p.value for p in block.properties if p.key == 'onclick']
        if any(TABS.search(c) for c in clicks) and block.get('down'):
            shortcut = [p.value for p in block.properties if p.key == 'shortcut']
            keys = [bindings[n] for s in shortcut for n in re.findall(r"'(\w+)'", s) or [s] if n in bindings]
            out.append(f'- línea {line_of(source, block.opening)}: down {block.get("down")}; atajo {shortcut} {keys}; {clicks}')
    out.append('\n## Receptores nativos de atajos (* = choca con las teclas de las hojas)')
    sheet_keys = {bindings[k] for k in SHEET_KEYS}
    for block, name in native_receivers(tree, types, source):
        if name not in bindings:
            continue    # palabra de una condición dentro de un atajo dinámico
        key = bindings[name]
        mark = '*' if key in sheet_keys else ' '
        clicks = [p.value for p in block.properties if p.key == 'onclick']
        inherited = '' if any(p.key == 'shortcut' for p in block.properties) else f' (heredado de {block.kind})'
        out.append(f'{mark} {name} = {key} en {block.get("name") or block.kind} línea {line_of(source, block.opening)}{inherited}: {clicks}')
    out.append('\n## Modelos (sangría = anidamiento) con lo que muestra cada fila')
    literal = set()
    for block in tree.descendants():
        model = block.get('datamodel')
        if not model:
            continue
        depth, ancestor = 0, block.parent
        while ancestor is not None:
            depth += ancestor.get('datamodel') is not None
            ancestor = ancestor.parent
        items = [c for c in block.children if c.kind == 'item']
        texts, tips, actions = ([], [], []) if not items else row_content(items[0], types)
        literal |= {t for t in texts if re.fullmatch(r'[A-Z][A-Z0-9_]+', t)}
        out.append(f'{"  " * depth}- línea {line_of(source, block.opening)}: {model}')
        for label, values in (('textos', texts), ('tooltips', tips), ('acciones', actions)):
            if values:
                out.append(f'{"  " * depth}    {label}: {values[:8]}')
    contexted = localization_with_context(game, literal | set(re.findall(r'text\s*=\s*"([A-Z][A-Z0-9_]+)"', source)))
    out.append('\n## Claves con contexto: no usar Localize; leer sus getters')
    out.extend(f'- {key}: {value}' for key, value in sorted(contexted.items()))
    return '\n'.join(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('relative', help='archivo dentro de game/gui, p. ej. window_military.gui')
    parser.add_argument('root', nargs='?', help='nombre de la raíz si el archivo tiene varias')
    parser.add_argument('--game', type=Path, default=GAME)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    print(survey(args.game, args.relative, args.root))
