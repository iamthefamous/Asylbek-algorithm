"""TSP algorithms for Part 2: nearest neighbour, genetic algorithm, brute force, branch and bound."""
import itertools
import math
import time

import numpy as np


def load_tsp(path):
    """Read 'i j distance' lines (1-based, every pair once) into a symmetric distance matrix."""
    rows = []
    with open(path) as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                i, j, d = line.split()
                rows.append((int(i) - 1, int(j) - 1, float(d)))
    n = max(max(i, j) for i, j, _ in rows) + 1
    dist = np.full((n, n), np.nan)
    np.fill_diagonal(dist, 0.0)
    for i, j, d in rows:
        dist[i, j] = dist[j, i] = d
    if np.isnan(dist).any():
        raise ValueError(f"{path}: not every pair of the {n} cities has a distance")
    return dist


def tour_length(dist, tour):
    tour = np.asarray(tour)
    return float(dist[tour, np.roll(tour, -1)].sum())


def nearest_neighbour(dist, start=0):
    n = len(dist)
    visited = np.zeros(n, dtype=bool)
    tour = [start]
    visited[start] = True
    for _ in range(n - 1):
        row = np.where(visited, np.inf, dist[tour[-1]])
        nxt = int(np.argmin(row))
        tour.append(nxt)
        visited[nxt] = True
    return tour


def genetic_algorithm(dist, rng, pop_size=150, generations=3000, time_limit=60.0,
                      elite=2, tournament=3, crossover_rate=0.9, mutation_rate=0.3, nn_seeds=5):
    """Permutation GA: tournament selection, order crossover, inversion mutation, elitism.

    A few nearest-neighbour tours seed the otherwise random first population.
    """
    n = len(dist)
    deadline = time.perf_counter() + time_limit
    starts = rng.choice(n, size=min(n, nn_seeds), replace=False)
    pop = [np.array(nearest_neighbour(dist, int(s))) for s in starts]
    while len(pop) < pop_size:
        pop.append(rng.permutation(n))
    pop = np.array(pop)
    lengths = _population_lengths(dist, pop)

    for _ in range(generations):
        if time.perf_counter() > deadline:
            break
        ranked = np.argsort(lengths)
        children = [pop[i].copy() for i in ranked[:elite]]
        while len(children) < pop_size:
            a = pop[_tournament(lengths, tournament, rng)]
            b = pop[_tournament(lengths, tournament, rng)]
            child = _order_crossover(a, b, rng) if rng.random() < crossover_rate else a.copy()
            if rng.random() < mutation_rate:
                i, j = sorted(rng.choice(n, size=2, replace=False))
                child[i:j + 1] = child[i:j + 1][::-1]
            children.append(child)
        pop = np.array(children)
        lengths = _population_lengths(dist, pop)
    best = int(np.argmin(lengths))
    return pop[best].tolist()


def _population_lengths(dist, pop):
    return dist[pop, np.roll(pop, -1, axis=1)].sum(axis=1)


def _tournament(lengths, size, rng):
    picks = rng.integers(0, len(lengths), size=size)
    return picks[np.argmin(lengths[picks])]


def _order_crossover(a, b, rng):
    """Keep a random slice of parent a in place; fill the other positions with b's cities in b's order."""
    n = len(a)
    i, j = sorted(rng.choice(n, size=2, replace=False))
    child = np.empty_like(a)
    child[i:j + 1] = a[i:j + 1]
    rest = b[~np.isin(b, a[i:j + 1])]
    child[:i] = rest[:i]
    child[j + 1:] = rest[i:]
    return child


