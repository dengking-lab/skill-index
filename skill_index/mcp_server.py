"""Zero-dependency stdio MCP server for skill-index."""

from __future__ import annotations

import json
import sys
from typing import Any

from . import __version__
from .core import build_index, find_duplicates, recommend_for_project, search_entries

PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "build_skill_catalog",
        "description": "Index SKILL.md, AGENTS.md, CLAUDE.md, and .mdc files across one or more local directories and report duplicates.",
        "inputSchema": {
            "type": "object",
            "properties": {"roots": {"type": "array", "items": {"type": "string"}}},
            "required": ["roots"],
        },
    },
    {
        "name": "search_local_skills",
        "description": "Rank local agent skills by keyword match across name, tags, description, and headings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "roots": {"type": "array", "items": {"type": "string"}},
                "query": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "default": 8},
            },
            "required": ["roots", "query"],
        },
    },
    {
        "name": "recommend_skills_for_repo",
        "description": "Detect a repository's tech stack (Python, Node, Rust, Go, Docker, GitHub Actions) and recommend matching local skills.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "roots": {"type": "array", "items": {"type": "string"}},
                "project_dir": {"type": "string"},
            },
            "required": ["roots", "project_dir"],
        },
    },
]


def _text_res(text: str, *, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    mid = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}
    if mid is None:
        return None
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION, "capabilities": {"tools": {}}, "serverInfo": {"name": "skill-index", "version": __version__}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = str(params.get("name") or "")
        args = params.get("arguments") or {}
        try:
            roots = [str(r) for r in (args.get("roots") or [])]
            if name == "build_skill_catalog":
                entries = build_index(roots)
                dupes = find_duplicates(entries)
                return {"jsonrpc": "2.0", "id": mid, "result": _text_res(json.dumps({"count": len(entries), "duplicate_groups": len(dupes), "entries": [e.to_dict() for e in entries]}, indent=2))}
            if name == "search_local_skills":
                entries = build_index(roots)
                hits = search_entries(entries, str(args["query"]), limit=int(args.get("limit", 8)))
                return {"jsonrpc": "2.0", "id": mid, "result": _text_res(json.dumps([{"score": s, **e.to_dict()} for s, e in hits], indent=2))}
            if name == "recommend_skills_for_repo":
                entries = build_index(roots)
                stack, hits = recommend_for_project(entries, str(args["project_dir"]))
                return {"jsonrpc": "2.0", "id": mid, "result": _text_res(json.dumps({"detected_stack": stack, "recommended": [{"score": s, **e.to_dict()} for s, e in hits]}, indent=2))}
            return {"jsonrpc": "2.0", "id": mid, "result": _text_res(f"Unknown tool: {name}", is_error=True)}
        except (OSError, KeyError, ValueError) as exc:
            return {"jsonrpc": "2.0", "id": mid, "result": _text_res(str(exc), is_error=True)}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve_stdio() -> int:
    for line in sys.stdin:
        s = line.strip()
        if not s:
            continue
        try:
            msg = json.loads(s)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
            continue
        if isinstance(msg, dict):
            resp = handle_message(msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
    return 0
