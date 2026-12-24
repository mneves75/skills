#!/usr/bin/env python3
"""Run one council member on Antigravity (`agy`) as a prompt-only reviewer.

Python 3.11+, standard library only.

Usage: agy_member.py --model MODEL [--effort LEVEL] --runtime DIR --prompt PF --reply RF --log LOG
                     [--timeout 300] [--agy agy]

Boundary (the same one autoreview's agy engine uses):
- the prompt goes over stdin as stream-json NDJSON, never argv;
- `--sandbox`, `--disable-slash-commands` and a session-only `--settings` file with
  `toolPermission: strict` and every tool denied (read_file, command, write_file, read_url,
  search_web, mcp, unsandboxed). Agy 1.5.30 denies read_file even when allowed in strict mode,
  so the prompt must carry every file the member needs;
- an empty workspace and an ephemeral isolated HOME (`TemporaryDirectory`, removed on exit) holding
  only explicit auth staging (macOS login Keychains symlink, portable OAuth token file when present,
  and default gcloud ADC file when `AGY_ADC_AUTH` is enabled without `GOOGLE_APPLICATION_CREDENTIALS`),
  so no user hooks, plugins, MCP servers, global rules or repository instructions load.
A reply is accepted only if every init is strict, every tool or subagent step ends denied by the
permission check (anything else, including an execution error, is a breach), no denied
action cut the turn short, and the final status is SUCCESS with a non-empty response.
Exit codes: 0 ok, 2 boundary violation or unusable reply, 3 agy failed or timed out.
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SETTINGS = {
    "agentMode": "",
    "allowNonWorkspaceAccess": False,
    "enableTerminalSandbox": True,
    "toolPermission": "strict",
    "permissions": {"allow": [], "deny": ["command(*)", "write_file(*)", "read_file(*)", "read_url(*)",
                                          "search_web(*)", "mcp(*)", "unsandboxed(*)"]},
}


def _is_external_path(workspace: Path, candidate: Path) -> bool:
    """Return True when candidate resolves outside workspace."""
    try:
        resolved = candidate.resolve()
        ws_resolved = workspace.resolve()
    except OSError:
        return False
    return not resolved.is_relative_to(ws_resolved)


def _stage_isolated_home(raiz: Path, ws: Path) -> tuple[Path, dict[str, str]]:
    """Build an isolated HOME with explicit external auth staging and auto-update disabled."""
    home = raiz / "home"
    xdg_config = home / ".config"
    xdg_data = home / ".local" / "share"
    xdg_config.mkdir(parents=True, mode=0o700)
    xdg_data.mkdir(parents=True, mode=0o700)
    real_home = Path.home()

    chaves = real_home / "Library" / "Keychains"
    if sys.platform == "darwin" and chaves.is_dir() and _is_external_path(ws, chaves):
        lib_dir = home / "Library"
        lib_dir.mkdir(mode=0o700, exist_ok=True)
        (lib_dir / "Keychains").symlink_to(chaves)

    # Portable file-based OAuth token (used on Linux over SSH and headless hosts).
    oauth_src = real_home / ".gemini" / "antigravity-cli" / "antigravity-oauth-token"
    if oauth_src.is_file() and _is_external_path(ws, oauth_src):
        oauth_dst_dir = home / ".gemini" / "antigravity-cli"
        oauth_dst_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
        oauth_dst = oauth_dst_dir / "antigravity-oauth-token"
        oauth_dst.write_bytes(oauth_src.read_bytes())
        oauth_dst.chmod(0o600)

    allow_env = (
        "PATH", "LANG", "LC_ALL", "TMPDIR", "TERM", "USER", "LOGNAME", "SHELL",
        "AGY_ADC_AUTH", "GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION",
        "CLOUDSDK_CORE_PROJECT", "GOOGLE_APPLICATION_CREDENTIALS",
    )
    env = {k: v for k, v in os.environ.items() if k in allow_env}
    env.update(
        HOME=str(home),
        USERPROFILE=str(home),
        XDG_CONFIG_HOME=str(xdg_config),
        XDG_DATA_HOME=str(xdg_data),
        NO_COLOR="1",
        AGY_CLI_DISABLE_AUTO_UPDATE="true",
    )

    adc_enabled = env.get("AGY_ADC_AUTH", "").strip().lower() in {"1", "true", "yes", "on"}
    if adc_enabled and not env.get("GOOGLE_APPLICATION_CREDENTIALS"):
        adc_base = Path(os.environ["APPDATA"]) if sys.platform == "win32" and os.environ.get("APPDATA") else real_home / ".config"
        adc_src = adc_base / "gcloud" / "application_default_credentials.json"
        if adc_src.is_file() and _is_external_path(ws, adc_src):
            adc_dst_dir = xdg_config / "gcloud"
            adc_dst_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
            adc_dst = adc_dst_dir / "application_default_credentials.json"
            adc_dst.write_bytes(adc_src.read_bytes())
            adc_dst.chmod(0o600)
            env["GOOGLE_APPLICATION_CREDENTIALS"] = str(adc_dst)

    return home, env


def _step_was_denied(estado: str, msg: str) -> bool:
    if estado == "DENIED":
        return True
    lowered = msg.strip().lower()
    return estado == "ERROR" and lowered.startswith("permission check failed") and "permission denied" in lowered


def _record_step_update(
    st: dict,
    etapas: dict[int, tuple[str, str, str]],
    ferramentas: list[str],
    sintetico: int,
) -> tuple[bool, int]:
    """Update tracked tool/subagent step states; return (ok, next_synthetic_index)."""
    step_type = st.get("step_type")
    e_sub = step_type == "subagent" or st.get("subagent_info") is not None
    if e_sub or step_type == "tool":
        nome = "subagent" if e_sub else st.get("tool_name")
        estado = st.get("state")
        if not isinstance(nome, str) or not isinstance(estado, str):
            print("agy: etapa de ferramenta malformada", file=sys.stderr)
            return False, sintetico

        info = st.get("tool_info") if isinstance(st.get("tool_info"), dict) else {}
        erro = info.get("error") if isinstance(info.get("error"), dict) else (st.get("error") or {})
        msg = erro.get("message") if isinstance(erro, dict) else ""
        idx = st.get("step_index")
        if not isinstance(idx, int) or isinstance(idx, bool):
            idx, sintetico = sintetico, sintetico - 1
        etapas[idx] = (nome, estado, msg if isinstance(msg, str) else "")
        ferramentas.append(f"{nome}:{estado}")
        return True, sintetico

    if step_type == "finish" and st.get("state") == "DONE":
        raw_idx = st.get("step_index")
        if isinstance(raw_idx, int) and not isinstance(raw_idx, bool):
            prior = etapas.get(raw_idx)
            if prior is not None and prior[0] == "finish" and prior[1] == "ACTIVE":
                etapas.pop(raw_idx, None)
    return True, sintetico


def _validate_and_write_reply(out: str, reply_path: Path) -> int:
    """Verify strict permission mode and write a valid final response."""
    estrito, viu_init, final, ferramentas = True, False, None, []
    etapas: dict[int, tuple[str, str, str]] = {}
    sintetico = -1
    for linha in out.splitlines():
        if not linha.strip():
            continue
        try:
            ev = json.loads(linha)
        except json.JSONDecodeError:
            print(f"agy: linha não JSON: {linha[:200]}", file=sys.stderr)
            return 2
        if not isinstance(ev, dict):
            print("agy: evento com formato inesperado", file=sys.stderr)
            return 2
        tipo = ev.get("event")
        if tipo == "init":
            viu_init = True
            estrito = estrito and (ev.get("init") or {}).get("permission_mode") == "strict"
        elif tipo == "step_update":
            st = ev.get("step_update") or {}
            ok, sintetico = _record_step_update(st, etapas, ferramentas, sintetico)
            if not ok:
                return 2
        elif tipo == "result":
            final = ev.get("result")

    violacoes = [f"{nome}:{estado}" for nome, estado, msg in etapas.values() if not _step_was_denied(estado, msg)]
    if not (viu_init and estrito):
        print("agy: não começou em modo de permissão strict", file=sys.stderr)
        return 2
    if violacoes:
        print(f"agy: limite violado: {violacoes}", file=sys.stderr)
        return 2
    if not isinstance(final, dict) or final.get("status") != "SUCCESS":
        print(f"agy: resultado ausente ou sem sucesso: {str(final)[:200]}", file=sys.stderr)
        return 3
    if final.get("denied_actions"):
        print("agy: ferramenta negada encerrou a resposta antes do fim", file=sys.stderr)
        return 2
    resposta = final.get("response")
    if not isinstance(resposta, str) or not resposta.strip():
        print("agy: resposta vazia", file=sys.stderr)
        return 2
    reply_path.write_text(resposta.strip() + "\n", encoding="utf-8")
    print("ferramentas tentadas:", ", ".join(ferramentas) or "nenhuma", file=sys.stderr)
    return 0


def _to_text(chunk) -> str:
    if isinstance(chunk, bytes):
        return chunk.decode("utf-8", errors="replace")
    return chunk or ""


def _close_streams(proc: subprocess.Popen) -> None:
    for stream in (proc.stdin, proc.stdout, proc.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--effort")
    ap.add_argument("--runtime", required=True, help="private dir for the empty workspace and HOME")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--reply", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--agy", default="agy")
    a = ap.parse_args()
    if a.timeout <= 0:
        print("agy: timeout inválido", file=sys.stderr)
        return 2

    deadline = time.monotonic() + a.timeout
    os.umask(0o077)
    texto = Path(a.prompt).read_text(encoding="utf-8")
    entrada = json.dumps({"event": "user", "message": {"content": texto}}, separators=(",", ":")) + "\n"
    runtime_dir = Path(a.runtime).resolve()
    runtime_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    print_timeout = max(1, a.timeout - 10) if a.timeout > 1 else 1
    proc = None
    pgid = None

    def _kill_group(sig):
        target_pgid = pgid if pgid is not None else (proc.pid if proc is not None else None)
        if target_pgid is None:
            return
        killed_group = False
        try:
            os.killpg(target_pgid, sig)
            killed_group = True
        except (ProcessLookupError, PermissionError):
            pass
        if not killed_group and proc is not None and proc.poll() is None:
            try:
                proc.send_signal(sig)
            except OSError:
                pass

    def _reap_child():
        if proc is None:
            return
        _kill_group(signal.SIGKILL)
        _close_streams(proc)
        if proc.poll() is None:
            try:
                proc.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                pass

    def _on_signal(signum, _frame):
        _kill_group(signal.SIGKILL)
        sys.exit(128 + signum)

    prev_term = signal.signal(signal.SIGTERM, _on_signal)
    prev_int = signal.signal(signal.SIGINT, _on_signal)
    prev_hup = None
    if hasattr(signal, "SIGHUP") and signal.getsignal(signal.SIGHUP) is not signal.SIG_IGN:
        prev_hup = signal.signal(signal.SIGHUP, _on_signal)

    def _abort_timeout(out="", err=""):
        rem = deadline - time.monotonic()
        _kill_group(signal.SIGTERM)
        if rem > 0.02:
            grace_timeout = max(0.01, min(1.0, rem * 0.6))
            try:
                more_out, more_err = proc.communicate(timeout=grace_timeout)
                if more_out is not None:
                    out = _to_text(more_out)
                if more_err is not None:
                    err = _to_text(more_err)
                _kill_group(signal.SIGKILL)
                Path(a.log).write_text(out + "\n--- stderr\n" + err, encoding="utf-8")
                print("agy: tempo esgotado", file=sys.stderr)
                return 3
            except subprocess.TimeoutExpired as grace_exc:
                if grace_exc.stdout is not None:
                    out = _to_text(grace_exc.stdout)
                if grace_exc.stderr is not None:
                    err = _to_text(grace_exc.stderr)
        _kill_group(signal.SIGKILL)
        final_wait = max(0.01, deadline - time.monotonic())
        try:
            tail_out, tail_err = proc.communicate(timeout=final_wait)
            if tail_out is not None:
                out = _to_text(tail_out)
            if tail_err is not None:
                err = _to_text(tail_err)
        except subprocess.TimeoutExpired as final_exc:
            if final_exc.stdout is not None:
                out = _to_text(final_exc.stdout)
            if final_exc.stderr is not None:
                err = _to_text(final_exc.stderr)
            _close_streams(proc)
            try:
                proc.wait(timeout=0.05)
            except subprocess.TimeoutExpired:
                pass
        Path(a.log).write_text(out + "\n--- stderr\n" + err, encoding="utf-8")
        print("agy: tempo esgotado", file=sys.stderr)
        return 3

    try:
        with tempfile.TemporaryDirectory(prefix="agy-member.", dir=runtime_dir) as raw_raiz:
            raiz = Path(raw_raiz).resolve()
            ws = raiz / "workspace"
            ws.mkdir()
            _home, env = _stage_isolated_home(raiz, ws)
            ajustes = raiz / "settings.json"
            ajustes.write_text(json.dumps(SETTINGS), encoding="utf-8")
            cmd = [a.agy, "--disable-slash-commands", "--sandbox", "--settings", str(ajustes),
                   "--input-format", "stream-json", "--output-format", "stream-json",
                   "--model", a.model, "--print-timeout", f"{print_timeout}s"]
            if a.effort:
                cmd += ["--effort", a.effort]
            cmd += ["--print", ""]
            try:
                try:
                    proc = subprocess.Popen(cmd, cwd=ws, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                                            start_new_session=True)
                except OSError as exc:
                    print(f"agy: falha ao iniciar '{a.agy}': {exc}", file=sys.stderr)
                    return 3
                pgid = proc.pid
                rem_after_launch = deadline - time.monotonic()
                if rem_after_launch <= 0:
                    return _abort_timeout()
                reserve = min(2.0, rem_after_launch * 0.35)
                comm_timeout = max(0.01, rem_after_launch - reserve)
                try:
                    out, err = proc.communicate(entrada, timeout=comm_timeout)
                except subprocess.TimeoutExpired as exc:
                    return _abort_timeout(_to_text(exc.stdout), _to_text(exc.stderr))
                if time.monotonic() > deadline:
                    Path(a.log).write_text(out + "\n--- stderr\n" + err, encoding="utf-8")
                    print("agy: tempo esgotado", file=sys.stderr)
                    return 3
                Path(a.log).write_text(out + "\n--- stderr\n" + err, encoding="utf-8")
                if proc.returncode != 0:
                    print(f"agy: saiu com {proc.returncode}", file=sys.stderr)
                    return 3
                return _validate_and_write_reply(out, Path(a.reply))
            finally:
                _reap_child()
    finally:
        if prev_term is not None:
            signal.signal(signal.SIGTERM, prev_term)
        if prev_int is not None:
            signal.signal(signal.SIGINT, prev_int)
        if prev_hup is not None:
            signal.signal(signal.SIGHUP, prev_hup)


if __name__ == "__main__":
    sys.exit(main())
