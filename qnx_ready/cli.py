from __future__ import annotations
import argparse
import os
import shutil
import sys
from pathlib import Path

from . import __version__
from .analyzer import analyze
from .generator import TARGETS, generate
from .report import render_html, render_json, render_text

def doctor() -> int:
    checks = []
    checks.append(("Python", sys.version.split()[0], True))
    for var in ("QNX_HOST", "QNX_TARGET", "QNX_CONFIGURATION"):
        checks.append((var, os.environ.get(var, "not set"), bool(os.environ.get(var))))
    qcc = shutil.which("qcc")
    checks.append(("qcc compiler", qcc or "not found (install QNX SDP 8.0 / QNX Everywhere)", bool(qcc)))
    for name, value, ok in checks:
        print(f"{'OK ' if ok else '!! '} {name}: {value}")
    print("\nQNX Ready analysis/generation works without SDP; compiling the sample needs QNX SDP 8.0.")
    return 0

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="qnx-ready",
        description="Analyze C/C++ projects for QNX 8.0 and generate qcc/CMake build files.")
    parser.add_argument("--version", action="version", version=f"qnx-ready {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", help="scan a project for Linux-only APIs")
    p.add_argument("path", nargs="?", default=".")
    p.add_argument("--format", choices=("text", "json", "html"), default="text")
    p.add_argument("--output", "-o", help="write report to this file")
    p.add_argument("--fail-under", type=int, default=0, help="exit 2 if score is below N (CI gate)")

    p = sub.add_parser("generate", help="generate QNX Makefile, CMake toolchain, and pulse sample")
    p.add_argument("--app", default="qnx-app")
    p.add_argument("--target", choices=sorted(TARGETS), default="x86_64")
    p.add_argument("--out", default=".")
    p.add_argument("--no-sample", action="store_true")

    sub.add_parser("doctor", help="check QNX SDP environment")
    args = parser.parse_args(argv)

    if args.command == "doctor":
        return doctor()
    if args.command == "generate":
        written = generate(args.out, args.app, args.target, sample=not args.no_sample)
        for path in written:
            print(f"wrote {path}")
        print("Next: source qnxsdp-env.sh, then: make -f Makefile.qnx")
        return 0

    report = analyze(args.path)
    rendered = {"text": render_text, "json": render_json, "html": render_html}[args.format](report)
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
        print(f"wrote {args.output} (score {report.score}/100, grade {report.grade})")
    else:
        print(rendered)
    return 2 if report.score < args.fail_under else 0

if __name__ == "__main__":
    raise SystemExit(main())
