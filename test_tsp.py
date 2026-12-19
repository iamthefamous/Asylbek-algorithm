import unittest

import numpy as np

from tsp import BranchAndBound, brute_force, genetic_algorithm, nearest_neighbour, tour_length, two_opt


def random_instance(rng, n):
    pts = rng.random((n, 2)) * 100
    return np.round(np.hypot(*(pts[:, None, :] - pts[None, :, :]).transpose(2, 0, 1)), 2)


class TspTest(unittest.TestCase):
    def test_branch_and_bound_matches_brute_force(self):
        rng = np.random.default_rng(5)
        for n in [4, 5, 6, 7, 8, 9]:
            for _ in range(3):
                dist = random_instance(rng, n)
                exact, _, finished = brute_force(dist, time_limit=60)
                self.assertTrue(finished)
                start = nearest_neighbour(dist)
                tour, length, proven, _ = BranchAndBound(dist).solve(start, time_limit=60)
                self.assertTrue(proven)
                self.assertEqual(sorted(tour), list(range(n)))
                self.assertAlmostEqual(length, tour_length(dist, exact), places=6)

    def test_heuristics_return_valid_tours(self):
        rng = np.random.default_rng(9)
        dist = random_instance(rng, 30)
        nn = nearest_neighbour(dist)
        ga = genetic_algorithm(dist, rng, pop_size=40, generations=50)
        opt = two_opt(dist, nn)
        for tour in (nn, ga, opt):
            self.assertEqual(sorted(tour), list(range(30)))
        self.assertLessEqual(tour_length(dist, opt), tour_length(dist, nn) + 1e-9)


if __name__ == "__main__":
    unittest.main()
