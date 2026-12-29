"""Checks for the evidence cited in the README and the exported examples."""

import json
import tempfile
import unittest
from pathlib import Path

from examples.check_update import check_update
from experiments.audit import DATA, archived, audit
from experiments.gallery import gallery
from misgraph.baselines import solve
from misgraph.explore import cases, main
from misgraph.score import read_rows


class ReplayTests(unittest.TestCase):
    def test_actual_proposals(self):
        item = next(
            row
            for row in read_rows(DATA / "observations.jsonl")
            if row["id"].startswith("be36a135f8")
        )
        g1 = item["outputs"]["g1"]
        self.assertTrue(audit(item["prompt"], g1)["silent"])
        checked = check_update(item["prompt"], g1)
        self.assertEqual(checked["lost_missing"], [tuple("Wjq")])
        self.assertEqual(checked["gained_missing"], [tuple("HMW")])
        self.assertFalse(checked["joint"])
        self.assertTrue(check_update(item["prompt"], item["outputs"]["astra"])["joint"])

    def test_archive_counts_and_identical_replays(self):
        rows = list(archived())
        self.assertEqual(len(rows), 384)
        original = next(
            item
            for item, model, r in rows
            if model == "astra" and item.get("study") == "overlap" and not r["joint"]
        )
        replays = [
            r
            for item, model, r in rows
            if item.get("study") == "recurrence" and item["id"] == original["id"]
        ]
        self.assertEqual(len(replays), 8)
        self.assertEqual([t for r in replays for t in r["gained_missing"]], [tuple("RXl")])
        failures = [r for item, m, r in rows if m == "astra" and not r["joint"]]
        self.assertEqual(len(failures), 7)
        self.assertTrue(all(r["supported"] and not r["checked"] for r in failures))
        hinted = [
            r
            for item, m, r in rows
            if m == "g1" and "study" not in item and item["condition"] == "hint"
        ]
        self.assertEqual(
            [
                sum(r[f] for r in hinted)
                for f in ("valid", "balanced", "supported", "checked", "silent", "joint")
            ],
            [16, 16, 14, 7, 5, 2],
        )

    def test_first_edge_and_intermediate(self):
        sample = cases("validation")
        first = sample[0]["views"][1]["answers"]
        self.assertEqual(first["first"]["answer"], first["oracle"]["answer"])
        self.assertEqual(len(first["oracle"]["lost"]) - len(first["first"]["lost"]), 2)
        for graph in sample:
            for view in graph["views"].values():
                answers = view["answers"]
                self.assertEqual(
                    answers["intermediate"] == answers["oracle"], graph["regime"] == "matching"
                )
        self.assertRaises(ValueError, solve, "", "unknown")

    def test_standalone_exports(self):
        self.assertEqual([g["model"] for g in gallery()], ["g1"] + ["astra"] * 7)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "explore.html"
            main([str(path)])
            data = json.loads(path.read_text(encoding="utf8").split("const data = ", 1)[1].split(";\n", 1)[0])
            self.assertEqual(list(data), ["validation"])
            self.assertEqual(len(data["validation"]), 72)
            self.assertTrue(all(set(f["views"]) == {"1", "2"} for f in data["validation"]))
