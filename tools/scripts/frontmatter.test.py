#!/usr/bin/env python3
"""Targeted tests for frontmatter.py (parse_frontmatter cccc=17/regex, _read_block_scalar cccc=7)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frontmatter import parse_frontmatter  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def test_rejects_missing_and_unterminated_delimiters(self) -> None:
        self.assertEqual(
            parse_frontmatter("name: missing\n"),
            ({}, ["missing YAML frontmatter opening ---"]),
        )
        self.assertEqual(
            parse_frontmatter("---\nname: open\n"),
            ({}, ["unterminated YAML frontmatter"]),
        )

    def test_parses_scalars_quotes_comments_block_scalars_and_duplicate_keys(self) -> None:
        text = """---
# comment
name: "demo-skill"
license: 'Apache-2.0'
description: >-
  First line
  second line

notes: |
  line one
  line two
name: duplicate
unmatched line
---
Body text
"""
        fields, errors = parse_frontmatter(text)
        self.assertEqual(
            fields,
            {
                "name": "duplicate",
                "license": "Apache-2.0",
                "description": "First line second line",
                "notes": "line one\nline two",
            },
        )
        self.assertEqual(errors, ["duplicate frontmatter key 'name'"])


if __name__ == "__main__":
    unittest.main()
