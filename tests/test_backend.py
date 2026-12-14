"""Small edge cases for the generic backend, independent of the booking model."""

import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from moonbit_tlc.model import generate, validate
from moonbit_tlc.tlc import counterexample, graph, run_tlc

# Parallel events, an always-disabled event, and a terminal state.
TABLE = {
    "states": ["start", "done"],
    "init": 0,
    "events": ["Finish", "Complete", "Never"],
    "invariant": "safe",
    "holds": [True, True],
    "next": [[1, 1, None], [None, None, None]],
}


class Backend(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)

    def test_parallel_labels_and_terminal_state(self):
        generate(TABLE, self.out)
        self.assertEqual(run_tlc(self.out)[0], 0)
        dot = self.out / "graph.dot"
        reached = graph(dot, TABLE)
        self.assertEqual(reached["edges"], [(0, "Complete", 1), (0, "Finish", 1)])
        dot.write_text(dot.read_text().replace("Act_Complete", "Act_Never"))
        with self.assertRaisesRegex(ValueError, "disagrees"):
            graph(dot, TABLE)

    def test_initial_violation_has_no_events(self):
        table = dict(TABLE, holds=[False, False])
        generate(table, self.out)
        code, log = run_tlc(self.out)
        self.assertEqual(code, 12)
        self.assertEqual(
            counterexample(log, table)["trace"],
            [{"id": 0, "event": None, "state": "start", "holds": False}],
        )

    def test_invalid_or_incomplete_tables(self):
        for key, value in [
            ("states", []),
            ("states", [0, 0]),
            ("events", ["Next", "Next", "Never"]),
            ("events", ["E\nNext == TRUE", "Complete", "Never"]),
            ("invariant", ""),
            ("init", False),
            ("init", -1),
            ("init", 2),
            ("holds", [True, 0]),
            ("holds", [True]),
            ("next", [[]]),
            ("next", [[None], [None]]),
            ("next", [[1, 2, None], [None, None, None]]),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                validate(dict(TABLE, **{key: value}))

    def test_missing_tlc_is_an_error(self):
        with (
            patch("moonbit_tlc.tlc.JAR", self.out / "missing.jar"),
            self.assertRaisesRegex(ValueError, "setup"),
        ):
            run_tlc(self.out)

    def test_malformed_counterexample_cannot_succeed(self):
        table = copy.deepcopy(TABLE)
        table["holds"][1] = False
        generate(table, self.out)
        code, log = run_tlc(self.out)
        self.assertEqual(code, 12)
        self.assertEqual(counterexample(log, table)["trace"][1]["event"], "Finish")
        for bad in [
            "",
            log.replace("2: <", "4: <"),
            log.replace("sid = 1", "sid = 0"),
            log.replace("Act_Finish", "Act_Never"),
            log.replace("Inv_safe", "Inv_other"),
        ]:
            with self.subTest(log=bad), self.assertRaises(ValueError):
                counterexample(bad, table)
