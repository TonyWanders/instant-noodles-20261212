"""Tests for the composed instant-noodles review entry."""

import hashlib
import os
import tempfile
import unittest
from pathlib import Path

import main

EXPECTED = (
    "2 stars: third night running, he calls me 'emergency dinner', "
    "boils me in the unwashed mug, eats me over the sink, then blames "
    "me for his 9am assignment. Sir, I am noodles, not a life plan."
)
EXPECTED_SHA256 = (
    "fe074a086033429065bb064e1402051ac56763913951ca70b0ec18413300c917"
)


class ComposeTests(unittest.TestCase):
    def test_entry_is_exactly_the_original_line(self):
        self.assertEqual(main.build_entry(), EXPECTED)

    def test_entry_byte_count_and_hash(self):
        data = main.build_entry().encode("utf-8")
        self.assertEqual(len(data), 189)
        self.assertEqual(hashlib.sha256(data).hexdigest(), EXPECTED_SHA256)

    def test_entry_within_limit_and_single_line(self):
        entry = main.build_entry()
        self.assertLessEqual(len(entry), main.MAX_ENTRY_CHARS)
        self.assertNotIn("\n", entry)

    def test_validation_rejects_overlong_and_multiline(self):
        with self.assertRaises(ValueError):
            main.validate_entry("x" * (main.MAX_ENTRY_CHARS + 1))
        with self.assertRaises(ValueError):
            main.validate_entry("two\nlines")
        with self.assertRaises(ValueError):
            main.validate_entry("   ")


class OutputTests(unittest.TestCase):
    def test_positional_argument_beats_environment(self):
        target = main.resolve_output_path(
            ["/tmp/from-arg.txt"], {"OUTPUT_PATH": "/tmp/from-env.txt"}
        )
        self.assertEqual(target, Path("/tmp/from-arg.txt"))

    def test_environment_beats_default(self):
        target = main.resolve_output_path([], {"OUTPUT_PATH": "/tmp/from-env.txt"})
        self.assertEqual(target, Path("/tmp/from-env.txt"))
        self.assertEqual(main.resolve_output_path([], {}), main.DEFAULT_OUTPUT)

    def test_write_creates_folders_and_leaves_no_temp_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "entry.txt"
            main.main([str(target)], environ={})
            self.assertEqual(target.read_bytes(), EXPECTED.encode("utf-8"))
            self.assertEqual(os.listdir(target.parent), ["entry.txt"])

    def test_entry_is_readable_by_other_users(self):
        # The grader reads entry.txt as a different user than the one
        # running main.py; an owner-only file fails as unreadable.
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "entry.txt"
            main.main([str(target)], environ={})
            mode = target.stat().st_mode
            self.assertEqual(mode & 0o444, 0o444)

    def test_rerun_overwrites_deterministically(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "entry.txt"
            target.write_text("stale contents, much longer than the entry")
            main.main([str(target)], environ={})
            first = target.read_bytes()
            main.main([str(target)], environ={})
            self.assertEqual(target.read_bytes(), first)
            self.assertEqual(
                hashlib.sha256(first).hexdigest(), EXPECTED_SHA256
            )


if __name__ == "__main__":
    unittest.main()
