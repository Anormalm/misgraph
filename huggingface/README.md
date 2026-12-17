---
pretty_name: MisGraph – Graph reasoning under renaming and edge edits
license: cc-by-4.0
language:
  - en
task_categories:
  - question-answering
tags:
  - graph-reasoning
  - robustness
  - evaluation
  - graphqa
  - structured-output
configs:
  - config_name: renaming
    default: true
    data_files:
      - split: test
        path: data/renaming.jsonl
  - config_name: triangle_graphs
    data_files:
      - split: test
        path: data/triangle_graphs.jsonl
  - config_name: triangle_scores
    data_files:
      - split: test
        path: data/triangle_scores.jsonl
  - config_name: graphqa_triangle
    data_files:
      - split: test
        path: data/graphqa_triangle.jsonl
  - config_name: hard_prompts
    data_files:
      - split: test
        path: data/hard_prompts.jsonl
  - config_name: hard_scores
    data_files:
      - split: test
        path: data/hard_scores.jsonl
  - config_name: updates
    data_files:
      - split: validation
        path: data/updates_validation.jsonl
      - split: test
        path: data/updates_test.jsonl
  - config_name: update_keys
    data_files:
      - split: validation
        path: data/updates_validation-keys.jsonl
      - split: test
        path: data/updates_test-keys.jsonl
---

# MisGraph

**We renamed the vertices of 96 graphs. Claude Sonnet 5.5’s triangle-counting accuracy fell from 86.5% to 62.5%.**

Every graph kept every edge. In the planned comparison, **32 correct answers became wrong** and 9 wrong answers became correct. The model returned a number on all 576 requests. None hit the token limit.

Start with row `r008` in the **renaming** viewer. The graph has 210 triangles.

| Same graph | Run 0 | Run 1 | Run 2 |
| --- | ---: | ---: | ---: |
| Original prompt, repeated exactly | 210 | 210 | 210 |
| Three different renamings | **204** | **204** | 210 |

The default view puts all six answers on one row so you can compare ordinary variation with sensitivity to new vertex names. For a fresh evaluation, start with `graphqa_triangle` or `updates`.

