"""Cooperative Coevolutionary Genetic Algorithm me një popullatë për satelit."""
from dataclasses import dataclass

import numpy as np

from problem import LIMITS


POPULATION_SIZE = 10
ELITE_COUNT = 3
MUTATION_STD = 0.18


@dataclass
class Result:
    formation: np.ndarray
    counts: np.ndarray
    initial_score: float
    evaluations: int
    last_improvement: int


def orbit_decoder(problem):
    later = problem.maps[1:].reshape(6, 6)
    position_map = later[:, :3]
    velocity_map = later[:, 3:]
    # Gjej shpejtësinë që minimizon largimin nga qendra, në të dyja matjet.
    central_velocity = np.linalg.lstsq(velocity_map, -position_map, rcond=None)[0]
    # Shkallëzo ndryshimet e shpejtësisë sipas efektit që kanë në pozicion.
    _, gains, axes = np.linalg.svd(velocity_map, full_matrices=False)
    velocity_offsets = axes.T / gains

    def decode(genes):
        positions = genes[:, :3]
        velocities = positions @ central_velocity.T + genes[:, 3:] @ velocity_offsets.T
        return np.column_stack((positions, np.clip(velocities, -LIMITS[3:], LIMITS[3:])))

    return decode


def solve(problem, evaluations, seed, objective="min"):
    reduce_time = {"max": np.max, "min": np.min}[objective]
    if evaluations < 1:
        raise ValueError("Buxheti duhet të jetë së paku 1.")
    rng = np.random.default_rng(seed)

    decode = orbit_decoder(problem)

    # Gjenet ruhen në [-1, 1], që mutacioni të ketë të njëjtën shkallë për secilin.
    populations = rng.uniform(-1, 1, (problem.satellites, POPULATION_SIZE, 6))
    representatives = populations[:, 0].copy()
    cells = problem.cells(decode(representatives))
    best_totals = problem.counts(cells).sum(axis=1)
    initial_score = -reduce_time(best_totals) / problem.denominator
    used = last_improvement = 1

    while used < evaluations:
        for index in rng.permutation(problem.satellites):
            if used == evaluations:
                break

            # Çdo kandidat bashkëpunon me përfaqësuesit e satelitëve të tjerë.
            group = populations[index]
            group[0] = representatives[index]
            size = min(POPULATION_SIZE, evaluations - used + 1)
            candidate_cells = problem.cells(decode(group[1:size]))
            teammates = np.delete(cells, index, axis=0)
            replacement_totals = problem.replacement_totals(teammates, candidate_cells)
            totals = np.vstack((best_totals, replacement_totals))
            scores, sums = reduce_time(totals, axis=1), totals.sum(axis=1)
            # Së pari objektivi i zgjedhur, vetëm në barazim shikon shumën në të tri matjet.
            order = np.lexsort((-sums, -scores))
            winner = order[0]
            if winner != 0:
                if scores[winner] > scores[0]:
                    last_improvement = used + winner
                representatives[index] = group[winner]
                cells[index] = candidate_cells[winner - 1]
                best_totals = totals[winner]
            used += size - 1
            if used == evaluations:
                break

            # Ruaj tre më të mirët. Kryqëzo gjenet, pastaj shto mutacion.
            elite = group[order[:ELITE_COUNT]].copy()
            group[:ELITE_COUNT] = elite
            children = POPULATION_SIZE - ELITE_COUNT - 1
            parents = elite[rng.integers(ELITE_COUNT, size=(2, children))]
            crossed = np.where(rng.random((children, 6)) < 0.5, parents[0], parents[1])
            mutation = rng.normal(0, MUTATION_STD, crossed.shape)
            group[ELITE_COUNT:-1] = np.clip(crossed + mutation, -1, 1)
            group[-1] = rng.uniform(-1, 1, 6)

    return Result(
        decode(representatives), problem.counts(cells), initial_score, used, last_improvement
    )
