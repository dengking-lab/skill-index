"""CLI for skill-index."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import build_index, find_duplicates, recommend_for_project, render_catalog_markdown, search_entries
from .mcp_server import serve_stdio


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="skill-index", description="Zero-dependency local catalog, search & stack recommender for AI Agent Skills.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="Scan directories and output a catalog in Markdown or JSON.")
    b.add_argument("roots", nargs="*", default=["."], help="Directories to scan.")
    b.add_argument("--format", choices=["markdown", "json"], default="markdown")
    b.add_argument("--lang", choices=["en", "zh"], default="en")
    b.add_argument("-o", "--output", help="Optional output file.")

    s = sub.add_parser("search", help="Search local skills by keywords.")
    s.add_argument("query", help="Search query.")
    s.add_argument("--roots", nargs="+", default=["."], help="Directories to scan.")
    s.add_argument("--limit", type=int, default=8)

    d = sub.add_parser("dupes", help="Find duplicate skills by normalized body SHA-256.")
    d.add_argument("roots", nargs="*", default=["."])

    r = sub.add_parser("recommend", help="Detect project tech stack and recommend local skills.")
    r.add_argument("project_dir", nargs="?", default=".")
    r.add_argument("--roots", nargs="+", default=["."])

    sub.add_parser("mcp", help="Run stdio MCP server.")
    args = parser.parse_args(argv)

    try:
        if args.command == "mcp":
            return serve_stdio()
        if args.command == "build":
            entries = build_index(args.roots)
            out = json.dumps([e.to_dict() for e in entries], indent=2, ensure_ascii=False) + "\n" if args.format == "json" else render_catalog_markdown(entries, lang=args.lang)
            if args.output:
                Path(args.output).write_text(out, encoding="utf-8")
            else:
                sys.stdout.write(out)
            return 0
        if args.command == "search":
            entries = build_index(args.roots)
            hits = search_entries(entries, args.query, limit=args.limit)
            sys.stdout.write(json.dumps([{"score": sc, **e.to_dict()} for sc, e in hits], indent=2, ensure_ascii=False) + "\n")
            return 0
        if args.command == "dupes":
            entries = build_index(args.roots)
            dupes = find_duplicates(entries)
            sys.stdout.write(json.dumps({h: [e.path for e in grp] for h, grp in dupes.items()}, indent=2) + "\n")
            return 2 if dupes else 0
        if args.command == "recommend":
            entries = build_index(args.roots)
            stack, hits = recommend_for_project(entries, args.project_dir)
            sys.stdout.write(json.dumps({"detected_stack": stack, "recommended": [{"score": sc, **e.to_dict()} for sc, e in hits]}, indent=2, ensure_ascii=False) + "\n")
            return 0
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
