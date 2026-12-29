# Evaluate a model

Start on validation. Freeze the model, prompt handling and decoding settings before running the test split. Use the supplied ordering and a fresh context for each question.

## 1. Export prompts

```sh
mkdir -p runs
python3 -m misgraph prompts --split validation > runs/questions.jsonl
```

Each line contains an ID and one prompt. Send only the prompt as a single user message. The reference protocol uses one sample, no tools, no demonstrations and no answer repair. For matched comparisons use an 8,192-token generation cap including reasoning, with greedy decoding or temperature zero where available. Identify runs with different or unobservable budgets.

If you already use Hugging Face Datasets, you can read the same local split directly. Run this from the repository root.

```python
from datasets import load_dataset

questions = load_dataset("json", data_files={"validation": "misgraph/data/validation.jsonl"}, split="validation")
questions = questions.filter(lambda row: row["track"] == "unhinted")
assert len(questions) == 144
```

## 2. Record each answer

Keep the ID and the raw visible answer string. Use `stop` for completed answers, `length` for cutoffs and `error` for unresolved request failures. Retry a transport failure only when it produced no answer. Preserve the first completed or truncated output. The [example adapter](../examples/predict.py) shows the complete loop with a local baseline.

```sh
python3 -m examples.predict < runs/questions.jsonl > runs/answers.jsonl
python3 -m misgraph score runs/answers.jsonl --split validation --details runs/details.jsonl
```

The example yields 2/72 validation graph passes. Replace the function in the adapter with your inference call. The scorer writes a fresh details file for each run. It lists missing and extra triangles, validity and paired agreement for each prompt.

## 3. Compare runs

The default split is `test` and the default track is `unhinted`. For the hinted track, use `--track hinted` on both export and scoring commands. Each track has its own prompt IDs. Compare two models on the same split and track.

```sh
python3 -m misgraph baseline oracle > runs/oracle.jsonl
python3 -m misgraph baseline zero > runs/zero.jsonl
python3 -m misgraph score runs/oracle.jsonl --compare runs/zero.jsonl
```

The paired difference is the first model's graph pass rate minus the second's. The example gives 1.0, or 100 percentage points. A missing prediction earns zero. Duplicate IDs, unknown IDs and IDs from another split or track reject the submission. For either predictions file, the scorer identifies the first invalid record by file path and one-based line number. Malformed model answers inside the `text` string still count as grading failures.

## 4. Report results

Give the benchmark version, split, track, passes and denominator, bootstrap interval, count accuracy, valid outputs, cutoffs, errors and missing predictions. Include the number of valid pairs when reporting agreement. Include the model snapshot, backend, precision, chat template, system message, decoding settings, reasoning budget, seed if available, evaluation date and prior exposure to the fixtures. Keep any repeated samples separate from the primary run.

Run `make check` from the repository root to reproduce all reference scores and verify the data. The equivalent commands are `python3 -m unittest discover -s tests -v`, `python3 -m misgraph verify` and `python3 -m experiments.reproduce`.

## 5. Inspect a failure

Run `python3 -m misgraph explore validation.html` to generate an offline, answer-bearing view of the validation set. Use `--split both` to include the test set. The explorer shows unhinted prompts. The source checkout also supports `python3 -m experiments.gallery gallery.html` for the archived model cases alongside the frozen data. Use a fresh filename for each export.
