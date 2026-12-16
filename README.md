# MisGraph

**Can a model tell which triangles changed when the count stays the same?**

MisGraph tests this on 360 synthetic graphs. Each update preserves every vertex degree. The model reports the signed change in triangle count and lists every triangle it gained or lost. Then it solves the same problem with renamed vertices.

[Evaluation protocol](docs/protocol.md) · [Run a model](docs/evaluation.md) · [Frozen data](misgraph/data) · [Reference scores](docs/reference-results.json)

## One triangle in, one triangle out

Start with edges `AB CD AE BE AF CF`. Delete `AB CD` and add `AC BD`. Removing `AB` breaks triangle `ABE`. Adding `AC` closes `ACF`. An answer of zero gets the count right and leaves out both changes.

```json
{"answer": 0, "gained": [["A", "C", "F"]], "lost": [["A", "B", "E"]]}
```

## Try it

From the repository root, run the following commands with Python 3.9 or later. The benchmark uses the standard library.

```sh
python3 -m misgraph verify
python3 -m misgraph baseline first > first.jsonl
python3 -m misgraph score first.jsonl
```

Look for **10 graph passes out of 288**. This baseline checks only the first deletion and the first addition. To install the `misgraph` command in a virtual environment, run `python3 -m pip install .`.

## Reading the score

A graph passes when both vertex labelings yield the exact signed count and both complete triangle sets. The primary track uses 576 unhinted prompts on 288 test graphs. A further 72 graphs are reserved for validation. The hinted track repeats each question with a common-neighbor instruction.

| Reference algorithm | Count correct | Both labelings correct |
| --- | ---: | ---: |
| Always return zero and empty lists | 192/576 | 0/288 |
| Check the first edge in each direction | 116/576 | 10/288 |
| Check every edited edge | 576/576 | 288/288 |

All three algorithms agree with themselves after relabeling. Only the last one solves every case. The scorer reports agreement and correctness separately. These are deterministic reference results. Model evaluations on the frozen split are pending.

## Research and attribution

MisGraph extends the [GroundLM study on graph serialization](https://aclanthology.org/2026.groundlm-1.23/) to graph updates. Cite the benchmark version with [CITATION.cff](CITATION.cff).

© 2026 Lifan Hu. Code and documentation use the [MIT License](LICENSE). The four benchmark JSONL files use [CC BY 4.0](LICENSE-DATA). See [data attribution](misgraph/data/README.md).
