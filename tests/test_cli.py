"""End-to-end tests for the CLI, driven through the public process interface."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_TEXT = "alpha beta gamma\nalpha beta\nalpha\n"


def run_cli(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    """Run ``python -m app.cli`` from the repository root and capture everything."""
    return subprocess.run(
        [sys.executable, "-m", "app.cli", *args],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
    )


class CliSuccessTest(unittest.TestCase):
    def test_prints_human_readable_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir, "sample.txt")
            target.write_text(SAMPLE_TEXT, encoding="utf-8")

            result = run_cli(str(target))

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(
            result.stdout,
            f"file:       {target}\n"
            "version:    1.0.0\n"
            "lines:      3\n"
            "words:      6\n"
            "characters: 34\n"
            "unique:     3\n"
            "top:        alpha=3, beta=2, gamma=1\n",
        )

    def test_json_output_is_machine_readable(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir, "sample.txt")
            target.write_text(SAMPLE_TEXT, encoding="utf-8")

            result = run_cli(str(target), "--json", "--top", "2")

        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["version"], "1.0.0")
        self.assertEqual(payload["top_words"], [["alpha", 3], ["beta", 2]])
        self.assertEqual(payload["words"], 6)

    def test_reads_standard_input(self) -> None:
        result = run_cli("-", "--top", "1", stdin="one two two\n")

        self.assertEqual(result.returncode, 0)
        self.assertIn("top:        two=2\n", result.stdout)

    def test_empty_input_renders_a_dash_for_top(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir, "empty.txt")
            target.write_text("", encoding="utf-8")

            result = run_cli(str(target))

        self.assertEqual(result.returncode, 0)
        self.assertIn("top:        -\n", result.stdout)


class CliRejectionTest(unittest.TestCase):
    def test_missing_file_exits_2_and_reports_on_stderr(self) -> None:
        result = run_cli("does-not-exist.txt")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "error: file not found: does-not-exist.txt\n")

    def test_out_of_range_top_exits_2_and_reports_on_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir, "sample.txt")
            target.write_text(SAMPLE_TEXT, encoding="utf-8")

            result = run_cli(str(target), "--top", "51")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "error: top must be between 1 and 50, got 51\n")

    def test_rejected_input_leaves_the_working_directory_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            before = sorted(Path(tmpdir).iterdir())
            result = subprocess.run(
                [sys.executable, "-m", "app.cli", "missing.txt", "--json"],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                check=False,
                env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
            )
            after = sorted(Path(tmpdir).iterdir())

        self.assertEqual(result.returncode, 2)
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
