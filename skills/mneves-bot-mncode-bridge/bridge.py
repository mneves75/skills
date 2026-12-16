"""Portable OpenBot / mncode bridge for mutually trusted hosts."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / ".config" / "mnbridge"
CONFIG = ROOT / "config.json"
SCRIPT = ROOT / "bridge.py"
MARK = "Origem mncode:"


def check(value, kind):
    pattern = (
        r"[A-Za-z0-9_][A-Za-z0-9._:-]*"
        if kind == "thread"
        else r"[A-Za-z0-9_][A-Za-z0-9._-]*"
    )
    if (
        not isinstance(value, str)
        or not re.fullmatch(pattern, value)
        or (kind == "alias" and value == "local")
    ):
        raise ValueError("invalid or missing " + kind)
    return value


def executable(name):
    found = shutil.which(name)
    if not found and "/" not in name:
        found = shutil.which(str(Path.home() / ".local" / "bin" / name))
    if not found:
        raise ValueError("executable unavailable: " + name)
    return os.path.abspath(found)


def agent_command(a):
    cli = a.cli or "openbot-cli"
    if cli.endswith(".mjs"):
        script = Path(cli).resolve(strict=True)
        command = [executable(a.node or "node"), str(script)]
    else:
        if a.node:
            raise ValueError("--node requires an .mjs CLI")
        command = [executable(cli)]
    return command


def initialize(a):
    if a.hub is not None:
        if a.allow or a.cli or a.node:
            raise ValueError("agent options belong on the hub")
        cfg = {"hub": check(a.hub, "alias"), "origin": check(a.origin, "alias")}
    else:
        if a.origin or not a.agent.strip() or a.agent.startswith("-"):
            raise ValueError("provide a valid agent, without --origin")
        command = agent_command(a)
        cfg = {
            "agent": a.agent,
            "allow": [check(x, "alias") for x in a.allow],
            "command": command,
        }
    if (
        a.hub is not None
        or a.mncode
        or shutil.which("mncode")
        or (Path.home() / ".local/bin/mncode").is_file()
    ):
        cfg["mncode"] = executable(a.mncode or "mncode")
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if CONFIG.exists() and json.loads(CONFIG.read_text()) != cfg:
        raise ValueError("different configuration exists at " + str(CONFIG))
    if not CONFIG.exists():
        with CONFIG.open("x") as f:
            json.dump(cfg, f, indent=2)
    if Path(__file__).resolve() != SCRIPT.resolve():
        import tempfile

        with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as f:
            f.write(Path(__file__).read_bytes())
        os.replace(f.name, SCRIPT)
    print("Configured", SCRIPT)


def remote(host, *args):
    # Only validated routing tokens enter the remote command. Text stays on stdin.
    return [
        "ssh",
        "-T",
        "-o",
        "BatchMode=yes",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "ConnectTimeout=15",
        check(host, "alias"),
        'python3 "$HOME/.config/mnbridge/bridge.py" ' + " ".join(args),
    ]


def notice(a, cfg, raw, body):
    hub = cfg.get("hub")
    key = check(a.key, "notice id")
    if MARK.casefold() in body.casefold():
        raise ValueError("reserved origin marker in notice")
    if a.op == "send":
        if not hub and "mncode" not in cfg:
            raise ValueError("local mncode unavailable")
        current = os.getenv("MNCODE_THREAD_ID")
        if current and a.thread and current != a.thread:
            raise ValueError("thread differs from current context")
        thread = check(a.thread or current, "thread")
        host = cfg["origin"] if hub else "local"
        if hub:
            cmd = remote(hub, "receive", key, check(host, "alias"), thread)
    else:
        host = check(a.host, "alias")
        thread = check(a.thread, "thread")
        if hub or host not in cfg["allow"]:
            raise ValueError("origin not allowed")
    if not hub:
        raw += f"\n\n{MARK} thread {thread} em {host}\n".encode()
        cmd = cfg["command"] + ["run", cfg["agent"], "-", "--id", key]
    return cmd, raw


def reply(a, cfg):
    hub = cfg.get("hub")
    thread = check(a.thread, "thread")
    if a.op == "deliver":
        if not hub or a.host != cfg["origin"]:
            raise ValueError("wrong destination")
    elif hub or (a.host != "local" and a.host not in cfg["allow"]):
        raise ValueError("destination not allowed")
    if a.op == "reply" and a.host != "local":
        cmd = remote(a.host, "deliver", a.host, thread)
    else:
        if "mncode" not in cfg:
            raise ValueError("local mncode unavailable")
        cmd = [cfg["mncode"], "thread", "send", thread, "-"]
    return cmd


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="op", required=True)
    init = sub.add_parser("init")
    role = init.add_mutually_exclusive_group(required=True)
    role.add_argument("--agent")
    role.add_argument("--hub")
    for key in ("origin", "cli", "node", "mncode"):
        init.add_argument("--" + key)
    init.add_argument("--allow", nargs="+", default=[])
    for op in ("send", "reply", "receive", "deliver"):
        parser = sub.add_parser(op, add_help=False)
        if op in ("send", "receive"):
            parser.add_argument("key")
        if op == "send":
            parser.add_argument("--thread")
        else:
            parser.add_argument("host")
            parser.add_argument("thread")
    a = p.parse_args()
    if a.op == "init":
        initialize(a)
        return 0
    cfg = json.loads(CONFIG.read_text())
    raw = sys.stdin.buffer.read()
    body = raw.decode("utf-8")
    if not body.strip() or "\0" in body:
        raise ValueError("expected nonempty UTF-8 text")
    if a.op in ("send", "receive"):
        cmd, raw = notice(a, cfg, raw, body)
    else:
        cmd = reply(a, cfg)
    return subprocess.run(cmd, check=False, input=raw).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        print("bridge:", error, file=sys.stderr)
        sys.exit(2)
