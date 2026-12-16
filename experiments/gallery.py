"""Build the release explorer with selected historical errors and both benchmark splits."""

import argparse
from pathlib import Path

from misgraph.baselines import solve
from misgraph.explore import cases, write_html
from misgraph.score import SPLITS, read_rows
from .audit import DATA, audit


def example(item, model, caption):
    prompt = item["prompt"]
    oracle = solve(prompt, "oracle")
    edges = prompt.splitlines()[2][7:-1].split(". Add ")[0]
    answers = {"oracle": oracle}
    for name, output in item["outputs"].items():
        if audit(prompt, output)["valid"]:
            obj = output["response"]
            answers[name] = dict(
                answer=obj["answer"],
                **{side: sorted(sorted(t) for t in obj[side]) for side in ("gained", "lost")},
            )
    assert model in answers
    return dict(
        id=item["id"],
        n=len(prompt.splitlines()[1].split()),
        k=len(set(edges.replace(" ", ""))),
        regime=item.get("study", "precision"),
        delta=oracle["answer"],
        model=model,
        caption=caption,
        hint=item["condition"] == "hint",
        views={1: dict(prompt=prompt, answers=answers)},
    )


def gallery():
    start = next(
        r
        for r in read_rows(DATA / "observations.jsonl")
        if (r["graph"], r["edit"], r["condition"]) == ("large05", "preserve", "hint")
    )
    yield example(
        start,
        "g1",
        "G1 returned two empty lists. Its count was right. Switch to Astra to see what changed.",
    )
    for row in read_rows(DATA / "stress.jsonl"):
        result = audit(row["prompt"], row["outputs"]["astra"])
        if result["joint"]:
            continue
        missing = ["".join(t) for s in ("gained", "lost") for t in result[s + "_missing"]]
        total = result["tp"] + result["fn"]
        caption = f"Astra listed {result['tp']} of {total} changes. It missed {' and '.join(missing)}."
        yield example(row, "astra", caption)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    data = {"pilot": list(gallery()), **{split: cases(split) for split in SPLITS}}
    write_html(args.path, data)


if __name__ == "__main__":
    main()
