# OpenBot ↔ mncode

One OpenBot agent per configured hub, any number of trusted mncode origins. No fixed account, machine, network address or app path. The same Python file runs at both ends. Use separate accounts for separate trust domains.

## Requirements

Use Python 3.9+ on a POSIX system such as macOS or Linux. No pip packages. The hub needs a working OpenBot CLI with local scripts enabled for the intended agent. Each origin needs the mncode CLI connected to the correct profile. Verify with `mncode thread send --help` and the OpenBot CLI's `list`. Use a unique agent name or ID. Examples below are fictitious.

For remote use, configure and verify OpenSSH aliases in both directions independently first. Each remote shell needs python3 on PATH. The tool uses noninteractive SSH with strict host checking, never edits keys or opens ports. Use only mutually trusted accounts with existing access. An allowed alias is a routing check, not authentication of the claimed origin. Do not expose this to untrusted senders.

## Install from this folder

Run `python3 test_bridge.py -v` first. It uses temporary homes and simulated commands, never real messages.

**One machine** with both CLIs on PATH:

```sh
python3 bridge.py init --agent "Example Inbox"
```

**Multiple machines** (choose this instead of the command above). On the OpenBot host, allow the names it uses to reach each origin:

```sh
python3 bridge.py init --agent "Example Inbox" --allow laptop studio
```

On the laptop, from its own copy of this folder, use the name it uses to reach the hub and the name the hub uses to reach it:

```sh
python3 bridge.py init --hub inbox --origin laptop
```

Repeat on the studio host with `--origin studio`. The hub can also originate local notices if mncode was found at setup. The word `local` is reserved. Do not use IPs or usernames as notice labels. Use short SSH aliases.

If discovery fails, pass `--mncode "/absolute/path/to/mncode"` on a source, or `--cli "/absolute/path/to/openbot-cli"` on the hub. For a JavaScript CLI use `--cli "/absolute/path/to/openbot-cli.mjs" --node "/absolute/path/to/node"`. Paths are resolved during setup on each machine. Different profiles can use a trusted executable wrapper that selects the right profile.

## Verify with permission

From a known test thread on the source, send one unique marker. Replace the example key each time.

```sh
printf '%s\n' 'Example notice 723' | python3 ~/.config/mnbridge/bridge.py send example-723
```

The bridge reads MNCODE_THREAD_ID. If unavailable, add `--thread` and the verified ID. A conflicting value is rejected. The hub should show the exact marker and one origin line. Follow SKILL.md for approval. For example, if that footer says `Origem mncode: thread mcp:example em laptop`, the approved return on the hub is:

```sh
printf '%s\n' 'Example reply 723' | python3 ~/.config/mnbridge/bridge.py reply laptop mcp:example
```

Verify the reply once in that thread on the laptop. Repeat with an unlisted alias and expect exit 2 before transport. Inspect errors on both ends. A lost connection can leave delivery unknown. Never retry automatically.

## Migration and rollback

Setup writes only ~/.config/mnbridge/bridge.py and config.json. It replaces its own runtime on repeat setup with matching settings. Different settings are refused. To reconfigure, preserve the whole existing directory under a new backup name, then initialize again. Restore that backup to roll back. Keep both endpoints on the same revision. Previous notification scripts, SSH files and startup hooks are untouched. Switch the calling workflow to the send command above after verification. Do not run both senders for one notice. Internal receive and deliver commands are for transport only.