[Interactive study](https://misgraph.anormalm.com/triangle.html) · [Benchmark and scorer](https://github.com/Anormalm/misgraph) · [Protocol](https://misgraph.anormalm.com/downloads/triangle-v1/protocol.json) · [GroundLM paper](https://aclanthology.org/2026.groundlm-1.23/)

## Reproduce the headline

Install `datasets`. Set `source` to the local dataset directory to run offline with the downloaded files.

```python
from datasets import load_dataset

source = "Anormalm/misgraph"
graphs = load_dataset(source, "renaming", split="test")
before = [g["original_0"] == g["exact_answer"] for g in graphs]
after = [g["neutral_0"] == g["exact_answer"] for g in graphs]
losses = sum(a and not b for a, b in zip(before, after))
gains = sum(b and not a for a, b in zip(before, after))
print(len(graphs), sum(before), sum(after), losses, gains)
# 96 83 60 32 9
```

The planned test uses the first designated pair per graph. Of 96 pairs, 51 stayed correct and 4 stayed wrong. The **24.0 percentage point drop** has a 95% graph-bootstrap interval of 11.5–36.5 points (exact two-sided McNemar *p* = 0.00043). Across all six runs per graph, the average drop was 19.4 points. Treat the **96 graphs** as the independent observations.

## Choose a configuration

| Configuration | Rows | Use it to… |
| --- | ---: | --- |
| `renaming` | 96 | Compare the exact count with three original and three renamed answers on each graph. |
| `triangle_graphs` | 96 | Recount triangles from undirected edge lists. Join `id` to `case_id`. Seeds are decimal strings. |
| `triangle_scores` | 576 | Inspect each numeric answer, correctness, outcome and token usage by `case_id` and `variant`. |
| `graphqa_triangle` | 2,340 | Test renaming, repetition and sorting on 468 distinct GraphQA structures. Includes prompts and keys, with no model scores. |
| `hard_prompts` | 960 | Run eight conditions on 120 cases across six tasks with 32 or 64 vertices. |
| `hard_scores` | 4,800 | Compare five model configurations. Join to prompts on `id`. Missing parsed answers are null. |
| `updates` | 288 validation, 1,152 test | Ask which triangles appeared and disappeared. Each row contains `id`, `track` and `prompt`. |
| `update_keys` | 288 validation, 1,152 test | Join by `id` to grade the signed count, gained set and lost set. Group by `family` and `track`. |

Only the last two configurations have a validation split. All others use `test`. The first three are different views of one study.

## Run an experiment

```python
from datasets import load_dataset

source = "Anormalm/misgraph"
updates = load_dataset(source, "updates", split="validation")
questions = [r for r in updates if r["track"] == "unhinted"]
assert len(questions) == 144
print(questions[0]["prompt"])
```

Send only `prompt` to the model. Start a fresh conversation per request, save the first response with its ID and record cutoffs. Keep the keys outside the model context.

**Does sorting help?** In `graphqa_triangle`, compare `original` with its identical `repeat`, then `neutral` with its identical `neutral_repeat`. The `neutral_sorted` condition sorts the renamed edge rows by their displayed identifiers. It changes 448 of 468 renamed prompts. Keep the other 20 when evaluating a policy that sorts every input. Count both rescues and regressions.

**Can a correct count hide an incomplete update?** Triangle Updates v0.1.0 contains 72 validation and 288 test families. Each has two labelings, each with and without a common-neighbor hint. All 96 zero-net test families replace at least one triangle. A graph passes only if the count and both sets are exact under both labelings within a track. Report hinted and unhinted scores separately. [Scoring guide](https://github.com/Anormalm/misgraph/blob/main/docs/evaluation.md)

## Scope and limitations

- **Renaming.** We used connected 32-node Watts–Strogatz graphs, high reasoning, no tools and a 16,384-token completion cap on the Anthropic route. Each mapping preserved vertex and edge occurrence order and reused the X000–X031 vocabulary. The visible sort order can change. The result covers this model and graph family. The release supports reanalysis of numeric answers and includes the graphs. Exact study prompts and full generations are unavailable here.
- **Hard v1.** The six tasks cover triangle counting, exact walk counts, weighted shortest paths, shortest-path counts, minimum cuts and constrained reachability. Of 2,515 scored failures, 2,345 hit the token limit. Report cutoff rates alongside accuracy. [Results and methodology](https://misgraph.anormalm.com/#leaderboard)
- **Exposure.** These are public evaluation fixtures with answer keys. Disclose prior exposure, keep variants of a graph together and estimate uncertainty by graph. The studies use different inputs and inference settings. Pooling them into one score would obscure those differences.

## Sources and reuse

MisGraph by Lifan Hu, 2026. Data are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the authors, link the license and describe your changes. The [GroundLM paper](https://aclanthology.org/2026.groundlm-1.23/) introduces the research question. Cite this dataset and the specific configuration for the subsequent experiments.

The GraphQA configuration adapts [Talk like a Graph](https://arxiv.org/abs/2310.04560) by Bahare Fatemi, Jonathan Halcrow and Bryan Perozzi. We recomputed the answers on all 500 [source examples](https://huggingface.co/datasets/baharef/GraphQA/blob/ca8b67f4961e4110c949e81d20b829b6af59cad1/triangle_counting/triangle_counting_zero_shot_test.json), preserved isolated vertices, grouped isomorphic graphs and rendered five prompts per representative. `source_rows` records zero-based indices. These prompts differ from the [original GraphQA dataset](https://huggingface.co/datasets/baharef/GraphQA), licensed under CC BY 4.0.

[Study scores](https://misgraph.anormalm.com/downloads/triangle-v1/scores.csv) · [Hard v1 archive](https://misgraph.anormalm.com/downloads/hard-v1/groundlm_hard_v1.zip) · [Build instructions](https://github.com/Anormalm/misgraph/blob/main/docs/dataset.md) · [Row counts and SHA-256 hashes](manifest.json)
