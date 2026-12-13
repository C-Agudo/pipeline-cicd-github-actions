"""Command line entry point: ``python -m app.cli FILE [--top N] [--json]``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app import __version__
from app.textstats import MAX_TOP_WORDS, MIN_TOP_WORDS, analyze

EXIT_OK = 0
EXIT_INVALID_INPUT = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="textstats",
        description="Print deterministic word statistics for a text file.",
    )
    parser.add_argument("path", type=Path, help="file to analyse, or - to read standard input")
    parser.add_argument(
        "--top",
        type=int,
        default=3,
        metavar="N",
        help=f"how many frequent words to list ({MIN_TOP_WORDS}-{MAX_TOP_WORDS}, default: 3)",
    )
    parser.add_argument("--json", action="store_true", help="emit the result as JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _read_text(path: Path) -> str:
    if str(path) == "-":
        return sys.stdin.read()
    return path.read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        text = _read_text(args.path)
    except FileNotFoundError:
        print(f"error: file not found: {args.path}", file=sys.stderr)
        return EXIT_INVALID_INPUT
    except OSError as exc:
        print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
        return EXIT_INVALID_INPUT

    try:
        stats = analyze(text, top=args.top)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INVALID_INPUT

    if args.json:
        payload = {"version": __version__, "path": str(args.path), **stats.as_dict()}
        print(json.dumps(payload, indent=2, sort_keys=True))
        return EXIT_OK

    top_rendered = ", ".join(f"{word}={count}" for word, count in stats.top_words) or "-"
    print(f"file:       {args.path}")
    print(f"version:    {__version__}")
    print(f"lines:      {stats.lines}")
    print(f"words:      {stats.words}")
    print(f"characters: {stats.characters}")
    print(f"unique:     {stats.unique_words}")
    print(f"top:        {top_rendered}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
