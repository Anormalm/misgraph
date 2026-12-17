"""Verify the published graph counts and re-score the 576 numeric answers offline."""

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIGINAL = [f"original_{i}" for i in range(3)]
RENAMED = [f"neutral_{i}" for i in range(3)]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def triangle_count(graph):
    edges = {tuple(sorted(edge)) for edge in graph["edges"]}
    nodes = range(graph["n"])
    require(len(edges) == len(graph["edges"]), "Duplicate edges")
    require(all(0 <= i < j < len(nodes) for i, j in edges), "Invalid edge")
    return sum(
        (i, j) in edges and (j, k) in edges and (i, k) in edges
        for i, j, k in combinations(nodes, 3)
    )


def main():
    for name, digest in read("manifest.json").items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name)
    plan = read("protocol.json")
    graphs = read("graphs.json")
    truth = {g["id"]: triangle_count(g) for g in graphs}
    require(len(truth) == len(graphs) == plan["independent_graphs"] == 96, "Graph count")
    require(all(g["answer"] == truth[g["id"]] for g in graphs), "Graph answer mismatch")
    scores = defaultdict(dict)
    with (ROOT / "scores.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            case, key = row["case_id"], row["variant"]
            require(key not in scores[case], f"Duplicate {case} {key}")
            require(truth[case] == int(row["exact_answer"]), case)
            ok = int(row["model_answer"]) == truth[case]
            require(int(row["correct"]) == ok, f"Incorrect grade {case} {key}")
            require(row["outcome"] == ("correct" if ok else "wrong"), case)
            scores[case][key] = ok
    require(set(scores) == set(truth), "Missing graphs")
    require(all(set(g) == set(ORIGINAL + RENAMED) for g in scores.values()), "Missing arms")
    pairs = Counter((g[ORIGINAL[0]], g[RENAMED[0]]) for g in scores.values())
    lost, gained = pairs[True, False], pairs[False, True]
    both = pairs[True, True]
    n = lost + gained
    p = min(1, 2 * sum(math.comb(n, i) for i in range(min(lost, gained) + 1)) / 2**n)
    delta = 100 * (gained - lost) / len(scores)
    reported = read("summary.json")["analysis"]
    require((lost, gained) == (reported["losses"], reported["gains"]), "Transitions")
    require(math.isclose(reported["primary_p_two_sided"], p), "McNemar p")
    require(math.isclose(reported["primary_delta_pp"], delta), "Paired difference")
    print(f"{plan['model']} | 96 graphs | 576 numeric answers | 0 cutoffs")
    print(f"Planned pair   {both + lost}/96 -> {both + gained}/96   {delta:+.2f} pp")
    print(
        f"Stayed right {both} | became wrong {lost} | recovered {gained} | "
        f"stayed wrong {pairs[False, False]}"
    )
    print(f"Exact two-sided McNemar p = {p:.7f}")
    stable = [g for g in scores.values() if all(g[k] for k in ORIGINAL)]
    misses = sum(not all(g[k] for k in RENAMED) for g in stable)
    print(
        f"Exploratory    {misses}/{len(stable)} correct on all originals "
        "missed at least one renaming"
    )


if __name__ == "__main__":
    main()
