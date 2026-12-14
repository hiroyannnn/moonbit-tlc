"""End-to-end checks through the same CLI used in the README."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from moonbit_tlc.tlc import ROOT, read_dot, run_tlc

GOOD = "examples/booking/correct"
BAD = "examples/booking/broken"
EMPTY, A, B, BOTH = (False, False), (True, False), (False, True), (True, True)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def boolean_pair(state):
    if set(state) != {"a", "b"} or not all(type(v) is bool for v in state.values()):
        raise ValueError(f"unexpected booking state {state!r}")
    return state["a"], state["b"]


def hand_written_graph(directory):
    # No generated state ids, truth tables or event mappings enter this run.
    directory.mkdir()
    for filename in ("Booking.cfg", "Booking.tla"):
        shutil.copyfile(ROOT / "reference" / filename, directory / filename)
    code, _ = run_tlc(directory, "Booking")
    if code:
        raise AssertionError("hand-written TLA+ reference did not pass")
    nodes, initial, edges = read_dot(directory / "graph.dot")
    pairs = {}
    for key, label in nodes.items():
        # TLC escapes both the backslash of /\ and the line break in DOT.
        values = {}
        for line in json.loads(f'"{label}"').splitlines():
            field = re.fullmatch(r"/\\ ([ab]) = (TRUE|FALSE)", line)
            if not field:
                raise ValueError(f"unexpected hand-written state {label!r}")
            values[field[1]] = field[2] == "TRUE"
        pairs[key] = boolean_pair(values)
    return (
        pairs[initial],
        set(pairs.values()),
        {(pairs[src], action, pairs[dst]) for src, action, dst in edges},
    )


class CLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "out"

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-m", "moonbit_tlc", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=180,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def test_correct_graph_equals_independent_tla(self):
        self.cli("check", GOOD, "-o", self.out)
        table = load(self.out / "table.json")
        graph = load(self.out / "graph.json")
        self.assertEqual(table["holds"], [True, True, True, False])
        self.assertEqual(len(table["next"]), 4)
        self.assertTrue(all(len(row) == 4 for row in table["next"]))
        # Rows from the unreachable double-booked state still exist.
        self.assertEqual(table["next"][3], [None, None, 2, 1])
        states = [boolean_pair(s) for s in table["states"]]
        reached = {states[i] for i in graph["states"]}
        edges = {(states[a], label, states[b]) for a, label, b in graph["edges"]}
        generated = (states[graph["init"]], reached, edges)
        oracle = hand_written_graph(self.out.parent / "reference")
        self.assertEqual(generated, oracle)
        self.assertEqual(reached, {EMPTY, A, B})
        self.assertEqual(
            edges,
            {
                (EMPTY, "BookA", A),
                (EMPTY, "BookB", B),
                (A, "CancelA", EMPTY),
                (B, "CancelB", EMPTY),
            },
        )
        self.assertEqual(
            {name for src, name, _ in edges if src == generated[0]}, {"BookA", "BookB"}
        )
        self.assertFalse((self.out / "trace.json").exists())

    def test_actual_tlc_violation_replays_and_rejects_changes(self):
        console = self.cli("check", BAD, "-o", self.out, code=1)
        self.assertIn("MoonBit replay matched", console)
        self.assertIn("no_double_booking", console)
        log = (self.out / "tlc.log").read_text(encoding="utf-8")
        self.assertIn("Invariant Inv_no_double_booking is violated.", log)
        self.assertIn("2: <Act_BookA ", log)
        self.assertIn("3: <Act_BookB ", log)
        path = self.out / "trace.json"
        saved = load(path)
        self.assertEqual(saved["invariant"], "no_double_booking")
        frames = saved["trace"]
        self.assertEqual([r["event"] for r in frames], [None, "BookA", "BookB"])
        self.assertEqual([boolean_pair(r["state"]) for r in frames], [EMPTY, A, BOTH])
        self.assertEqual([r["holds"] for r in frames], [True, True, False])
        self.assertIn("reproduced", self.cli("replay", BAD, path))
        self.assertIn("disabled", self.cli("replay", GOOD, path, code=2))
        frames[1]["state"]["a"] = 1  # JSON true and the number 1 are distinct.
        path.write_text(json.dumps(saved), encoding="utf-8")
        self.assertIn("differs", self.cli("replay", BAD, path, code=2))
        self.cli("generate", GOOD, "-o", self.out)
        self.assertFalse(path.exists(), "stale violation after a new run")

    def test_counter_includes_explicit_self_loop(self):
        self.cli("check", "examples/counter", "-o", self.out)
        graph = load(self.out / "graph.json")
        self.assertEqual(graph["states"], [0, 1, 2])
        self.assertEqual(
            {tuple(edge) for edge in graph["edges"]},
            {
                (0, "Increment", 1),
                (1, "Increment", 2),
                (0, "Reset", 0),
                (1, "Reset", 0),
                (2, "Reset", 0),
            },
        )

    def test_preserve_unrelated_files(self):
        self.out.mkdir()
        unrelated = self.out / "Model.tla"
        unrelated.write_text("mine", encoding="utf-8")
        self.assertIn("empty output directory", self.cli("generate", GOOD, "-o", self.out, code=2))
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "mine")