def brute_force(dist, time_limit):
    """Try every tour that starts at city 0 (each direction once). Returns (tour, tours_checked, finished)."""
    n = len(dist)
    if n <= 3:
        return list(range(n)), 1, True
    deadline = time.perf_counter() + time_limit
    d = dist.tolist()
    best_len, best = math.inf, None
    checked = 0
    for perm in itertools.permutations(range(1, n)):
        if perm[0] > perm[-1]:
            continue
        checked += 1
        if checked % 20000 == 0 and time.perf_counter() > deadline:
            return best, checked, False
        length = d[0][perm[0]] + d[perm[-1]][0]
        for x, y in zip(perm, perm[1:]):
            length += d[x][y]
        if length < best_len:
            best_len, best = length, [0, *perm]
    return best, checked, True


def two_opt(dist, tour):
    """Reverse segments while that shortens the tour (used for the branch-and-bound starting tour)."""
    tour = np.array(tour)
    n = len(tour)
    improved = True
    while improved:
        improved = False
        for i in range(n - 2):
            a, b = tour[i], tour[i + 1]
            c = tour[i + 2:]
            d = np.roll(tour, -1)[i + 2:]
            delta = dist[a, c] + dist[b, d] - dist[a, b] - dist[c, d]
            if i == 0:
                delta[-1] = 0.0
            k = int(np.argmin(delta))
            if delta[k] < -1e-9:
                j = i + 2 + k
                tour[i + 1:j + 1] = tour[i + 1:j + 1][::-1]
                improved = True
    return tour.tolist()


