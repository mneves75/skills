#!/usr/bin/env python3
"""End-to-end controls for the film scripts, without Remotion or a network.

usage: python3 tests/test_pipeline.py

Synthesizes the music for a 4 s timing, normalises it, muxes it under a
synthetic ffmpeg picture and requires every check to pass; then plants one
violation per check (audio two frames late, yuv444p, a misquoted line, a line
never shown, a low-contrast pair, a seventh colour, a cut off the beat, a cue
kind outside swish/click/hit, malformed MP4 boxes, a non-http(s) capture URL)
and requires each to fail. Needs python3 and ffmpeg/ffprobe on PATH.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
PY = [sys.executable, "-B"]

TIMING = {
    "fps": 60, "bpm": 120, "beatFrames": 30, "durationFrames": 240, "width": 320, "height": 180,
    "scenes": [{"id": "a", "from": 0, "to": 120}, {"id": "b", "from": 120, "to": 240}],
    "cues": [{"frame": 120, "kind": "swish", "scene": "b"}, {"frame": 150, "kind": "click", "key": "x"}],
    "music": {
        "chords": [[57, 60, 64], [53, 57, 60]],
        "sections": [{"from": 0, "to": 6, "voices": ["pad", "kick", "hat", "bass", "arp"]}],
        "final": {"beat": 6, "chord": [57, 60, 64, 69]},
    },
}
THEME = {
    "colours": {"bg": "#0a0a0a", "ink": "#efefec", "accent": "#c8ff38"},
    "text": {"body": ["ink", "bg"], "accent": ["accent", "bg"]},
}
FACTS = [{"id": "f00000001", "text": "Preview first. Approve once.", "link": "https://example.test/"}]
COPY = {"head": {"text": "Approve once.", "fact": "f00000001"}}
SOURCE = 'export const Head = () => <h1>{line("head")}</h1>;\n'

failures: list[str] = []


def run(name: str, args: list[str], expect_ok: bool) -> None:
    result = subprocess.run(args, capture_output=True, text=True, timeout=600)
    ok = result.returncode == 0
    if ok == expect_ok:
        # The check's own last word, so a refusal can be seen to refuse for the planted reason.
        lines = (result.stdout + result.stderr).strip().splitlines()
        said = next((line for line in lines if line.startswith("FAIL")), lines[-1] if lines else "")
        print(f"PASS {name}: exit {result.returncode}: {said[:150]}")
    else:
        failures.append(name)
        print(f"FAIL {name}: exit {result.returncode}, expected {'0' if expect_ok else 'nonzero'}")
        print(result.stdout[-1500:], result.stderr[-1500:], sep="\n")


def write_json(path: Path, value: object) -> Path:
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True, timeout=300)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="motion-film-test-") as tmp:
        root = Path(tmp)
        timing = write_json(root / "timing.json", TIMING)
        size = ["--width", "320", "--height", "180", "--fps", "60", "--seconds", "4"]

        run("music", PY + [str(SCRIPTS / "music.py"), str(timing), str(root)], True)
        run("loudness", PY + [str(SCRIPTS / "loudness.py"), str(root / "mix.wav"), str(root / "mix-norm.wav")], True)
        ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x180:rate=60:duration=4", "-pix_fmt", "yuv420p", "-c:v", "libx264", str(root / "picture.mp4"))
        mux = ["-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-movflags", "+faststart", "-shortest"]
        ffmpeg("-i", str(root / "picture.mp4"), "-i", str(root / "mix-norm.wav"), *mux, str(root / "film.mp4"))
        run("media", PY + [str(SCRIPTS / "check_media.py"), str(root / "film.mp4"), *size, "--audio"], True)
        run("sync", PY + [str(SCRIPTS / "check_sync.py"), str(timing), str(root / "film.mp4"), "--sfx", str(root)], True)
        run("contact sheet", PY + [str(SCRIPTS / "contact.py"), str(root / "film.mp4"), str(root / "contact"), "--every", "0.5"], True)

        # Planted violations: each check must refuse its own failure.
        ffmpeg("-i", str(root / "mix-norm.wav"), "-af", "adelay=33:all=1", str(root / "late.wav"))
        ffmpeg("-i", str(root / "picture.mp4"), "-i", str(root / "late.wav"), *mux, str(root / "late.mp4"))
        run("sync refuses audio two frames (33 ms) late", PY + [str(SCRIPTS / "check_sync.py"), str(timing), str(root / "late.mp4")], False)
        off_grid = json.loads(json.dumps(TIMING))
        off_grid["scenes"][1]["from"] = 121
        run("sync refuses a cut off the beat", PY + [str(SCRIPTS / "check_sync.py"), str(write_json(root / "off.json", off_grid)), str(root / "film.mp4")], False)
        ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x180:rate=60:duration=4", "-pix_fmt", "yuv444p", "-c:v", "libx264", "-movflags", "+faststart", str(root / "444.mp4"))
        run("media refuses yuv444p", PY + [str(SCRIPTS / "check_media.py"), str(root / "444.mp4"), *size], False)
        # The click sits on a kick: the mix alone would pass without it, its own stem does not.
        silent = root / "no-click"
        silent.mkdir()
        no_click = {**TIMING, "cues": [c for c in TIMING["cues"] if c["kind"] != "click"]}
        run("music without the click", PY + [str(SCRIPTS / "music.py"), str(write_json(silent / "timing.json", no_click)), str(silent)], True)
        run("sync refuses a missing click", PY + [str(SCRIPTS / "check_sync.py"), str(timing), str(root / "film.mp4"), "--sfx", str(silent)], False)
        # A cue kind names a stem file: one outside music.py's kinds is refused by name, before any path is built.
        stray = {**TIMING, "cues": [*TIMING["cues"], {"frame": 180, "kind": "../../x"}]}
        sync = subprocess.run(PY + [str(SCRIPTS / "check_sync.py"), str(write_json(root / "stray.json", stray)), str(root / "film.mp4"),
                                    "--sfx", str(root)], capture_output=True, text=True, timeout=300)
        said = sync.stdout + sync.stderr
        ok = sync.returncode != 0 and "unknown cue kind '../../x'" in said and "Traceback" not in said
        print(f"{'PASS' if ok else 'FAIL'} sync refuses a cue kind outside swish, click, hit: exit {sync.returncode}")
        if not ok:
            failures.append("sync refuses a cue kind outside swish, click, hit")
            print(said[-800:])
        # Malformed top-level boxes end the faststart walk: a 64-bit size of 0 used to loop forever,
        # and a size below the header's own length used to walk into the next bytes and find moov there.
        boxes = {
            "largesize 0": (1).to_bytes(4, "big") + b"ftyp" + bytes(8) + (8).to_bytes(4, "big") + b"moov",
            "size 4": (4).to_bytes(4, "big") + (8).to_bytes(4, "big") + b"moov",
            "largesize 12": (1).to_bytes(4, "big") + b"free" + (12).to_bytes(8, "big") + b"moov",
        }
        for label, data in boxes.items():
            (root / f"box-{label}.mp4").write_bytes(data)
        walk = ("import sys; sys.path.insert(0, sys.argv[1]); import check_media; "
                "print(' '.join(str(check_media.faststart(p)) for p in sys.argv[2:]))")
        cases = [*(str(root / f"box-{label}.mp4") for label in boxes), str(root / "film.mp4"), str(root / "picture.mp4")]
        try:
            walked = subprocess.run(PY + ["-c", walk, str(SCRIPTS), *cases], capture_output=True, text=True, timeout=20)
            seen = walked.stdout.split()
        except subprocess.TimeoutExpired:
            seen = ["timeout"]
        # film.mp4 was muxed with +faststart, picture.mp4 without: the controls keep their answers.
        ok = seen == ["False"] * len(boxes) + ["True", "False"]
        print(f"{'PASS' if ok else 'FAIL'} faststart ends on malformed boxes ({', '.join(boxes)}; controls True, False): {' '.join(seen)}")
        if not ok:
            failures.append("faststart ends on malformed boxes")
        # A kick expected on frame 0 over silence: the strongest of nothing is not an attack.
        only_kick = {"fps": 60, "bpm": 120, "scenes": [{"id": "a", "from": 0, "to": 240}], "cues": [],
                     "music": {"sections": [{"from": 0, "to": 1, "voices": ["kick"]}]}}
        ffmpeg("-i", str(root / "picture.mp4"), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", *mux, "-t", "4", str(root / "hush.mp4"))
        run("sync refuses a frame-0 kick over silence",
            PY + [str(SCRIPTS / "check_sync.py"), str(write_json(root / "kick0.json", only_kick)), str(root / "hush.mp4")], False)
        # Truncated audio and silent WAV fail cleanly without tracebacks.
        ffmpeg("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "0.5", str(root / "short.wav"))
        ffmpeg("-i", str(root / "picture.mp4"), "-i", str(root / "short.wav"), "-map", "0:v:0", "-map", "1:a:0",
               "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-movflags", "+faststart", str(root / "short.mp4"))
        trunc = subprocess.run(PY + [str(SCRIPTS / "check_sync.py"), str(timing), str(root / "short.mp4")],
                               capture_output=True, text=True, timeout=300)
        ok = trunc.returncode == 1 and "Traceback" not in (trunc.stdout + trunc.stderr)
        print(f"{'PASS' if ok else 'FAIL'} sync reports truncated audio cleanly without traceback: exit {trunc.returncode}")
        if not ok:
            failures.append("sync reports truncated audio cleanly without traceback")
            print((trunc.stdout + trunc.stderr)[-800:])
        silent_res = subprocess.run(PY + [str(SCRIPTS / "loudness.py"), str(root / "short.wav"), str(root / "short-norm.wav")],
                                    capture_output=True, text=True, timeout=300)
        ok = silent_res.returncode != 0 and "Traceback" not in (silent_res.stdout + silent_res.stderr)
        print(f"{'PASS' if ok else 'FAIL'} loudness refuses silent audio without traceback: exit {silent_res.returncode}")
        if not ok:
            failures.append("loudness refuses silent audio without traceback")
            print((silent_res.stdout + silent_res.stderr)[-800:])
        # Frame 0 alone is white: the first tile of the sheet, stamped 0 s, must be that frame.
        ffmpeg("-f", "lavfi", "-i", "color=black:size=320x180:rate=60:duration=2",
               "-vf", "drawbox=c=white:t=fill:enable='eq(n,0)'", "-pix_fmt", "yuv420p", "-c:v", "libx264", str(root / "first.mp4"))
        run("contact sheet of the white frame", PY + [str(SCRIPTS / "contact.py"), str(root / "first.mp4"), str(root / "first"), "--every", "0.2"], True)
        tile = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(root / "first-01.png"),
                               "-vf", "crop=100:60:150:100,scale=1:1", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                              capture_output=True, check=True, timeout=60).stdout
        if tile and tile[0] > 200:
            print(f"PASS contact sheet's 0 s tile is frame 0 (luma {tile[0]})")
        else:
            failures.append("contact sheet's 0 s tile is frame 0")
            print(f"FAIL contact sheet's 0 s tile is frame 0 (luma {tile[0] if tile else None})")
        # Every other frame dropped after 2 s: the timestamp base still says 60.
        ffmpeg("-i", str(root / "film.mp4"), "-vf", "select=lt(t\\,2)+not(mod(n\\,2))", "-fps_mode", "vfr", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(root / "vfr.mp4"))
        run("media refuses a variable frame rate", PY + [str(SCRIPTS / "check_media.py"), str(root / "vfr.mp4"), *size, "--audio"], False)

        facts = write_json(root / "facts.json", FACTS)
        src = root / "src"
        src.mkdir()
        (src / "Head.tsx").write_text(SOURCE, encoding="utf-8")
        run("facts", PY + [str(SCRIPTS / "check_facts.py"), str(facts), str(write_json(root / "copy.json", COPY)), str(src)], True)
        misquoted = {"head": {"text": "Approve twice.", "fact": "f00000001"}}
        run("facts refuse a misquote", PY + [str(SCRIPTS / "check_facts.py"), str(facts), str(write_json(root / "bad.json", misquoted)), str(src)], False)
        unshown = {**COPY, "tail": {"text": "Preview first.", "fact": "f00000001"}}
        run("facts refuse a line never shown", PY + [str(SCRIPTS / "check_facts.py"), str(facts), str(write_json(root / "unshown.json", unshown)), str(src)], False)
        single = root / "src-single"
        single.mkdir()
        (single / "Head.tsx").write_text(SOURCE.replace('"head"', "'head'"), encoding="utf-8")
        run("facts accept a single-quoted line()", PY + [str(SCRIPTS / "check_facts.py"), str(facts), str(root / "copy.json"), str(single)], True)
        (single / "Tail.tsx").write_text("export const Tail = () => <p>{line('tail')}</p>;\n", encoding="utf-8")
        run("facts refuse a single-quoted unknown id", PY + [str(SCRIPTS / "check_facts.py"), str(facts), str(root / "copy.json"), str(single)], False)
        page = root / "index.html"
        page.write_text("<!doctype html><title>t</title><p>Preview first. Approve once.</p>\n", encoding="utf-8")
        made = subprocess.run(PY + [str(SCRIPTS / "facts.py"), "https://example.test/", str(page)], capture_output=True, text=True, check=True)
        (root / "made.json").write_text(made.stdout, encoding="utf-8")
        check = PY + [str(SCRIPTS / "facts.py"), "--check", str(root / "made.json"), "https://example.test/", str(page)]
        run("facts match their page", check, True)
        page.write_text("<!doctype html><title>t</title><p>Preview first. Approve twice.</p>\n", encoding="utf-8")
        run("facts refuse a page edited since", check, False)
        # Page text is untrusted: a stale or new line holding terminal controls is reported
        # escaped, never as raw ESC/BEL bytes the operator's terminal would act on.
        page.write_text("<!doctype html><title>t</title><p>New \x1b[2J\x1b[H line.</p>\n", encoding="utf-8")
        write_json(root / "hostile.json", [{"id": "f0", "text": "Old \x1b]0;TITLE\x07 line.", "link": ""}])
        hostile = subprocess.run(PY + [str(SCRIPTS / "facts.py"), "--check", str(root / "hostile.json"), "https://example.test/", str(page)],
                                 capture_output=True, text=True, timeout=60)
        said = hostile.stdout + hostile.stderr
        escaped = hostile.returncode == 1 and "\x1b" not in said and "\x07" not in said and said.count("\\x1b") >= 3
        print(f"{'PASS' if escaped else 'FAIL'} facts report hostile page text escaped: exit {hostile.returncode}")
        if not escaped:
            failures.append("facts report hostile page text escaped")
            print(repr(said[-800:]))
        # The extracted JSON escapes DEL and C1 controls too (json escapes only C0), and the
        # loaded text keeps every character.
        page.write_text("<!doctype html><title>t</title><p>A\x7fB\x85C\x9b2JD</p>\n", encoding="utf-8")
        made = subprocess.run(PY + [str(SCRIPTS / "facts.py"), "https://example.test/", str(page)], capture_output=True, text=True, timeout=60)
        raw = [c for c in made.stdout if c == "\x7f" or "\x80" <= c <= "\x9f"]
        collapsed = " ".join("A\x7fB\x85C\x9b2JD".split())  # NEL is whitespace, so it collapses like a space
        kept = any(f["text"] == collapsed for f in json.loads(made.stdout)) if made.returncode == 0 else False
        ok = made.returncode == 0 and not raw and kept
        print(f"{'PASS' if ok else 'FAIL'} facts JSON escapes DEL and C1 and keeps the text: exit {made.returncode}, raw {len(raw)}, kept {kept}")
        if not ok:
            failures.append("facts JSON escapes DEL and C1 and keeps the text")
        # Chrome's stderr can carry page-driven text: capture.py reports it escaped.
        chrome = root / "chrome-stub"
        chrome.write_text("#!/bin/sh\nprintf 'page says \\033]0;TITLE\\007\\033[2J\\n' >&2\nexit 1\n", encoding="utf-8")
        chrome.chmod(0o755)
        shot = subprocess.run(PY + [str(SCRIPTS / "capture.py"), "https://example.test/", str(root / "shots"), "--chrome", str(chrome)],
                              capture_output=True, text=True, timeout=120)
        said = shot.stdout + shot.stderr
        ok = shot.returncode != 0 and "page says" in said and "\x1b" not in said and "\x07" not in said
        print(f"{'PASS' if ok else 'FAIL'} capture reports Chrome's stderr escaped: exit {shot.returncode}")
        if not ok:
            failures.append("capture reports Chrome's stderr escaped")
            print(repr(said[-600:]))
        # capture.py takes only http(s), and hands Chrome the URL after "--" so it can never read as a switch.
        record = root / "chrome-args.txt"
        recorder = root / "chrome-recorder"
        recorder.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{record}'\nexit 1\n", encoding="utf-8")
        recorder.chmod(0o755)
        for url in ("file:///etc/passwd", "javascript:alert(1)", "https:///no-host"):
            record.unlink(missing_ok=True)
            shot = subprocess.run(PY + [str(SCRIPTS / "capture.py"), url, str(root / "shots"), "--chrome", str(recorder)],
                                  capture_output=True, text=True, timeout=60)
            ok = shot.returncode == 2 and "http or https" in shot.stderr and not record.exists()
            print(f"{'PASS' if ok else 'FAIL'} capture refuses {url}: exit {shot.returncode}")
            if not ok:
                failures.append(f"capture refuses {url}")
                print(shot.stdout[-400:], shot.stderr[-400:], sep="\n")
        subprocess.run(PY + [str(SCRIPTS / "capture.py"), "https://example.test/", str(root / "shots"), "--chrome", str(recorder)],
                       capture_output=True, text=True, timeout=60)
        passed = record.read_text(encoding="utf-8").splitlines() if record.exists() else []
        ok = passed[-2:] == ["--", "https://example.test/"]
        print(f"{'PASS' if ok else 'FAIL'} capture passes the URL after --: {passed[-2:]}")
        if not ok:
            failures.append("capture passes the URL after --")

        run("contrast", PY + [str(SCRIPTS / "check_contrast.py"), str(write_json(root / "theme.json", THEME))], True)
        low = json.loads(json.dumps(THEME))
        low["colours"]["grey"] = "#444444"
        low["text"]["faint"] = ["grey", "bg"]
        run("contrast refuses a faint pair", PY + [str(SCRIPTS / "check_contrast.py"), str(write_json(root / "low.json", low))], False)
        many = json.loads(json.dumps(THEME))
        many["colours"].update({f"c{i}": "#ffffff" for i in range(4)})
        run("contrast refuses a seventh colour", PY + [str(SCRIPTS / "check_contrast.py"), str(write_json(root / "many.json", many))], False)

        # build.py runs the project's ESLint (react/jsx-no-literals) before it renders, with a stub
        # npx: a failing lint stops the build there, naming what to install; a passing one lets it go
        # on to the music and the render. Every npx call carries --no, so a missing package fails
        # instead of being downloaded.
        film = root / "build-film"
        film.mkdir()
        page.write_text("<!doctype html><title>t</title><p>Preview first. Approve once.</p>\n", encoding="utf-8")
        made = subprocess.run(PY + [str(SCRIPTS / "facts.py"), "https://example.test/", str(page)], capture_output=True, text=True, check=True)
        (film / "facts.json").write_text(made.stdout, encoding="utf-8")
        fact_id = next(f["id"] for f in json.loads(made.stdout) if "Approve once." in f["text"])
        write_json(film / "copy.json", {"head": {"text": "Approve once.", "fact": fact_id}})
        write_json(film / "timing.json", TIMING)
        write_json(film / "theme.json", THEME)
        build = PY + [str(SCRIPTS / "build.py"), "--composition", "Film", "--site", "https://example.test/", "--page", str(page),
                      "--film", str(film), "--src", str(src), "--out", str(root / "build-out")]
        for lint_exit, name in ((1, "build stops at a failing JSX lint"), (0, "build goes past a passing JSX lint")):
            stub = root / f"bin-{lint_exit}"
            stub.mkdir()
            calls = stub / "calls.txt"
            (stub / "npx").write_text(
                f'#!/bin/sh\necho "$*" >> \'{calls}\'\n[ "$1" = --no ] && shift\n[ "$1" = eslint ] && exit {lint_exit}\nexit 0\n',
                encoding="utf-8")
            (stub / "npx").chmod(0o755)
            env = {**os.environ, "PATH": f"{stub}:{os.environ['PATH']}"}
            result = subprocess.run(build, capture_output=True, text=True, timeout=600, env=env)
            said = result.stdout + result.stderr
            npx = [line.split()[:2] for line in calls.read_text(encoding="utf-8").splitlines()] if calls.exists() else []
            stopped = "jsx literals failed" in said
            went_on = "==> music" in said
            if lint_exit:
                ok = stopped and not went_on and "install eslint" in said and npx == [["--no", "eslint"]]
            else:
                ok = went_on and not stopped and npx == [["--no", "eslint"], ["--no", "remotion"]]
            print(f"{'PASS' if ok else 'FAIL'} {name}: exit {result.returncode}, npx calls {npx}")
            if not ok:
                failures.append(name)
                print(said[-1500:])

        # Regression checks: empty text in copy.json, unknown cue kind without --sfx,
        # rational beat-grid check (fps=60, bpm=140, frame=180), and exact --count 15 sheet.
        empty_copy = write_json(root / "empty-copy.json", {"head": {"text": "", "fact": fact_id}})
        run("facts refuses empty text", PY + [str(SCRIPTS / "check_facts.py"), str(film / "facts.json"), str(empty_copy), str(src)], False)

        bad_cue = json.loads(json.dumps(TIMING))
        bad_cue["cues"].append({"frame": 0, "kind": "boom"})
        run("sync refuses unknown cue kind without --sfx", PY + [str(SCRIPTS / "check_sync.py"), str(write_json(root / "bad-cue.json", bad_cue)), str(root / "film.mp4")], False)

        rational = {
            "fps": 60, "bpm": 140.0, "durationFrames": 360, "width": 320, "height": 180,
            "scenes": [{"id": "a", "from": 0, "to": 180}, {"id": "b", "from": 180, "to": 360}],
            "cues": [{"frame": 180, "kind": "swish"}, {"frame": 180, "kind": "hit"}],
            "music": {"chords": [[57, 60, 64]], "sections": [{"from": 0, "to": 14, "voices": ["kick"]}]},
        }
        rat_dir = root / "rat"
        rat_dir.mkdir()
        rat_timing = write_json(rat_dir / "timing.json", rational)
        run("music at 140 BPM", PY + [str(SCRIPTS / "music.py"), str(rat_timing), str(rat_dir)], True)
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=60:d=6",
             "-i", str(rat_dir / "mix.wav"), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-ar", "48000", "-shortest", str(rat_dir / "rat.mp4")],
            check=True, timeout=120,
        )
        run("sync accepts exact rational 140.0 BPM beat grid", PY + [str(SCRIPTS / "check_sync.py"), str(rat_timing), str(rat_dir / "rat.mp4"), "--sfx", str(rat_dir)], True)
        cnt = subprocess.run(PY + [str(SCRIPTS / "contact.py"), str(rat_dir / "rat.mp4"), str(rat_dir / "thumbs"), "--count", "15", "--per-sheet", "15"],
                             capture_output=True, text=True, timeout=120)
        ok_cnt = cnt.returncode == 0 and "(15 frames from" in cnt.stdout and (rat_dir / "thumbs-01.png").is_file()
        print(f"{'PASS' if ok_cnt else 'FAIL'} contact --count 15 emits 15-frame thumbs-01.png: exit {cnt.returncode}")
        if not ok_cnt:
            failures.append("contact --count 15")
            print(cnt.stdout[-400:], cnt.stderr[-400:], sep="\n")
        # Multi-sheet non-multiple-of-5 per-sheet must leave unused grid slots blank (not overfill).
        part = subprocess.run(PY + [str(SCRIPTS / "contact.py"), str(rat_dir / "rat.mp4"), str(rat_dir / "part"), "--count", "16", "--per-sheet", "6", "--width", "100"],
                              capture_output=True, text=True, timeout=120)
        raw_sheet = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(rat_dir / "part-01.png"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=False, timeout=60,
        )
        # Sheet 1 is 5x2 tiles of 100x56 = 500x112; tile (col 0, row 1) is populated (blue), tile (col 1, row 1) is unused (black).
        w, h = 500, 112
        buf = raw_sheet.stdout
        def px(x: int, y: int) -> tuple[int, int, int]:
            i = (y * w + x) * 3
            return (buf[i], buf[i + 1], buf[i + 2])
        ok_part = (part.returncode == 0 and len(buf) == w * h * 3
                   and px(50, 84)[2] > 150 and px(150, 84) == (0, 0, 0))
        print(f"{'PASS' if ok_part else 'FAIL'} contact --count 16 --per-sheet 6 caps populated tiles at 6 on sheet 1")
        if not ok_part:
            failures.append("contact tile nb_frames cap")
            print(part.stdout[-400:], part.stderr[-400:], f"len={len(buf)}", sep="\n")

    print(f"test_pipeline.py: {len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
