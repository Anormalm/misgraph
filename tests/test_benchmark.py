"""Regression checks for the frozen protocol and the packaged entry points."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from misgraph import score
from misgraph.grading import grade
from misgraph.oracle import text_oracle

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, check=False):
    return subprocess.run(
        [sys.executable, "-m", "misgraph", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=check,
    )


class GradingTests(unittest.TestCase):
    def setUp(self):
        self.key = {
            "answer": 0,
            "gained": [list("ABC")],
            "lost": [list("BCD")],
            "vertices": list("ABCD"),
        }
        self.answer = {"answer": 0, "gained": [list("CBA")], "lost": [list("DCB")]}

    def check_answer(self, obj, finish="stop"):
        return grade({"finish": finish, "response": obj}, self.key)

    def test_triangle_order_and_direction(self):
        self.assertTrue(self.check_answer(self.answer)["joint"])
        wrong = self.check_answer({"answer": 0, "gained": [list("BCD")], "lost": [list("ABC")]})
        self.assertTrue(wrong["count"])
        self.assertEqual((wrong["fp"], wrong["fn"]), (2, 2))
        self.assertFalse(wrong["joint"])

    def test_invalid_or_truncated_answers(self):
        for edit in (
            {"answer": True},
            {"answer": 0.0},
            {"gained": [list("ABC"), list("CAB")]},
            {"gained": [list("ABA")]},
            {"lost": [list("BCd")]},
            {"lost": [list("ABC")]},
            {"extra": 1},
            {"lost": None},
        ):
            with self.subTest(edit=edit):
                self.assertFalse(self.check_answer({**self.answer, **edit})["valid"])
        for finish in ("length", "error", "missing"):
            self.assertFalse(self.check_answer(self.answer, finish)["joint"])

    def test_json_extraction(self):
        raw = json.dumps(self.answer)
        self.assertEqual(score.parse_final("```json\n" + raw + "\n```"), self.answer)
        for text in ('{"answer":0,"answer":1}', '{"answer":NaN}', raw + raw, "here " + raw):
            self.assertIsNone(score.parse_final(text))

    def test_worked_example(self):
        prompt = "Graph\nA:BEF B:AE C:DF D:C E:AB F:AC\nDelete AB CD. Add AC BD."
        self.assertEqual(text_oracle(prompt), ([tuple("ACF")], [tuple("ABE")]))


class IntegrationTests(unittest.TestCase):
    def test_export_and_example(self):
        export = cli("prompts", "--split", "validation", check=True).stdout
        questions = [json.loads(line) for line in export.splitlines()]
        self.assertEqual(len(questions), 144)
        self.assertTrue(all(set(q) == {"prompt", "id"} for q in questions))
        predicted = subprocess.check_output(
            [sys.executable, "-m", "examples.predict"], cwd=ROOT, input=export, text=True
        )
        self.assertEqual(
            predicted, cli("baseline", "first", "--split", "validation", check=True).stdout
        )

    def test_all_frozen_references(self):
        references = json.loads((ROOT / "docs/reference-results.json").read_text())
        self.assertEqual(len(references), 20)
        with tempfile.TemporaryDirectory() as directory:
            predictions = Path(directory) / "predictions.jsonl"
            for ref in references:
                method = ref.pop("method")
                args = ["--split", ref["split"], "--track", ref["track"]]
                with self.subTest(method=method, args=args):
                    predictions.write_text(cli("baseline", method, *args, check=True).stdout)
                    actual = json.loads(cli("score", predictions, *args, check=True).stdout)
                    self.assertEqual(actual, ref)

    def test_pairs_missing_duplicate_and_wrong_track(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pred.jsonl"
            other = Path(directory) / "empty.jsonl"
            other.write_text("")
            baseline = cli("baseline", "oracle", check=True).stdout.splitlines(keepends=True)
            path.write_text("".join(baseline[1:]))
            result = json.loads(cli("score", path, "--compare", other, check=True).stdout)
            self.assertEqual(result["valid_pairs"], 287)
            self.assertEqual(result["graph_passes"], 287)
            self.assertEqual(result["paired_graph_exact_difference"]["rate"], 287 / 288)
            self.assertNotEqual(cli("score", path, "--track", "hinted").returncode, 0)
            path.write_text(baseline[0] * 2)
            self.assertIn("duplicate", cli("score", path).stderr)

    def test_prediction_file_errors_locate_the_first_bad_record(self):
        key = next(r for r in score.read_rows(score.ROOT / "data/validation-keys.jsonl")
                   if r["track"] == "unhinted")
        valid = json.dumps({"id": key["id"], "finish": "stop", "text": "not JSON"})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "comparison.jsonl"
            first = Path(directory) / "first.jsonl"
            first.write_text(valid)
            for bad, message in [
                ("{", "column 2"), (valid, "duplicate prediction id"),
                ('{"id":"x","id":"y"}', "Duplicate JSON field"),
                ("[]", "string id"), ('{"id":"other"}', "out-of-track"),
                ('{"id":NaN}', "Invalid JSON number"),
            ]:
                with self.subTest(bad=bad):
                    path.write_text(valid + "\n" + bad + "\n{")
                    result = cli("score", first, "--split", "validation", "--compare", path)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(f"{path}:2:", result.stderr)
                    self.assertIn(message, result.stderr)
                    self.assertEqual(result.stdout, "")

    def test_consistency_with_wrong_and_missing_predictions(self):
        keys = {
            r["id"]: r
            for r in score.read_rows(score.ROOT / "data/validation-keys.jsonl")
            if r["track"] == "unhinted"
        }
        zero = {"answer": 0, "gained": [], "lost": []}
        submitted = {pid: {"text": json.dumps(zero), "finish": "stop"} for pid in keys}
        ids = list(keys)
        submitted[ids[0]]["text"] = json.dumps({**zero, "answer": 1})
        rows = score.evaluate(keys, submitted)
        self.assertEqual(sum(r["pair_agrees"] is False for r in rows), 2)
        del submitted[ids[0]]
        rows = score.evaluate(keys, submitted)
        self.assertEqual(sum(r["pair_agrees"] is None for r in rows), 2)

    def test_details_are_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pred.jsonl"
            details = Path(directory) / "details.jsonl"
            path.write_text("")
            cli("score", path, "--details", details, check=True)
            self.assertEqual(len(score.read_rows(details)), 576)
            self.assertNotEqual(cli("score", path, "--details", details).returncode, 0)


if __name__ == "__main__":
    unittest.main()
