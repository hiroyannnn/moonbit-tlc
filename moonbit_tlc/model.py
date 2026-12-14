"""The MoonBit boundary and a small, explicit TLA+ backend."""

import json
import re
import subprocess
from pathlib import Path


def canonical(data):
    # Python considers True == 1. A replay must preserve the JSON types too.
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False)


def save(path, data):
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )


def invoke(package, *args):
    package = Path(package).resolve(strict=True)
    run = subprocess.run(
        ["moon", "run", str(package), "--", *args], capture_output=True, text=True, timeout=120
    )
    if run.returncode:
        raise ValueError(f"moon run failed\n{run.stderr or run.stdout}")
    try:
        data = json.loads(run.stdout)
    except ValueError as error:
        raise ValueError("expected one JSON value on stdout from @tlc.run") from error
    if not isinstance(data, dict):
        raise ValueError("expected a MoonBit model response")
    if "error" in data:
        raise ValueError(data["error"])
    return data


def validate(table):
    states, events = table["states"], table["events"]
    if (
        not isinstance(states, list)
        or not states
        or len(set(map(canonical, states))) != len(states)
    ):
        raise ValueError("states must be a nonempty list of distinct JSON values")
    if not isinstance(events, list) or not events:
        raise ValueError("expected a nonempty event domain")
    for name in [*events, table["invariant"]]:
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
            raise ValueError(f"invalid event or invariant name: {name!r}")
    if len(set(events)) != len(events):
        raise ValueError("duplicate event")

    def valid_id(value):
        return type(value) is int and 0 <= value < len(states)

    if not valid_id(table["init"]):
        raise ValueError("initial state outside the domain")
    holds, rows = table["holds"], table["next"]
    if (
        not isinstance(holds, list)
        or len(holds) != len(states)
        or not all(type(v) is bool for v in holds)
    ):
        raise ValueError("expected one invariant result per state")
    if not isinstance(rows, list) or len(rows) != len(states):
        raise ValueError("expected one row per state")
    for row in rows:
        if not isinstance(row, list) or len(row) != len(events):
            raise ValueError("expected one cell per event")
        if any(cell is not None and not valid_id(cell) for cell in row):
            raise ValueError("transition outside the domain")


def generate(table, out):
    validate(table)
    # Prefixes keep MoonBit names distinct from TLA+ keywords and built-ins.
    actions = ["Act_" + event for event in table["events"]]
    prop = "Inv_" + table["invariant"]
    lines = [
        "---------------- MODULE Model ----------------",
        "VARIABLE sid",
        "",
        f"Init == sid = {table['init']}",
        "",
    ]
    for column, action in enumerate(actions):
        lines.append(f"{action} ==")
        branches = [
            rf"    \/ /\ sid = {i} /\ sid' = {row[column]}"
            for i, row in enumerate(table["next"])
            if row[column] is not None
        ]
        lines.extend(branches or ["    FALSE"])
        lines.append("")
    lines.append("Next ==")
    lines.extend(rf"    \/ {action}" for action in actions)
    safe = ", ".join(str(i) for i, ok in enumerate(table["holds"]) if ok)
    lines.extend(
        ["", rf"{prop} == sid \in {{{safe}}}", "=============================================="]
    )
    (out / "Model.tla").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "Model.cfg").write_text(
        f"INIT Init\nNEXT Next\nINVARIANT {prop}\nCHECK_DEADLOCK FALSE\n",
        encoding="utf-8",
    )
    save(out / "table.json", table)


def check_replay(package, trace):
    rows = trace["trace"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty trace")
    events = [row["event"] for row in rows[1:]]
    if not all(isinstance(e, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", e) for e in events):
        raise ValueError("invalid replay event")
    actual = invoke(package, "replay", *events)
    if canonical(actual) != canonical(trace):
        raise ValueError("MoonBit replay differs from the recorded TLC trace")
    if rows[-1]["holds"] is not False or any(r["holds"] is not True for r in rows[:-1]):
        raise ValueError("expected the first violation at the last step")
