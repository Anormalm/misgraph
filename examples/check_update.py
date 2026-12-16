"""Replay one real proposal against a local triangle index. No database or API required."""

from misgraph.baselines import solve
from misgraph.grading import grade
from misgraph.score import read_rows
from experiments.audit import DATA, gold


def check_update(prompt, output):
    """Trust the input graph and edit list. Accept only an exact proposal."""
    target = solve(prompt, "oracle")
    key = dict(**target, vertices=[token[0] for token in prompt.splitlines()[1].split()])
    result = grade(output, key)
    return {
        k: result[k]
        for k in (
            "count",
            "valid",
            "joint",
            "lost_missing",
            "gained_missing",
            "lost_extra",
            "gained_extra",
        )
    }


def main():
    item = next(
        r
        for r in read_rows(DATA / "observations.jsonl")
        if (r["graph"], r["edit"], r["condition"]) == ("large05", "preserve", "hint")
    )
    prompt = item["prompt"]
    key = gold(prompt)
    print(prompt.splitlines()[2])
    print("Trusted net change", key["answer"])
    for model in ("g1", "astra"):
        output = item["outputs"][model]
        r = check_update(prompt, output)
        print("\n", model, output["response"], sep=" ")
        print("Count check", "PASS" if r["count"] else "FAIL")
        print("Full update", "ACCEPT" if r["joint"] else "REJECT")
        for field in ("lost_missing", "gained_missing", "lost_extra", "gained_extra"):
            if r[field]:
                print(field, *("".join(t) for t in r[field]))


if __name__ == "__main__":
    main()
