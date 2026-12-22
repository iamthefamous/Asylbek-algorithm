# Asylbek-algorithm

Course project, two parts:

- **Part 1:** the **Sakiev-Zhunusov algorithm**, our own algorithm for **Minimum Vertex Cover (MVC)**. Maximum Independent Set (MIS) and Maximum Clique (MC) are obtained from it by reduction.
- **Part 2:** the Travelling Salesman Problem (TSP) with Nearest Neighbour, a Genetic Algorithm, Brute Force and Branch & Bound.

**Presentation:** [`presentation/Sakiev-Zhunusov_presentation.pptx`](presentation/Sakiev-Zhunusov_presentation.pptx) (12 slides with speaker notes), also as [PDF](presentation/Sakiev-Zhunusov_presentation.pdf). Rebuild it from the results CSVs with `node presentation/build_deck.js` (needs the `pptxgenjs` package).

---

## Part 1: the Sakiev-Zhunusov algorithm for Minimum Vertex Cover

### The problem

Given a graph G = (V, E), a **vertex cover** is a set of vertices that touches every edge: each edge has at least one endpoint in the set. MVC asks for the smallest such set. Its decision version ("is there a cover of size ≤ k?") is NP-complete (Karp, 1972). The other two problems follow by reduction (n = |V|, G' = complement of G):

| Reduction | Why it holds |
|---|---|
| MIS(G) = n − MVC(G) | V \ C has no edge inside exactly when C touches every edge |
| MC(G) = MIS(G') = n − MVC(G') | a clique in G is an independent set in G' |

### 01. Proposed methodology

**Key idea.** The simple greedy algorithm ("repeatedly take the vertex with the most edges") makes one decision per step and never reconsiders it. That is why it can be fooled. In the graph below, greedy takes X first and ends with 5 vertices, but {A, B, C, D} covers everything with 4:

```
   A' ── A           B ── B'
           \       /
               X
           /       \
   C' ── C           D ── D'
```

The Sakiev-Zhunusov algorithm keeps the greedy as its first answer and then **corrects** it. Every greedy decision "put v in the cover" has exactly one alternative: "leave v out". In that case **all of v's neighbours** must be in the cover, or an edge at v would stay uncovered. This gives an exact recurrence:

```
MVC(R) = min( 1 + MVC(R − v),   |N(v)| + MVC(R − N[v]) )
```

Here R is the set of remaining vertices, N(v) is v's neighbours, and N[v] is v plus its neighbours. Greedy always takes the left option; the Sakiev-Zhunusov algorithm also checks the right one.

**Steps:**
1. **Prepare the graph.** Complement it when the benchmark is stored as the original clique graph (see "Which graph each row uses" below).
2. **Greedy start (upper bound).** Repeatedly take the vertex with the most edges until none are left. This is the first answer, `best`.
3. **Safe reductions.** These never lose the optimum:
   - an isolated vertex is never needed;
   - if a neighbour u of v satisfies N[v] ⊆ N[u], then some optimal cover contains u. The degree-1 rule ("take the only neighbour") is the special case.
4. **Lower bound.** Split the graph greedily into cliques. A cover needs all but one vertex of every clique, so MVC ≥ n − (number of cliques). If this equals |best|, stop: the answer is optimal.
5. **Improve by one, repeatedly.** Ask "is there a cover with |best| − 1 vertices?" and answer it with the recurrence:
   - **greedy choice first** (v of most edges goes in), then the alternative (its neighbours go in);
   - **reductions** at every step (isolated vertices, degree-1 rule);
   - **pieces:** when the graph falls apart, each piece is solved on its own;
   - **bound:** a branch is cut when its lower bound exceeds the remaining budget;
   - **memo (the DP table):** a subgraph proven to have no cover within budget k is stored, so it is never searched again with budget ≤ k.

   If a smaller cover is found, it becomes `best` and the question is asked again. If none exists, `best` is **proven optimal**. If the time limit is reached, `best` is returned as the best cover found.
6. **Derive the other answers.** MIS = V \ C. For MC, run the same algorithm on the complement: MC = n − MVC(G'). Every returned set is checked: the cover touches all edges, the independent set has no inner edge, and the clique is complete.

**Correctness.** The algorithm is exact when it finishes:
- the two branches cover every possibility (v in, or v out and then all its neighbours in);
- the reductions are safe;
- the clique bound never overestimates;
- the memo stores only proven failures.

**Complexity:**
- The greedy start is polynomial: O(n²) bitset operations.
- After the reductions, every vertex in a branch has at least 2 neighbours, so the search satisfies T(k) ≤ T(k−1) + T(k−2). That is O(1.62^k · poly(n)), where k is the cover size.
- An exponential worst case is unavoidable for an exact method on an NP-hard problem. The time limit makes the algorithm *anytime*: its answer is always valid, and optimal when it finishes.

### 02. Pseudocode

```text
GREEDY-DP(G, time_limit):
    best ← GREEDY(G)
    (F, K) ← REDUCE(G)                          # F: forced into the cover, K: remaining vertices
    if |F| + LOWER_BOUND(K) = |best|: return best, "optimal"
    loop:
        C ← HAS_COVER(K, |best| − |F| − 1)      # can we do one better?
        if time is up:  return best, "best found"
        if C = NONE:    return best, "optimal"
        best ← F ∪ C

GREEDY(G):
    C ← ∅
    while G has an edge:
        v ← vertex with the most edges
        C ← C ∪ {v};  delete v from G
    return C

HAS_COVER(R, k):                                # a cover of G[R] with ≤ k vertices, or NONE
    if k < 0: return NONE
    T ← ∅
    repeat until nothing changes:               # safe reductions
        isolated v:              delete v
        v with one neighbour u:  T ← T ∪ {u};  delete u and v;  k ← k − 1
    if k < 0:              return NONE
    if R has no edges:     return T
    if MEMO[R] ≥ k:        return NONE          # already proven impossible
    if R splits into pieces P1..Pt:
        solve each piece with the fewest vertices; result ← NONE if their total > k
    else if LOWER_BOUND(R) > k:
        result ← NONE
    else:
        v ← vertex of R with the most edges
        result ← HAS_COVER(R − v, k − 1) ∪ {v}                    # greedy choice
        if result = NONE:
            result ← HAS_COVER(R − N[v], k − |N(v)|) ∪ N(v)      # the alternative
    if result = NONE:  MEMO[R] ← k;  return NONE
    return result ∪ T

LOWER_BOUND(R):
    for each vertex v of R (lowest degree first):
        put v in the first clique whose members are all neighbours of v, else open a new clique
    return |R| − (number of cliques)
```

### 03. Flowchart

Overall process:

```mermaid
flowchart TD
    A([Benchmark file]) --> B{"Stored as the original<br/>DIMACS clique graph?"}
    B -- yes --> C["Take complement: G"]
    B -- no --> D["Use the file as G"]
    C --> E
    D --> E["GREEDY: repeatedly take the vertex<br/>with the most edges, giving best"]
    E --> F["REDUCE: drop isolated vertices,<br/>take dominating vertices"]
    F --> G["LOWER BOUND from a clique partition"]
    G --> H{"size of best =<br/>lower bound?"}
    H -- yes --> P["Proven optimal"]
    H -- no --> I["DP question: is there a cover<br/>with one vertex fewer than best?"]
    I --> J{"Answer"}
    J -- "yes, found one" --> K["best = the new cover"]
    K --> I
    J -- "no" --> P
    J -- "time limit" --> Q["Best cover found so far"]
    P --> R["MVC = size of best<br/>MIS = n − MVC"]
    Q --> R
    R --> S["Run Sakiev-Zhunusov on the complement G'<br/>MC = n − MVC of G'"]
    S --> T([Verify the sets, record times])
```

Inside the DP question, `HAS_COVER(R, k)`:

```mermaid
flowchart TD
    A(["HAS_COVER(R, k)"]) --> B["Reduce: drop isolated vertices,<br/>take the neighbour of each degree-1 vertex"]
    B --> C{"No edges left?"}
    C -- yes --> Y(["Return the taken vertices"])
    C -- no --> D{"Memo: already proven<br/>no cover within k?"}
    D -- yes --> N(["Return NONE"])
    D -- no --> E{"Graph splits<br/>into pieces?"}
    E -- yes --> F{"Smallest covers of the<br/>pieces fit within k?"}
    F -- yes --> Y
    F -- no --> M["Store R, k in memo"]
    E -- no --> G{"Lower bound > k?"}
    G -- yes --> M
    G -- no --> H["v = vertex with the most edges"]
    H --> I{"Greedy choice:<br/>HAS_COVER without v, budget k − 1"}
    I -- found --> Y
    I -- NONE --> J{"Alternative: all neighbours of v in,<br/>HAS_COVER without v and its neighbours"}
    J -- found --> Y
    J -- NONE --> M
    M --> N
```

### 04. Results

Settings: 60 s time limit per run, one benchmark at a time on one 4.4 GHz core (`results/part1_results.csv`). Approximation ratio = MVC found / optimal MVC. MIS = n − MVC. MC = n − MVC(complement). A `*` on MC means that run hit the time limit, so the value is the best clique found rather than a proven maximum. "Greedy (baseline)" is the plain max-degree greedy alone, i.e. the Sakiev-Zhunusov algorithm without the DP correction.

| Benchmark | \|V\| | Optimal MVC | Greedy (baseline) | **Sakiev-Zhunusov MVC** | MIS | MC | Ratio | Proven optimal | Time (s) | Time to best (s) |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|---:|---:|
| johnson8-2-4 | 28 | 24 | 24 | **24** | 4 | 7 | 1.0000 | yes | 0.00 | 0.00 |
| graph50-6 | 50 | 38 | 38 | **38** | 12 | 11 | 1.0000 | yes | 0.00 | 0.00 |
| graph50-10 | 50 | 35 | 35 | **35** | 15 | 9 | 1.0000 | yes | 0.00 | 0.00 |
| hamming6-2 | 64 | 32 | 32 | **32** | 32 | 2 | 1.0000 | yes | 0.00 | 0.00 |
| hamming6-4 | 64 | 60 | 60 | **60** | 4 | 12 | 1.0000 | yes | 0.01 | 0.00 |
| johnson8-4-4 | 70 | 56 | 62 | **56** | 14 | 5 | 1.0000 | yes | 0.06 | 0.04 |
| graph100-1 | 100 | 60 | 60 | **60** | 40 | 20 | 1.0000 | yes | 0.01 | 0.00 |
| graph100-10 | 100 | 70 | 70 | **70** | 30 | 33 | 1.0000 | yes | 0.01 | 0.01 |
| johnson16-2-4 | 120 | 112 | 112 | **112** | 8 | 15 | 1.0000 | yes | 19.93 | 0.00 |
| C125.9 | 125 | 91 | 93 | **91** | 34 | 4 | 1.0000 | yes | 5.61 | 0.30 |
| keller4 | 171 | 160 | 163 | **160** | 11 | 15 | 1.0000 | yes | 2.47 | 1.28 |
| graph200-5 | 200 | 150 | 150 | **150** | 50 | 12 | 1.0000 | yes | 0.01 | 0.01 |
| brock200_2 | 200 | 188 | 192 | **188** | 12 | 11 | 1.0000 | yes | 1.02 | 0.97 |
| brock200_4 | 200 | 183 | 188 | **183** | 17 | 8 | 1.0000 | yes | 9.70 | 4.99 |
| c-fat200-1 | 200 | 188 | 188 | **188** | 12 | 18 | 1.0000 | yes | 0.02 | 0.02 |
| c-fat200-2 | 200 | 176 | 176 | **176** | 24 | 9 | 1.0000 | yes | 0.02 | 0.02 |
| c-fat200-5 | 200 | 142 | 142 | **142** | 58 | 3 | 1.0000 | yes | 0.03 | 0.01 |
| gen200_p0.9_44 | 200 | 156 | 169 | **159** | 41 | 5 | 1.0192 | no | 60.00 | 59.98 |
| sanr200_0.7 | 200 | 182 | 184 | **182** | 18 | 7 | 1.0000 | yes | 25.03 | 1.01 |
| C250.9 | 250 | 206 | 211 | **207** | 43 | 5 | 1.0049 | no | 60.00 | 12.93 |
| hamming8-2 | 256 | 128 | 128 | **128** | 128 | 2 | 1.0000 | yes | 0.01 | 0.01 |
| hamming8-4 | 256 | 240 | 240 | **240** | 16 | 16 | 1.0000 | yes | 4.15 | 0.02 |
| p_hat300-1 | 300 | 292 | 293 | **292** | 8 | 39* | 1.0000 | yes | 0.69 | 0.12 |
| p_hat300-2 | 300 | 275 | 278 | **275** | 25 | 27 | 1.0000 | yes | 1.51 | 0.24 |
| MANN_a27 | 378 | 252 | 261 | **252** | 126 | 3 | 1.0000 | no | 60.00 | 34.77 |
| sanr400_0.5 | 400 | 387 | 392 | **387** | 13 | 13 | 1.0000 | no | 60.00 | 35.69 |
| sanr400_0.7 | 400 | 379 | 384 | **380** | 20 | 8 | 1.0026 | no | 60.00 | 30.67 |
| johnson32-2-4 | 496 | 480 | 480 | **480** | 16 | 31 | 1.0000 | no | 60.00 | 0.03 |
| graph500-1 | 500 | 350 | 350 | **350** | 150 | 14* | 1.0000 | yes | 0.07 | 0.07 |
| graph500-2 | 500 | 400 | 400 | **400** | 100 | 34* | 1.0000 | yes | 0.10 | 0.10 |
| graph500-5 | 500 | 290 | 290 | **290** | 210 | 47* | 1.0000 | yes | 0.09 | 0.09 |
| c-fat500-1 | 500 | 486 | 486 | **486** | 14 | 40 | 1.0000 | yes | 0.11 | 0.11 |

**Summary:**

| Measure | Greedy alone | Sakiev-Zhunusov |
|---|---|---|
| Optimum found | 19 of 32 rows | **29 of 32** rows |
| Proven optimal | (no proof) | **26** rows |
| Mean approximation ratio | 1.0122 | **1.0008** |
| Worst approximation ratio | 1.1071 (johnson8-4-4) | **1.0192** (gen200_p0.9_44) |

The three rows below optimum are the densest DIMACS clique instances, where the exact search runs out of time and returns its best cover: gen200_p0.9_44 (159 vs 156), C250.9 (207 vs 206) and sanr400_0.7 (380 vs 379). Rows that stop at the time limit can come out slightly differently on another run or machine.

### Which graph each table row uses

For a DIMACS clique benchmark, the slide's "Optimal MVC" equals n − ω(DIMACS graph), which is the MVC of the **complement** of the DIMACS graph. So the input G is always that complement:

- Files named `clq-compliment` already hold the complement. Their edge counts equal C(n,2) minus the DIMACS edge count. This includes `sanr400_0.5` and `sanr400_0.7`, which are red on the slide but already complemented.
- `gen200_p0.9_44`, `phat300-1/2`, `MANN_a27`, `keller4`, `broc 200-2/4` and `hamming8-4` hold the original DIMACS graph, so they are complemented first.
- `hamming6-2`, `hamming6-4` and `hamming8-2` are not among the provided files. They are generated from the DIMACS definition (bit words, adjacent when the Hamming distance is ≥ d). The same generator reproduces the provided `hamming8-4` file exactly (see `test_mvc.py`).
- The `graphXX-YY` files are MVC benchmarks and are used as given.
- The slide lists the c-fat200 rows twice; they are run once.

---

## Part 2: TSP

| Algorithm | How it works | Exact? |
|---|---|---|
| Nearest Neighbour | Start at city 1 and always go to the nearest unvisited city. O(n²). | No |
| Genetic Algorithm | Population 150, tournament selection (size 3), order crossover (rate 0.9), inversion mutation (rate 0.3), 2 elites. At most 3000 generations or 60 s. 5 starting tours are nearest-neighbour tours from random cities; the rest are random. | No |
| Brute Force | Every tour with city 1 fixed, each direction once: (n−1)!/2 tours. Time limit 120 s. | Yes |
| Branch & Bound | Depth-first search with the Held–Karp 1-tree lower bound tightened by subgradient optimisation (1000 iterations at the root, 60 per node), and Volgenant–Jonker three-way edge branching. The starting tour is the best nearest-neighbour tour (over all start cities) improved by 2-opt. Distances are scaled to integers for exact pruning. Time limit 120 s. | Yes |

**About the data.** Each file in `Small Benchmark Instances` (except `att48`) holds only the **first 100 cities** of the TSPLIB instance, as an edge list with distances rounded to 2 decimals. The slide's "Optimal Distance" belongs to the full instance, so it is not the optimum of these files and the gap % against it is not meaningful. `att48` is complete, but its file uses plain Euclidean distances, whose optimum (33523.67, proven by our branch & bound) differs from the slide's 10628, which uses TSPLIB's "ATT" distance.

### Results

Settings: 120 s limit for brute force and branch & bound, 60 s or 3000 generations for the GA, seed 1 (`results/part2_results.csv`). "Best for this file" is the shortest tour any of our methods found; "(optimal)" means branch & bound proved it.

| Name | Cities in file | Optimal (slide) | Nearest Neighbour | Time (s) | GA | Time (s) | Brute Force | Time (s) | Branch & Bound | Time (s) | Best for this file |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ali535 | 100 | 202339 | 1302.76 | 0.0006 | 1071.90 | 46.70 | timed out | >120 | timed out | >120 | 1071.90 |
| att48 | 48 | 10628 | 40526.40 | 0.0003 | 33783.98 | 46.07 | timed out | >120 | 33523.67 | 1.15 | 33523.67 (optimal) |
| att532 | 100 | 27686 | 18681.78 | 0.0006 | 16255.83 | 46.40 | timed out | >120 | timed out | >120 | 15498.12 |
| d198 | 100 | 15780 | 22.22 | 0.0006 | 22.22 | 46.61 | timed out | >120 | timed out | >120 | 22.22 |
| d493 | 100 | 35002 | 9.88 | 0.0008 | 9.42 | 59.06 | timed out | >120 | timed out | >120 | 9.42 |
| d657 | 100 | 48912 | 21.95 | 0.0008 | 21.77 | 59.68 | timed out | >120 | timed out | >120 | 21.77 |
| d1291 | 100 | 50801 | 22.21 | 0.0008 | 22.21 | 59.71 | timed out | >120 | timed out | >120 | 22.21 |
| d1655 | 100 | 62128 | 6.76 | 0.0008 | 6.76 | 59.61 | timed out | >120 | timed out | >120 | 6.76 |
| fl1400 | 100 | 20127 | 18.31 | 0.0008 | 18.20 | 58.87 | timed out | >120 | timed out | >120 | 18.20 |
| fl3795 | 100 | 28772 | 15.21 | 0.0009 | 15.17 | 56.46 | timed out | >120 | timed out | >120 | 15.17 |
| fnl4461 | 100 | 182566 | 5063.57 | 0.0009 | 4244.99 | 56.71 | timed out | >120 | timed out | >120 | 4005.46 |
| gr431 | 100 | 171414 | 368.90 | 0.0009 | 336.85 | 56.50 | timed out | >120 | 331.33 | 12.54 | 331.33 (optimal) |
| pa561 | 100 | 2763 | 221.59 | 0.0008 | 158.75 | 59.37 | timed out | >120 | timed out | >120 | 158.74 |
| pcb3038 | 100 | 137694 | 0.26 | 0.0008 | 0.25 | 59.41 | timed out | >120 | timed out | >120 | 0.25 |
| pla7397 | 100 | 23260728 | 1734510.55 | 0.0008 | 1476042.17 | 59.21 | timed out | >120 | timed out | >120 | 1459530.17 |
| rat575 | 100 | 6773 | 1492.21 | 0.0008 | 1292.64 | 59.64 | timed out | >120 | timed out | >120 | 1230.11 |
| rl11849 | 100 | 923288 | 19.04 | 0.0008 | 18.47 | 56.61 | timed out | >120 | timed out | >120 | 18.47 |

Brute force times out on every file: a 48-city instance already has 47!/2 ≈ 1.3·10⁵⁹ tours. Branch & bound proves the optimum for att48 (1.2 s) and for the gr431 file (12.5 s), and times out on the other 15. The GA beats nearest neighbour on 14 files and ties on 3.

Several files have distances scaled so small that 2-decimal rounding turns many of them into 0.00. In pcb3038 the largest distance is 0.13, and 30% of city pairs are at 0.00. Tour lengths for d198, d493, d657, d1291, d1655, fl1400, fl3795, pcb3038 and rl11849 therefore cannot be compared with the slide's optimum.

---

## Running

```bash
python3 -m unittest test_mvc test_tsp                  # correctness tests (against brute force)
python3 run_part1.py                                   # Part 1 -> results/part1_results.csv
python3 run_part1.py --only C125.9 keller4             # selected rows
python3 run_part2.py --workers 4 --exact-limit 120     # Part 2 -> results/part2_results.csv
```

The benchmark folders (`Benchamarks/`, `Small Benchmark Instances/`) are course files and are not included in this repository; put them next to the scripts to run.
