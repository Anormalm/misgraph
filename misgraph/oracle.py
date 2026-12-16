import itertools

HINT = "Hint: In the original graph, intersect the two neighbor lists for each deleted edge to find lost triangles. In the final graph, do the same for every added edge to find gained triangles. Deduplicate each set."
TASK = 'Work independently without tools. Give the signed triangle count change (after minus before) and every gained and lost triangle. Return exactly one JSON object with keys "answer", "gained", "lost". Each triangle is a list of three case-sensitive vertex letters.'
TITLE = "Undirected adjacency lists. Uppercase and lowercase letters are distinct."


def text_oracle(prompt):
    # Independent brute-force 3-subset enumeration, using only the displayed text.
    lines = prompt.splitlines()
    adj = {row.split(":")[0]: set(row.split(":")[1]) for row in lines[1].split()}
    assert all(u != v and u in adj[v] for u in adj for v in adj[u])
    old, new = lines[2][7:-1].split(". Add ")

    def collect():
        return {
            t
            for t in itertools.combinations(sorted(adj), 3)
            if all(v in adj[u] for u, v in itertools.combinations(t, 2))
        }

    before = collect()
    for u, v in old.split():
        adj[u].remove(v)
        adj[v].remove(u)
    for u, v in new.split():
        assert v not in adj[u] and u not in adj[v]
        adj[u].add(v)
        adj[v].add(u)
    after = collect()
    return sorted(after - before), sorted(before - after)
