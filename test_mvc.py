import itertools
import os
import random
import unittest

from graph_io import Graph, hamming_graph, read_edge_list
from mvc_solver import clique_partition_size, is_vertex_cover, peel, solve_mvc


def brute_force_mvc(graph):
    for size in range(graph.n + 1):
        for subset in itertools.combinations(range(graph.n), size):
            if is_vertex_cover(graph, subset):
                return size


def random_graph(rng, n, p):
    return Graph(n, [(u, v) for u in range(n) for v in range(u + 1, n) if rng.random() < p])


class SqueezeTest(unittest.TestCase):
    def test_matches_brute_force_on_small_random_graphs(self):
        rng = random.Random(7)
        for trial in range(60):
            g = random_graph(rng, rng.randint(1, 13), rng.choice([0.1, 0.3, 0.5, 0.8]))
            optimum = brute_force_mvc(g)
            result = solve_mvc(g, time_limit=5, stall_steps=3000, seed=trial)
            self.assertTrue(is_vertex_cover(g, result.cover))
            self.assertLessEqual(result.lower_bound, optimum)
            self.assertEqual(len(result.cover), optimum, f"trial {trial}: {g.edges}")

    def test_peel_never_loses_optimality(self):
        rng = random.Random(11)
        for _ in range(60):
            g = random_graph(rng, rng.randint(1, 12), rng.choice([0.15, 0.3, 0.6]))
            forced, kernel = peel(g)
            keep = set(kernel)
            sub = Graph(g.n, [(u, v) for u, v in g.edges if u in keep and v in keep])
            self.assertEqual(len(forced) + brute_force_mvc(sub), brute_force_mvc(g))

    def test_clique_partition_bound_is_valid(self):
        rng = random.Random(3)
        for _ in range(40):
            g = random_graph(rng, rng.randint(1, 12), rng.choice([0.3, 0.7, 0.9]))
            bound = g.n - clique_partition_size(g.adj, rng)
            self.assertLessEqual(bound, brute_force_mvc(g))

    @unittest.skipUnless(os.path.exists("Benchamarks/hamming8-4.xlsx"), "benchmark files not present")
    def test_hamming_generator_reproduces_benchmark_file(self):
        self.assertEqual(hamming_graph(8, 4).edges, read_edge_list("Benchamarks/hamming8-4.xlsx").edges)


if __name__ == "__main__":
    unittest.main()
