# Asylbek-algorithm

Course project, two parts:

- **Part 1:** **SQUEEZE**, our own algorithm for **Minimum Vertex Cover (MVC)**. Maximum Independent Set (MIS) and Maximum Clique (MC) are obtained from it by reduction.
- **Part 2:** the Travelling Salesman Problem (TSP) with Nearest Neighbour, a Genetic Algorithm, Brute Force and Branch & Bound.

---

## Part 1: SQUEEZE, a Minimum Vertex Cover algorithm

### The problem

Given a graph G = (V, E), a **vertex cover** is a set C ⊆ V that touches every edge (each edge has at least one endpoint in C). MVC asks for the smallest such set. Its decision version ("is there a cover of size ≤ k?") is NP-complete (Karp, 1972). The other two problems follow by reduction (n = |V|, G' = complement of G):

| Reduction | Why it holds |
|---|---|
| MIS(G) = n − MVC(G) | V \ C has no edge inside exactly when C touches every edge |
| MC(G) = MIS(G') = n − MVC(G') | a clique in G is an independent set in G' |

### 01. Proposed methodology

The idea is to **squeeze** the unknown optimum between two bounds and stop as soon as they meet:

- **from above:** a valid cover that we keep trying to shrink by one vertex;
- **from below:** a lower bound from a clique partition. A cover must contain all but at most one vertex of every clique, so if V splits into q cliques, then MVC ≥ n − q.

When the cover size equals the lower bound, the cover is **proven optimal** and the search stops early. Otherwise it stops after a fixed number of steps without improvement, or when the time limit is reached.

The algorithm has five phases:

1. **PEEL (safe reductions).** These rules never lose the optimum:
   - *Isolated vertex:* it is never needed in the cover, so delete it.
   - *Domination:* if u is a neighbour of v and N[v] ⊆ N[u], then some optimal cover contains u (swap v for u in any optimal cover that lacks u). So u goes into the cover. A degree-1 vertex is the special case N[v] = {v, u}.

   The rules are repeated until none fires. What remains is the **kernel**.
2. **LOWER BOUND (clique partition).** Greedily put each vertex into the first clique whose members are all its neighbours, otherwise open a new clique. Repeat with the cliques shuffled but each kept together. This can never need more cliques (Culberson's iterated greedy), so the bound only improves. LB = |forced| + |kernel| − q.
3. **GROW (initial cover).** Build a maximal independent set by always taking the vertex with the **fewest** remaining neighbours. Everything not taken is the cover. Because the set is maximal, no cover vertex is redundant.
4. **SQUEEZE (pressure-guided swap search).** Every edge carries a *pressure* (weight). The gain of a vertex is how much uncovered pressure flipping it would remove (if outside C) or create (if inside C, a negative number).
   - When C covers every edge, record it as the best so far and drop the cheapest vertex, so the search now aims for one fewer.
   - Otherwise, **swap**: remove the cover vertex whose removal costs least, then add the better endpoint of a random uncovered edge.
   - After each swap, the pressure of every still-uncovered edge grows by 1, so edges that stay hard to cover pull their endpoints in. When the average pressure gets too high, all pressures shrink to 30% so old history fades.
5. **DERIVE.** MVC = |C|, MIS = V \ C, and MC(G) = n − MVC(G') by running the same algorithm on the complement. Every returned set is checked: the cover touches all edges, the independent set has no inner edge, and the clique is complete.

**Cost.** Let n be the number of vertices and m the number of edges:
- PEEL: O(passes · m · n/64) with bitsets.
- GROW: O(m log n).
- Clique partition: O(rounds · n · q).
- Each search step: O(|C| + deg), plus the number of uncovered edges.

The search is a heuristic: it carries no worst-case ratio guarantee, but the lower bound proves optimality whenever the two bounds meet.

### 02. Pseudocode

```text
SQUEEZE(G, time_limit, stall_limit):
    (F, K) ← PEEL(G)                          # F: forced into cover, K: kernel vertices
    LB ← |F| + |K| − CLIQUE_PARTITION(G[K])
    C  ← GROW(G[K])
    C  ← PRESSURE_SWAP(G[K], C, target = LB − |F|)
    return F ∪ C                               # proven optimal if |F ∪ C| = LB

PEEL(G):
    F ← ∅
    repeat
        for each vertex v still in G:
            if deg(v) = 0:                     delete v
            else if some neighbour u has N[v] ⊆ N[u]:
                                               F ← F ∪ {u};  delete u
    until no rule fired in a full pass
    return F, remaining vertices

CLIQUE_PARTITION(H):
    order ← vertices by increasing degree;  best ← ∞
    repeat R times:
        cliques ← ∅
        for v in order:
            put v in the first clique all of whose members are adjacent to v,
            or open a new clique {v}
        best ← min(best, |cliques|)
        order ← the cliques in random order, each clique's vertices kept together
    return best

GROW(H):
    I ← ∅
    while H has vertices:
        v ← vertex of minimum degree in H
        I ← I ∪ {v};  delete v and all its neighbours from H
    return V(H) \ I

PRESSURE_SWAP(H, C, target):
    w(e) ← 1 for every edge;  best ← C
    gain(v) = Σ w(e) over uncovered edges at v          if v ∉ C
            = −Σ w(e) over edges covered only by v       if v ∈ C
    loop:
        if C covers every edge:
            best ← C
            if |C| ≤ target: return best                 # met the lower bound: optimal
            remove from C the vertex of largest gain     # now look for a cover one smaller
            continue
        if no improvement for stall_limit steps or time is up: return best
        u ← vertex of C with largest gain, other than the one added last step
        remove u from C
        e ← a random uncovered edge
        v ← endpoint of e with larger gain (never u)
        add v to C
        for each uncovered edge e:  w(e) ← w(e) + 1
        if average w > |V(H)| / 2:  w(e) ← max(1, ⌊0.3 · w(e)⌋) for every edge
```

### 03. Flowchart

```mermaid
flowchart TD
    A([Benchmark file]) --> B{"Original DIMACS clique graph?<br/>(red rows, keller4, brock, hamming)"}
    B -- yes --> C["Take complement: G"]
    B -- no --> D["Use file as G"]
    C --> E
    D --> E["PEEL: delete isolated vertices,<br/>put dominating vertices in the cover"]
    E --> F["LOWER BOUND: clique partition<br/>LB = forced + kernel − #cliques"]
    F --> G["GROW: min-degree independent set<br/>gives first cover C"]
    G --> H{"Does C cover<br/>every edge?"}
    H -- yes --> I["best ← C"]
    I --> J{"size of best = LB ?"}
    J -- yes --> P["Proven optimal"]
    J -- no --> K["Drop cheapest vertex from C<br/>(aim for one smaller)"]
    K --> H
    H -- no --> L{"Stalled or<br/>time limit?"}
    L -- yes --> Q["Keep best found"]
    L -- no --> M["SWAP: remove lowest-cost vertex,<br/>add endpoint of a random uncovered edge"]
    M --> N["Raise pressure on uncovered edges<br/>(shrink all if average too high)"]
    N --> H
    P --> R["MVC = size of best,  MIS = n − MVC"]
    Q --> R
    R --> S["Run SQUEEZE on complement G'<br/>MC = n − MVC(G')"]
    S --> T([Verify sets, record times])
```

### 04. Results

The results table will be added here after the final run: [`results/part1_results.csv`](results/part1_results.csv).

### Which graph each table row uses

For a DIMACS clique benchmark, the slide's "Optimal MVC" equals n − ω(DIMACS graph), which is the MVC of the **complement** of the DIMACS graph. So the input G is always that complement:

- Files named `clq-compliment` already hold the complement. Their edge counts equal C(n,2) minus the DIMACS edge count. This includes `sanr400_0.5` and `sanr400_0.7`, which are red on the slide but already complemented.
- `gen200_p0.9_44`, `phat300-1/2`, `MANN_a27`, `keller4`, `broc 200-2/4` and `hamming8-4` hold the original DIMACS graph, so they are complemented first.
- `hamming6-2`, `hamming6-4` and `hamming8-2` are not among the provided files. They are generated from the DIMACS definition (bit words, adjacent when the Hamming distance is ≥ d). The same generator reproduces the provided `hamming8-4` file exactly (see `test_mvc.py`).
- The `graphXX-YY` files are MVC benchmarks and are used as given.

### Running

```bash
python3 -m unittest test_mvc                 # correctness against brute force
python3 run_part1.py                         # all benchmarks -> results/part1_results.csv
python3 run_part1.py --only C125.9 keller4   # selected rows
```

The benchmark folders (`Benchamarks/`, `Small Benchmark Instances/`) are course files and are not included in this repository; put them next to the scripts to run.
