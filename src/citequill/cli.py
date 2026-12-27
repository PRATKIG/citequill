from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__, check
from .check import CONFLICT, SUPPORTED, UNSUPPORTED


def load_sources(paths: list[Path]) -> dict[str, str]:
    files: list[Path] = []
    for path in paths:
        files += sorted(p for p in path.rglob("*") if p.suffix in {".md", ".txt"}) if path.is_dir() else [path]
    if not files:
        raise ValueError("no .md or .txt sources found")
    return {str(f): f.read_text(encoding="utf-8") for f in files}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="citequill", description="Check an article against its sources.")
    parser.add_argument("article", type=Path)
    parser.add_argument("sources", nargs="+", type=Path, help="source files, or folders of .md and .txt")
    parser.add_argument("--all", action="store_true", help="also list supported claims")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--min-support", type=float, default=0.0, metavar="SHARE",
                        help="exit with 1 below this share (0 to 1) or on any conflict; for CI")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        report = check(args.article.read_text(encoding="utf-8"), load_sources(args.sources))
    except (OSError, ValueError) as error:
        print(f"citequill: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"support": round(report.support, 3), "skipped": report.skipped,
                          "findings": [asdict(f) for f in report.findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"{len(report.findings)} claims checked: {report.count(SUPPORTED)} supported, "
              f"{report.count(CONFLICT)} in conflict, {report.count(UNSUPPORTED)} unsupported")
        for verdict in (CONFLICT, UNSUPPORTED, *([SUPPORTED] if args.all else [])):
            for f in (f for f in report.findings if f.verdict == verdict):
                print(f"\n{verdict.upper()}: {f.claim}\n  {f.reason}")
                if f.evidence and f.coverage >= 0.45:
                    print(f"  {f.source}: \"{f.evidence}\"")
    return int(bool(args.min_support) and (report.support < args.min_support or bool(report.count(CONFLICT))))
