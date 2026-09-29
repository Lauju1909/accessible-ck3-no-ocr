"""Valida la salida viva de la sonda de colecciones de Nueva partida."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys


MARKER = re.compile(r"AAC_COLLECTION1\|([^\r\n]*?)\|AAC_COLLECTION_END\|")
TRACE_MARKER = re.compile(r"AAC_COLLECTION_TRACE1\|([^\r\n]*?)\|AAC_COLLECTION_END\|")


@dataclass(frozen=True)
class ProbeRow:
    session: str
    generation: str
    collection: str
    identity: str
    identity_status: str
    activation: str
    index: int
    visible: bool
    selected: bool
    name: str


@dataclass(frozen=True)
class ProbeEvent:
    session: str
    generation: str
    name: str


def _fields(raw: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for field in raw.split("|"):
        if "=" not in field:
            raise ValueError(f"Campo sin clave en mensaje de fila: {field!r}")
        key, value = field.split("=", 1)
        if not key or key in values:
            raise ValueError(f"Campo vacio o duplicado: {key!r}")
        values[key] = value
    return values


def parse_messages(content: str) -> tuple[list[ProbeRow], list[ProbeEvent]]:
    rows: list[ProbeRow] = []
    events: list[ProbeEvent] = []
    for match in MARKER.finditer(content):
        fields = match.group(1).split("|", 3)
        if len(fields) != 4:
            raise ValueError(f"Cabecera AAC_COLLECTION1 incompleta: {match.group(1)!r}")
        session, generation, kind, remainder = fields
        if not generation or set(generation) != {"g"}:
            raise ValueError(f"Generacion no valida: {generation!r}")
        if kind == "event":
            events.append(ProbeEvent(session, generation, remainder))
            continue
        if kind != "row":
            raise ValueError(f"Tipo de mensaje no reconocido: {kind!r}")
        collection, separator, raw_values = remainder.partition("|")
        if not separator:
            raise ValueError("Fila sin campos.")
        values = _fields(raw_values)
        required = {
            "identity", "identity_status", "activation", "index",
            "visible", "selected", "name",
        }
        if values.keys() != required:
            raise ValueError(f"Campos de fila incompatibles: {sorted(values)}")
        if values["visible"] not in ("yes", "no") or values["selected"] not in ("yes", "no"):
            raise ValueError("Estado booleano no reconocido.")
        if values["activation"] not in ("enabled", "disabled"):
            raise ValueError("Estado de activacion no reconocido.")
        try:
            index = int(values["index"])
        except ValueError as err:
            raise ValueError(f"Indice no numerico: {values['index']!r}") from err
        if index < 0:
            raise ValueError(f"Indice negativo: {index}")
        rows.append(ProbeRow(
            session=session,
            generation=generation,
            collection=collection,
            identity=values["identity"],
            identity_status=values["identity_status"],
            activation=values["activation"],
            index=index,
            visible=values["visible"] == "yes",
            selected=values["selected"] == "yes",
            name=values["name"],
        ))
    return rows, events


def _check_probe(probe: dict[str, object]) -> dict[str, object]:
    session = probe["session"]
    profile = Path(str(probe["profile"]))
    debug_log = profile / "logs" / "debug.log"
    error_log = profile / "logs" / "error.log"
    content = debug_log.read_text(encoding="utf-8-sig", errors="replace")
    rows, events = parse_messages(content)
    traces = [match.group(1) for match in TRACE_MARKER.finditer(content)
              if match.group(1).startswith(f"{session}|")]

    failures: list[str] = []
    if not rows and not events:
        failures.append("La sonda no publico filas ni eventos; revisar la carga de GUI y la condicion de entrada.")
    if any(row.session != session for row in rows) or any(
            event.session != session for event in events):
        failures.append("Aparecieron mensajes de otra sesion.")
    for row in rows:
        if row.visible and row.identity_status != "known":
            failures.append(
                f"Identidad visible no resuelta: {row.collection}[{row.index}] "
                f"{row.identity_status}.")
        expected_activation = "enabled" if row.visible and row.identity_status == "known" else "disabled"
        if row.activation != expected_activation:
            failures.append(
                f"Activacion incoherente: {row.collection}[{row.index}] "
                f"{row.activation}, esperado {expected_activation}.")

    keys = [(row.generation, row.collection, row.index) for row in rows]
    if len(keys) != len(set(keys)):
        failures.append("Hay indices duplicados dentro de una generacion de coleccion.")

    generations = sorted({row.generation for row in rows}, key=len)
    if generations != ["g", "gg"]:
        failures.append(f"Generaciones observadas inesperadas: {generations!r}.")
    selected_by_generation: dict[str, list[str]] = {}
    characters_by_generation: dict[str, set[str]] = {}
    for generation in ("g", "gg"):
        selected_by_generation[generation] = [
            row.identity for row in rows
            if row.generation == generation and row.collection == "scenarios"
            and row.visible and row.selected
        ]
        characters_by_generation[generation] = {
            row.identity for row in rows
            if row.generation == generation and row.collection == "characters" and row.visible
        }
        if len(selected_by_generation[generation]) != 1:
            failures.append(
                f"La generacion {generation} no tiene exactamente un escenario seleccionado.")
        if not characters_by_generation[generation]:
            failures.append(f"La generacion {generation} no publico personajes visibles.")
    if all(len(selected_by_generation[generation]) == 1 for generation in ("g", "gg")):
        if selected_by_generation["g"] == selected_by_generation["gg"]:
            failures.append("El escenario seleccionado no cambio entre generaciones.")
    stale = characters_by_generation["g"] & characters_by_generation["gg"]
    if stale:
        failures.append(f"Identidades de personaje arrastradas a la nueva generacion: {sorted(stale)!r}.")

    event_names = [event.name for event in events]
    if event_names != ["collection_rebuilt_after_scenario_change"]:
        failures.append(f"Eventos finales inesperados: {event_names!r}.")
    console_errors = []
    gui_errors: list[str] = []
    if error_log.is_file():
        with error_log.open(encoding="utf-8-sig", errors="replace") as stream:
            for line in stream:
                if "console.cpp:1245" in line:
                    console_errors.append(line.rstrip())
                if ("pdx_data_factory.cpp" in line or "pdx_gui_factory.cpp" in line) and (
                        "BookmarkCharacter" in line or "aac_probe" in line
                        or "frontend_bookmarks.gui" in line):
                    # Las expresiones generadas pueden ocupar decenas de miles de caracteres.
                    diagnostic = line.rstrip()[:400]
                    if diagnostic not in gui_errors:
                        gui_errors.append(diagnostic)
        if console_errors:
            failures.append("El motor registro errores de evaluacion de consola.")
        if gui_errors:
            failures.append("El motor rechazo expresiones al cargar la GUI de Nueva partida; consultar gui_errors.")

    return {
        **probe,
        "passed": not failures,
        "scope": "Sonda interna viva; no acredita teclado fisico, voz ni inicio de campana.",
        "rows": [asdict(row) for row in rows],
        "events": [asdict(event) for event in events],
        "selected_scenarios": selected_by_generation,
        "visible_character_identities": {
            generation: sorted(identities)
            for generation, identities in characters_by_generation.items()
        },
        "failures": failures,
        "console_errors": console_errors,
        "gui_errors": gui_errors,
        "traces": traces,
    }


def check(pointer: Path) -> dict[str, object]:
    probe = json.loads(pointer.read_text(encoding="utf-8-sig"))
    return _check_probe(probe)


def check_installed(user_dir: Path) -> dict[str, object]:
    target = user_dir / "mod" / "alfreds-accessible-ck3"
    manifest_path = target / "aac-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    probe = manifest.get("collection_probe")
    if not isinstance(probe, dict) or probe.get("enabled") is not True:
        raise ValueError(
            f"El mod instalado ({manifest.get('version', 'version desconocida')}) "
            "no contiene la sonda de colecciones. Con CK3 cerrado, ejecuta "
            "dev_start_collection_probe.bat desde la carpeta del proyecto y entra "
            "en Nueva partida. Despues de cerrar CK3, ejecuta check_collection_probe.bat. "
            "dev_start.bat sin -CollectionProbe reinstala la variante normal."
        )
    return _check_probe({
        "session": manifest["session"],
        "version": manifest["version"],
        "profile": str(user_dir),
        "payload": str(target),
        "collection_probe": probe,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pointer", nargs="?", type=Path)
    parser.add_argument("--user-dir", type=Path)
    parser.add_argument("--report", type=Path)
    arguments = parser.parse_args()
    if (arguments.pointer is None) == (arguments.user_dir is None):
        parser.error("Indica un probe.json o --user-dir, pero no ambos.")
    try:
        result = (check(arguments.pointer) if arguments.pointer is not None
                  else check_installed(arguments.user_dir))
    except (OSError, ValueError) as err:
        print(f"No se pudo comprobar la sonda: {err}", file=sys.stderr)
        raise SystemExit(2)
    serialized = json.dumps(result, ensure_ascii=False, indent=2)
    if arguments.report:
        arguments.report.write_text(serialized + "\n", encoding="utf-8")
    print(serialized)
    raise SystemExit(0 if result["passed"] else 1)
