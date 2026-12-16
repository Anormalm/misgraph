"""Replay model proposals against a derived triangle index, without writing to a database."""

import hashlib
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from misgraph.baselines import solve
from misgraph.grading import grade
from misgraph.oracle import text_oracle
from misgraph.score import read_rows

DATA = Path(__file__).parent / "pilot"


@lru_cache(maxsize=None)
def gold(prompt):
    gains, losses = text_oracle(prompt)
    key = dict(
        vertices=[r[0] for r in prompt.splitlines()[1].split()],
        gained=gains,
        lost=losses,
        answer=len(gains) - len(losses),
    )
    # The fast verifier and exhaustive enumeration must independently agree.
    assert solve(prompt, "oracle") == {
        k: [list(t) for t in key[k]] if k != "answer" else key[k]
        for k in ("answer", "gained", "lost")
    }
    return key


def audit(prompt, output):
    """Compare increasingly strict acceptance rules on the same extracted response."""
    key = gold(prompt)
    r = grade(output, key)
    obj = output["response"]
    balanced = r["valid"] and len(obj["gained"]) - len(obj["lost"]) == obj["answer"]
    supported = balanced and r["fp"] == 0
    # Even a trusted net count and truthful individual entries can miss replacements.
    checked = supported and r["count"]
    if checked:
        assert r["joint"] == (r["fn"] == 0)
    return dict(
        **r,
        balanced=balanced,
        supported=supported,
        checked=checked,
        silent=checked and not r["joint"],
    )


def archived():
    for name in ("observations", "stress"):
        for item in read_rows(DATA / (name + ".jsonl")):
            assert hashlib.sha256(item["prompt"].encode()).hexdigest() == item["id"]
            for model, output in item["outputs"].items():
                yield item, model, audit(item["prompt"], output)


def replay():
    groups = defaultdict(list)
    misses = []
    for item, model, result in archived():
        study = item.get("study", "precision")
        condition = "hint" if item["condition"] == "hint" else "no_hint"
        groups[study, model, condition].append(result)
        if model == "astra" and not result["joint"]:
            misses.append(
                dict(
                    study=study,
                    run=item["run"],
                    condition=condition,
                    id=item["id"],
                    **{
                        k: result[k]
                        for k in (
                            "predicted_delta",
                            "tp",
                            "gained_missing",
                            "lost_missing",
                            "gained_extra",
                            "lost_extra",
                            "supported",
                        )
                    },
                )
            )
    fields = (
        "valid",
        "count",
        "balanced",
        "supported",
        "checked",
        "silent",
        "joint",
        "tp",
        "fp",
        "fn",
    )
    summaries = [
        dict(
            study=study,
            model=model,
            condition=condition,
            responses=len(rows),
            **{k: sum(r[k] for r in rows) for k in fields},
        )
        for (study, model, condition), rows in sorted(groups.items())
    ]
    return dict(groups=summaries, astra_errors=misses)
