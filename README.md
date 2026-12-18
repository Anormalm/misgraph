# MisGraph

**We renamed the vertices. Claude Sonnet 5.5’s triangle-counting accuracy fell from 86.5% to 62.5%.**

Every edge stayed in place. On 96 graphs, **32 correct answers became wrong** and 9 wrong answers became correct. All 576 responses across the study returned a number. None hit the token limit.

<a href="https://misgraph.anormalm.com/triangle.html">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/renaming-mobile.svg">
    <img width="100%" src="docs/renaming.svg" alt="Of 96 graphs, 51 stayed correct, 32 became wrong, 9 became correct and 4 stayed wrong. Accuracy went from 83 of 96 to 60 of 96.">
  </picture>
</a>

[Interactive study](https://misgraph.anormalm.com/triangle.html) · [Raw scores](studies/renaming/scores.csv) · [Hugging Face dataset](https://huggingface.co/datasets/Anormalm/misgraph) · [Evaluate a model](docs/evaluation.md) · [GroundLM paper](https://aclanthology.org/2026.groundlm-1.23/) · [arXiv](https://arxiv.org/abs/2612.28303)

## One graph, six answers

[Graph r008](studies/renaming/) has **210 triangles**. We asked the same question in six fresh conversations.

| What the model saw | Run 0 | Run 1 | Run 2 |
| --- | ---: | ---: | ---: |
| The exact same prompt three times | 210 | 210 | 210 |
| Three different renamings | **204** | **204** | 210 |

A graph has the same triangles whether a vertex is called `X003` or `X027`. If your agent rebuilds an index and assigns new IDs, can you trust it to reach the same conclusion?

MisGraph tests that question in two ways. First, change the names and check whether the answer holds. Then change the edges and ask the model to name **exactly what changed**.

## Load the data

With [Hugging Face Datasets](https://huggingface.co/docs/datasets/installation) installed, load one row per graph. Each row contains the exact count and all six model answers.

```python
from datasets import load_dataset

graphs = load_dataset("Anormalm/misgraph", "renaming", split="test")
print(sum(g["original_0"] == g["exact_answer"] for g in graphs))  # 83
print(sum(g["neutral_0"] == g["exact_answer"] for g in graphs))   # 60
```

[All configurations and splits](huggingface/README.md)

## Check the result yourself

From the repository root, run this with Python 3.9 or later. It needs no API key, network access or third-party packages.

```sh
python3 studies/renaming/check.py
```

The script counts triangles directly from the 96 edge lists, regrades all 576 answers and checks the planned comparison. The first original and first renamed prompts gave **83/96 vs. 60/96**, a drop of **24.0 percentage points** (95% CI 11.5–36.5, exact paired *p* = 0.00043).

<details>
<summary><strong>Could ordinary variation explain the result?</strong></summary>

Of the 83 graphs answered correctly on the first original prompt, 11 and 12 were missed on the two identical repeats. The three renamings produced 32, 30 and 23 misses on those same 83 graphs.

On 62 graphs, all three original answers were correct. **48 of those 62** had at least one miss across three renamings. This is an exploratory comparison. The planned test uses one pair per graph.

These results cover one model configuration and one family of 32-node graphs. The model had high reasoning enabled and no tools. Renaming preserved the graph, the vocabulary and the order of occurrences, but could disrupt the visible sort order of the identifiers. [Study design and limits](studies/renaming/)

</details>

## Would you write this answer to a database?

In a separate pilot we gave G1-7B F16 a 48-vertex graph, four edge edits and a hint explaining how to find the affected triangles. It returned this update.

```json
{"answer": 0, "gained": [], "lost": []}
```

**The count is right. The index would be wrong.** One triangle disappeared and another took its place.

<details>
<summary><strong>See the missing records</strong></summary>

![Deleting Wj removed Wjq. Adding MW created HMW. The count stayed at zero.](docs/one-update.svg)

The old index would still contain `Wjq` and omit `HMW`. GPT-6.2 Astra found both on this prompt. Across 16 hinted edits, G1 got the count right seven times. Five of those seven updates were incomplete.

The pilot used synthetic graphs and different inference budgets. It illustrates a failure mode. It cannot establish a model ranking or a production error rate. [Replay the archived responses](experiments/pilot/) · [Compare validation checks](experiments/)

</details>

## Test your model

**Triangle Updates** gives a model a graph and a batch of edits that preserve each vertex’s degree. For a graph to pass, the signed count and both lists of changed triangles must be exact under two labelings. All 96 test graphs with a net change of zero have at least one replacement.

| Split | Graphs | Without a hint | With a hint |
| --- | ---: | ---: | ---: |
| Validation | 72 | 144 prompts | 144 prompts |
| Test | 288 | 576 prompts | 576 prompts |

```sh
python3 -m misgraph prompts --split validation > questions.jsonl
python3 -m misgraph baseline first > first.jsonl
python3 -m misgraph score first.jsonl
```

The first command exports validation questions. The next two run and score a shortcut on the unhinted test split. It gets the count right on 58 graphs, yet only 10 pass. The exact solver passes all 288. The frozen benchmark currently reports algorithmic baselines. The earlier model pilots used separate graphs.

[Evaluation guide](docs/evaluation.md) · [Protocol](docs/protocol.md) · [Prompts and keys](misgraph/data/) · [Five baselines](experiments/#when-9884-f1-hides-48-failures)

## Explore further

- **Run the offline explorer.** Run `python3 -m experiments.gallery explorer.html` and open the generated file to step through the edits and archived model answers.
- **[Browse the dataset on Hugging Face](https://huggingface.co/datasets/Anormalm/misgraph).** Explore eight configurations, including 468 GraphQA graphs with repeat, renaming and sorting controls. [Rebuild locally](docs/dataset.md).
- **Explore six graph tasks.** [Hard v1](https://misgraph.anormalm.com/#leaderboard) covers 120 cases in eight conditions. Check completion rates alongside accuracy. Token cutoffs account for 2,345 of 2,515 scored failures.
- **Verify the release.** Run `make check` to verify the frozen prompts, regrade the pilots, reproduce the baselines and check the renaming study.

## Credit

MisGraph by Lifan Hu · [Website](https://misgraph.anormalm.com/) · [Software citation](CITATION.cff) · [MIT code](LICENSE) · [CC BY 4.0 benchmark data](LICENSE-DATA)

The [GroundLM 2026 paper](https://aclanthology.org/2026.groundlm-1.23/) introduced the research question. The renaming study and Triangle Updates are later experiments. Please cite the specific study or benchmark version you use.
