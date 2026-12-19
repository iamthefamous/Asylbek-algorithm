"""SQUEEZE: our Minimum Vertex Cover algorithm.

The optimum is squeezed between two bounds:
  * from above, by a cover that keeps shrinking (peel -> grow -> pressure-guided swap search);
  * from below, by a clique partition (a cover must hold all but one vertex of every clique).
When the two meet, the cover is proven optimal and the search stops early.
"""
import heapq
import random
import time
from dataclasses import dataclass


@dataclass
class MVCResult:
    cover: list
    lower_bound: int
    proven_optimal: bool
    seconds: float
    seconds_to_best: float
    search_steps: int


def solve_mvc(graph, time_limit=60.0, stall_steps=2_000_000, seed=1):
    start = time.perf_counter()
    rng = random.Random(seed)

    forced, kernel = peel(graph)
    index = {v: i for i, v in enumerate(kernel)}
    k_adj = [[index[u] for u in graph.adj[v] if u in index] for v in kernel]
    k_edges = [(index[u], index[v]) for u, v in graph.edges if u in index and v in index]

    lower_bound = len(forced) + len(kernel) - clique_partition_size(k_adj, rng)
    k_cover = grow_cover(k_adj)
    search = PressureSwapSearch(len(kernel), k_adj, k_edges, k_cover, rng)
    k_best, best_at, steps = search.run(
        target=lower_bound - len(forced),
        deadline=start + time_limit,
        stall_steps=stall_steps,
    )

    cover = sorted(forced + [kernel[i] for i in k_best])
    if not is_vertex_cover(graph, cover):
        raise AssertionError("solver returned a set that is not a vertex cover")
    return MVCResult(
        cover=cover,
        lower_bound=lower_bound,
        proven_optimal=len(cover) == lower_bound,
        seconds=time.perf_counter() - start,
        seconds_to_best=best_at - start,
        search_steps=steps,
    )


def peel(graph):
    """Apply safe reductions until none fires; return (vertices forced into the cover, kernel vertices).

    Isolated vertex: never needed in the cover.
    Domination: if u is a neighbour of v and N[v] is inside N[u], some optimal cover contains u
    (swap v for u in any optimal cover without u). A degree-1 vertex is the special case N[v] = {v, u}.
    """
    nbr = [0] * graph.n
    for u, v in graph.edges:
        nbr[u] |= 1 << v
        nbr[v] |= 1 << u
    alive = (1 << graph.n) - 1
    forced = []
    changed = True
    while changed:
        changed = False
        for v in range(graph.n):
            bit_v = 1 << v
            if not alive & bit_v:
                continue
            open_v = nbr[v] & alive
            if not open_v:
                alive ^= bit_v
                changed = True
                continue
            closed_v = open_v | bit_v
            rest = open_v
            while rest:
                bit_u = rest & -rest
                rest ^= bit_u
                u = bit_u.bit_length() - 1
                if not closed_v & ~(nbr[u] | bit_u):
                    forced.append(u)
                    alive ^= bit_u
                    changed = True
                    break
    return forced, [v for v in range(graph.n) if alive >> v & 1]


def clique_partition_size(adj, rng, rounds=60):
    """Fewest cliques found covering all vertices. Any independent set takes at most one vertex
    per clique, so MVC >= n - (number of cliques)."""
    n = len(adj)
    if n == 0:
        return 0
    masks = [sum(1 << u for u in nbrs) for nbrs in adj]
    order = sorted(range(n), key=lambda v: len(adj[v]))
    best = None
    for _ in range(rounds):
        groups = _greedy_cliques(order, masks)
        if best is None or len(groups) < len(best):
            best = groups
        # Re-running greedy with each found clique kept contiguous can never need more cliques
        # (Culberson's iterated greedy), so shuffling clique order explores without losing ground.
        rng.shuffle(groups)
        order = [v for group in groups for v in group]
    return len(best)


def _greedy_cliques(order, masks):
    groups, commons = [], []
    for v in order:
        bit = 1 << v
        for i, common in enumerate(commons):
            if common & bit:
                groups[i].append(v)
                commons[i] = common & masks[v]
                break
        else:
            groups.append([v])
            commons.append(masks[v])
    return groups


def grow_cover(adj):
    """Grow a maximal independent set by always taking the vertex with fewest remaining neighbours;
    every vertex not taken is in the cover. Maximality means no cover vertex is redundant."""
    n = len(adj)
    degree = [len(a) for a in adj]
    gone = bytearray(n)
    heap = [(degree[v], v) for v in range(n)]
    heapq.heapify(heap)
    cover = []
    while heap:
        d, v = heapq.heappop(heap)
        if gone[v] or d != degree[v]:
            continue
        gone[v] = 1
        for u in adj[v]:
            if gone[u]:
                continue
            gone[u] = 1
            cover.append(u)
            for w in adj[u]:
                if not gone[w]:
                    degree[w] -= 1
                    heapq.heappush(heap, (degree[w], w))
    return cover


