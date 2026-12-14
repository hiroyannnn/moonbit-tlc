"""The demo must fail closed on missing tools or unexpected outcomes."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import demo

ROOT = Path(__file__).resolve().parent.parent


class Demo(unittest.TestCase):
    def test_missing_tools_report_prerequisites_before_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Path(tmp)
            (tools / "dirname").symlink_to(shutil.which("dirname"))
            for missing, hint in [
                ("python3", "Python 3.12"),
                ("curl", "curl"),
                ("tar", "tar"),
                ("java", "Java 17"),
            ]:
                with self.subTest(missing=missing):
                    result = subprocess.run(
                        [ROOT / "scripts/demo.sh"],
                        cwd=tmp,
                        env=dict(os.environ, PATH=tmp),
                        text=True,
                        capture_output=True,
                        timeout=15,
                    )
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn(hint, result.stderr)
                    self.assertNotIn("Fetching", result.stdout)
                if missing != "java":
                    binary = sys.executable if missing == "python3" else shutil.which(missing)
                    (tools / missing).symlink_to(binary)

    def test_reject_bad_java_launcher(self):
        bad = subprocess.CompletedProcess(["java"], 1, "", "No runtime installed")
        with (
            patch("scripts.demo.subprocess.run", return_value=bad),
            self.assertRaisesRegex(ValueError, "Java 17"),
        ):
            demo.prerequisites()

    @patch("builtins.print")
    def test_command_errors_and_unexpected_results_cannot_pass(self, _print):
        graph = json.dumps({
            "init": 0, "states": [0, 1, 2],
            "edges": [[0, "BookA", 1], [0, "BookB", 2], [1, "CancelA", 0], [2, "CancelB", 0]],
        })
        for outcome in [0, 2, subprocess.CalledProcessError(1, "moon")]:
            with (
                self.subTest(outcome=outcome),
                patch("scripts.demo.cli", side_effect=[0, outcome]),
                patch.object(Path, "read_text", return_value=graph) as read,
            ):
                with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                    demo.booking_demo()
                # Only the graph was read. Ignore any stale counterexample on disk.
                self.assertEqual(read.call_count, 1)
        wrong = json.dumps({"invariant": "no_double_booking", "trace": [{"event": "CancelA"}]})
        with (
            patch("scripts.demo.cli", side_effect=[0, 1]),
            patch.object(Path, "read_text", side_effect=[graph, wrong]),
            self.assertRaisesRegex(ValueError, "Unexpected counterexample"),
        ):
            demo.booking_demo()
