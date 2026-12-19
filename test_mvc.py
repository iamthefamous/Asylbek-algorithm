import itertools
import os
import random
import unittest

from graph_io import Graph, hamming_graph, is_vertex_cover, read_edge_list
from greedy_dp import greedy_cover, peel, solve_mvc_dp

# X joined to A, B, C, D; each of those has one more neighbour (A', B', C', D').
TRAP = Graph(9, [(0, 1), (0, 2), (0, 3), (0, 4), (1, 5), (2, 6), (3, 7), (4, 8)])


def brute_force_mvc(graph):
    for size in range(graph.n + 1):
        for subset in itertools.combinations(range(graph.n), size):
            if is_vertex_cover(graph, subset):
                return size


def random_graph(rng, n, p):
    return Graph(n, [(u, v) for u in range(n) for v in range(u + 1, n) if rng.random() < p])


class GreedyDPTest(unittest.TestCase):
    def test_greedy_falls_for_the_trap_and_dp_escapes_it(self):
        self.assertEqual(len(greedy_cover(TRAP)), 5)
        result = solve_mvc_dp(TRAP)
        self.assertEqual(len(result.cover), 4)
        self.assertTrue(result.proven_optimal)

    def test_matches_brute_force_on_small_random_graphs(self):
        rng = random.Random(21)
        for trial in range(150):
            g = random_graph(rng, rng.randint(1, 14), rng.choice([0.1, 0.2, 0.35, 0.5, 0.8]))
            result = solve_mvc_dp(g, time_limit=30)
            self.assertTrue(is_vertex_cover(g, result.cover))
            self.assertTrue(result.proven_optimal)
            self.assertLessEqual(result.lower_bound, len(result.cover))
            self.assertEqual(len(result.cover), brute_force_mvc(g), f"trial {trial}: {g.edges}")

    def test_greedy_returns_a_vertex_cover(self):
        rng = random.Random(4)
        for _ in range(50):
            g = random_graph(rng, rng.randint(1, 30), rng.choice([0.1, 0.4, 0.8]))
            self.assertTrue(is_vertex_cover(g, greedy_cover(g)))

    def test_peel_never_loses_optimality(self):
        rng = random.Random(11)
        for _ in range(80):
            g = random_graph(rng, rng.randint(1, 12), rng.choice([0.15, 0.3, 0.6]))
            forced, kernel = peel(g)
            keep = set(kernel)
            rest = Graph(g.n, [(u, v) for u, v in g.edges if u in keep and v in keep])
            self.assertEqual(len(forced) + brute_force_mvc(rest), brute_force_mvc(g))

    @unittest.skipUnless(os.path.exists("Benchamarks/hamming8-4.xlsx"), "benchmark files not present")
    def test_hamming_generator_reproduces_benchmark_file(self):
        self.assertEqual(hamming_graph(8, 4).edges, read_edge_list("Benchamarks/hamming8-4.xlsx").edges)


if __name__ == "__main__":
    unittest.main()