class PressureSwapSearch:
    """Local search for a cover of size k-1 once one of size k is known.

    Each edge carries a pressure (weight) that grows every step it stays uncovered, so edges that are
    hard to cover pull their endpoints into the cover. gain[v] is the change in uncovered pressure when
    v flips: for v outside the cover it is the pressure v would cover, for v inside it is minus the
    pressure that would become uncovered.
    """

    def __init__(self, n, adj, edges, cover, rng):
        self.n, self.edges, self.rng = n, edges, rng
        self.inc = [[] for _ in range(n)]
        for e, (a, b) in enumerate(edges):
            self.inc[a].append((b, e))
            self.inc[b].append((a, e))
        self.in_cover = bytearray(n)
        self.cover, self.cover_pos = [], [-1] * n
        for v in cover:
            self._cover_insert(v)
        self.weight = [1] * len(edges)
        self.total_weight = len(edges)
        self.decay_threshold = max(1, n // 2) * max(1, len(edges))
        self.uncovered, self.uncovered_pos = [], [-1] * len(edges)
        self.gain = [0] * n
        self._recompute_gains()

    def run(self, target, deadline, stall_steps):
        best = list(self.cover)
        best_at = time.perf_counter()
        step = last_gain = 0
        last_added = -1
        gain, edges, uncovered, weight = self.gain, self.edges, self.uncovered, self.weight
        while True:
            if not uncovered:
                best = list(self.cover)
                best_at = time.perf_counter()
                last_gain = step
                if len(best) <= target or not best:
                    break
                self._remove(max(self.cover, key=gain.__getitem__))
                continue
            if step - last_gain > stall_steps or ((step & 127) == 0 and time.perf_counter() > deadline):
                break
            step += 1

            out = max((v for v in self.cover if v != last_added), key=gain.__getitem__, default=None)
            if out is None:
                break
            self._remove(out)
            a, b = edges[uncovered[self.rng.randrange(len(uncovered))]]
            if b == out or (a != out and gain[a] >= gain[b]):
                chosen = a
            else:
                chosen = b
            self._add(chosen)
            last_added = chosen

            for e in uncovered:
                weight[e] += 1
                x, y = edges[e]
                gain[x] += 1
                gain[y] += 1
            self.total_weight += len(uncovered)
            if self.total_weight > self.decay_threshold:
                self._decay()
        return best, best_at, step

    def _decay(self):
        # Old pressure would otherwise dominate forever; shrinking it lets the search forget stale history.
        self.weight[:] = [max(1, w * 3 // 10) for w in self.weight]
        self.total_weight = sum(self.weight)
        self._recompute_gains()

    def _recompute_gains(self):
        gain = self.gain
        gain[:] = [0] * self.n
        in_cover = self.in_cover
        self.uncovered.clear()
        for e, (a, b) in enumerate(self.edges):
            self.uncovered_pos[e] = -1
            if in_cover[a] and not in_cover[b]:
                gain[a] -= self.weight[e]
            elif in_cover[b] and not in_cover[a]:
                gain[b] -= self.weight[e]
            elif not in_cover[a] and not in_cover[b]:
                self._uncover(e)
                gain[a] += self.weight[e]
                gain[b] += self.weight[e]

    def _add(self, v):
        self._cover_insert(v)
        gain, weight = self.gain, self.weight
        gain[v] = -gain[v]
        for u, e in self.inc[v]:
            if self.in_cover[u]:
                gain[u] += weight[e]
            else:
                self._recover(e)
                gain[u] -= weight[e]

    def _remove(self, v):
        self._cover_delete(v)
        gain, weight = self.gain, self.weight
        gain[v] = -gain[v]
        for u, e in self.inc[v]:
            if self.in_cover[u]:
                gain[u] -= weight[e]
            else:
                self._uncover(e)
                gain[u] += weight[e]

    def _cover_insert(self, v):
        self.in_cover[v] = 1
        self.cover_pos[v] = len(self.cover)
        self.cover.append(v)

    def _cover_delete(self, v):
        self.in_cover[v] = 0
        i, last = self.cover_pos[v], self.cover[-1]
        self.cover[i], self.cover_pos[last] = last, i
        self.cover.pop()
        self.cover_pos[v] = -1

    def _uncover(self, e):
        self.uncovered_pos[e] = len(self.uncovered)
        self.uncovered.append(e)

    def _recover(self, e):
        i, last = self.uncovered_pos[e], self.uncovered[-1]
        self.uncovered[i], self.uncovered_pos[last] = last, i
        self.uncovered.pop()
        self.uncovered_pos[e] = -1


def is_vertex_cover(graph, vertices):
    s = set(vertices)
    return all(u in s or v in s for u, v in graph.edges)


def is_independent_set(graph, vertices):
    s = set(vertices)
    return not any(u in s and v in s for u, v in graph.edges)


def is_clique(graph, vertices):
    vs = sorted(set(vertices))
    present = set(graph.edges)
    return all((vs[i], vs[j]) in present for i in range(len(vs)) for j in range(i + 1, len(vs)))
