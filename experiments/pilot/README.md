# Where the models slipped

The archive holds extracted answers from exploratory runs before the frozen Triangle Updates benchmark. It lets you regrade 384 responses offline. These experiments used different reasoning budgets and included targeted retries. They do not support a model ranking.

## Four edited endpoints

Each of eight graphs supplied two edits, one with zero net change and one with a nonzero change. Four graphs had 24 vertices and four had 48. Each edit appeared once per model with the hint and once without. The hint described a common-neighbor method valid for these disjoint edits.

| Model | Hint | Correct count / 16 | Both sets exact / 16 | Both sets exact on actual changes / 14 |
| --- | --- | ---: | ---: | ---: |
| G1-7B F16 | No | 4 | 0 | 0 |
| G1-7B F16 | Yes | 7 | 2 | 0 |
| G1-7B Q4_K_M | No | 5 | 2 | 0 |
| G1-7B Q4_K_M | Yes | 6 | 2 | 0 |
| GPT-6.2 Astra | No | 16 | 16 | 14 |
| GPT-6.2 Astra | Yes | 16 | 16 | 14 |

Six edits replaced triangles without changing their number. With the hint, G1 F16 got 5/6 counts right and 0/6 complete sets. All 16 hinted F16 responses were well formed. The two exact answers required empty lists. The [workflow replay](../) explains why this matters.

## More edits and repeated prompts

The next experiment used 12 graphs with 48 vertices each. Four matched blocks varied disjoint edits, shared endpoints and triangles touched by multiple edits. Each update replaced 6 or 40 triangles. All had zero net change, so a constant zero earns every count. G1 F16 got 10/12 counts without a hint and 11/12 with it, and 0/12 complete updates in each condition.

The table counts fully correct Astra responses. The first row covers that 12-graph experiment. Subsequent rows track selected failures and matched controls. A repeated response on one graph is a new draw on that graph.

| Experiment | Without hint | With hint | What went missing |
| --- | ---: | ---: | --- |
| Matched overlap controls | 12/12 | 11/12 | Gain Tck on a disjoint control |
| Original prompts and eight fresh graphs | 16/16 | 15/16 | Gain RXl on the original graph |
| Relabeling and edit order on one graph | 12/14 | 14/14 | Gains Ikz and Tck on separate runs |
| Insertion position on four fresh graphs | 24/24 | 23/24 | Losses Mfk and Wjv in one response |
| Moving the two deletions | 18/18 | 18/18 | None |
| Repeating paired deletion positions | 24/24 | 23/24 | Gain kxz |
| Moving the kx insertion | 24/24 | 23/24 | Gain Pbe |

**Did the first miss repeat?** On the eight immediate repeats of the identical hinted prompt, Astra recovered Tck eight times. One of those answers missed RXl. Tck was absent again in a later unhinted trial. The named targets were all recovered during the fresh insertion-position study. We found no reliable early or late position effect.

## Records and limits

- [observations.jsonl](observations.jsonl) holds 32 precision-pilot prompts and three extracted responses per prompt. [stress.jsonl](stress.jsonl) holds 264 Astra trials, including 24 matched G1 responses. The pair `study` and `run` identifies a stress trial. Repeated prompt hashes are intentional.
- Each ID is the SHA-256 of the assigned UTF-8 prompt. The archive contains extracted JSON candidates and finish reasons. A null candidate means no structured answer was recovered. Earlier prompts allowed working before the JSON. The replay grades the extracted objects and cannot audit surrounding prose. Missing or truncated outputs earn no joint credit.
- G1 used [G1-7B GGUF](https://huggingface.co/mradermacher/G1-7B-GGUF/tree/f977ea48c48c51f476146b3854ba075ef27a06ef) with llama.cpp b13171 on Metal, a 4,096-token cap, temperature 0.6, top-p 0.95, top-k 30 and seed 1294812703. F16 checkpoint SHA-256 was `074ba6587ad743a03dda383e23558389913c0583fecec5730d4e453c98d47948`.
- GPT-6.2 Astra used high reasoning effort in fresh single-question contexts with no inherited conversation or answer key. Three stress trials recorded an outgoing coordination message, marked `coordination`. No graph solver or lookup was used. The primary archive omits supplemental retries and stopped dispatches. Provider seeds and exact reasoning budgets were unavailable.
- [results.json](results.json) reports the precision pilot. [audit.json](audit.json) records both studies and follow-ups by arm, plus each Astra omission. Use `python3 -m experiments.reproduce` from the repository root to regrade the archive. The replay does not regenerate model completions.

The public [node-renaming study](https://anormalm.com/misgraph/triangle.html) measured static triangle counts on separate graphs. Its scores belong to that study alone.
