"""Build the MisGraph Hub directory from two pinned downloads and this checkout."""

import argparse
import csv
import hashlib
import json
import random
import re
import shutil
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

import networkx as nx


def check_hash(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"Unexpected SHA-256 for {path.name}: {actual}")


def write_rows(directory, name, rows):
    path = directory / f"{name}.jsonl"
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    return {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def fields(row, names):
    return {name: row[name] for name in names.split()}


def hard_tables(package):
    check_hash(package, "b1f7f7e87e0578d3632b6fe206c7307cc5f62fa7d7f46c5f640bf0f1700c09c3")
    with ZipFile(package) as archive:
        prompts = json.loads(archive.read("groundlm_hard_v1/data/prompts.json"))
        scores = json.loads(archive.read("groundlm_hard_v1/results/scored_results.json"))
    return {
        "hard_prompts": [
            fields(row, "id case_id task n replicate variant prompt ground_truth")
            for row in prompts
        ],
        "hard_scores": [
            fields(
                row,
                "id case_id model endpoint quantization task n variant ground_truth parsed_answer correct finish_reason format_compliant",
            )
            for row in scores
        ],
    }


def triangle_tables(path):
    hashes = json.loads((path / "manifest.json").read_text())
    for name in ("graphs.json", "scores.csv"):
        check_hash(path / name, hashes[name])
    graphs = json.loads((path / "graphs.json").read_text())
    for graph in graphs:
        graph["seed"] = str(graph["seed"])
    with (path / "scores.csv").open(newline="") as stream:
        scores = list(csv.DictReader(stream))
    for score in scores:
        for key in ("exact_answer", "model_answer", "prompt_tokens", "completion_tokens"):
            score[key] = int(score[key])
        score["correct"] = bool(int(score["correct"]))
    grouped = defaultdict(dict)
    for row in scores:
        case, slot = row["case_id"], row["variant"]
        if slot in grouped[case]:
            raise ValueError(f"Repeated answer for {case} {slot}")
        grouped[case][slot] = row["model_answer"]
    slots = [f"{arm}_{i}" for arm in ("original", "neutral") for i in range(3)]
    pairs = []
    for graph in graphs:
        case = graph["id"]
        answers = grouped[case]
        pairs.append(
            dict(case_id=case, exact_answer=graph["answer"], **{k: answers[k] for k in slots})
        )
    return {"renaming": pairs, "triangle_graphs": graphs, "triangle_scores": scores}


def read_graphqa(path):
    check_hash(path, "39efc3e7e82eb59386cc28203ce112c20213a950437311e9bfbf85cec7077c1a")
    buckets = defaultdict(list)
    groups = []
    for index, row in enumerate(json.loads(path.read_text())):
        node_count = int(row["nnodes"])
        edges = [tuple(map(int, pair)) for pair in re.findall(r"\((\d+), (\d+)\)", row["question"])]
        graph = nx.Graph()
        graph.add_nodes_from(range(node_count))
        graph.add_edges_from(edges)
        assert row["algorithm"] == "er" and row["text_encoding"] == "adjacency"
        assert len(graph) == node_count and nx.number_of_selfloops(graph) == 0
        assert len(edges) == graph.number_of_edges() == int(row["nedges"])
        answer = sum(nx.triangles(graph).values()) // 3
        assert answer == int(row["answer"].rstrip("."))
        fingerprint = (node_count, tuple(sorted(degree for _, degree in graph.degree())), answer)
        for group in buckets[fingerprint]:
            if nx.is_isomorphic(graph, group["graph"]):
                group["source_rows"].append(index)
                break
        else:
            group = {"graph": graph, "edges": edges, "source_rows": [index], "answer": answer}
            groups.append(group)
            buckets[fingerprint].append(group)
    return groups


def graphqa_prompts(groups):
    rows = []
    for group in groups:
        source_rows = group["source_rows"]
        case_id = f"graphqa-triangle-{source_rows[0]:03}"
        labels = [f"X{i:03}" for i in group["graph"]]
        renamed = labels.copy()
        rng = random.Random(case_id)
        while renamed == labels:
            rng.shuffle(renamed)
        conditions = (
            ("original", labels),
            ("repeat", labels),
            ("neutral", renamed),
            ("neutral_repeat", renamed),
            ("neutral_sorted", renamed),
        )
        for variant, names in conditions:
            edges = [[names[i], names[j]] for i, j in group["edges"]]
            if variant == "neutral_sorted":
                edges.sort()
            adjacency = {frozenset(edge) for edge in edges}
            count = sum(
                all(frozenset(e) in adjacency for e in combinations(triple, 2))
                for triple in combinations(names, 3)
            )
            assert count == group["answer"]
            lines = ["This is a simple undirected graph.", "Nodes: " + ", ".join(names), "Edges:"]
            lines.extend(" -- ".join(edge) for edge in edges)
            lines.extend(
                [
                    "Question: How many triangles are in this graph?",
                    'Return only {"answer": INTEGER}.',
                ]
            )
            rows.append(
                {
                    "id": f"{case_id}-{variant}",
                    "case_id": case_id,
                    "variant": variant,
                    "task": "triangle_count",
                    "n": len(names),
                    "nodes": names,
                    "edges": edges,
                    "ground_truth": count,
                    "source_rows": source_rows,
                    "prompt": "\n".join(lines),
                }
            )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hard_zip", type=Path, help="groundlm_hard_v1.zip")
    parser.add_argument("graphqa_json", type=Path, help="GraphQA zero-shot triangle file")
    parser.add_argument("destination", type=Path, help="New or empty output directory")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Use standard Python execution so graph checks run")
    source = Path(__file__).resolve().parent
    repo = source.parent
    root = args.destination
    if root.exists() and any(root.iterdir()):
        parser.error("Choose an empty directory")
    directory = root / "data"
    directory.mkdir(parents=True, exist_ok=True)
    tables = triangle_tables(repo / "studies" / "renaming")
    tables.update(hard_tables(args.hard_zip))
    tables["graphqa_triangle"] = graphqa_prompts(read_graphqa(args.graphqa_json))
    manifest = {name: write_rows(directory, name, rows) for name, rows in tables.items()}
    suite = repo / "misgraph"
    expected = json.loads((suite / "manifest.json").read_text())["sha256"]
    for filename, digest in sorted(expected.items()):
        path = suite / filename
        check_hash(path, digest)
        name = "updates_" + path.stem
        shutil.copyfile(path, directory / f"{name}.jsonl")
        manifest[name] = {"rows": len(path.read_bytes().splitlines()), "sha256": digest}
    reference = json.loads((source / "manifest.json").read_text())
    if reference != manifest:
        raise ValueError("Output differs from the published row counts or SHA-256 digests")
    for path in (source / "README.md", source / "manifest.json", repo / "LICENSE-DATA"):
        shutil.copyfile(path, root / path.name)
    print(json.dumps({name: entry["rows"] for name, entry in manifest.items()}))


if __name__ == "__main__":
    main()
