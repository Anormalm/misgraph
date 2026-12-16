# MisGraph

[**Project website**](https://anormalm.com/misgraph/) · [Leaderboard](https://anormalm.com/misgraph/#hard-v1) · [GroundLM paper](https://aclanthology.org/2026.groundlm-1.23/) · [Download the explorer](https://github.com/Anormalm/misgraph/releases/download/v0.2.0/misgraph-explorer.html) · [Evaluate a model](docs/evaluation.md)

**We renamed the vertices. Claude Sonnet 5.5 went from 83 correct answers to 60 on the same 96 graphs.**

The task was to count triangles. Every edge stayed in place. The correct answers stayed the same. Renaming turned 32 right answers into wrong ones and rescued 9. None of the 576 responses hit the token limit. [Read the controlled study and inspect the data.](https://anormalm.com/misgraph/triangle.html)

## What if the count is right?

This repository adds **Triangle Updates** to MisGraph. We give a model the entire graph, tell it which edges to delete and add, and ask it to name every triangle that appeared or disappeared.

[![G1 reported zero and two empty lists. Deleting Wj destroyed Wjq and adding MW created HMW.](docs/one-update.svg)](https://github.com/Anormalm/misgraph/releases/tag/v0.2.0)

In this pilot, G1-7B received the method as a hint. Its answer was valid JSON. The arithmetic checked out. **An agent using that answer to update a triangle index would keep a stale entry and leave out its replacement.** GPT-6.2 Astra got both changes right on this prompt.

Across 16 hinted edits, G1 got the count right seven times. **Five of those seven answers still left the index wrong.** Its two complete answers came on edits that changed no triangles.

On a larger update, Astra listed 79 of 80 changes. Every item was real. It missed one gain, `Tck`, so it reported −1 instead of zero. On eight identical retries it found `Tck` every time and once missed a different triangle.

[Replay the model answers](experiments/pilot/) · [See which checks caught the errors](experiments/) · [Download the offline explorer](https://github.com/Anormalm/misgraph/releases/download/v0.2.0/misgraph-explorer.html)

## Run the example

From the repository root with Python 3.9 or newer, run the two archived answers through a local verifier. No API key or third-party packages are required.

```sh
python3 -m examples.check_update
python3 -m experiments.gallery explorer.html
```

Open `explorer.html` in a browser. Switch from G1 to Astra on the first case, then advance to the missed gain. Choose **Validation** or **Test** to explore the frozen graphs, rename vertices and compare five algorithms. The explorer contains answers.

## Benchmark a model

The primary test covers **288 graphs**, each presented twice under different vertex names. A graph passes only if the count and both complete sets are correct on both presentations. Another 72 graphs are reserved for validation. A separate track adds a common-neighbor hint.

```sh
python3 -m misgraph verify
python3 -m misgraph baseline first > first.jsonl
python3 -m misgraph score first.jsonl
```

This shortcut gets both counts right on 58 graphs. Only 10 pass. The exact solver passes all 288. [Compare the algorithms](experiments/#when-9884-f1-hides-48-failures) or [run your own model](docs/evaluation.md).

**Scope.** The public counting study, the exploratory model runs and the frozen update benchmark use different graphs and protocols. The frozen release currently reports algorithm scores only. The agent example illustrates a failure mode on synthetic graphs. We have not measured production knowledge-graph error rates.

[Protocol](docs/protocol.md) · [Data](misgraph/data/) · [Reference scores](docs/reference-results.json) · [Citation](CITATION.cff)

Software v0.2.0 keeps the Triangle Updates v0.1.0 fixtures and scoring rule. © 2026 Lifan Hu. [MIT](LICENSE) for code and documentation. [CC BY 4.0](LICENSE-DATA) for the [benchmark data](misgraph/data/README.md).
