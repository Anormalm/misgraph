[![MisGraph — Can an LLM track a changing graph?](docs/misgraph.svg)](https://misgraph.anormalm.com/)

<p align="center">
  <a href="https://misgraph.anormalm.com/"><strong>Website</strong></a> &nbsp;·&nbsp;
  <a href="https://misgraph.anormalm.com/#leaderboard">Leaderboard</a> &nbsp;·&nbsp;
  <a href="https://aclanthology.org/2026.groundlm-1.23/">Paper</a> &nbsp;·&nbsp;
  <a href="https://github.com/Anormalm/misgraph/releases/download/v0.2.0/misgraph-explorer.html"><strong>Download&nbsp;explorer&nbsp;↓</strong></a> &nbsp;·&nbsp;
  <a href="docs/evaluation.md">Evaluate&nbsp;a&nbsp;model</a>
</p>

## We renamed the vertices. Accuracy fell 24 points.

Claude Sonnet 5.5 counted triangles on 96 graphs. Every edge stayed in place. With new vertex names, **32 correct answers became wrong** and 9 wrong answers became correct.

<a href="https://misgraph.anormalm.com/triangle.html">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/renaming-mobile.svg">
    <img width="100%" src="docs/renaming.svg" alt="Original labels gave 83 correct counts. Renamed labels gave 60. Of 96 pairs, 51 stayed correct, 32 became wrong, 9 became correct and 4 stayed wrong.">
  </picture>
</a>

Accuracy fell from **86.5% to 62.5%** on the first paired comparison. All 576 responses across the full study finished within the token limit. [Study and data](https://misgraph.anormalm.com/triangle.html)

## Would you let this answer update a database?

In a separate pilot, we gave G1-7B the 48-vertex graph in the banner, four edge edits and a hint explaining the method. We asked which triangles changed.

```json
{"answer": 0, "gained": [], "lost": []}
```

The JSON is valid. The count is correct. **An agent applying this answer would keep a stale record and miss its replacement.**

<details>
<summary><strong>Reveal the two missed changes</strong></summary>

![Deleting Wj removed Wjq. Adding MW created HMW. The count stayed at zero.](docs/one-update.svg)

Deleting `Wj` destroyed `Wjq`. Adding `MW` created `HMW`. GPT-6.2 Astra found both on this prompt.

</details>

G1-7B F16 got the count right on 7 of 16 hinted edits. **Five of those seven answers missed changes.** The two complete answers came on edits that left every triangle intact.

On a larger update, GPT-6.2 Astra listed **79 of 80** changes. Every triangle it named was genuine. It missed one gain and reported −1 instead of zero. On eight identical retries it recovered that triangle every time, but once missed a different one.

[Replay 384 archived responses](experiments/pilot/) · [See which checks caught the errors](experiments/) · [Explore the graphs offline](https://github.com/Anormalm/misgraph/releases/tag/v0.2.0)

## Try it locally

Run these commands from the repository root with Python 3.9 or later. No API key or third-party packages required.

```sh
python3 -m examples.check_update
python3 -m experiments.gallery explorer.html
```

Open `explorer.html` and switch from G1 to Astra. Advance one case to find Astra’s missing triangle. The explorer includes answer keys.

## Triangle Updates

This repository tests whether a model can identify **every triangle gained and lost** after a batch of edge edits. Each vertex keeps its degree. A graph passes only when the count and both complete lists are correct under **both** vertex labelings.

| Split | Graphs | Unhinted prompts | Hinted prompts |
| :--- | ---: | ---: | ---: |
| Validation | 72 | 144 | 144 |
| Test | 288 | 576 | 576 |

```sh
python3 -m misgraph verify
python3 -m misgraph baseline first > first.jsonl
python3 -m misgraph score first.jsonl
```

The first-edge shortcut gets the count right on 58 test graphs. Only 10 pass. The exact solver passes all 288.

[Evaluate your model →](docs/evaluation.md) · [Protocol](docs/protocol.md) · [Dataset](misgraph/data/) · [Five baselines](experiments/#when-9884-f1-hides-48-failures)

<details>
<summary><strong>What these results cover</strong></summary>

The public counting study, archived model pilots and frozen update benchmark use different graphs and protocols. The frozen split currently has algorithm scores only. The database example illustrates a risk on synthetic graphs. We have not measured error rates in production knowledge graphs.

Run `make check` to verify the fixtures, regrade the archived answers and reproduce the [reference scores](docs/reference-results.json).

</details>

---

[How to cite](CITATION.cff) · [MIT code](LICENSE) · [CC BY 4.0 benchmark data](LICENSE-DATA) · [v0.2.0 release](https://github.com/Anormalm/misgraph/releases/tag/v0.2.0)

© 2026 Lifan Hu · Triangle Updates v0.1.0
