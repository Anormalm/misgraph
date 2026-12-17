"""Load each local configuration and check the relationships used by the card."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from datasets import get_dataset_config_names, load_dataset
from huggingface_hub import DatasetCard


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O so checks are active")
    root = args.directory.resolve()
    card = DatasetCard.load(str(root / "README.md"))
    assert card.data.license == "cc-by-4.0"
    manifest = json.loads((root / "manifest.json").read_text())
    reference = Path(__file__).with_name("manifest.json")
    assert manifest == json.loads(reference.read_text())
    configs = get_dataset_config_names(str(root))
    assert len(configs) == 8
    db = {}
    checked = set()
    for spec in card.data.configs:
        name = spec["config_name"]
        tables = load_dataset(str(root), name)
        for data in spec["data_files"]:
            path = root / data["path"]
            meta = manifest[path.stem]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"]
            checked.add(path.stem)
            table = tables[data["split"]]
            assert len(table) == meta["rows"]
            db[name, data["split"]] = list(table)
            print(name, data["split"], len(table))
    assert checked == set(manifest)
    assert load_dataset(str(root), split="test")[0] == db["renaming", "test"][0]
    pairs = {r["case_id"]: r for r in db["renaming", "test"]}
    for row in db["triangle_scores", "test"]:
        graph = pairs[row["case_id"]]
        assert graph[row["variant"]] == row["model_answer"]
        assert graph["exact_answer"] == row["exact_answer"]
    for row in db["triangle_graphs", "test"]:
        assert pairs[row["id"]]["exact_answer"] == row["answer"]
    before = [g["original_0"] == g["exact_answer"] for g in pairs.values()]
    after = [g["neutral_0"] == g["exact_answer"] for g in pairs.values()]
    losses = sum(a and not b for a, b in zip(before, after))
    gains = sum(b and not a for a, b in zip(before, after))
    assert (len(pairs), sum(before), sum(after), losses, gains) == (96, 83, 60, 32, 9)
    for split in ("validation", "test"):
        questions = {r["id"]: r for r in db["updates", split]}
        keys = {r["id"]: r for r in db["update_keys", split]}
        assert len(questions) == len(db["updates", split])
        assert questions.keys() == keys.keys()
        for digest, question in questions.items():
            assert set(question) == {"id", "track", "prompt"}
            assert hashlib.sha256(question["prompt"].encode()).hexdigest() == digest
            assert keys[digest]["track"] == question["track"]
        assert set(Counter(r["family"] for r in keys.values()).values()) == {4}
    hard = {r["id"]: r for r in db["hard_prompts", "test"]}
    scores = db["hard_scores", "test"]
    assert len(hard) == 960 and len({(r["model"], r["id"]) for r in scores}) == 4800
    assert all(hard[r["id"]]["ground_truth"] == r["ground_truth"] for r in scores)
    assert sum(not r["correct"] for r in scores) == 2515
    assert sum(not r["correct"] and r["finish_reason"] == "length" for r in scores) == 2345
    qa = defaultdict(dict)
    for row in db["graphqa_triangle", "test"]:
        qa[row["case_id"]][row["variant"]] = row["prompt"]
    assert len(qa) == 468
    assert all(
        g["original"] == g["repeat"] and g["neutral"] == g["neutral_repeat"] for g in qa.values()
    )
    assert sum(g["neutral"] != g["neutral_sorted"] for g in qa.values()) == 448
    print("All configurations, hashes, joins and headline counts passed.")


if __name__ == "__main__":
    main()
