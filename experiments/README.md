# Which checks catch an incomplete graph update?

Imagine an agent maintaining an index of triangles as edges change. A stale index can have exactly the right number of rows. To see how this happens, replay the archived outputs with `python3 -m examples.check_update`.

## One stale row, one missing row

On the 48-vertex pilot graph `large05`, the edit was `Delete Mo Wj. Add MW jo.` Only two of those edges affected triangles.

| Index entry | Before | After applying G1’s proposal | Correct after update |
| --- | --- | --- | --- |
| Wjq | Present | Present | Absent |
| HMW | Absent | Absent | Present |
| Net change in row count | — | 0 | 0 |

G1-7B F16 returned `{"answer":0,"gained":[],"lost":[]}`. Astra returned both changes. The [full prompt and extracted answers](pilot/observations.jsonl) have ID prefix `be36a135f8`.

## Replay the acceptance checks

We applied increasingly strict checks to the same 16 hinted G1 F16 responses in the precision pilot. Each row includes every requirement above it. “Incomplete” means the response passed the check but failed the full update.

| Requirement | Accepted | Incomplete among accepted |
| --- | ---: | ---: |
| Valid fields and well-formed triangles | 16 | 14 |
| Reported gains minus losses equals the reported count | 16 | 14 |
| Every listed triangle really changed in that direction | 14 | 12 |
| The count also matches an independently computed total | 7 | 5 |
| Both lists are complete | 2 | 0 |

The two complete answers were the two edits where no triangle changed. Always returning zero with empty lists would get 8/16 counts right. A correct zero alone tells us little about whether the model computed it.

The Astra errors expose a different weakness. In all seven incorrect responses in the [stress tests](pilot/), each listed triangle was genuine and the reported count agreed with the lists. An independent count caught all seven errors. These targeted tests include repeated prompts and graphs chosen after earlier misses.

**For a workflow that writes derived records**, compute the change set from the trusted graph before applying a proposal. For each deleted edge, intersect its endpoints’ original neighbor lists. For each added edge, intersect their final lists after all edits. Deduplicate the triples and compare both sets. If you already have that computation, it can supply the update directly. The [example](../examples/check_update.py) shows the check. It assumes the input graph and proposed edge edits are themselves trusted.

## When 98.84% F1 hides 48 failures

Here we switch to the frozen, unhinted test split. The algorithms below read only the displayed prompt. Both count and full credit require success on both labelings of a graph. Micro-F1 pools individual (direction, triangle) predictions across 576 prompts.

| Algorithm | Correct count / 288 | Full pass / 288 | Matching / 240 | Overlap / 48 | Micro-F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Always zero, empty lists | 96 | 0 | 0 | 0 | 0% |
| First deletion and first addition | 58 | 10 | 10 | 0 | 24.07% |
| Original neighbors for gains | 67 | 65 | 65 | 0 | 87.73% |
| Neighbors after deletions only | 240 | 240 | 240 | 0 | 98.84% |
| Final neighbors for gains | 288 | 288 | 240 | 48 | 100% |

The first-edge shortcut misses changes on **48 of the 58 graphs** where it gets the count right. Of those failures, 28 have zero net change and 20 have a nonzero change.

The fourth row has a structural explanation. Suppose edge AB exists and the update adds AC and BC. Before either insertion, A and C lack common neighbor B, and B and C lack common neighbor A. Checking both additions against that intermediate graph misses ABC.

Disjoint added edges cannot share a triangle. In the overlap condition, the generator requires at least one gained triangle with two inserted edges. This guarantees the shortcut fails every overlap case. The result checks the benchmark design. It does not estimate how often a language model uses that shortcut.

## Reproduce the tables

Run `python3 -m experiments.reproduce` from the source root. It rebuilds the [20 reference reports](../docs/reference-results.json), [graph breakdowns](effects.json), [pilot scores](pilot/results.json) and [acceptance checks](pilot/audit.json) in memory and compares them with the committed files. The pilot replay verifies prompt hashes and compares exhaustive triangle enumeration with the common-neighbor solver. It makes no inference requests.

The [model archive](pilot/) contains 384 recorded responses across eight experiments. Its diagrams and tables describe earlier prompts. Run `make check` to also verify every frozen fixture and exercise the CLI.
