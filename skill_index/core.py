"""Local Agent Skill catalog indexer, search engine, duplicate detector & stack recommender."""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

SKILL_FILENAMES = {"skill.md", "agents.md", "claude.md", "copilot-instructions.md"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "_site", "dist", "build"}

STACK_SIGNATURES: dict[str, list[str]] = {
    "python": ["pyproject.toml", "requirements.txt", "setup.py"],
    "node": ["package.json", "tsconfig.json", "pnpm-lock.yaml"],
    "rust": ["Cargo.toml"],
    "go": ["go.mod"],
    "docker": ["Dockerfile", "docker-compose.yml", "compose.yml"],
    "mcp": ["mcp.json", ".mcp.json"],
    "github-actions": [".github/workflows"],
    "3d": ["scene.glb", "model.glb"],
}

TAG_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("security", re.compile(r"\b(security|audit|prompt[- ]injection|secret|redact|sandbox|policy|hardening|sarif)\b", re.I)),
    ("mcp", re.compile(r"\b(mcp|json-rpc|stdio|tool schema|tools/list)\b", re.I)),
    ("docker", re.compile(r"\b(docker|compose|container|dockerfile|self-host)\b", re.I)),
    ("github", re.compile(r"\b(github|trending|pull request|issue|release|actions|ci)\b", re.I)),
    ("3d", re.compile(r"\b(glb|gltf|blender|3d|mesh|material|primitive)\b", re.I)),
    ("python", re.compile(r"\b(python|pytest|unittest|pyproject)\b", re.I)),
    ("node", re.compile(r"\b(node|typescript|javascript|npm|react|next\.js)\b", re.I)),
    ("rust", re.compile(r"\b(rust|cargo|gpui)\b", re.I)),
    ("testing", re.compile(r"\b(test|eval|bench|regression|junit|lint|diagnos)\b", re.I)),
    ("research", re.compile(r"\b(trend|radar|discover|opportunity|catalog|search|index)\b", re.I)),
]


@dataclass
class SkillEntry:
    name: str
    path: str
    kind: str
    description: str
    tags: list[str]
    est_tokens: int
    line_count: int
    sha256: str
    headings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text
    lines = text.splitlines()
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, text
    meta: dict[str, str] = {}
    current_key: str | None = None
    for raw in lines[1:end_idx]:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if ":" in raw and not raw.startswith((" ", "\t")):
            k, v = raw.split(":", 1)
            current_key = k.strip()
            meta[current_key] = v.strip().strip('"').strip("'")
        elif current_key and raw.startswith((" ", "\t")):
            meta[current_key] = (meta[current_key] + " " + s).strip()
    return meta, "\n".join(lines[end_idx + 1 :])


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return int(math.ceil((len(text) - cjk) / 4.0 + cjk / 1.5))


def extract_tags(text: str) -> list[str]:
    return [tag for tag, pat in TAG_RULES if pat.search(text)]


def build_index(roots: list[str | Path]) -> list[SkillEntry]:
    """Recursively index SKILL.md, AGENTS.md, CLAUDE.md, and .mdc files."""
    seen_paths: set[str] = set()
    entries: list[SkillEntry] = []

    for root_raw in roots:
        root = Path(root_raw).expanduser()
        if not root.exists():
            continue
        candidates = [root] if root.is_file() else sorted(root.rglob("*"))
        for p in candidates:
            if not p.is_file():
                continue
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            low = p.name.lower()
            if low not in SKILL_FILENAMES and p.suffix.lower() != ".mdc":
                continue
            resolved = str(p.resolve())
            if resolved in seen_paths:
                continue
            seen_paths.add(resolved)

            raw = p.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(raw)
            headings: list[str] = []
            in_fence = False
            for ln in body.splitlines():
                stripped = ln.strip()
                if stripped.startswith(("```", "~~~")):
                    in_fence = not in_fence
                    continue
                if not in_fence:
                    hm = re.match(r"^#{1,6}\s+(.+?)\s*$", stripped)
                    if hm:
                        headings.append(hm.group(1))
                        if len(headings) >= 8:
                            break
            name = meta.get("name") or (p.parent.name if low == "skill.md" else p.stem)
            desc = meta.get("description") or (body.strip().splitlines()[0][:160] if body.strip() else "")
            tags = extract_tags(f"{name} {desc} {' '.join(headings)}")
            kind = "mdc" if p.suffix.lower() == ".mdc" else low.replace(".md", "")
            digest = hashlib.sha256(body.strip().encode("utf-8")).hexdigest()[:16]

            entries.append(
                SkillEntry(
                    name=name,
                    path=str(p),
                    kind=kind,
                    description=desc,
                    tags=tags,
                    est_tokens=estimate_tokens(raw),
                    line_count=len(raw.splitlines()),
                    sha256=digest,
                    headings=headings,
                )
            )
    entries.sort(key=lambda e: (e.name.lower(), e.path))
    return entries


