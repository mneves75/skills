#!/usr/bin/env python3
"""
SRS Database Manager for mneves-teach-back-srs skill.

Manages a per-project SQLite database with SM-2 spaced repetition scheduling.
Python 3.11+, standard library only.
Stores cards generated from teach-back sessions, tracks reviews, and schedules
future reviews based on recall quality.

Usage:
    python srs_db.py init                          # Create DB in .ai-learn/srs.db
    python srs_db.py add-card --question Q --answer A [--context path] [--tags t1,t2] [--session-id N]
    python srs_db.py add-session --topic T --summary S --gaps N --cards N
    python srs_db.py due                           # List cards due for review
    python srs_db.py review --card-id ID --quality Q  # Record review (quality 0-5)
    python srs_db.py stats                         # Show learning statistics
    python srs_db.py cards [--topic T] [--session-id N]  # List cards with filters
    python srs_db.py sessions                      # List all teach-back sessions
    python srs_db.py export [--format md|csv] [--output FILE]  # Export cards; FILE keeps controls (formula-cell ' stays)
"""

import argparse
import json
import math
import os
import re
import sqlite3
import stat
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DB_DIR = ".ai-learn"
# C0 except tab and newline, DEL, and C1: a terminal may act on them (ESC, CSI, OSC, BEL).
TERMINAL_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
DB_NAME = "srs.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    summary TEXT,
    gaps_found INTEGER DEFAULT 0,
    cards_generated INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    context TEXT,
    tags TEXT,
    difficulty TEXT CHECK(difficulty IN ('easy', 'medium', 'hard')) DEFAULT 'medium',
    session_id INTEGER REFERENCES sessions(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    -- SM-2 scheduling fields
    ease_factor REAL NOT NULL DEFAULT 2.5,
    interval_days INTEGER NOT NULL DEFAULT 0,
    repetitions INTEGER NOT NULL DEFAULT 0,
    next_review TEXT NOT NULL DEFAULT (datetime('now')),
    deleted_at TEXT
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id INTEGER NOT NULL REFERENCES cards(id),
    quality INTEGER NOT NULL CHECK(quality BETWEEN 0 AND 5),
    reviewed_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_cards_next_review ON cards(next_review)
    WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_cards_session ON cards(session_id);
CREATE INDEX IF NOT EXISTS idx_reviews_card ON reviews(card_id);
"""


def show(text: str) -> None:
    """Print text that may hold stored card or session data, with control characters made visible."""
    print(TERMINAL_CONTROL.sub(lambda m: f"\\x{ord(m.group()):02x}", text))


def get_db_path() -> Path:
    """Resolve DB path relative to current working directory."""
    return Path.cwd() / DB_DIR / DB_NAME


class SrsError(Exception):
    """A user-facing failure; the CLI prints it and exits with status 1."""


def check_private(path: Path, *, directory: bool = False) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    expected = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not expected:
        raise SrsError(f"Unsafe SRS path {path}. Use a real directory and unlinked regular files.")
    if os.name == "posix" and (info.st_uid != os.geteuid() or info.st_mode & 0o077):
        mode = "700" if directory else "600"
        raise SrsError(f"SRS path {path} must be owned by you and private. Set its permissions to {mode}.")
    return True


def check_database(path: Path) -> bool:
    exists = check_private(path)
    for suffix in ("-journal", "-wal", "-shm"):
        check_private(path.with_name(path.name + suffix))
    return exists


def connect() -> sqlite3.Connection:
    """Connect to the SRS database."""
    path = get_db_path()
    if not check_private(path.parent, directory=True) or not check_database(path):
        raise SrsError(f"Database not found at {path}. Run 'init' first.")
    conn = sqlite3.connect(f"{path.as_uri()}?mode=rw", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> Path:
    """Create database directory and schema."""
    db_path = get_db_path()
    try:
        db_path.parent.mkdir(mode=0o700)
    except FileExistsError:
        pass
    check_private(db_path.parent, directory=True)
    exists = check_database(db_path)

    # Add .gitignore to keep learning data out of repo
    gitignore = db_path.parent / ".gitignore"
    try:
        with gitignore.open("x", encoding="utf-8") as ignore:
            ignore.write("*\n!.gitignore\n")
    except FileExistsError:
        if not stat.S_ISREG(gitignore.lstat().st_mode):
            raise SrsError(f"Unsafe SRS path {gitignore}. Use a regular .gitignore file.")

    if not exists:
        try:
            os.close(os.open(db_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        except FileExistsError:
            check_private(db_path)

    conn = sqlite3.connect(f"{db_path.as_uri()}?mode=rw", uri=True)
    conn.executescript(SCHEMA)
    conn.close()
    print(f"Initialized SRS database at {db_path}")
    return db_path


def sm2_update(
    quality: int,
    repetitions: int,
    ease_factor: float,
    interval_days: int,
) -> tuple[int, float, int]:
    """
    SM-2 algorithm: compute next repetitions, ease_factor, interval.

    Quality scale:
        0 - Complete blackout
        1 - Wrong, but recognized answer when shown
        2 - Wrong, but answer felt familiar
        3 - Correct with serious difficulty
        4 - Correct with some hesitation
        5 - Perfect, instant recall

    Returns (new_repetitions, new_ease_factor, new_interval_days).
    """
    new_ef = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ef = max(1.3, new_ef)

    if quality >= 3:
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = round(interval_days * new_ef)
        new_reps = repetitions + 1
    else:
        new_reps = 0
        new_interval = 1

    return new_reps, new_ef, new_interval


def add_session(topic: str, summary: str = "", gaps: int = 0, cards: int = 0) -> int:
    """Record a teach-back session. Returns session ID."""
    conn = connect()
    cur = conn.execute(
        "INSERT INTO sessions (topic, summary, gaps_found, cards_generated) VALUES (?, ?, ?, ?)",
        (topic, summary, gaps, cards),
    )
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    show(f"Session #{session_id} recorded: {topic}")
    return session_id


def add_card(
    question: str,
    answer: str,
    context: str = "",
    tags: str = "",
    difficulty: str = "medium",
    session_id: int | None = None,
) -> int:
    """Add a flashcard. Returns card ID."""
    conn = connect()
    cur = conn.execute(
        """INSERT INTO cards (question, answer, context, tags, difficulty, session_id)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (question, answer, context, tags, difficulty, session_id),
    )
    conn.commit()
    card_id = cur.lastrowid
    conn.close()
    show(f"Card #{card_id} added: {question[:60]}...")
    return card_id


