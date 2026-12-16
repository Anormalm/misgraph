"""Rebuild the frozen synthetic benchmark. Only writes into a new or empty directory."""

import argparse
import hashlib
import itertools
import json
import random
import string
from pathlib import Path

from .oracle import HINT, TASK, TITLE

SEED = 92831761
STRATA = [
    (24, 4, "matching"),
    (24, 16, "matching"),
    (48, 4, "matching"),
    (48, 16, "matching"),
    (48, 40, "matching"),
    (48, 16, "overlap"),
]
SPLITS = [("validation", 4), ("test", 16)]


def digest(text):
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def write_rows(path, rows):
    path.write_text(
        "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows), encoding="utf8"
    )


def neighbors(n, edges):
    rows = [set() for _ in range(n)]
    for u, v in edges:
        rows[u].add(v)
        rows[v].add(u)
    return rows


def connected(adj):
    seen = {0}
    pending = [0]
    while pending:
        added = adj[pending.pop()] - seen
        seen.update(added)
        pending.extend(added)
    return len(seen) == len(adj)


def signature(adj):
    # Unequal signatures certify nonisomorphism. Reject ties conservatively.
    colors = [str(len(row)) for row in adj]
    for _ in range(2):
        colors = [
            digest(colors[v] + "|" + ",".join(sorted(colors[u] for u in row)))
            for v, row in enumerate(adj)
        ]
    return digest(",".join(sorted(colors)))


def edit_edges(vertices, regime, rng):
    order = rng.sample(vertices, len(vertices))
    if regime == "matching":
        pairs = zip(order[::2], order[1::2])
    else:
        pairs = zip(order, order[1:] + order[:1])
    return {tuple(sorted(edge)) for edge in pairs}


def hits(edges, adj):
    return {tuple(sorted((u, v, w))) for u, v in edges for w in adj[u] & adj[v]}


def double_hit(triangles, edits):
    return sum(sum(e in edits for e in itertools.combinations(t, 2)) > 1 for t in triangles)


def sample_case(n, k, regime, sign, seen, rng):
    universe = list(itertools.combinations(range(n), 2))
    while True:
        endpoints = rng.sample(range(n), k)
        removed = edit_edges(endpoints, regime, rng)
        added = edit_edges(endpoints, regime, rng)
        if removed & added:
            continue
        available = [e for e in universe if e not in removed and e not in added]
        fixed = set(rng.sample(available, 3 * n - len(removed)))
        before, after = neighbors(n, fixed | removed), neighbors(n, fixed | added)
        if not connected(before) or not connected(after):
            continue
        lost, gained = hits(removed, before), hits(added, after)
        delta = len(gained) - len(lost)
        if (delta > 0) - (delta < 0) != sign or not (lost or gained):
            continue
        if regime == "overlap" and not (double_hit(lost, removed) and double_hit(gained, added)):
            continue
        sigs = [signature(before), signature(after)]
        if sigs[0] == sigs[1] or any(s in seen for s in sigs):
            continue
        seen.update(sigs)
        return before, sorted(removed), sorted(added), gained, lost, sigs


def render(rows, removed, added, names, display_order, hint):
    lines = [
        TITLE,
        " ".join(
            names[v] + ":" + "".join(names[u] for u in sorted(rows[v])) for v in display_order
        ),
    ]

    def show(edges):
        return " ".join(names[u] + names[v] for u, v in edges)

    lines.append("Delete " + show(removed) + ". Add " + show(added) + ".")
    if hint:
        lines.append(HINT)
    return "\n".join(lines + [TASK])


def transported(triples, mapping):
    return sorted(sorted(mapping[v] for v in t) for t in triples)


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit("Choose an empty output directory.")
    rng = random.Random(SEED)
    seen = set()
    for split, per_cell in SPLITS:
        prompts, keys = [], []
        for n, k, regime in STRATA:
            for sign in (-1, 0, 1):
                for _ in range(per_cell):
                    rows, removed, added, gained, lost, sigs = sample_case(
                        n, k, regime, sign, seen, rng
                    )
                    rng.shuffle(removed)
                    rng.shuffle(added)
                    order = rng.sample(range(n), n)
                    names = rng.sample(string.ascii_letters, n)
                    alternate = rng.sample(names, n)
                    assert names != alternate
                    for label, mapping in enumerate((names, alternate), 1):
                        for track in ("unhinted", "hinted"):
                            prompt = render(rows, removed, added, mapping, order, track == "hinted")
                            pid = digest(prompt)
                            prompts.append({"id": pid, "track": track, "prompt": prompt})
                            keys.append(
                                {
                                    "id": pid,
                                    "family": sigs[0],
                                    "after_signature": sigs[1],
                                    "n": n,
                                    "endpoints": k,
                                    "regime": regime,
                                    "sign": sign,
                                    "label": label,
                                    "track": track,
                                    "vertices": mapping,
                                    "answer": len(gained) - len(lost),
                                    "gained": transported(gained, mapping),
                                    "lost": transported(lost, mapping),
                                }
                            )
        rng.shuffle(prompts)
        write_rows(out / (split + ".jsonl"), prompts)
        write_rows(out / (split + "-keys.jsonl"), sorted(keys, key=lambda r: r["id"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    generate(parser.parse_args(argv).directory)


if __name__ == "__main__":
    main()
