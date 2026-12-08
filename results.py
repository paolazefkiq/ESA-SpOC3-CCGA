"""Ruajtja, renditja dhe përmbledhja e rezultateve të CCGA."""

import csv
from pathlib import Path
from statistics import median


HISTORY = Path("results.csv")
REPORT = Path("results.md")

FIELDS = (
    "instance", "objective", "seed", "evaluations", "min", "max",
    "search_seconds", "record_displayed",
)

INSTANCES = {
    "tiny": "Tiny DRO",
    "dro": "Large DRO",
    "halo": "Large Halo",
}

BENCHMARK_SEEDS = range(1, 11)
BENCHMARK_BUDGETS = (10000, 100000)


def record_run(metadata):
    row = {field: metadata[field] for field in FIELDS}

    with HISTORY.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        if stream.tell() == 0:
            writer.writeheader()
        writer.writerow(row)

    rebuild_report()


def latest_runs(rows):
    """Mban provën e fundit për çdo kombinim parametrash."""
    latest = {}

    for row in rows:
        key = (
            row["instance"],
            row["objective"],
            int(row["evaluations"]),
            int(row["seed"]),
        )
        latest[key] = row

    return list(latest.values())


def record_comparison(row):
    """Rekordi dhe diferenca përdoren vetëm për objektivin min."""
    score = float(row["min"])
    record = float(row["record_displayed"])
    gap = 100 * (score - record) / abs(record)

    difference = (
        "Përputhet në tri shifra"
        if round(score, 3) == record
        else f"{gap:.2f}"
    )

    return [f"{record:.3f}", difference]


def rebuild_report():
    if HISTORY.exists():
        with HISTORY.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
    else:
        rows = []

    rows = latest_runs(rows)

    lines = [
        "# Rezultatet e CCGA",
        "",
        "Rezultatet më negative janë më të mira.",
        "Nëse ekzekutohet përsëri i njëjti kombinim i instancës, "
        "objektivit, buxhetit dhe seed-it, tabelat përdorin vetëm "
        "ekzekutimin e fundit.",
        "CSV-ja ruan të gjitha ekzekutimet.",
        "",
    ]

    lines.extend(best_results_lines(rows))
    lines.extend(summary_lines(rows))
    lines.extend(history_lines(rows))

    REPORT.write_text("\n".join(lines), encoding="utf-8")


def best_results_lines(rows):
    lines = [
        "## Rezultatet më të mira",
        "",
        "Për secilën instancë paraqitet një provë me rezultatin më të mirë "
        "nga kombinimet e ruajtura.",
        "Këto prova mund të kenë buxhete të ndryshme.",
        "Kur disa prova japin të njëjtin rezultat më të mirë, "
        "shfaqet ajo me më pak vlerësime. "
        "Nëse edhe numri i vlerësimeve është i njëjtë, "
        "shfaqet prova me numrin më të vogël të seed-it.",
        "",
    ]

    for objective in ("min", "max"):
        lines.extend([f"### {objective.upper()}", ""])

        labels = [
            "Instanca",
            "Seed",
            "Vlerësime",
            f"Rezultati (−{objective})",
            "Koha (s)",
        ]
        if objective == "min":
            labels += ["Rekordi ESA", "Diferenca (%)"]

        lines.append("| " + " | ".join(labels) + " |")
        lines.append("| " + " | ".join(["---"] * len(labels)) + " |")

        for instance, title in INSTANCES.items():
            group = [
                row for row in rows
                if row["instance"] == instance
                and row["objective"] == objective
            ]

            if not group:
                values = [title] + ["—"] * (len(labels) - 1)
            else:
                best = min(
                    group,
                    key=lambda row: (
                        float(row[objective]),
                        int(row["evaluations"]),
                        int(row["seed"]),
                    ),
                )

                values = [
                    title,
                    best["seed"],
                    best["evaluations"],
                    f"{float(best[objective]):.6f}",
                    f"{float(best['search_seconds']):.3f}",
                ]

                if objective == "min":
                    values += record_comparison(best)

            lines.append("| " + " | ".join(values) + " |")

        lines.append("")

    return lines