def get_due_cards(limit: int = 20) -> list[dict]:
    """Get cards due for review (next_review <= now)."""
    conn = connect()
    rows = conn.execute(
        """SELECT id, question, answer, context, tags, difficulty,
                  ease_factor, interval_days, repetitions, next_review
           FROM cards
           WHERE deleted_at IS NULL AND next_review <= datetime('now')
           ORDER BY next_review ASC
           LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def record_review(card_id: int, quality: int) -> dict:
    """Record a review and update SM-2 scheduling. Returns updated card info."""
    conn = connect()
    # Take the write lock before reading the schedule: a concurrent review then waits (up to the
    # connection's busy timeout) and reads this review's result instead of overwriting it.
    conn.execute("BEGIN IMMEDIATE")
    card = conn.execute(
        "SELECT * FROM cards WHERE id = ? AND deleted_at IS NULL", (card_id,)
    ).fetchone()
    if not card:
        conn.rollback()
        conn.close()
        raise SrsError(f"Card #{card_id} not found.")

    new_reps, new_ef, new_interval = sm2_update(
        quality, card["repetitions"], card["ease_factor"], card["interval_days"]
    )
    next_dt = datetime.now(timezone.utc) + timedelta(days=new_interval)
    next_review = next_dt.strftime("%Y-%m-%d %H:%M:%S")

    conn.execute(
        """UPDATE cards
           SET repetitions = ?, ease_factor = ?, interval_days = ?, next_review = ?
           WHERE id = ?""",
        (new_reps, new_ef, new_interval, next_review, card_id),
    )
    conn.execute(
        "INSERT INTO reviews (card_id, quality) VALUES (?, ?)", (card_id, quality)
    )
    conn.commit()
    conn.close()

    return {
        "card_id": card_id,
        "quality": quality,
        "new_interval_days": new_interval,
        "new_ease_factor": round(new_ef, 2),
        "next_review": next_review,
        "repetitions": new_reps,
    }


def get_stats() -> dict:
    """Get learning statistics."""
    conn = connect()

    total = conn.execute(
        "SELECT COUNT(*) FROM cards WHERE deleted_at IS NULL"
    ).fetchone()[0]
    due = conn.execute(
        "SELECT COUNT(*) FROM cards WHERE deleted_at IS NULL AND next_review <= datetime('now')"
    ).fetchone()[0]
    mastered = conn.execute(
        "SELECT COUNT(*) FROM cards WHERE deleted_at IS NULL AND repetitions >= 5 AND ease_factor >= 2.5"
    ).fetchone()[0]
    struggling = conn.execute(
        "SELECT COUNT(*) FROM cards WHERE deleted_at IS NULL AND ease_factor < 1.8"
    ).fetchone()[0]
    sessions_count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    reviews_count = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]

    avg_ef = conn.execute(
        "SELECT AVG(ease_factor) FROM cards WHERE deleted_at IS NULL"
    ).fetchone()[0]

    today_reviews = conn.execute(
        "SELECT COUNT(*) FROM reviews WHERE date(reviewed_at) = date('now')"
    ).fetchone()[0]

    upcoming_7d = conn.execute(
        """SELECT COUNT(*) FROM cards
           WHERE deleted_at IS NULL
             AND next_review > datetime('now')
             AND next_review <= datetime('now', '+7 days')"""
    ).fetchone()[0]

    # Next scheduled review
    next_due = conn.execute(
        """SELECT next_review FROM cards
           WHERE deleted_at IS NULL AND next_review > datetime('now')
           ORDER BY next_review ASC LIMIT 1"""
    ).fetchone()

    conn.close()

    return {
        "total_cards": total,
        "due_now": due,
        "mastered": mastered,
        "struggling": struggling,
        "sessions": sessions_count,
        "total_reviews": reviews_count,
        "today_reviews": today_reviews,
        "upcoming_7d": upcoming_7d,
        "avg_ease_factor": round(avg_ef, 2) if avg_ef else None,
        "next_scheduled": next_due[0] if next_due else None,
    }


def list_cards(
    topic: str | None = None, session_id: int | None = None
) -> list[dict]:
    """List active cards, filtered by topic text or session ID."""
    conn = connect()
    if session_id is not None:
        rows = conn.execute(
            """SELECT id, question, answer, context, tags, difficulty,
                      ease_factor, interval_days, repetitions, next_review
               FROM cards
               WHERE deleted_at IS NULL AND session_id = ?
               ORDER BY created_at DESC""",
            (session_id,),
        ).fetchall()
    elif topic:
        rows = conn.execute(
            """SELECT id, question, answer, context, tags, difficulty,
                      ease_factor, interval_days, repetitions, next_review
               FROM cards
               WHERE deleted_at IS NULL
                 AND (tags LIKE ? OR context LIKE ? OR question LIKE ?)
               ORDER BY created_at DESC""",
            (f"%{topic}%", f"%{topic}%", f"%{topic}%"),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT id, question, answer, context, tags, difficulty,
                      ease_factor, interval_days, repetitions, next_review
               FROM cards WHERE deleted_at IS NULL
               ORDER BY created_at DESC"""
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def list_sessions() -> list[dict]:
    """List all teach-back sessions."""
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM sessions ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def csv_cell(value: str | None) -> str:
    """Quote one CSV text cell; a leading formula character gets a ' so spreadsheets show it as text."""
    text = value or ""
    if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
        text = "'" + text
    return '"' + text.replace('"', '""') + '"'


def export_cards(fmt: str = "md") -> str:
    """Export all active cards in markdown or CSV format."""
    cards = list_cards()
    if fmt == "csv":
        lines = ["question,answer,context,tags,difficulty,ease_factor,interval_days,repetitions"]
        for c in cards:
            # Scheduling columns come from a database file that may not be ours, and SQLite keeps text in a
            # REAL/INTEGER column: write only real numbers, never raw values that could add cells, rows or formulas.
            ease, interval, reps = c["ease_factor"], c["interval_days"], c["repetitions"]
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (ease, interval, reps)):
                raise SrsError(f"Card #{c['id']} has non-numeric scheduling fields; refusing to export.")
            # Integers stay exact (no float round-trip); a REAL must be finite, and whole where a count is due.
            whole = all(isinstance(v, int) or (math.isfinite(v) and v.is_integer()) for v in (interval, reps))
            if not math.isfinite(ease) or not whole:
                raise SrsError(f"Card #{c['id']} has non-finite or fractional scheduling fields; refusing to export.")
            numbers = (float(ease), int(interval), int(reps))
            text = ",".join(csv_cell(c[k]) for k in ("question", "answer", "context", "tags", "difficulty"))
            lines.append(f"{text},{numbers[0]},{numbers[1]},{numbers[2]}")
        return "\n".join(lines)
    else:
        lines = ["# SRS Cards Export\n"]
        for c in cards:
            lines.append(f"## Card #{c['id']}")
            lines.append(f"**Q:** {c['question']}")
            lines.append(f"**A:** {c['answer']}")
            if c["context"]:
                lines.append(f"**Context:** `{c['context']}`")
            if c["tags"]:
                lines.append(f"**Tags:** {c['tags']}")
            lines.append(
                f"**Status:** EF={c['ease_factor']:.2f} | "
                f"interval={c['interval_days']}d | reps={c['repetitions']}"
            )
            lines.append("")
        return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="SRS Database Manager")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("init", help="Initialize database")

    p_session = sub.add_parser("add-session", help="Record a teach-back session")
    p_session.add_argument("--topic", required=True)
    p_session.add_argument("--summary", default="")
    p_session.add_argument("--gaps", type=int, default=0)
    p_session.add_argument("--cards", type=int, default=0)

    p_card = sub.add_parser("add-card", help="Add a flashcard")
    p_card.add_argument("--question", required=True)
    p_card.add_argument("--answer", required=True)
    p_card.add_argument("--context", default="")
    p_card.add_argument("--tags", default="")
    p_card.add_argument("--difficulty", default="medium", choices=["easy", "medium", "hard"])
    p_card.add_argument("--session-id", type=int, default=None, dest="session_id")

    sub.add_parser("due", help="List due cards")

    p_review = sub.add_parser("review", help="Record a review")
    p_review.add_argument("--card-id", type=int, required=True, dest="card_id")
    p_review.add_argument("--quality", type=int, required=True, choices=range(6))

    sub.add_parser("stats", help="Show statistics")

    p_cards = sub.add_parser("cards", help="List cards")
    p_cards.add_argument("--topic", default=None)
    p_cards.add_argument("--session-id", type=int, default=None, dest="session_id")

    sub.add_parser("sessions", help="List sessions")

    p_export = sub.add_parser("export", help="Export cards")
    p_export.add_argument("--format", default="md", choices=["md", "csv"], dest="fmt")
    p_export.add_argument("--output", help="new file for the export; keeps control characters, prefixes ' to a formula-like CSV cell (stdout escapes controls)")

    args = parser.parse_args()

    if args.command == "init":
        init_db()
    elif args.command == "add-session":
        add_session(args.topic, args.summary, args.gaps, args.cards)
    elif args.command == "add-card":
        add_card(
            args.question, args.answer, args.context,
            args.tags, args.difficulty, args.session_id,
        )
    elif args.command == "due":
        cards = get_due_cards()
        if not cards:
            print("No cards due for review.")
        else:
            print(f"{len(cards)} card(s) due:\n")
            for c in cards:
                show(f"  #{c['id']} [{c['difficulty']}] {c['question'][:80]}")
                print(f"    EF={c['ease_factor']:.2f} | interval={c['interval_days']}d | reps={c['repetitions']}")
    elif args.command == "review":
        result = record_review(args.card_id, args.quality)
        print(json.dumps(result, indent=2))
    elif args.command == "stats":
        stats = get_stats()
        print(json.dumps(stats, indent=2))
    elif args.command == "cards":
        cards = list_cards(args.topic, args.session_id)
        if not cards:
            print("No cards found.")
        else:
            for c in cards:
                show(f"  #{c['id']} [{c['difficulty']}] {c['question'][:80]}")
    elif args.command == "sessions":
        sessions = list_sessions()
        if not sessions:
            print("No sessions recorded.")
        else:
            for s in sessions:
                show(f"  #{s['id']} {s['topic']} ({s['gaps_found']} gaps, {s['cards_generated']} cards)")
    elif args.command == "export":
        text = export_cards(args.fmt)
        if args.output is None:
            show(text)
        else:
            try:
                # Owner-only and never replacing: an export copies card text out of the ignored .ai-learn/.
                fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with open(fd, "w", encoding="utf-8", newline="") as f:
                    f.write(text + "\n")
            except OSError as error:
                raise SrsError(f"Cannot write export: {error.strerror}") from None
            show(f"Exported to {args.output}")
    else:
        parser.print_help()


if __name__ == "__main__":
    try:
        main()
    except SrsError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
