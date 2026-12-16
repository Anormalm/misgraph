"""Build a self-contained HTML explorer from the frozen fixtures."""

import argparse
import json
from pathlib import Path

from .baselines import METHODS, solve
from .score import ROOT, SPLITS, read_rows


def cases(split):
    prompts = {q["id"]: q["prompt"] for q in read_rows(ROOT / "data" / f"{split}.jsonl")}
    families = {}
    for key in read_rows(ROOT / "data" / f"{split}-keys.jsonl"):
        if key["track"] != "unhinted":
            continue
        family = families.setdefault(
            key["family"],
            {
                "id": key["family"],
                "n": key["n"],
                "k": key["endpoints"],
                "regime": key["regime"],
                "delta": key["answer"],
                "views": {},
            },
        )
        prompt = prompts[key["id"]]
        answers = {method: solve(prompt, method) for method in METHODS}
        if any(answers["oracle"][field] != key[field] for field in ("answer", "gained", "lost")):
            raise ValueError("Answer key mismatch for " + key["id"])
        family["views"][key["label"]] = {"prompt": prompt, "answers": answers}
    return sorted(
        families.values(), key=lambda row: (not row["id"].startswith("05e3e22092"), row["id"])
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="New HTML file to create.")
    parser.add_argument("--split", choices=(*SPLITS, "both"), default="validation")
    args = parser.parse_args(argv)
    splits = SPLITS if args.split == "both" else (args.split,)
    try:
        write_html(args.path, {name: cases(name) for name in splits})
    except OSError as exc:
        parser.error(str(exc))
    print(f"Open {args.path} in a browser. Includes answer keys for {', '.join(splits)}.")


def write_html(path, datasets):
    data = json.dumps(datasets, separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "explorer.html").read_text(encoding="utf8")
    with path.open("x", encoding="utf8") as output:
        output.write(template.replace("/*DATA*/", data))
