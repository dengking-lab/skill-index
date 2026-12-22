---
name: skill-index
description: Index local AI agent skills (SKILL.md, AGENTS.md, CLAUDE.md, .mdc), search by keyword, detect SHA-256 duplicates, and recommend skills matching a repository tech stack.
---

# skill-index Skill

Use `skill-index` to organize growing local skill libraries and discover the right skill for the current repository.

## Quick Commands

```bash
# Build a catalog of local skills
python3 -m skill_index build ./skills --format markdown

# Search by keyword
python3 -m skill_index search "docker security" --roots ./skills

# Detect duplicate skill bodies
python3 -m skill_index dupes ./skills

# Recommend skills matching a project's stack
python3 -m skill_index recommend . --roots ./skills
```
