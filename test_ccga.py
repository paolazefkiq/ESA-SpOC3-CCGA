import unittest

import numpy as np

from ccga import solve
from problem import LIMITS, Problem


class ProblemTests(unittest.TestCase):
    def test_duplicates_and_empty_measurement(self):
        problem = Problem.load("tiny")
        cells = np.array([
            [[1, 1, 1], [-1, -1, -1], [0, 0, 0]],
            [[1, 1, 1], [-1, -1, -1], [0, 0, 0]],
            [[2, 1, 1], [-1, -1, -1], [0, 0, 0]],
        ])
        # Baselines XY dhe XZ: (-1,0), (0,0), (1,0). YZ: vetëm (0,0).
        np.testing.assert_array_equal(problem.counts(cells), [[3, 3, 1], [0, 0, 0], [1, 1, 1]])
        np.testing.assert_array_equal(
            problem.replacement_totals(cells[:1], cells[1:]), [[3, 0, 3], [7, 0, 3]]
        )

    def test_delta_matches_full_counts(self):
        rng = np.random.default_rng(42)
        for name in ("tiny", "dro", "halo"):
            problem = Problem.load(name)
            for size in (0, 1, problem.satellites - 1):
                with self.subTest(instance=name, teammates=size):
                    # Përzierje me qeliza të vlefshme, satelitë jashtë dhe kopje.
                    cells = rng.integers(0, problem.grid, (size + 10, 3, 3))
                    cells[rng.random((size + 10, 3)) < 0.25] = -1
                    cells[-1] = cells[0]
                    teammates, candidates = cells[:size], cells[size:]
                    totals = problem.replacement_totals(teammates, candidates)
                    full = [problem.counts(np.concatenate((teammates, c[None]))).sum(axis=1)
                            for c in candidates]
                    np.testing.assert_array_equal(totals, full)

    def test_edges_and_grouped_chromosome(self):
        problem = Problem.load("tiny")
        formation = np.array([[0.99, -0.99, 0, 1, 2, 3], [1.01, 0, 0, 0, 0, 0]])
        np.testing.assert_array_equal(problem.cells(formation)[:, 0], [[10, 0, 5], [-1, -1, -1]])
        self.assertEqual(problem.chromosome(formation)[:6], [0.99, 1.01, -0.99, 0, 0, 0])


class CcgaTests(unittest.TestCase):
    def test_search_is_reproducible_and_keeps_best(self):
        for name in ("tiny", "dro", "halo"):
            with self.subTest(instance=name):
                problem = Problem.load(name)
                first = solve(problem, 106, 42)
                second = solve(problem, 106, 42)
                np.testing.assert_array_equal(first.formation, second.formation)
                np.testing.assert_array_equal(first.counts, problem.counts(problem.cells(first.formation)))
                self.assertTrue(np.all(np.abs(first.formation) <= LIMITS))
                self.assertEqual(first.evaluations, 106)
                self.assertLessEqual(-first.counts.sum(axis=1).min() / problem.denominator,
                                     first.initial_score)
                self.assertEqual(len(problem.chromosome(first.formation)), 6 * problem.satellites)

    def test_budget_of_one_evaluates_initial_formation(self):
        problem = Problem.load("tiny")
        result = solve(problem, 1, 42)
        self.assertEqual(result.evaluations, result.last_improvement)
        self.assertEqual(-result.counts.sum(axis=1).min() / problem.denominator, result.initial_score)


if __name__ == "__main__":
    unittest.main()
