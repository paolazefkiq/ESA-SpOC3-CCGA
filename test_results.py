"""Testet e historikut dhe raportit të rezultateve."""

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import results


MAIN = Path(__file__).with_name("main.py").resolve()


def sample_row(seed=1, score=-0.1, seconds=1.0, budget=10000):
    return {
        "instance": "tiny",
        "objective": "min",
        "seed": seed,
        "evaluations": budget,
        "min": score,
        "max": score,
        "search_seconds": seconds,
        "record_displayed": -0.143,
    }


class ResultsTests(unittest.TestCase):
    def test_history_keeps_runs_report_uses_latest(self):
        with tempfile.TemporaryDirectory() as tmp:
            history = Path(tmp) / "results.csv"
            report = Path(tmp) / "results.md"

            with patch.object(results, "HISTORY", history), \
                    patch.object(results, "REPORT", report):
                results.record_run(sample_row(seconds=1))
                results.record_run(sample_row(seconds=3))

                with history.open(encoding="utf-8", newline="") as stream:
                    rows = list(csv.DictReader(stream))

                self.assertEqual(len(rows), 2)

                latest = results.latest_runs(rows)
                self.assertEqual(len(latest), 1)
                self.assertEqual(float(latest[0]["search_seconds"]), 3)

                text = report.read_text(encoding="utf-8")
                self.assertIn(
                    "| 10000 | 1 | -0.100000 | -0.100000 | 3.000 |",
                    text,
                )
                self.assertEqual(
                    text.count("## Krahasimi me kushte të njëjta"), 1
                )

                before = history.read_bytes()
                results.rebuild_report()

                self.assertEqual(history.read_bytes(), before)
                self.assertEqual(report.read_text(encoding="utf-8"), text)

    def test_summary_filters_seeds_budgets_and_handles_ties(self):
        rows = [
            sample_row(seed=seed, seconds=seed)
            for seed in range(1, 11)
        ]
        rows += [
            sample_row(seed=55, score=-0.14),
            sample_row(seed=1, score=-0.14, budget=1000000),
        ]

        summary = "\n".join(
            results.summary_lines(results.latest_runs(rows))
        )

        self.assertIn(
            "| 10000 | 1–10 (të gjithë) "
            "| -0.100000 | -0.100000 | 5.500 |",
            summary,
        )
        self.assertNotIn("-0.140000", summary)
        self.assertNotIn("| 1000000 |", summary)

        rows = [
            sample_row(seed=1, score=-0.12),
            sample_row(seed=2, score=-0.12),
            sample_row(seed=3, score=-0.10),
        ]

        summary = "\n".join(results.summary_lines(rows))
        self.assertIn(
            "| 10000 | 1, 2 | -0.120000 | -0.120000 | 1.000 |",
            summary,
        )
        self.assertIn(
            "mungojnë seed-et: 4, 5, 6, 7, 8, 9, 10.",
            summary,
        )

        # Leximi nga CSV jep vlera tekstuale.
        csv_rows = [
            {key: str(value) for key, value in row.items()}
            for row in rows
        ]
        history = "\n".join(results.history_lines(csv_rows))

        self.assertIn("| 1 | 1 | 10000 |", history)
        self.assertIn("| 1 | 2 | 10000 |", history)
        self.assertIn("| 2 | 3 | 10000 |", history)

    def test_verify_does_not_change_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args):
                done = subprocess.run(
                    [sys.executable, str(MAIN), "tiny", *args],
                    cwd=tmp,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(done.returncode, 0, done.stderr)

            run(
                "--objective", "min",
                "--seed", "1",
                "--evaluations", "100",
            )

            folder = Path(tmp)
            history = folder / "results.csv"
            report = folder / "results.md"
            before_history = history.read_bytes()
            before_report = report.read_bytes()

            vector = (
                folder / "solutions" / "tiny_min_seed1_eval100.json"
            )
            run("--verify", str(vector))

            self.assertEqual(history.read_bytes(), before_history)
            self.assertEqual(report.read_bytes(), before_report)


if __name__ == "__main__":
    unittest.main()