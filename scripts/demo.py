"""Run both booking examples with the pinned, project-local toolchain."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from moonbit_tlc.__main__ import main as cli
from moonbit_tlc.model import canonical

from .setup import TOOLS, setup


def prerequisites():
    missing = [tool for tool in ("curl", "tar") if not shutil.which(tool)]
    if missing:
        raise ValueError("Install " + " and ".join(missing) + " and add to PATH.")
    # macOS may have a java launcher even when no runtime is installed.
    if shutil.which("java"):
        result = subprocess.run(
            ["java", "-XshowSettings:properties", "-version"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        version = re.search(r"java\.specification\.version\s*=\s*(\d+)", result.stderr)
        if result.returncode == 0 and version and int(version[1]) >= 17:
            return
    raise ValueError("Install a Java 17 JDK and make java available on PATH.")


def booking_demo():
    # Only an explicit CLI return of 1 is a verified violation. Exceptions
    # propagate, even if an earlier run left a valid trace on disk.
    print("\n[1/2] Correct booking model. Expect PASS.", flush=True)
    if cli(["check", "examples/booking/correct", "-o", "out/demo/correct"]) != 0:
        raise ValueError("The correct model should pass.")
    graph = json.loads(Path("out/demo/correct/graph.json").read_text(encoding="utf-8"))
    first = {label for src, label, _ in graph["edges"] if src == graph["init"]}
    if len(graph["states"]) != 3 or len(graph["edges"]) != 4 or first != {"BookA", "BookB"}:
        raise ValueError("Expected three reachable states, four edges and both first moves.")

    print("\n[2/2] Deliberate bug. Expect FAIL after BookA, then BookB.", flush=True)
    if cli(["check", "examples/booking/broken", "-o", "out/demo/broken"]) != 1:
        raise ValueError("The broken model should violate no_double_booking.")
    trace = json.loads(Path("out/demo/broken/trace.json").read_text(encoding="utf-8"))
    if (
        trace["invariant"] != "no_double_booking"
        or [row["event"] for row in trace["trace"]] != [None, "BookA", "BookB"]
        or canonical(trace["trace"][-1]["state"]) != canonical({"a": True, "b": True})
    ):
        raise ValueError("Unexpected counterexample. Inspect out/demo/broken/trace.json.")
    print("\nDemo passed. MoonBit reproduced the double booking after BookA → BookB.")


def main():
    prerequisites()
    setup(with_moon=True)
    home = TOOLS / "moon"
    os.environ["MOON_HOME"] = str(home)
    os.environ["PATH"] = f"{home / 'bin'}:{os.environ['PATH']}"
    booking_demo()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        print(f"Demo failed. {error}", file=sys.stderr)
        sys.exit(2)
