"""Run the pinned TLC and decode its -tool messages and action-labelled DOT."""

import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAR = ROOT / ".tools" / "tla2tools.jar"


def run_tlc(directory, module="Model"):
    pin = json.loads((ROOT / "toolchain.json").read_text(encoding="utf-8"))["tlc"]
    if not JAR.is_file() or hashlib.sha256(JAR.read_bytes()).hexdigest() != pin["sha256"]:
        raise ValueError("missing or incorrect TLC jar, run python3 scripts/setup.py")
    # TLC normally derives its state directory from a low-resolution timestamp.
    with tempfile.TemporaryDirectory(dir=directory) as meta:
        cmd = [
            "java",
            "-XX:+UseParallelGC",
            "-Xmx512m",
            "-cp",
            str(JAR),
            "tlc2.TLC",
            "-tool",
            "-workers",
            "1",
            "-fp",
            "0",
            "-metadir",
            str(Path(meta).resolve()),
            "-dump",
            "dot,actionlabels",
            "graph.dot",
            "-config",
            f"{module}.cfg",
            module,
        ]
        result = subprocess.run(
            cmd,
            cwd=directory,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=120,
        )
    log = result.stdout
    path = directory / "tlc.log"
    path.write_text(log, encoding="utf-8")
    if result.returncode not in (0, 12) or "@!@!@ENDMSG 2186 @!@!@" not in log:
        raise ValueError(f"TLC failed (exit {result.returncode}), see {path}")
    if result.returncode == 0 and "@!@!@STARTMSG 2193:0 @!@!@" not in log:
        raise ValueError(f"missing TLC success message, see {path}")
    return result.returncode, log


def read_dot(path):
    """Read TLC's raw DOT lines. A graph layout tool may merge parallel edges."""
    nodes, edges, initial = {}, set(), []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not re.match(r"-?\d", line):
            continue
        node = re.fullmatch(r'(-?\d+) \[label="(.*?)"(,style = filled)?\];?', line)
        edge = re.fullmatch(r'(-?\d+) -> (-?\d+) \[label="(\w+)",.*\];', line)
        if node:
            key, label, start = node.groups()
            nodes[key] = label
            if start:
                initial.append(key)
        elif edge:
            src, dst, label = edge.groups()
            edges.add((src, label, dst))
        else:
            raise ValueError(f"unexpected TLC DOT line: {line}")
    if len(initial) != 1 or any(a not in nodes or b not in nodes for a, _, b in edges):
        raise ValueError("incomplete TLC graph")
    return nodes, initial[0], edges


def state_id(text, table):
    match = re.fullmatch(r"sid = (\d+)", text)
    if not match or int(match[1]) >= len(table["states"]):
        raise ValueError(f"unexpected TLC state: {text!r}")
    return int(match[1])


def event_name(label, table):
    name = label.removeprefix("Act_")
    if name == label or name not in table["events"]:
        raise ValueError(f"unexpected TLC action: {label!r}")
    return name


def graph(path, table):
    nodes, initial, edges = read_dot(path)
    ids = {key: state_id(label, table) for key, label in nodes.items()}
    actual = {(ids[a], event_name(label, table), ids[b]) for a, label, b in edges}
    expected = {
        (i, event, dest)
        for i in ids.values()
        for event, dest in zip(table["events"], table["next"][i], strict=True)
        if dest is not None
    }
    if (
        len(ids) != len(set(ids.values()))
        or ids[initial] != table["init"]
        or actual != expected
        or not all(table["holds"][i] for i in ids.values())
    ):
        raise ValueError("TLC graph disagrees with the MoonBit table")
    return {"init": ids[initial], "states": sorted(ids.values()), "edges": sorted(actual)}


def counterexample(log, table):
    """Decode actual TLC records, including the special initial-state violation."""
    messages = re.findall(r"@!@!@STARTMSG (\d+):\d+ @!@!@\n(.*?)\n@!@!@ENDMSG \1 @!@!@", log, re.S)
    prop = "Inv_" + table["invariant"]
    trace = []

    def add(event, text):
        i = state_id(text, table)
        if not trace:
            expected = table["init"]
        else:
            expected = table["next"][trace[-1]["id"]][table["events"].index(event)]
        if i != expected:
            raise ValueError("TLC trace disagrees with the MoonBit transition table")
        trace.append(
            {"id": i, "event": event, "state": table["states"][i], "holds": table["holds"][i]}
        )

    violation = False
    for code, msg in messages:
        if code == "2107":
            first, _, state = msg.strip().partition("\n")
            violation = first == f"Invariant {prop} is violated by the initial state:"
            add(None, state)
        elif code == "2110":
            violation = msg.strip() == f"Invariant {prop} is violated."
        elif code == "2217":
            frame = re.fullmatch(r"(\d+): <(.+)>\n(sid = \d+)", msg.strip())
            if not frame or int(frame[1]) != len(trace) + 1:
                raise ValueError("malformed TLC trace frame")
            if not trace and frame[2] != "Initial predicate":
                raise ValueError("expected TLC initial predicate")
            event = event_name(frame[2].split()[0], table) if trace else None
            add(event, frame[3])
    if not violation or not trace or trace[-1]["holds"] or any(not r["holds"] for r in trace[:-1]):
        raise ValueError("missing or inconsistent TLC invariant violation")
    return {"invariant": table["invariant"], "trace": trace}
