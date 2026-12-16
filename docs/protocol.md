# Triangle Updates · v0.1.0

## Task and example

The input gives every adjacency list of a finite, simple, undirected graph, a set of existing edges to delete, and a disjoint set of absent edges to add. Apply the entire update before comparing graphs. A triangle is an unordered set of three distinct vertices connected by all three edges. Capitalization distinguishes vertices. For original and final triangle sets T and T′, the required outputs are listed below.

| JSON key | Required value |
| --- | --- |
| `answer` | Signed integer equal to the size of T′ minus the size of T |
| `gained` | Every triangle in T′ ∖ T, once |
| `lost` | Every triangle in T ∖ T′, once |

For a small worked example, take edges AB, CD, AE, BE, AF and CF. Delete AB and CD and add AC and BD. Removing AB destroys ABE. Adding AC closes ACF. The same number of triangles exists in both graphs, but their identities change. Here is the complete answer.

```json
{"answer":0,"gained":[["A","C","F"]],"lost":[["A","B","E"]]}
```

## Data and unit of analysis

One family contains one original graph, one fixed update and two neutral labelings. Each labeling produces an unhinted and a hinted prompt. A vertex permutation transports both the graph and its answer. Row order, neighbor order and edit order correspond under that permutation. The hinted condition adds a single fixed instruction to intersect endpoint neighbor lists before deletion and after insertion and to deduplicate.

| Split | Distinct graph families | Unhinted prompts | Hinted prompts | Total prompts |
| --- | ---: | ---: | ---: | ---: |
| Validation | 72 | 144 | 144 | 288 |
| Test | 288 | 576 | 576 | 1,152 |

Every base and post-edit graph has a distinct label-invariant fingerprint across the release, including across splits. Isomorphic graphs have identical fingerprints. The generator rejects ties. All four renderings of each family stay together. The test set contains 96 negative, 96 zero and 96 positive net changes. All 96 zero-change families replace at least one triangle. Test cases require between 1 and 32 triangle identities, with net changes from −10 to +9.

The generator crosses six graph/edit conditions with three signs. Each of these 18 cells supplies four validation and sixteen test families.

| Vertices | Distinct edited endpoints | Edited edges within each direction |
| ---: | ---: | --- |
| 24 | 4 or 16 | Disjoint pairs |
| 48 | 4, 16 or 40 | Disjoint pairs |
| 48 | 16 | A cycle in each direction, with triangles touched twice |

To sample an instance, draw endpoints and edge sets, fill remaining edges uniformly without replacement to reach 3 times the vertex count, and retain connected before/after graphs with the requested sign. Each vertex retains its degree. In the overlap condition, both the gained and the lost sets must contain a triangle touched by multiple edits. Conditioning on connectivity, sign, nonempty changes and overlap defines a controlled synthetic distribution. Endpoint count and graph size do not alone define a difficulty scale. The 48-vertex, 16-endpoint matching and cycle conditions differ in edit-list length as well as overlap.


## Reproducibility

The evaluation uses only synthetic graphs. The generator samples vertex names without replacement from the 52 ASCII letters and permutes the same names for the second labeling. The hint changes one instruction. A family is the unit for splitting, scoring and resampling.

The [manifest](../misgraph/manifest.json) fixes the four UTF-8 JSONL files by SHA-256. CPython 3.9.6 with seed 92831761 produced the fixtures. Run `python3 -m misgraph generate new-empty-directory` to rebuild them. Use the committed data for comparisons across interpreter versions. The verifier reconstructs both graphs from each prompt, enumerates all vertex triples and checks the keys independently of the common-neighbor solver.

## Response rules

Each completed response must contain one JSON object. Surrounding whitespace and one Markdown code fence with an optional lowercase json label are accepted. Extra prose, extra fields, duplicate keys, unknown labels, repeated vertices, duplicate triangles and triangles listed on both sides fail the joint check. Vertex order and triangle order are immaterial. A signed count must be an integer. Boolean and floating-point values fail this check.

## Metrics and uncertainty

**Primary.** Compute a joint pass per unhinted prompt when the signed count and both witness sets are exactly correct in the requested schema. A graph earns one point only when both labelings pass. Report points out of 288 and their percentage. Each graph contributes exactly once. Two equally wrong answers earn zero.

**Diagnostics.** Report the hinted graph score separately, plus per-prompt joint passes, signed-count accuracy, correct-count/wrong-set frequency, valid outputs, cutoffs, directional omissions and extras, and witness micro-F1. The F1 counts distinct (direction, triangle) pairs across prompts. Parseable, individually valid triples receive partial credit even if duplicates or other schema issues break the joint metric. An unparsable or unfinished answer supplies no triples. Micro-F1 gives more weight to graphs with many changed triangles. The count diagnostic accepts a correct integer in the parsed object even if its witness fields fail.

**Uncertainty.** The scorer provides a descriptive 95% percentile interval by drawing 2,000 stratified bootstrap samples of whole families, preserving the 18 design quotas. A paired comparison resamples the within-family score differences of two models. The prompt variants are correlated. The graph denominator is 288. The interval describes variation across sampled graph families conditional on this generator and observed model draws. At a floor or a ceiling the empirical bootstrap can collapse to a point. Repeated decoding on one graph measures a different source of variation.

**Relabeling agreement.** For pairs with two valid responses, map vertices back to their original indices. Compare the signed integer and both unordered sets of triples. Report `agreeing_pairs / valid_pairs` and the number of `agreeing_wrong_pairs`. When no pair is valid, agreement is undefined. An always-empty answer can agree on every pair and still fail every graph. The field `valid_count_right_sets_wrong` restricts count-correct errors to valid answers. The broader count diagnostic also includes malformed witness fields.

## Interpretation

A pass measures complete output correctness on two labelings of one edit. Differences between labelings can also reflect decoding variability. Test repeated identical prompts separately before attributing differences to renaming. The published keys make exposure possible. This distribution covers one graph format, one motif and a fixed range of edit sizes. It cannot establish generalization to other motifs or real-world graphs. Early G1 and Astra pilots used separate fixtures.

## Related work

[GroundLM](https://aclanthology.org/2026.groundlm-1.23/) and [GraphQA](https://proceedings.iclr.cc/paper_files/paper/2024/hash/bf72f65f30eedf5d48da6980ee02b589-Abstract-Conference.html) study how graph representations affect model answers. [GraphArena](https://proceedings.iclr.cc/paper_files/paper/2025/file/77fa8253adfc8b33209639f3e9985741-Paper-Conference.pdf) evaluates graph solution components. [DyGraphQA](https://openreview.net/pdf/6d08f3bac18b8ebb2b748ff6e898ae3008bf9953.pdf) includes counting triangles formed through a graph history. MisGraph compares the original and final triangle sets after a batch of edits and checks the resulting identities under relabeling.
