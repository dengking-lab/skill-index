<div align="center">

# skill-index

**零依赖的本地 AI Agent 技能目录索引、关键词检索、SHA-256 去重与项目技术栈推荐工具。**

[English](README.md) · **简体中文** · [浏览器端目录检索台](https://dengking-lab.github.io/skill-index/?lang=zh)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](pyproject.toml)

</div>

---

与 [`skill-guard`](https://github.com/dengking-lab/skill-guard) 形成互补：**`skill-guard` 管安全审计，`skill-index` 管本地目录索引、去重和按项目技术栈自动推荐。**

## 快速开始

```bash
python3 -m skill_index build ./skills --lang zh
python3 -m skill_index search "docker security" --roots ./skills
python3 -m skill_index dupes ./skills
python3 -m skill_index recommend . --roots ./skills
python3 -m skill_index mcp
```

协议：[MIT](LICENSE)
