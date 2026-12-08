"""Modeli i tri matjeve dhe pikëzimi sipas faqes About."""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np


LIMITS = np.array([1., 1., 1., 10., 10., 10.])
PLANES = [(0, 1), (0, 2), (1, 2)]  # XY, XZ, YZ
INSTANCES = {"tiny": (5, 11, "dro"), "dro": (40, 21, "dro"), "halo": (40, 21, "halo")}


@dataclass
class Problem:
    satellites: int
    grid: int
    maps: np.ndarray

    @classmethod
    def load(cls, instance):
        satellites, grid, orbit = INSTANCES[instance]
        maps = json.loads(Path(__file__).with_name("orbits.json").read_text(encoding="utf-8"))
        return cls(satellites, grid, np.array(maps[orbit]))

    @property
    def denominator(self):
        return (2 * self.grid - 1) ** 2

    def cells(self, states):
        """Rreshtat e hyrjes janë satelitë. Dalja është [satelit, matje, koordinatë]."""
        positions = (states @ self.maps.reshape(9, 6).T).reshape(-1, 3, 3)
        visible = (np.abs(positions) < 1).all(axis=2)
        cells = (positions * (self.grid / 2) + self.grid // 2).astype(np.int32)
        cells[~visible] = -1
        return cells

    def counts(self, cells):
        """Numri i zhvendosjeve të ndryshme në secilin plan për çdo matje."""
        counts = np.zeros((3, 3), dtype=int)
        for time in range(3):
            visible = cells[cells[:, time, 0] >= 0, time]
            for plane, axes in enumerate(PLANES):
                points = visible[:, axes]
                offsets = (points[:, None, :] - points[None, :, :]).reshape(-1, 2)
                counts[time, plane] = len(np.unique(offsets, axis=0))
        return counts

    def replacement_totals(self, teammates, candidates):
        """Për secilin kandidat, llogarit tri shumat me të njëjtët bashkëlojtarë."""
        width = 2 * self.grid - 1
        center = self.denominator // 2
        totals = np.zeros((len(candidates), 3), dtype=int)
        rows = np.arange(len(candidates))[:, None]
        for time in range(3):
            fixed = teammates[teammates[:, time, 0] >= 0, time]
            visible = candidates[:, time, 0] >= 0
            for a, b in PLANES:
                # ID-ja është unike për çdo zhvendosje (dx, dy).
                points = fixed[:, [a, b]]
                fixed_ids = points[:, 0] * width + points[:, 1]
                existing = np.zeros(self.denominator, dtype=bool)
                existing[center + fixed_ids[:, None] - fixed_ids[None, :]] = True
                projected = candidates[visible, time][:, [a, b]]
                candidate_ids = projected[:, 0] * width + projected[:, 1]
                shifts = candidate_ids[:, None] - fixed_ids
                added = np.zeros((len(projected), self.denominator), dtype=bool)
                visible_rows = rows[:len(projected)]
                added[visible_rows, center + shifts] = True
                added[visible_rows, center - shifts] = True
                added[:, center] = True
                totals[:, time] += existing.sum()
                totals[visible, time] += (added & ~existing).sum(axis=1)
        return totals

    def chromosome(self, formation):
        return formation.T.ravel().tolist()