def summary_lines(rows):
    lines = [
        "## Krahasimi me kushte të njëjta",
        "",
        "Për çdo instancë dhe buxhet përdoren seed-et 1–10.",
        "Shfaqen të gjitha seed-et që arrijnë rezultatin më të mirë "
        "brenda grupit.",
        "Nëse të dhjetë seed-et arrijnë të njëjtin rezultat, "
        "shfaqet «1–10 (të gjithë)».",
        "",
    ]

    for objective in ("min", "max"):
        lines.extend([f"### {objective.upper()}", ""])

        for instance, title in INSTANCES.items():
            lines.extend([
                f"#### {title}",
                "",
                "| Vlerësime | Seed-et me rezultatin më të mirë "
                f"| Rezultati më i mirë (−{objective}) "
                f"| Mediana (−{objective}) | Koha mediane (s) |",
                "| ---: | :--- | ---: | ---: | ---: |",
            ])

            notes = []

            for budget in BENCHMARK_BUDGETS:
                trials = [
                    row for row in rows
                    if row["instance"] == instance
                    and row["objective"] == objective
                    and int(row["evaluations"]) == budget
                    and int(row["seed"]) in BENCHMARK_SEEDS
                ]

                present = {int(row["seed"]) for row in trials}
                missing = sorted(set(BENCHMARK_SEEDS) - present)

                if missing:
                    note = (
                        f"- Për {budget} vlerësime mungojnë seed-et: "
                        + ", ".join(map(str, missing))
                        + "."
                    )
                    if trials:
                        note += (
                            " Statistikat përfshijnë vetëm provat ekzistuese."
                        )
                    notes.append(note)

                if not trials:
                    lines.append(f"| {budget} | — | — | — | — |")
                    continue

                scores = [float(row[objective]) for row in trials]
                times = [float(row["search_seconds"]) for row in trials]
                best_score = min(scores)

                best_seeds = sorted(
                    int(row["seed"])
                    for row in trials
                    if float(row[objective]) == best_score
                )

                if set(best_seeds) == set(BENCHMARK_SEEDS):
                    seed_text = "1–10 (të gjithë)"
                else:
                    seed_text = ", ".join(map(str, best_seeds))

                lines.append(
                    f"| {budget} | {seed_text} "
                    f"| {best_score:.6f} "
                    f"| {median(scores):.6f} "
                    f"| {median(times):.3f} |"
                )

            lines.append("")

            if notes:
                lines.extend(notes)
                lines.append("")

    return lines


def history_lines(rows):
    lines = [
        "## Renditja e të gjitha kombinimeve",
        "",
        "Renditjet përfshijnë të gjitha kombinimet e provuara të "
        "instancës, objektivit, buxhetit dhe seed-it, pa përsëritje.",
        "Rezultatet e barabarta ndajnë të njëjtin vend. ",
        "",
    ]

    for objective in ("min", "max"):
        lines.extend([f"### {objective.upper()}", ""])

        for instance, title in INSTANCES.items():
            lines.extend([f"#### {title}", ""])

            group = [
                row for row in rows
                if row["objective"] == objective
                and row["instance"] == instance
            ]

            if not group:
                lines.extend(["Ende pa prova.", ""])
                continue

            group.sort(
                key=lambda row: (
                    float(row[objective]),
                    int(row["evaluations"]),
                    int(row["seed"]),
                )
            )

            labels = [
                "Vendi",
                "Seed",
                "Vlerësime",
                f"Rezultati (−{objective})",
                "Koha (s)",
            ]
            if objective == "min":
                labels += ["Rekordi ESA", "Diferenca (%)"]

            lines.append("| " + " | ".join(labels) + " |")
            lines.append("| " + " | ".join(["---:"] * len(labels)) + " |")

            prior_score = None
            place = 0

            for row in group:
                score = float(row[objective])

                if score != prior_score:
                    place += 1
                prior_score = score

                values = [
                    str(place),
                    row["seed"],
                    row["evaluations"],
                    f"{score:.6f}",
                    f"{float(row['search_seconds']):.3f}",
                ]

                if objective == "min":
                    values += record_comparison(row)

                lines.append("| " + " | ".join(values) + " |")

            lines.append("")

    return lines