def find_duplicates(entries: list[SkillEntry]) -> dict[str, list[SkillEntry]]:
    """Group skills with identical normalized body SHA-256 or identical name."""
    by_hash: dict[str, list[SkillEntry]] = {}
    for e in entries:
        by_hash.setdefault(e.sha256, []).append(e)
    return {h: grp for h, grp in by_hash.items() if len(grp) > 1}


def search_entries(entries: list[SkillEntry], query: str, *, limit: int = 10) -> list[tuple[int, SkillEntry]]:
    terms = [t for t in re.split(r"[\s,]+", query.lower().strip()) if t]
    if not terms:
        return [(1, e) for e in entries[:limit]]
    scored: list[tuple[int, SkillEntry]] = []
    for e in entries:
        score = 0
        name_l = e.name.lower()
        desc_l = e.description.lower()
        tags_l = " ".join(e.tags).lower()
        head_l = " ".join(e.headings).lower()
        for t in terms:
            if t in name_l:
                score += 6
            if t in tags_l:
                score += 4
            if t in desc_l:
                score += 3
            if t in head_l:
                score += 1
        if score > 0:
            scored.append((score, e))
    scored.sort(key=lambda pair: (-pair[0], pair[1].est_tokens, pair[1].name.lower()))
    return scored[:limit]


def detect_stack(project_dir: str | Path) -> list[str]:
    p = Path(project_dir)
    if not p.exists():
        return []
    found: list[str] = []
    for stack, markers in STACK_SIGNATURES.items():
        if any((p / m).exists() for m in markers):
            found.append(stack)
    return found


def recommend_for_project(entries: list[SkillEntry], project_dir: str | Path, *, limit: int = 8) -> tuple[list[str], list[tuple[int, SkillEntry]]]:
    stack = detect_stack(project_dir)
    if not stack:
        return [], [(1, e) for e in entries[:limit]]
    query_terms = list(stack)
    if "python" in stack or "node" in stack or "rust" in stack:
        query_terms.extend(["testing", "security"])
    if "github-actions" in stack:
        query_terms.append("github")
    hits = search_entries(entries, " ".join(query_terms), limit=limit)
    return stack, hits


def render_catalog_markdown(entries: list[SkillEntry], *, lang: str = "en") -> str:
    zh = (lang or "en").lower().startswith("zh")
    total_tok = sum(e.est_tokens for e in entries)
    lines = [
        "# skill-index 本地技能目录" if zh else "# skill-index Local Skill Catalog",
        "",
        f"> {'技能总数' if zh else 'Indexed'}: **{len(entries)}** · {'总估算 Token' if zh else 'Total Est. Tokens'}: **~{total_tok:,}**",
        "",
        "| 名称 | 类型 | 标签 | Token | 简介 |" if zh else "| Name | Kind | Tags | Tokens | Description |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for e in entries:
        tags_s = ", ".join(f"`{t}`" for t in e.tags[:4]) or "—"
        desc_s = " ".join(e.description.replace("|", "\\|").split())[:85]
        lines.append(f"| **{e.name}** | `{e.kind}` | {tags_s} | ~{e.est_tokens} | {desc_s} |")
    return "\n".join(lines).rstrip() + "\n"
