"""Verify the archive and independently enumerate the triangles in every literal prompt."""

import hashlib
import itertools
import json
from collections import Counter, defaultdict

from .baselines import solve
from .generate import SPLITS, STRATA, connected, neighbors, signature
from .grading import grade
from .oracle import HINT, text_oracle
from .score import ROOT, read_rows


def check_family(group, all_signatures):
    assert len(group) == 4
    indexed = {(k["label"], k["track"]): (q, k) for q, k in group}
    assert len(indexed) == 4
    base, key = indexed[1, "unhinted"]
    alt, alt_key = indexed[2, "unhinted"]
    table = str.maketrans(dict(zip(key["vertices"], alt_key["vertices"])))
    # Only the names in the graph and edge tokens may change under relabeling.
    old_lines, new_lines = base.splitlines(), alt.splitlines()
    assert old_lines[0] == new_lines[0] and old_lines[3:] == new_lines[3:]
    assert old_lines[1].translate(table) == new_lines[1]

    def parse_edits(line):
        return [v.split() for v in line[7:-1].split(". Add ")]

    old_edits = parse_edits(old_lines[2])
    assert [[e.translate(table) for e in edges] for edges in old_edits] == parse_edits(new_lines[2])
    for label in (1, 2):
        plain = indexed[label, "unhinted"][0]
        hinted = indexed[label, "hinted"][0]
        assert hinted.splitlines() == plain.splitlines()[:3] + [HINT] + plain.splitlines()[3:]
    names = key["vertices"]
    assert set(names) == set(alt_key["vertices"]) and names != alt_key["vertices"]
    idx = {name: i for i, name in enumerate(names)}
    edges = {
        tuple(sorted((idx[token[0]], idx[w]))) for token in old_lines[1].split() for w in token[2:]
    }
    deleted, added = ({tuple(sorted((idx[u], idx[v]))) for u, v in pack} for pack in old_edits)
    assert deleted <= edges and not added & edges
    after_edges = (edges - deleted) | added
    before, after = (neighbors(len(names), e) for e in (edges, after_edges))
    assert len(edges) == len(after_edges) == 3 * key["n"] and connected(before) and connected(after)
    assert [len(r) for r in before] == [len(r) for r in after]
    incidences = [Counter(v for e in pack for v in e) for pack in (deleted, added)]
    assert incidences[0] == incidences[1] and len(incidences[0]) == key["endpoints"]
    assert set(incidences[0].values()) == ({2} if key["regime"] == "overlap" else {1})
    if key["regime"] == "overlap":
        for field, edits in [("gained", added), ("lost", deleted)]:
            assert any(
                sum(
                    tuple(sorted(pair)) in edits
                    for pair in itertools.combinations([idx[v] for v in tri], 2)
                )
                >= 2
                for tri in key[field]
            )
    sigs = {signature(before), signature(after)}
    assert len(sigs) == 2 and not sigs & all_signatures
    assert signature(before) == key["family"] and signature(after) == key["after_signature"]
    all_signatures.update(sigs)


def main():
    if not __debug__:
        raise SystemExit("Verification requires Python assertions. Run without -O.")
    manifest = json.loads((ROOT / "manifest.json").read_text())
    for f, h in manifest["sha256"].items():
        assert hashlib.sha256((ROOT / f).read_bytes()).hexdigest() == h, f
    seen = set()
    ids = set()
    for split, quota in SPLITS:
        prompts = read_rows(ROOT / "data" / (split + ".jsonl"))
        gold = read_rows(ROOT / "data" / (split + "-keys.jsonl"))
        keys = {k["id"]: k for k in gold}
        groups = defaultdict(list)
        assert len(prompts) == len(keys) == len(gold) == len(STRATA) * 3 * quota * 4
        for q in prompts:
            pid = q["id"]
            assert pid not in ids and hashlib.sha256(q["prompt"].encode()).hexdigest() == pid
            ids.add(pid)
            k = keys[pid]
            assert q["track"] == k["track"]
            gains, losses = text_oracle(q["prompt"])
            assert list(map(list, gains)) == k["gained"] and list(map(list, losses)) == k["lost"]
            delta = len(gains) - len(losses)
            assert (gains or losses) and delta == k["answer"] and (delta > 0) - (delta < 0) == k["sign"]
            assert grade({"finish": "stop", "response": solve(q["prompt"], "oracle")}, k)["joint"]
            groups[k["family"]].append((q["prompt"], k))
        quotas = Counter()
        for group in groups.values():
            check_family(group, seen)
            k = group[0][1]
            quotas[k["n"], k["endpoints"], k["regime"], k["sign"]] += 1
        assert quotas == {(n, e, r, s): quota for n, e, r in STRATA for s in (-1, 0, 1)}
        print(f"{split}: verified {len(groups)} graph families and {len(prompts)} literal prompts.")
    print("All graph controls, split boundaries, and hashes passed.")


if __name__ == "__main__":
    main()
