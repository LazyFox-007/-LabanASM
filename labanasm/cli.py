"""Command-line interface for LabanASM."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .compiler import Compilation, compile_text
from .machine import execution_to_dict
from .report import render_report


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8-sig")


def _compile(path: str) -> Compilation:
    return compile_text(_read(path), source_name="<stdin>" if path == "-" else path)


def _dump(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=False) + "\n"


def _print_diagnostics(comp: Compilation, stream=sys.stderr) -> None:
    for diagnostic in comp.execution.diagnostics:
        print(diagnostic.render(comp.analysis.source_name), file=stream)


def main(argv: list[str] | None = None) -> int:
    # Windows consoles often default to a legacy code page.  Diagnostics and
    # source paths may contain non-ASCII characters, so prefer UTF-8 output
    # while still degrading gracefully on streams that cannot be reconfigured.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass

    parser = argparse.ArgumentParser(
        prog="labanasm",
        description="LabanASM 0.1.1: a textual, executable Labanotation-derived movement assembly language.",
    )
    parser.add_argument("--version", action="version", version=f"LabanASM {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="check and symbolically execute a source file")
    run_p.add_argument("source", help="LabanASM source file, or '-' for stdin")
    run_p.add_argument("--json", action="store_true", help="emit MotionIR + execution trace as JSON")
    run_p.add_argument("--ir-out", metavar="PATH", help="also write MotionIR JSON to PATH")

    check_p = sub.add_parser("check", help="parse, check and state-check without printing the timeline")
    check_p.add_argument("source", help="LabanASM source file, or '-' for stdin")
    check_p.add_argument("--json", action="store_true", help="emit diagnostics as JSON")

    ir_p = sub.add_parser("ir", help="emit MotionIR JSON")
    ir_p.add_argument("source", help="LabanASM source file, or '-' for stdin")
    ir_p.add_argument("--out", metavar="PATH", help="write MotionIR to PATH instead of stdout")

    args = parser.parse_args(argv)
    try:
        comp = _compile(args.source)
    except OSError as exc:
        print(f"labanasm: cannot read {args.source!r}: {exc}", file=sys.stderr)
        return 2
    except UnicodeError as exc:
        print(f"labanasm: source is not valid UTF-8: {exc}", file=sys.stderr)
        return 2

    if args.command == "run":
        if args.ir_out:
            Path(args.ir_out).write_text(_dump(comp.motion_ir), encoding="utf-8")
        if args.json:
            payload = {
                "motion_ir": comp.motion_ir,
                "execution": execution_to_dict(comp.execution),
            }
            print(_dump(payload), end="")
        elif comp.status == "ok":
            sys.stdout.write(render_report(comp.execution))
            sys.stdout.flush()
        if comp.status != "ok":
            if not args.json:
                _print_diagnostics(comp)
            return 1
        return 0

    if args.command == "check":
        if args.json:
            print(
                _dump(
                    {
                        "status": comp.status,
                        "guarantee": comp.execution.guarantee,
                        "diagnostics": [d.to_dict() for d in comp.execution.diagnostics],
                    }
                ),
                end="",
            )
        elif comp.status == "ok":
            warning_count = sum(1 for d in comp.execution.diagnostics if d.severity != "error")
            print(
                f"OK ({comp.execution.guarantee}): {comp.analysis.source_name}: "
                f"{len(comp.analysis.actions)} actions, {warning_count} warning(s)"
            )
            for diagnostic in comp.execution.diagnostics:
                print(diagnostic.render(comp.analysis.source_name))
        else:
            _print_diagnostics(comp)
        return 0 if comp.status == "ok" else 1

    if args.command == "ir":
        text = _dump(comp.motion_ir)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        if not comp.analysis.valid:
            print(
                f"labanasm: MotionIR is marked invalid; see diagnostics (source {comp.analysis.source_name})",
                file=sys.stderr,
            )
            return 1
        return 0

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
