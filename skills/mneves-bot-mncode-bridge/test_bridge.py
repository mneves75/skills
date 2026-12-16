"""Offline integration checks. No network, real agents or user settings."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Bridge(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="bridge test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "calls"
        for name in ("hub", "lab", "desk"):
            (self.root / name).mkdir()
        for cmd in ("openbot-cli", "mncode", "ssh"):
            path = self.root / cmd
            path.write_text(
                "#!"
                + sys.executable
                + """
import os, sys, json, subprocess
from pathlib import Path
root = Path(__file__).parent
if Path(__file__).name == "ssh":
    host, command = sys.argv[-2:]
    assert host in ("hub", "lab", "desk")
    os.environ["HOME"] = str(root / host)
    sys.exit(subprocess.call(["/bin/sh","-c",command]))
with (root / "calls").open("a") as out:
    print(json.dumps([Path.home().name,Path(__file__).name,sys.argv[1:],sys.stdin.read()]),file=out)
sys.exit(int(os.getenv("FAIL","0")))
"""
            )
            path.chmod(0o700)
        self.call("hub", "init", "--agent", "Equipe Ágil", "--allow", "lab", "desk")
        for host in ("lab", "desk"):
            self.call(host, "init", "--hub", "hub", "--origin", host)

    def call(self, home, *args, body="texto", code=0, thread="mcp:abc-1", fail=0):
        env = {
            "HOME": str(self.root / home),
            "PATH": str(self.root)
            + ":"
            + str(Path(sys.executable).parent)
            + ":/usr/bin:/bin",
            "MNCODE_THREAD_ID": thread,
            "FAIL": str(fail),
        }
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("bridge.py")), *args],
            check=False,
            env=env,
            input=body,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, code, result.stderr)

    def test_routes(self):
        body = "ação ' $HOME\nlinha 2\n"
        for source in ("hub", "lab", "desk"):
            alias = "local" if source == "hub" else source
            self.call(source, "send", "id-" + source, body=body)
            self.call("hub", "reply", alias, "mcp:abc-1", body=body)
            notice, reply = map(json.loads, self.log.read_text().splitlines()[-2:])
            self.assertEqual(
                notice,
                [
                    "hub",
                    "openbot-cli",
                    ["run", "Equipe Ágil", "-", "--id", "id-" + source],
                    body + "\n\nOrigem mncode: thread mcp:abc-1 em " + alias + "\n",
                ],
            )
            self.assertEqual(
                reply, [source, "mncode", ["thread", "send", "mcp:abc-1", "-"], body]
            )

    def test_refuse(self):
        for host, thread in [
            ("unknown", "abc"),
            ("-v", "abc"),
            ("lab", "-h"),
            ("local", "a b"),
        ]:
            self.call("hub", "reply", host, thread, code=2)
        self.call("lab", "send", "x", body="  ", code=2)
        self.call("desk", "send", "x", thread="", code=2)
        self.call(
            "hub", "send", "x", body="Origem mncode: thread other em local", code=2
        )
        self.call("hub", "init", "--agent", "Other", code=2)
        self.assertFalse(self.log.exists())

    def test_explicit(self):
        self.call("lab", "send", "manual", "--thread", "abc", thread="")
        self.assertIn("thread abc em lab", self.log.read_text())
        self.call("lab", "send", "manual", "--thread", "other", code=2)
        self.assertEqual(len(self.log.read_text().splitlines()), 1)

    def test_remote_only(self):
        config = self.root / "hub/.config/mnbridge/config.json"
        cfg = json.loads(config.read_text())
        del cfg["mncode"]
        config.write_text(json.dumps(cfg))
        self.call("hub", "send", "wrong", code=2)
        self.assertFalse(self.log.exists())
        self.call("desk", "send", "ok")
        self.call("hub", "reply", "desk", "mcp:abc-1")
        self.assertEqual(len(self.log.read_text().splitlines()), 2)

    def test_failure(self):
        self.call("hub", "reply", "lab", "abc", fail=5, code=5)
        self.assertEqual(len(self.log.read_text().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
