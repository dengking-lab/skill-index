<div align="center">

# skill-index

**Zero-dependency local catalog indexer, keyword search engine, SHA-256 duplicate detector, and tech-stack recommender for AI Agent Skills.**

**English** · [简体中文](README.zh-CN.md) · [Browser Catalog Explorer](https://dengking-lab.github.io/skill-index/)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](pyproject.toml)

</div>

---

Once you collect dozens or hundreds of `SKILL.md`, `AGENTS.md`, `CLAUDE.md`, and `.mdc` files, finding the right one (and pruning duplicates) gets messy. Pair `skill-index` with [`skill-guard`](https://github.com/dengking-lab/skill-guard): **`skill-guard` audits safety; `skill-index` organizes & recommends.**

## Quick Start

```bash
python3 -m skill_index build ./skills --format json -o skills-index.json
python3 -m skill_index search "docker security" --roots ./skills
python3 -m skill_index dupes ./skills
python3 -m skill_index recommend . --roots ./skills
python3 -m skill_index mcp
```

## License

[MIT](LICENSE)