class BranchAndBound:
    """Exact TSP: depth-first branch and bound with the Held-Karp 1-tree lower bound.

    A 1-tree is a spanning tree on cities 1..n-1 plus the two cheapest edges at city 0; every tour is
    a 1-tree, so the cheapest 1-tree bounds every tour from below. Vertex penalties pi (subgradient
    ascent) push the 1-tree towards degree 2 everywhere, which tightens the bound. Branching follows
    Volgenant and Jonker: at a city of tree degree > 2 with free tree edges e1, e2 the children are
    {e1 excluded}, {e1 included, e2 excluded}, {e1 and e2 included}.
    Distances are scaled to integers (they have 2 decimals), so a node is pruned once ceil(bound) >= best.
    """

    def __init__(self, dist, scale=100):
        self.scale = scale
        cost = np.rint(dist * scale)
        if not np.allclose(cost, dist * scale, atol=1e-6):
            raise ValueError("distances must have at most 2 decimals for exact integer pruning")
        self.cost = cost
        self.n = len(dist)
        self.big = float(cost.max() + 1) * self.n * 4

    def solve(self, start_tour, time_limit):
        deadline = time.perf_counter() + time_limit
        n = self.n
        self.best_tour = list(start_tour)
        self.best = self._length(self.best_tour)
        self.nodes = 0
        pi = np.zeros(n)
        stack = [(frozenset(), frozenset(), pi, 1000)]
        while stack:
            if time.perf_counter() > deadline:
                return self._result(proven=False)
            forced, banned, pi, iters = stack.pop()
            self.nodes += 1
            bound, tree_deg, tree_edges, pi = self._bound(forced, banned, pi, iters)
            if bound is None or math.ceil(bound - 1e-7) >= self.best:
                continue
            v = int(np.argmax(tree_deg))
            if tree_deg[v] <= 2:
                continue  # the 1-tree is a tour and _bound already recorded it
            free = [e for e in tree_edges if v in e and e not in forced]
            e1, e2 = free[0], free[1] if len(free) > 1 else None
            children = [(forced, banned | {e1})]
            if e2 is not None:
                children.append((forced | {e1}, banned | {e2}))
                children.append((forced | {e1, e2}, banned))
            else:
                children.append((forced | {e1}, banned))
            for f, b in reversed(children):
                closed = self._close(f, b)
                if closed is not None:
                    stack.append((*closed, pi, 60))
        return self._result(proven=True)

    def _result(self, proven):
        return self.best_tour, self.best / self.scale, proven, self.nodes

    def _length(self, tour):
        t = np.asarray(tour)
        return int(self.cost[t, np.roll(t, -1)].sum())

    def _close(self, forced, banned):
        """Propagate: a city with 2 forced edges loses all its other edges. Reject a city with 3 forced
        edges, a forced edge that is also banned, or forced edges that close a cycle shorter than n."""
        if forced & banned:
            return None
        n = self.n
        count = [0] * n
        for a, b in forced:
            count[a] += 1
            count[b] += 1
        if max(count) > 2:
            return None
        if not self._forced_is_path_forest(forced):
            return None
        extra = set()
        for v in range(n):
            if count[v] == 2:
                for u in range(n):
                    e = (min(u, v), max(u, v))
                    if u != v and e not in forced:
                        extra.add(e)
        return forced, banned | extra

    def _forced_is_path_forest(self, forced):
        parent = list(range(self.n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for a, b in forced:
            ra, rb = find(a), find(b)
            if ra == rb:
                return len(forced) == self.n  # only a full tour may close a cycle
            parent[ra] = rb
        return True

    def _bound(self, forced, banned, pi, iters):
        n = self.n
        base = self.cost.copy()
        for a, b in banned:
            base[a, b] = base[b, a] = np.inf
        for a, b in forced:
            base[a, b] = base[b, a] = self.cost[a, b] - self.big
        offset = self.big * len(forced)
        pi = pi.copy()
        best = -np.inf
        best_deg = best_edges = best_pi = None
        step_scale, stall = 2.0, 0
        for _ in range(iters):
            total, deg, edges = self._one_tree(base + pi[:, None] + pi[None, :])
            if not np.isfinite(total):
                return None, None, None, pi
            value = total + offset - 2 * pi.sum()
            if value > best + 1e-9:
                best, best_deg, best_edges, best_pi, stall = value, deg, edges, pi.copy(), 0
            else:
                stall += 1
                if stall >= 10:
                    step_scale, stall = step_scale / 2, 0
            if math.ceil(best - 1e-7) >= self.best:
                break
            g = deg - 2
            if not g.any():
                tour = self._tree_to_tour(edges)
                length = self._length(tour)
                if length < self.best:
                    self.best, self.best_tour = length, tour
                return value, deg, edges, pi
            pi += step_scale * (self.best - value) / float(g @ g) * g
            if step_scale < 1e-4:
                break
        return best, best_deg, best_edges, best_pi

    def _one_tree(self, w):
        n = self.n
        in_tree = np.zeros(n, dtype=bool)
        in_tree[0] = in_tree[1] = True
        key = w[1].copy()
        parent = np.ones(n, dtype=int)
        key[in_tree] = np.inf
        total = 0.0
        edges = []
        deg = np.zeros(n, dtype=int)
        for _ in range(n - 2):
            v = int(np.argmin(key))
            if not np.isfinite(key[v]):
                return np.inf, None, None
            total += key[v]
            p = int(parent[v])
            edges.append((min(p, v), max(p, v)))
            deg[p] += 1
            deg[v] += 1
            in_tree[v] = True
            key[v] = np.inf
            better = (w[v] < key) & ~in_tree
            key[better] = w[v][better]
            parent[better] = v
        row = w[0].copy()
        row[0] = np.inf
        a, b = np.argpartition(row, 2)[:2]
        if not np.isfinite(row[a]) or not np.isfinite(row[b]):
            return np.inf, None, None
        total += row[a] + row[b]
        for x in (int(a), int(b)):
            edges.append((0, x))
            deg[0] += 1
            deg[x] += 1
        return total, deg, edges

    def _tree_to_tour(self, edges):
        adj = [[] for _ in range(self.n)]
        for a, b in edges:
            adj[a].append(b)
            adj[b].append(a)
        tour, prev = [0], -1
        while len(tour) < self.n:
            nxt = adj[tour[-1]][0] if adj[tour[-1]][0] != prev else adj[tour[-1]][1]
            prev = tour[-1]
            tour.append(nxt)
        return tour
