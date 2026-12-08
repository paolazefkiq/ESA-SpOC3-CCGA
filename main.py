import argparse
import json
from itertools import count
from pathlib import Path
from time import perf_counter

import numpy as np

from ccga import solve, POPULATION_SIZE, ELITE_COUNT, MUTATION_STD
from problem import INSTANCES, LIMITS, Problem
from results import HISTORY, REPORT, record_run


# Vlerat e shfaqura në faqet e instancave më 7 dhjetor 2026.
RECORDS = {"tiny": -0.143, "dro": -1.923, "halo": -1.596}


def load_vector(path, problem):
    values = np.asarray(json.loads(path.read_text(encoding="utf-8")))
    if values.shape != (6 * problem.satellites,) or values.dtype.kind not in "iuf":
        raise ValueError(f"Pritet një listë prej {6 * problem.satellites} numrash.")
    states = values.astype(float).reshape(6, -1).T
    if not np.isfinite(states).all() or (np.abs(states) > LIMITS).any():
        raise ValueError("Vektori ka vlera jashtë kufijve të instancës.")
    return states


def save_run(requested, base, vector, metadata):
    base = requested or base
    base.parent.mkdir(parents=True, exist_ok=True)
    for run in count(1):
        path = base if run == 1 else base.with_name(f"{base.stem}_run{run:02d}{base.suffix}")
        sidecar = path.with_name(path.stem + ".meta.json")
        if sidecar == path:
            raise ValueError("Zgjidh emër tjetër për vektorin.")
        try:
            stream = path.open("x", encoding="utf-8")
        except FileExistsError:
            if requested:
                raise ValueError(f"Skedari ekziston: {path}")
            continue
        with stream:
            try:
                meta = sidecar.open("x", encoding="utf-8")
            except FileExistsError:
                stream.close()
                path.unlink()
                if requested:
                    raise ValueError(f"Metadata ekziston: {sidecar}")
                continue
            except OSError:
                stream.close()
                path.unlink()
                raise
            try:
                with meta:
                    json.dump(metadata, meta, indent=2, allow_nan=False)
                    json.dump(vector, stream, indent=2, allow_nan=False)
                    stream.flush()
            except BaseException:
                stream.close()
                path.unlink()
                sidecar.unlink()
                raise
        return path


def report(instance, counts, denominator):
    factors = counts / denominator
    totals = counts.sum(axis=1) / denominator
    score_max = -float(totals.max())
    score_min = -float(totals.min())
    record = RECORDS[instance]

    print(f"{'Matja':<10} {'XY':>9} {'XZ':>9} {'YZ':>9} {'Shuma':>9} {'-max':>10} {'-min':>10} {'Rekordi':>9}")
    for t, ((xy, xz, yz), total) in enumerate(zip(factors, totals)):
        print(f"t{t:<9} {xy:9.6f} {xz:9.6f} {yz:9.6f} {total:9.6f}")

    print(f"{'Rezultati':<10} {'':39} {score_max:10.6f} {score_min:10.6f} {record:9.3f}")

    gap = 100 * (score_min - record) / abs(record)
    if round(score_min, 3) == record:
        print("Përputhet me rekordin në tri shifra dhjetore.")
    else:
        print(f"Diferenca ndaj rekordit të shfaqur (-min): {gap:.2f}%")

    return {
        "max": score_max,
        "min": score_min,
        "record_displayed": record,
        "measurement_sums": totals.tolist(),
    }


def main():
    parser = argparse.ArgumentParser(description="CCGA për ESA SpOC-3")
    parser.add_argument("instance", choices=INSTANCES)
    parser.add_argument("--objective", choices=["max", "min"])
    parser.add_argument("--evaluations", type=int)
    parser.add_argument("--seed", type=int)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    p = Problem.load(args.instance)
    print(f"{args.instance} | {p.satellites} satelitë | rrjeta {p.grid} x {p.grid}")
    try:
        if args.verify:
            if any(v is not None for v in (args.objective, args.seed, args.evaluations)):
                parser.error("--verify kërkon vetëm instancën dhe skedarin.")
            formation = load_vector(args.verify, p)
            print(f"Verifikim lokal i vektorit {args.verify}")
            report(args.instance, p.counts(p.cells(formation)), p.denominator)
            return
        if args.output and args.output.resolve() in {HISTORY.resolve(), REPORT.resolve()}:
            parser.error("--output kërkon një emër tjetër nga results.csv dhe results.md.")
        objective = args.objective or "min"
        seed = 42 if args.seed is None else args.seed
        budget = 10000 if args.evaluations is None else args.evaluations
        if budget < 1 or seed < 0:
            parser.error("Përdor buxhet pozitiv dhe seed ≥ 0.")
        print(f"CCGA | objektivi {objective} | seed {seed} | buxheti {budget}")
        start = perf_counter()
        result = solve(p, budget, seed, objective)
        elapsed = perf_counter() - start
        metrics = report(args.instance, result.counts, p.denominator)
        metadata = dict(instance=args.instance, objective=objective, seed=seed, evaluations=budget,
                        initial_score=result.initial_score, last_improvement=int(result.last_improvement),
                        search_seconds=elapsed, population_size=POPULATION_SIZE, elites=ELITE_COUNT,
                        mutation_std=MUTATION_STD, **metrics)
        base = Path("solutions") / f"{args.instance}_{objective}_seed{seed}_eval{budget}.json"
        path = save_run(args.output, base, p.chromosome(result.formation), metadata)
        record_run(metadata)
        print(f"Objektivi fillestar {result.initial_score:.6f} | më i miri në vlerësimin {result.last_improvement}")
        print(f"Koha e kërkimit {elapsed:.3f} s | Vektori {path}")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Gabim: {exc}\n")


if __name__ == "__main__":
    main()
