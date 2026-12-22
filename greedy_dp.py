"""Sakiev-Zhunusov algorithm: max-degree greedy made exact by a memoized recurrence.

For any vertex v, either v is in the cover, or v is not and then all of its neighbours are:

    MVC(R) = min( 1 + MVC(R - v),  deg(v) + MVC(R - N[v]) )

The plain greedy always takes the first option for the vertex of highest degree. The Sakiev-Zhunusov algorithm starts from
the greedy cover and then asks "is there a cover with one vertex fewer?" until the answer is no
(proven optimal) or time runs out (best cover so far). Each question is answered by the recurrence,
evaluated depth-first with the greedy option first, with:
  * reductions: isolated vertices are dropped, a degree-1 vertex's neighbour is taken;
  * components: separate pieces are solved independently;
  * bound: a branch is cut when n - (number of cliques in a clique partition) exceeds the budget;
  * memo (the DP table): a subgraph proven to have no cover within budget k is never searched again
    with a budget of k or less.
Vertex sets are Python ints used as bitsets.
"""
import sys
import time
from dataclasses import dataclass

from graph_io import is_vertex_cover


@dataclass
class MVCResult:
    cover: list
    lower_bound: int
    proven_optimal: bool
    seconds: float
    seconds_to_best: float
    dp_calls: int


class _Timeout(Exception):
    pass


def greedy_cover(graph):
    """The plain greedy: repeatedly put the vertex with the most uncovered edges into the cover."""
    nbr = _neighbour_masks(graph)
    alive, cover = (1 << graph.n) - 1, []
    while True:
        best_v, best_d = -1, 0
        for v in _bits(alive):
            d = (nbr[v] & alive).bit_count()
            if d > best_d:
                best_v, best_d = v, d
        if best_d == 0:
            return cover
        cover.append(best_v)
        alive &= ~(1 << best_v)


def solve_mvc_dp(graph, time_limit=60.0):
    start = time.perf_counter()
    solver = _GreedyDP(graph, start + time_limit)
    forced, kernel = peel(graph)
    forced_mask = sum(1 << v for v in forced)
    kernel_mask = sum(1 << v for v in kernel)

    best = set(greedy_cover(graph))
    best_at = time.perf_counter()
    lower_bound = len(forced) + solver.lower_bound(kernel_mask)
    proven = len(best) == lower_bound
    while not proven:
        try:
            found = solver.has_cover(kernel_mask, len(best) - 1 - len(forced))
        except _Timeout:
            break
        if found is None:
            proven = True
        else:
            best = set(_bits(found | forced_mask))
            best_at = time.perf_counter()

    cover = sorted(best)
    if not is_vertex_cover(graph, cover):
        raise AssertionError("The Sakiev-Zhunusov algorithm returned a set that is not a vertex cover")
    return MVCResult(
        cover=cover,
        lower_bound=len(cover) if proven else lower_bound,
        proven_optimal=proven,
        seconds=time.perf_counter() - start,
        seconds_to_best=best_at - start,
        dp_calls=solver.calls,
    )


def peel(graph):
    """Apply safe reductions to the whole graph until none fires.

    Returns (vertices forced into the cover, remaining kernel vertices).
    Isolated vertex: never needed in the cover.
    Domination: if u is a neighbour of v and N[v] is inside N[u], some optimal cover contains u
    (swap v for u in any optimal cover without u). A degree-1 vertex is the special case N[v] = {v, u}.
    """
    nbr = _neighbour_masks(graph)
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
            for u in _bits(open_v):
                if not closed_v & ~(nbr[u] | (1 << u)):
                    forced.append(u)
                    alive ^= 1 << u
                    changed = True
                    break
    return forced, list(_bits(alive))


class _GreedyDP:
    MEMO_LIMIT = 2_000_000

    def __init__(self, graph, deadline):
        self.nbr = _neighbour_masks(graph)
        self.order = sorted(range(graph.n), key=lambda v: len(graph.adj[v]))
        self.deadline = deadline
        self.no_cover_within = {}
        self.calls = 0
        sys.setrecursionlimit(max(sys.getrecursionlimit(), 10 * graph.n + 1000))

    def has_cover(self, alive, k):
        """Return a vertex cover (bitset) of the subgraph on `alive` with at most k vertices, or None."""
        self.calls += 1
        if (self.calls & 31) == 0 and time.perf_counter() > self.deadline:
            raise _Timeout
        if k < 0:
            return None
        alive, taken, k = self._reduce(alive, k)
        if k < 0:
            return None
        if not any(self.nbr[v] & alive for v in _bits(alive)):
            return taken
        if self.no_cover_within.get(alive, -1) >= k:
            return None

        pieces = self._components(alive)
        if len(pieces) > 1:
            found = self._cover_pieces(pieces, k)
        elif self.lower_bound(alive) > k:
            found = None
        else:
            found = self._branch(alive, k)

        if found is None:
            if len(self.no_cover_within) > self.MEMO_LIMIT:
                self.no_cover_within.clear()
            self.no_cover_within[alive] = k
            return None
        return found | taken

    def _branch(self, alive, k):
        v, v_nbrs = max(((u, self.nbr[u] & alive) for u in _bits(alive)), key=lambda p: p[1].bit_count())
        bit_v = 1 << v
        found = self.has_cover(alive & ~bit_v, k - 1)
        if found is not None:
            return found | bit_v
        found = self.has_cover(alive & ~(v_nbrs | bit_v), k - v_nbrs.bit_count())
        if found is not None:
            return found | v_nbrs
        return None

    def _cover_pieces(self, pieces, k):
        bounds = [self.lower_bound(p) for p in pieces]
        others = sum(bounds)
        if others > k:
            return None
        cover = 0
        for piece, bound in zip(pieces, bounds):
            others -= bound
            for size in range(bound, k - others + 1):
                found = self.has_cover(piece, size)
                if found is not None:
                    break
            else:
                return None
            cover |= found
            k -= found.bit_count()
        return cover

    def _reduce(self, alive, k):
        nbr, taken = self.nbr, 0
        changed = True
        while changed and k >= 0:
            changed = False
            for v in _bits(alive):
                bit_v = 1 << v
                if not alive & bit_v:
                    continue
                nv = nbr[v] & alive
                if not nv:
                    alive ^= bit_v
                elif not nv & (nv - 1):
                    taken |= nv
                    alive &= ~(nv | bit_v)
                    k -= 1
                    changed = True
        return alive, taken, k

    def _components(self, alive):
        pieces, rest = [], alive
        while rest:
            piece = frontier = rest & -rest
            while frontier:
                grown = 0
                for v in _bits(frontier):
                    grown |= self.nbr[v]
                frontier = grown & rest & ~piece
                piece |= frontier
            pieces.append(piece)
            rest &= ~piece
        return pieces

    def lower_bound(self, alive):
        """|alive| minus the number of cliques in a greedy clique partition of the subgraph."""
        commons = []
        for v in self.order:
            bit = 1 << v
            if not alive & bit:
                continue
            for i, common in enumerate(commons):
                if common & bit:
                    commons[i] = common & self.nbr[v]
                    break
            else:
                commons.append(self.nbr[v] & alive)
        return alive.bit_count() - len(commons)


def _neighbour_masks(graph):
    nbr = [0] * graph.n
    for u, v in graph.edges:
        nbr[u] |= 1 << v
        nbr[v] |= 1 << u
    return nbr


def _bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low
