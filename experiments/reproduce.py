"""Recompute reference scores, edit diagnostics and the archived pilot from the repo root."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from misgraph import __version__, score
from misgraph.baselines import METHODS, solve
from misgraph.grading import grade
from .audit import gold, replay

ROOT = Path(__file__).resolve().parents[1]


def compare_methods():
    reports = []
    effects = []
    for split in score.SPLITS:
        questions = score.read_rows(score.ROOT / "data" / f"{split}.jsonl")
        gold = score.read_rows(score.ROOT / "data" / f"{split}-keys.jsonl")
        for track in score.TRACKS:
            keys = {k["id"]: k for k in gold if k["track"] == track}
            for method in METHODS:
                submitted = {
                    q["id"]: {"finish": "stop", "text": json.dumps(solve(q["prompt"], method))}
                    for q in questions
                    if q["track"] == track
                }
                rows = score.evaluate(keys, submitted)
                summary = score.summary(rows, score.family_scores(rows))
                reports.append(
                    dict(
                        method=method,
                        version=__version__,
                        benchmark_version="0.1.0",
                        split=split,
                        track=track,
                        **summary,
                    )
                )
                if track == "unhinted":
                    effects.extend(diagnostics(rows, split, method))
    return reports, effects


def diagnostics(rows, split, method):
    """Count a family only once and require both labelings to pass each check."""
    pairs = defaultdict(list)
    for row in rows:
        pairs[row["family"]].append(row)
    for condition in ("all", "matching", "overlap", "zero", "nonzero"):
        selected = []
        for pair in pairs.values():
            row = pair[0]
            sign_group = "zero" if row["sign"] == 0 else "nonzero"
            if condition in ("all", row["regime"], sign_group):
                selected.append(pair)
        count = sum(all(r["count"] for r in pair) for pair in selected)
        exact = sum(all(r["joint"] for r in pair) for pair in selected)
        yield dict(
            split=split,
            method=method,
            condition=condition,
            graphs=len(selected),
            count=count,
            exact=exact,
            count_only=count - exact,
        )


def pilot():
    observations = score.read_rows(ROOT / "experiments/pilot/observations.jsonl")
    assert len({r["id"] for r in observations}) == len(observations) == 32
    buckets = defaultdict(list)
    for item in observations:
        prompt = item["prompt"]
        key = gold(prompt)
        for model, output in item["outputs"].items():
            result = grade(output, key)
            buckets[model, item["condition"], "all"].append(result)
            if key["answer"] == 0 and key["gained"]:
                buckets[model, item["condition"], "replacements"].append(result)
    for (model, condition, subset), rows in sorted(buckets.items()):
        yield dict(
            model=model,
            condition=condition,
            subset=subset,
            edits=len(rows),
            count=sum(r["count"] for r in rows),
            exact_sets=sum(r["exact"] for r in rows),
            valid=sum(r["valid"] for r in rows),
            joint=sum(r["joint"] for r in rows),
            cutoff=sum(r["cutoff"] for r in rows),
        )


def main():
    if not __debug__:
        raise SystemExit("Run without -O to enable the integrity checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh the checked-in summaries.")
    args = parser.parse_args()
    references, effects = compare_methods()
    for name, data in (
        ("docs/reference-results.json", references),
        ("experiments/effects.json", effects),
        ("experiments/pilot/results.json", list(pilot())),
        ("experiments/pilot/audit.json", replay()),
    ):
        path = ROOT / name
        if args.write:
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
        elif json.loads(json.dumps(data)) != json.loads(path.read_text(encoding="utf8")):
            raise SystemExit(f"Mismatch in {name}")
        print(f"Verified {name}")


if __name__ == "__main__":
    main()
