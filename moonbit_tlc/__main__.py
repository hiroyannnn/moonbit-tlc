"""Command line for source-tree use. Run python3 -m moonbit_tlc --help."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .model import canonical, check_replay, generate, invoke, save
from .tlc import counterexample, graph, run_tlc


def output_dir(path):
    """Reuse only dedicated output directories. Avoid stale traces on a new run."""
    marker = path / ".moonbit-tlc"
    if path.is_symlink() or marker.is_symlink():
        raise ValueError(f"refusing symlink output directory: {path}")
    path.mkdir(parents=True, exist_ok=True)
    if any(path.iterdir()) and not marker.is_file():
        raise ValueError(f"choose an empty output directory: {path}")
    marker.touch()
    for name in (
        "Model.tla",
        "Model.cfg",
        "table.json",
        "trace.json",
        "graph.dot",
        "graph.json",
        "tlc.log",
    ):
        (path / name).unlink(missing_ok=True)
    return path


def show(trace):
    for index, row in enumerate(trace["trace"]):
        label = row["event"] or "initial"
        state = canonical(row["state"])
        suffix = "" if row["holds"] else "  VIOLATION"
        print(f"  {index}  {label}  {state}{suffix}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python3 -m moonbit_tlc", description="Check a finite MoonBit model with TLC."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in [
        ("generate", "write Model.tla, Model.cfg and table.json"),
        ("check", "generate, run TLC and replay any invariant violation"),
        ("replay", "reproduce a saved counterexample using MoonBit only"),
    ]:
        sub = commands.add_parser(command, help=help_text)
        sub.add_argument("package", type=Path, help="MoonBit main package")
        if command == "replay":
            sub.add_argument("trace", type=Path, help="trace.json from check")
        else:
            sub.add_argument(
                "-o", "--out", type=Path, help="output directory (default out/PACKAGE_NAME)"
            )
    args = parser.parse_args(argv)
    if args.command == "replay":
        trace = json.loads(args.trace.read_text(encoding="utf-8"))
        check_replay(args.package, trace)
        show(trace)
        print(f"MoonBit reproduced the violation of {trace['invariant']}.")
        return 0

    table = invoke(args.package, "table")
    out = output_dir(args.out or Path("out") / args.package.resolve().name)
    generate(table, out)
    print(f"{out}  {len(table['states'])} states x {len(table['events'])} events")
    if args.command == "generate":
        return 0
    code, log = run_tlc(out)
    if code == 0:
        reached = graph(out / "graph.dot", table)
        save(out / "graph.json", reached)
        print(
            f"PASS  {table['invariant']}  {len(reached['states'])} reachable states, "
            f"{len(reached['edges'])} labelled transitions"
        )
        return 0

    trace = counterexample(log, table)
    save(out / "trace.json", trace)
    print(f"FAIL  {table['invariant']}")
    show(trace)
    check_replay(args.package, trace)
    print(f"MoonBit replay matched every step. Saved {out / 'trace.json'}")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(2)
