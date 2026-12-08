import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from problem import Problem

MAIN = Path(__file__).with_name("main.py").resolve()


class CommandTests(unittest.TestCase):
    def test_runs_and_verifies_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            def cli(*args):
                return subprocess.run([sys.executable, MAIN, "dro", *args], cwd=tmp,
                                      capture_output=True, text=True)
            folder = Path(tmp) / "solutions"
            for mode in ("max", "min"):
                run = cli("--objective", mode, "--evaluations", "100")
                self.assertEqual(run.returncode, 0, run.stderr)
                path = folder / f"dro_{mode}_seed42_eval100.json"
                before = path.read_bytes()
                metadata = json.loads(path.with_suffix(".meta.json").read_text())
                self.assertLessEqual(metadata[mode], metadata["initial_score"])
                p = Problem.load("dro")
                states = np.array(json.loads(before)).reshape(6, -1).T
                totals = p.counts(p.cells(states)).sum(axis=1) / p.denominator
                self.assertEqual(metadata["max"], -totals.max())
                self.assertEqual(metadata["min"], -totals.min())
                self.assertEqual(cli("--objective", mode, "--evaluations", "100").returncode, 0)
                self.assertTrue(path.with_name(path.stem + "_run02.json").exists())
                self.assertNotEqual(cli("--output", str(path), "--evaluations", "1").returncode, 0)
                self.assertEqual(path.read_bytes(), before)
                old = Path(tmp) / "x_dro_42_100.json"
                old.write_bytes(before)
                verified = cli("--verify", str(old))
                self.assertEqual(verified.returncode, 0, verified.stderr)
                self.assertIn(f"{metadata['min']:.6f}", verified.stdout)
            old.write_text("[1, 2]")
            self.assertNotEqual(cli("--verify", str(old)).returncode, 0)

    def test_grid_edges_and_internal_boundary(self):
        p = Problem.load("dro")
        x = [-1, -0.99999, -0.9, -0.85, 0, 0.99999, 1]
        states = np.zeros((len(x),6))
        states[:,0] = x
        np.testing.assert_array_equal(p.cells(states)[:,0,0], [-1, 0, 0, 1, 10, 20, -1])
