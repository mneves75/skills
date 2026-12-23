"""Summarize one project's T3 v2 main-agent turns. Python 3.11+, SQLite with JSON."""

import argparse
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import sqlite3


FIELDS = ("inputTokens", "outputTokens", "cachedInputTokens", "cacheCreationTokens", "reasoningTokens")
PATHS = [f"$.turnTokenUsage.{key}" for key in ("usageScope", "usageStatus", "hasSubagents", *FIELDS)]
# Multiple paths return a JSON array, so a boolean cannot become a SQLite integer.
QUERY = """
SELECT CASE WHEN json_valid(r.payload_json)
            THEN json_extract(r.payload_json, ?, ?, ?, ?, ?, ?, ?, ?) END
FROM orchestration_v2_projection_provider_turns AS r
JOIN orchestration_v2_projection_threads AS t USING (thread_id)
JOIN projection_projects AS p USING (project_id)
WHERE p.workspace_root = ? AND (? IS NULL OR date(r.started_at) = ?)
"""


def valid_count(n):
    return type(n) is int and n >= 0


def add_counts(totals, counts):
    for key, value in zip(FIELDS, counts, strict=True):
        if not valid_count(value):
            totals[key] = None
        elif totals[key] is not None:
            totals[key] += value


def summarize(rows):
    coverage = dict(complete=0, partial=0, unavailable=0, unknown=0)
    totals = dict.fromkeys(FIELDS, 0)
    children = 0
    for (encoded,) in rows:
        if encoded is None:
            coverage["unknown"] += 1
            continue
        scope, status, has_children, *counts = json.loads(encoded)
        if scope != "main_agent" or status not in ("complete", "partial", "unavailable"):
            coverage["unknown"] += 1
            continue
        children += has_children is True
        if status == "complete":
            if not all(map(valid_count, counts[:2])):
                coverage["unknown"] += 1
                continue
            add_counts(totals, counts)
        coverage[status] += 1
    return {"coverage": coverage, "turns_with_subagents": children,
            "complete_main_agent": totals if coverage["complete"] else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="Local T3 statev2.sqlite")
    parser.add_argument("--project", default=str(Path.cwd()), help="Exact workspace root (default cwd)")
    parser.add_argument("--day", type=date.fromisoformat, help="UTC start date, YYYY-MM-DD")
    args = parser.parse_args()
    day = args.day.isoformat() if args.day else None
    try:
        with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("PRAGMA query_only = ON")
            result = summarize(db.execute(QUERY, (*PATHS, args.project, day, day)))
    except sqlite3.Error:
        parser.error("Cannot read T3 v2 usage. Check the database, schema and SQLite JSON support.")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
