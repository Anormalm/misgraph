"""Make reference predictions using only the model-facing prompts."""

import argparse
import json

from .score import ROOT, SPLITS, TRACKS, read_rows


METHODS = ("zero", "first", "stale", "intermediate", "oracle")


def solve(prompt, method):
    if method not in METHODS:
        raise ValueError(f"Unknown method {method}")
    if method == "zero":
        return {"answer": 0, "gained": [], "lost": []}
    lines = prompt.splitlines()
    before = {token[0]: set(token[2:]) for token in lines[1].split()}
    deletes, inserts = (s.split() for s in lines[2][7:-1].split(". Add "))
    after = {v: adj.copy() for v, adj in before.items()}
    for u, v in deletes:
        after[u].remove(v)
        after[v].remove(u)
    # Vary only the graph used to find gains. Losses always use the original.
    if method == "stale":
        after = before
    elif method != "intermediate":
        for u, v in inserts:
            after[u].add(v)
            after[v].add(u)
    if method == "first":
        deletes, inserts = deletes[:1], inserts[:1]

    def through(edges, adj):
        triangles = {tuple(sorted((u, v, w))) for u, v in edges for w in adj[u] & adj[v]}
        return [list(t) for t in sorted(triangles)]

    gained, lost = through(inserts, after), through(deletes, before)
    return {"answer": len(gained) - len(lost), "gained": gained, "lost": lost}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=METHODS)
    parser.add_argument("--split", choices=SPLITS, default="test")
    parser.add_argument("--track", choices=TRACKS, default="unhinted")
    args = parser.parse_args(argv)
    for row in read_rows(ROOT / "data" / (args.split + ".jsonl")):
        if row["track"] == args.track:
            answer = solve(row["prompt"], args.method)
            print(json.dumps({"id": row["id"], "text": json.dumps(answer), "finish": "stop"}))


if __name__ == "__main__":
    main()
