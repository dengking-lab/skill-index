"""Unit tests for skill-index."""

import tempfile
import unittest
from pathlib import Path

from skill_index.core import build_index, find_duplicates, recommend_for_project, render_catalog_markdown, search_entries
from skill_index.mcp_server import handle_message


class SkillIndexTests(unittest.TestCase):
    def test_index_search_dupes_and_recommend(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            s1 = root / "skills" / "docker-audit"
            s2 = root / "skills" / "docker-audit-copy"
            s3 = root / "skills" / "glb-check"
            s1.mkdir(parents=True)
            s2.mkdir(parents=True)
            s3.mkdir(parents=True)

            body = "---\nname: docker-audit\ndescription: Audit Dockerfile and compose security risks.\n---\n\n# Docker Audit\nCheck root users.\n"
            (s1 / "SKILL.md").write_text(body, encoding="utf-8")
            (s2 / "SKILL.md").write_text(body, encoding="utf-8")
            (s3 / "SKILL.md").write_text("---\nname: glb-check\ndescription: Validate GLB 3D meshes and duplicate materials.\n---\n\n# GLB\n", encoding="utf-8")

            repo = root / "my-app"
            repo.mkdir()
            (repo / "docker-compose.yml").write_text("services: {}\n", encoding="utf-8")

            entries = build_index([root / "skills"])
            self.assertEqual(len(entries), 3)
            dupes = find_duplicates(entries)
            self.assertEqual(len(dupes), 1)
            hits = search_entries(entries, "glb material")
            self.assertEqual(hits[0][1].name, "glb-check")

            stack, recs = recommend_for_project(entries, repo)
            self.assertIn("docker", stack)
            self.assertEqual(recs[0][1].name, "docker-audit")

            self.assertIn("Local Skill Catalog", render_catalog_markdown(entries, lang="en"))
            self.assertIn("本地技能目录", render_catalog_markdown(entries, lang="zh"))

    def test_mcp_protocol(self) -> None:
        init = handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert init is not None
        self.assertEqual(init["result"]["serverInfo"]["name"], "skill-index")
        self.assertIsNone(handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        tools = handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert tools is not None
        self.assertEqual(len(tools["result"]["tools"]), 3)


if __name__ == "__main__":
    unittest.main()
