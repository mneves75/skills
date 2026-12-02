#!/usr/bin/env python3
"""Tests for scripts/srs_db.py; Python 3.11+, standard library only.

Run: python3 skills/mneves-teach-back-srs/tests/test_srs_db.py
Each test works in its own temporary directory, so no real .ai-learn database is touched.
"""

import contextlib
import subprocess
import sys
import importlib.util
import io
import os
import sqlite3
import stat
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "srs_db.py"


def load_srs():
    spec = importlib.util.spec_from_file_location("srs_db", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ConcurrentReviews(unittest.TestCase):
    def setUp(self):
        self.srs = load_srs()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)  # srs_db.py keeps its database under the working directory
        with contextlib.redirect_stdout(io.StringIO()):
            self.srs.init_db()
            self.card = self.srs.add_card("Overlapping question?", "Answer.")
            self.control = self.srs.add_card("Sequential question?", "Answer.")

    def state(self, card_id):
        conn = sqlite3.connect(str(self.srs.get_db_path()))
        try:
            card = conn.execute(
                "SELECT repetitions, interval_days, ease_factor FROM cards WHERE id = ?", (card_id,)
            ).fetchone()
            reviews = conn.execute("SELECT COUNT(*) FROM reviews WHERE card_id = ?", (card_id,)).fetchone()[0]
        finally:
            conn.close()
        return card, reviews

    def test_two_overlapping_reviews_advance_like_two_in_a_row(self):
        self.srs.record_review(self.control, 4)
        self.srs.record_review(self.control, 4)
        expected = self.state(self.control)

        # Each review, once it has read the card, waits up to 1 s for the other to read it too. A
        # review that reads before it holds the write lock then computes from a state the other
        # review replaces; one that locks first makes the other wait, and the barrier times out.
        both_read = threading.Barrier(2, timeout=1)
        sm2_update = self.srs.sm2_update

        def paced(*args):
            with contextlib.suppress(threading.BrokenBarrierError):
                both_read.wait()
            return sm2_update(*args)

        self.srs.sm2_update = paced
        errors = []

        def review():
            try:
                self.srs.record_review(self.card, 4)
            except Exception as error:
                errors.append(error)

        threads = [threading.Thread(target=review) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
        self.assertFalse(any(thread.is_alive() for thread in threads), "a review never finished")
        self.assertEqual(errors, [])
        self.assertEqual(self.state(self.card), expected)


class ErrorsAreExceptions(unittest.TestCase):
    """Library calls raise SrsError; only the CLI turns it into a message and exit status 1."""

    def setUp(self):
        self.srs = load_srs()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.tmp = tmp.name

    def test_missing_database_raises(self):
        with self.assertRaisesRegex(self.srs.SrsError, "Run 'init' first"):
            self.srs.connect()

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_private_permissions_and_legacy_migration(self):
        db = self.srs.get_db_path()
        previous = os.umask(0)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                self.srs.init_db()
        finally:
            os.umask(previous)
        self.assertEqual(stat.S_IMODE(db.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(db.stat().st_mode), 0o600)
        with contextlib.redirect_stdout(io.StringIO()):
            self.srs.add_card("Preserve this question?", "Yes.")

        for path, legacy_mode, private_mode in ((db.parent, 0o755, 0o700), (db, 0o644, 0o600)):
            with self.subTest(path=path):
                path.chmod(legacy_mode)
                with self.assertRaisesRegex(self.srs.SrsError, "must be owned by you and private"):
                    self.srs.connect()
                with self.assertRaises(self.srs.SrsError):
                    self.srs.init_db()
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), legacy_mode)
                path.chmod(private_mode)
        self.assertEqual(self.srs.list_cards()[0]["question"], "Preserve this question?")

    def test_linked_state_directory_is_rejected_for_both_entry_points(self):
        db = self.srs.get_db_path()
        local = Path(self.tmp) / "unrelated"
        local.mkdir(mode=0o700)
        db.parent.symlink_to(local, target_is_directory=True)
        for action in (self.srs.init_db, self.srs.connect):
            with self.subTest(action=action.__name__), self.assertRaisesRegex(self.srs.SrsError, "Unsafe SRS path"):
                action()
        self.assertEqual(list(local.iterdir()), [])

    def test_linked_database_and_sidecars_are_rejected(self):
        db = self.srs.get_db_path()
        with contextlib.redirect_stdout(io.StringIO()):
            self.srs.init_db()
        local = Path(self.tmp) / "unrelated.txt"
        local.write_text("keep this", encoding="utf-8")
        for suffix in ("-journal", "-wal", "-shm", ""):
            with self.subTest(suffix=suffix):
                artifact = db.with_name(db.name + suffix)
                artifact.unlink(missing_ok=True)
                artifact.symlink_to(local)
                for action in (self.srs.init_db, self.srs.connect):
                    with self.assertRaisesRegex(self.srs.SrsError, "Unsafe SRS path"):
                        action()
                self.assertEqual(local.read_text(encoding="utf-8"), "keep this")
                artifact.unlink()

    def test_missing_card_raises_and_keeps_the_database_usable(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.srs.init_db()
        with self.assertRaisesRegex(self.srs.SrsError, "Card #999 not found"):
            self.srs.record_review(999, 4)
        with contextlib.redirect_stdout(io.StringIO()):
            card = self.srs.add_card("Still writable?", "Yes.")
        self.assertEqual(self.srs.record_review(card, 4)["repetitions"], 1)

    def test_cli_reports_errors_with_exit_status_1(self):
        for argv, message in ((["stats"], "Run 'init' first"), (["review", "--card-id", "999", "--quality", "4"], "Card #999 not found")):
            if argv[0] == "review":
                subprocess.run([sys.executable, str(SCRIPT), "init"], cwd=self.tmp, check=True, capture_output=True)
            done = subprocess.run([sys.executable, str(SCRIPT), *argv], cwd=self.tmp, capture_output=True, text=True)
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn(message, done.stderr)
            self.assertNotIn("Traceback", done.stderr)


class CsvExport(unittest.TestCase):
    def setUp(self):
        self.srs = load_srs()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        with contextlib.redirect_stdout(io.StringIO()):
            self.srs.init_db()

    def rows(self):
        import csv
        return list(csv.DictReader(io.StringIO(self.srs.export_cards("csv"))))

    def test_formula_cells_are_neutralised(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.srs.add_card('=HYPERLINK("http://x","y")', "+1+1", context="@SUM(A1)", tags="-2,\tx")
        row = self.rows()[0]
        for field in ("question", "answer", "context", "tags"):
            self.assertTrue(row[field].startswith("'"), (field, row[field]))
        self.assertEqual(row["question"], '\'=HYPERLINK("http://x","y")')

    def test_ordinary_cells_are_unchanged(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.srs.add_card('What is "SM-2"?', "A schedule, with commas", context="line one\nline two", tags="srs")
        row = self.rows()[0]
        self.assertEqual((row["question"], row["answer"], row["context"], row["tags"]),
                         ('What is "SM-2"?', "A schedule, with commas", "line one\nline two", "srs"))


class TerminalOutput(unittest.TestCase):
    """Stored text reaches the terminal without C0/C1 control characters; newline and tab stay."""

    # Arguments cannot carry NUL; the rest of C0, DEL and C1 (CSI) are covered.
    HOSTILE = "Q\x1b]52;c;aGk=\x07 \x9b31m\rend\x01\x7f"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.cli("init")

    def cli(self, *argv):
        done = subprocess.run([sys.executable, str(SCRIPT), *argv], cwd=self.tmp, capture_output=True,
                              check=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        return done.stdout.decode("utf-8")

    def assert_inert(self, output):
        controls = [c for c in output if (ord(c) < 0x20 and c not in "\n\t") or 0x7F <= ord(c) <= 0x9F]
        self.assertEqual(controls, [], repr(output))
        self.assertIn("\\x1b", output)

    def test_every_output_of_stored_text_is_inert(self):
        self.assert_inert(self.cli("add-session", "--topic", self.HOSTILE))
        self.assert_inert(self.cli("add-card", "--question", self.HOSTILE, "--answer", self.HOSTILE,
                                   "--context", "line one\n\tline two", "--tags", self.HOSTILE))
        for argv in (["due"], ["cards"], ["sessions"], ["export"], ["export", "--format", "csv"]):
            with self.subTest(argv=argv):
                self.assert_inert(self.cli(*argv))
        self.assertIn("line one\n\tline two", self.cli("export"))

    def test_export_to_a_file_keeps_text_as_stored(self):
        import csv
        self.cli("add-card", "--question", "a\rb", "--answer", "=1+1")
        reply = self.cli("export", "--format", "csv", "--output", "cards.csv")
        self.assertIn("cards.csv", reply)
        with open(os.path.join(self.tmp, "cards.csv"), encoding="utf-8", newline="") as f:
            row = next(csv.DictReader(f))
        self.assertEqual((row["question"], row["answer"]), ("a\rb", "'=1+1"))
        self.assertIn("\\x0d", self.cli("export", "--format", "csv"))

    def test_csv_export_refuses_text_in_scheduling_columns(self):
        self.cli("add-card", "--question", "Q", "--answer", "A")
        db = sqlite3.connect(os.path.join(self.tmp, ".ai-learn", "srs.db"))
        db.execute("UPDATE cards SET ease_factor = ?, interval_days = ? WHERE id = 1",
                   ('2.5,=HYPERLINK("http://example.invalid")', "1\n=ROW()"))
        db.commit()
        db.close()
        done = subprocess.run([sys.executable, str(SCRIPT), "export", "--format", "csv"], cwd=self.tmp,
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("non-numeric scheduling fields", done.stderr)
        self.assertNotIn("HYPERLINK", done.stdout)
        db = sqlite3.connect(os.path.join(self.tmp, ".ai-learn", "srs.db"))
        db.execute("UPDATE cards SET ease_factor = 2.5, interval_days = ? WHERE id = 1", (9007199254740993,))
        db.commit()
        db.close()
        self.assertIn(",2.5,9007199254740993,", self.cli("export", "--format", "csv"))
        for interval in (1.5, float("inf")):
            with self.subTest(interval=interval):
                db = sqlite3.connect(os.path.join(self.tmp, ".ai-learn", "srs.db"))
                db.execute("UPDATE cards SET ease_factor = 2.5, interval_days = ? WHERE id = 1", (interval,))
                db.commit()
                db.close()
                done = subprocess.run([sys.executable, str(SCRIPT), "export", "--format", "csv"], cwd=self.tmp,
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertIn("non-finite or fractional", done.stderr)

    def test_export_never_overwrites_a_file(self):
        self.cli("add-card", "--question", "Q", "--answer", "A")
        path = os.path.join(self.tmp, "kept.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("mine")
        done = subprocess.run([sys.executable, str(SCRIPT), "export", "--output", "kept.csv"], cwd=self.tmp,
                              capture_output=True)
        self.assertEqual(done.returncode, 1)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "mine")

    def test_export_file_is_private_to_its_owner(self):
        self.cli("add-card", "--question", "Q", "--answer", "A")
        old = os.umask(0o022)
        try:
            self.cli("export", "--output", "cards.csv")
        finally:
            os.umask(old)
        self.assertEqual(os.stat(os.path.join(self.tmp, "cards.csv")).st_mode & 0o777, 0o600)

    def test_ordinary_text_is_unchanged(self):
        self.cli("add-card", "--question", "Ação é tão útil?", "--answer", "Sim")
        self.assertIn("Ação é tão útil?", self.cli("cards"))


if __name__ == "__main__":
    unittest.main()
