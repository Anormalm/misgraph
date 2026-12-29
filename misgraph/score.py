"""Score frozen MisGraph prompts from raw final text, with the graph as the sampling unit."""

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from . import __version__
from .grading import grade

ROOT = Path(__file__).resolve().parent
TRACKS = ("unhinted", "hinted")
SPLITS = ("validation", "test")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return obj


def iter_rows(path):
    with path.open("rb") as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(
                    line.rstrip(b"\r\n").decode("utf8"), object_pairs_hook=unique, parse_constant=reject_constant
                )
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{number}: {exc.msg} (column {exc.colno})") from exc
            except (ValueError, RecursionError) as exc:
                raise ValueError(f"{path}:{number}: {exc}") from exc
            yield number, row


def read_rows(path):
    return [row for _, row in iter_rows(path)]


def parse_final(text):
    # The task asks for one JSON object. A single Markdown JSON fence is tolerated.
    cleaned = text.strip()
    lines = cleaned.splitlines()
    if len(lines) >= 3 and lines[0] in ("```json", "```") and lines[-1] == "```":
        cleaned = "\n".join(lines[1:-1])
    try:
        obj = json.loads(cleaned, object_pairs_hook=unique, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        return None
    return obj if isinstance(obj, dict) else None


def reject_constant(value):
    raise ValueError("Invalid JSON number " + value)


def predictions(path, keys):
    result = {}
    for number, row in iter_rows(path):
        location = f"{path}:{number}: "
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise TypeError(location + "Each prediction must be a JSON object with a string id.")
        pid = row["id"]
        if pid in result:
            raise ValueError(f"{location}duplicate prediction id: {pid}")
        if pid not in keys:
            raise ValueError(location + "Unknown or out-of-track prediction id: " + pid)
        if row.get("finish") not in ("stop", "length", "error") or not isinstance(
            row.get("text"), str
        ):
            raise ValueError(location + "Each prediction needs text and finish (stop, length, or error).")
        result[pid] = row
    return result


def canonical_answer(obj, vertices):
    """Undo the naming permutation before testing agreement across the two answers."""
    index = {v: i for i, v in enumerate(vertices)}

    def triples(side):
        return frozenset(tuple(sorted(index[v] for v in tri)) for tri in obj[side])

    return obj["answer"], triples("gained"), triples("lost")


def evaluate(keys, submitted):
    rows = []
    for pid, key in keys.items():
        pred = submitted.get(pid, {"finish": "missing", "text": ""})
        obj = parse_final(pred["text"])
        s = grade({"finish": pred["finish"], "response": obj}, key)
        if s["valid"]:
            s["_canonical"] = canonical_answer(obj, key["vertices"])
        rows.append(
            dict(
                id=pid,
                family=key["family"],
                n=key["n"],
                endpoints=key["endpoints"],
                regime=key["regime"],
                sign=key["sign"],
                finish=pred["finish"],
                **s,
            )
        )
    pairs = defaultdict(list)
    for row in rows:
        pairs[row["family"]].append(row)
    for first, second in pairs.values():
        answer_a = first.pop("_canonical", None)
        answer_b = second.pop("_canonical", None)
        agree = None if answer_a is None or answer_b is None else answer_a == answer_b
        first["pair_agrees"] = second["pair_agrees"] = agree
    return rows


def family_scores(rows):
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["family"]].append(r)
    result = {}
    for family, variants in grouped.items():
        assert len(variants) == 2
        r = variants[0]
        result[family] = (
            (r["n"], r["endpoints"], r["regime"], r["sign"]),
            int(all(v["joint"] for v in variants)),
        )
    return result


def estimate(families):
    strata = defaultdict(list)
    for cell, value in families.values():
        strata[cell].append(value)
    rng = random.Random(34091)
    # Fixed cell quotas. Draw whole graph families within their cell.
    samples = sorted(
        sum(sum(rng.choices(values, k=len(values))) for values in strata.values()) / len(families)
        for _ in range(2000)
    )
    return {
        "rate": mean(v for _, v in families.values()),
        "bootstrap_95": [samples[49], samples[1949]],
        "families": len(families),
    }


def summary(rows, families):
    tp, fp, fn = (sum(r[k] for r in rows) for k in ("tp", "fp", "fn"))
    omitted = ("gained_missing", "lost_missing", "gained_extra", "lost_extra")
    groups = defaultdict(list)
    for cell, value in families.values():
        groups[cell].append(value)
    pairs = {r["family"]: r["pair_agrees"] for r in rows}
    return dict(
        graph_exact=estimate(families),
        valid_pairs=sum(a is not None for a in pairs.values()),
        agreeing_pairs=sum(a is True for a in pairs.values()),
        agreeing_wrong_pairs=sum(a is True and not families[f][1] for f, a in pairs.items()),
        valid_count_right_sets_wrong=sum(
            r["valid"] and r["count"] and not r["exact"] for r in rows
        ),
        graph_passes=sum(v for _, v in families.values()),
        prompts=len(rows),
        submitted=sum(r["finish"] != "missing" for r in rows),
        joint_correct=sum(r["joint"] for r in rows),
        count_correct=sum(r["count"] for r in rows),
        count_right_sets_wrong=sum(r["count"] and not r["exact"] for r in rows),
        valid=sum(r["valid"] for r in rows),
        cutoffs=sum(r["cutoff"] for r in rows),
        errors=sum(r["finish"] == "error" for r in rows),
        witness_micro_f1=2 * tp / (2 * tp + fp + fn),
        **{k: sum(len(r[k]) for r in rows) for k in omitted},
        by_cell=[
            {
                "n": n,
                "endpoints": k,
                "regime": regime,
                "sign": sign,
                "graph_passes": sum(values),
                "families": len(values),
            }
            for (n, k, regime, sign), values in sorted(groups.items())
        ],
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--split", choices=SPLITS, default="test")
    parser.add_argument("--track", choices=TRACKS, default="unhinted")
    parser.add_argument("--details", type=Path, help="Write per-prompt errors to a new JSONL file.")
    parser.add_argument(
        "--compare", type=Path, help="Second predictions file. Report first minus second."
    )
    args = parser.parse_args(argv)
    keys = {
        r["id"]: r
        for r in read_rows(ROOT / "data" / (args.split + "-keys.jsonl"))
        if r["track"] == args.track
    }
    try:
        rows = evaluate(keys, predictions(args.predictions, keys))
        if args.compare:
            other = family_scores(evaluate(keys, predictions(args.compare, keys)))
    except (ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))
    families = family_scores(rows)
    report = dict(
        version=__version__,
        benchmark_version="0.1.0",
        split=args.split,
        track=args.track,
        **summary(rows, families),
    )
    if args.compare:
        report["paired_graph_exact_difference"] = estimate(
            {f: (cell, score - other[f][1]) for f, (cell, score) in families.items()}
        )
    if args.details:
        try:
            details = args.details.open("x", encoding="utf8")
        except OSError as exc:
            parser.error(str(exc))
        with details as f:
            for row in rows:
                print(json.dumps(row), file=f)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
