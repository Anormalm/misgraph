# The 96-graph renaming study

Run `python3 studies/renaming/check.py` from the repository root. The script checks the [published file hashes](manifest.json), enumerates every triple of vertices, regrades all 576 numeric answers and recomputes the primary paired test. It runs offline with Python 3.9+.

| File | What you can inspect |
| --- | --- |
| [graphs.json](graphs.json) | The 96 undirected edge lists, graph seeds and reference counts |
| [scores.csv](scores.csv) | Returned counts, correctness, outcome and token usage. Join `case_id` to graph `id`. |
| [protocol.json](protocol.json) | Planned comparison, generation settings, eligibility rules and input hashes |
| [summary.json](summary.json) | Published estimates, bootstrap intervals and per-condition results |

## Read one graph

Search the CSV for `misgraph-triangle-confirmation-v1-n32-r008`. Its 32 vertices form 210 triangles. Each run used 1,546 prompt tokens.

| Condition | Run 0 | Run 1 | Run 2 |
| --- | ---: | ---: | ---: |
| Identical original prompt | 210 | 210 | 210 |
| Three different renamings | 204 | 204 | 210 |

Run numbers identify planned slots. Requests ran in randomized order, each in a fresh conversation. This example was chosen after scoring. The primary estimate includes every graph.

## Read the paired result

Claude Sonnet 5.5 ran through the pinned Anthropic route on OpenRouter, with high reasoning, default sampling, a 16,384-token completion cap and no tools. We used 32-node Watts–Strogatz graphs with initial degree 10 and rewiring probability 0.22. The study selected connected graphs with at least 80 triangles and 40 edges belonging to multiple triangles.

The primary comparison pairs `original_0` with `neutral_0` on each graph. Renaming permutes the same X000–X031 identifiers while preserving the sequence of vertex and edge occurrences. The numeric order visible in those names can change. This design cannot isolate the mechanism behind the difference.

Accuracy fell by **24.0 percentage points** (95% graph-bootstrap interval for the drop, 11.5–36.5 points). The exact two-sided McNemar test uses the 32 losses and 9 gains among 41 discordant pairs, giving *p* = 0.00043. The published intervals use 20,000 graph-level bootstrap draws. The script verifies the point estimate and test. It reads the published summary for comparison and does not regenerate the intervals.

Across all three slots per condition, accuracy was 248/288 versus 192/288, a 19.4-point drop. As an exploratory check, 62 graphs had three correct original responses. Of those, 48 had at least one incorrect renamed response. Repeated answers are correlated within each graph.

The release supports reanalysis of the recorded answers. The archive includes a hash for the original prompt file, but does not contain the original prompt file or full generations. The [interactive study](https://misgraph.anormalm.com/triangle.html) describes the collection and links to the source data.

MisGraph triangle confirmation v1 · Lifan Hu · [CC BY 4.0 data](../../LICENSE-DATA) · [MIT code](../../LICENSE)
