"""Exercise the T3 usage CLI against a synthetic database. Python 3.11+."""

import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


class UsageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.db = self.root / "sample #1.sqlite"
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                CREATE TABLE projection_projects(project_id, workspace_root);
                CREATE TABLE orchestration_v2_projection_threads(thread_id, project_id);
                CREATE TABLE orchestration_v2_projection_provider_turns(thread_id, started_at, payload_json);
                INSERT INTO orchestration_v2_projection_threads VALUES (1,1),(2,2);
            """)
            db.executemany("INSERT INTO projection_projects VALUES (?,?)",
                           [(1, str(self.root)), (2, str(self.root / "other"))])
            base = dict(usageScope="main_agent", usageStatus="complete", hasSubagents=False,
                        inputTokens=100, cachedInputTokens=80, cacheCreationTokens=5,
                        outputTokens=20, reasoningTokens=10, otherUsage={"inputTokens": 999})
            for thread, day, changes in [
                (1, "01", {}), (1, "01", dict(hasSubagents=True, cachedInputTokens=None)),
                (1, "01", dict(usageStatus="partial")), (1, "01", dict(usageStatus="unavailable")),
                (1, "01", dict(usageScope="other")), (1, "01", dict(outputTokens=-1)),
                (1, "01", dict(inputTokens=True)), (1, "01", dict(outputTokens=1.5)),
                (1, "02", {}), (2, "01", dict(inputTokens=999)),
            ]:
                body = dict(turnTokenUsage=base | changes, tokenUsage={"usedTokens": 999}, text="PRIVATE")
                db.execute("INSERT INTO orchestration_v2_projection_provider_turns VALUES (?,?,?)",
                           (thread, f"2026-01-{day}T12:00:00Z", json.dumps(body)))

    def run_tool(self, *args):
        return subprocess.run([sys.executable, Path(__file__).with_name("t3-usage.py"), self.db, *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_scope_and_coverage(self):
        before = self.db.read_bytes()
        result = self.run_tool("--day", "2026-01-01")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, self.db.read_bytes())
        self.assertNotIn("PRIVATE", result.stdout + result.stderr)
        self.assertNotIn(str(self.root), result.stdout)
        data = json.loads(result.stdout)
        self.assertEqual(data["coverage"], dict(complete=2, partial=1, unavailable=1, unknown=4))
        self.assertEqual(data["turns_with_subagents"], 1)
        self.assertEqual(data["complete_main_agent"], dict(inputTokens=200, outputTokens=40,
                         cachedInputTokens=None, cacheCreationTokens=10, reasoningTokens=20))
        self.assertEqual(json.loads(self.run_tool().stdout)["coverage"]["complete"], 3)

    def test_explicit_workspace_is_literal(self):
        saved = str(self.root) + "/alias/../other/"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE projection_projects SET workspace_root = ? WHERE project_id = 2", (saved,))
        exact = self.run_tool("--project", saved)
        self.assertEqual(exact.returncode, 0, exact.stderr)
        self.assertEqual(json.loads(exact.stdout)["complete_main_agent"]["inputTokens"], 999)
        normalized = self.run_tool("--project", str(self.root / "other"))
        self.assertIsNone(json.loads(normalized.stdout)["complete_main_agent"])

    def test_absence_is_not_zero_usage(self):
        self.assertIsNone(json.loads(self.run_tool("--day", "2025-01-01").stdout)["complete_main_agent"])
        self.assertNotEqual(self.run_tool("--day", "invalid").returncode, 0)
        self.db = self.root / "absent.sqlite"
        self.assertNotEqual(self.run_tool().returncode, 0)
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
