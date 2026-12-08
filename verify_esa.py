"""Kontroll opsional në mjedisin me varësitë zyrtare të ESA-s."""
import argparse
import runpy
from pathlib import Path

import numpy as np

from main import load_vector
from problem import INSTANCES, Problem


def main():
    parser = argparse.ArgumentParser(description="Krahaso modelin lokal me evaluatorin e ESA-s.")
    parser.add_argument("instance", choices=INSTANCES)
    parser.add_argument("solution", type=Path)
    parser.add_argument("evaluator", type=Path, help="Skedari Evaluation code i instancës nga ESA.")
    args = parser.parse_args()
    p = Problem.load(args.instance)
    formation = load_vector(args.solution, p)
    udp = runpy.run_path(str(args.evaluator))["udp"]
    if (udp.n_sat, udp.grid_size) != (p.satellites, p.grid):
        parser.error("Kontrollo instancën dhe skedarin Evaluation code.")
    maps = np.array(udp.stms)[:, :3, :].copy()
    maps[1:] /= udp.inflation_factor
    error = np.max(np.abs(maps - p.maps))
    local = -p.counts(p.cells(formation)).sum(axis=1).min() / p.denominator
    official = udp.fitness(p.chromosome(formation))[0]
    print(f"Dallimi maksimal në matricat orbitale {error:.3e}")
    print(f"Rezultati lokal (-min) {local:.9f} | ESA fitness {official:.9f}")
    if not np.allclose(maps, p.maps, rtol=1e-8, atol=1e-8):
        parser.exit(1, "Matricat ndryshojnë. Kontrollo edhe orbitën e zgjedhur.\n")
    if abs(local - official) > 1e-12:
        parser.exit(1, "Pikëzimet ndryshojnë për këtë vektor.\n")


if __name__ == "__main__":
    main()
