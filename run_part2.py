"""Part 2: run the four TSP algorithms on every instance and write results/part2_results.csv."""
import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from tsp import BranchAndBound, brute_force, genetic_algorithm, load_tsp, nearest_neighbour, tour_length, two_opt

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Small Benchmark Instances")

# (name, file, optimal distance from the slide; it belongs to the full TSPLIB instance)
INSTANCES = [
    ("ali535", "ali535.txt", 202339), ("att48", "att48.tsp.txt", 10628), ("att532", "att532.txt", 27686),
    ("d198", "d198.txt", 15780), ("d493", "d493.txt", 35002), ("d657", "d657.txt", 48912),
    ("d1291", "d1291.txt", 50801), ("d1655", "d1655.txt", 62128), ("fl1400", "fl1400.txt", 20127),
    ("fl3795", "fl3795.txt", 28772), ("fnl4461", "fnl4461.txt", 182566), ("gr431", "gr431.txt", 171414),
    ("pa561", "pa561.txt", 2763), ("pcb3038", "pcb3038.txt", 137694), ("pla7397", "pla7397.txt", 23260728),
    ("rat575", "rat575.txt", 6773), ("rl11849", "rl11849.txt", 923288),
]

COLUMNS = [
    "Name", "Cities in file", "Optimal Distance (slide)",
    "Nearest Neighbor Distance", "Time NN (s)", "GA Distance", "Time GA (s)",
    "Brute Force Distance", "Time Brute Force (s)", "Branch and Bound Distance", "Time B&B (s)",
    "B&B nodes", "Best known for this file",
]


def run_instance(instance, exact_limit, ga_limit, seed):
    name, filename, optimum = instance
    dist = load_tsp(os.path.join(DATA, filename))
    n = len(dist)
    rng = np.random.default_rng(seed)

    t = time.perf_counter()
    nn = nearest_neighbour(dist, 0)
    t_nn = time.perf_counter() - t

    t = time.perf_counter()
    ga = genetic_algorithm(dist, rng, time_limit=ga_limit)
    t_ga = time.perf_counter() - t

    t = time.perf_counter()
    bf_tour, _, bf_done = brute_force(dist, exact_limit)
    t_bf = time.perf_counter() - t

    t = time.perf_counter()
    start = min((two_opt(dist, nearest_neighbour(dist, s)) for s in range(n)), key=lambda x: tour_length(dist, x))
    bb_tour, bb_len, bb_done, nodes = BranchAndBound(dist).solve(start, max(0.0, exact_limit - (time.perf_counter() - t)))
    t_bb = time.perf_counter() - t

    best = min(tour_length(dist, nn), tour_length(dist, ga), bb_len)
    return {
        "Name": name, "Cities in file": n, "Optimal Distance (slide)": optimum,
        "Nearest Neighbor Distance": f"{tour_length(dist, nn):.2f}", "Time NN (s)": f"{t_nn:.4f}",
        "GA Distance": f"{tour_length(dist, ga):.2f}", "Time GA (s)": f"{t_ga:.2f}",
        "Brute Force Distance": f"{tour_length(dist, bf_tour):.2f}" if bf_done else "timed out",
        "Time Brute Force (s)": f"{t_bf:.2f}" if bf_done else f">{exact_limit:g}",
        "Branch and Bound Distance": f"{bb_len:.2f}" if bb_done else "timed out",
        "Time B&B (s)": f"{t_bb:.2f}" if bb_done else f">{exact_limit:g}",
        "B&B nodes": nodes,
        "Best known for this file": f"{best:.2f}" + (" (optimal)" if bb_done else ""),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exact-limit", type=float, default=300.0, help="time limit (s) for brute force and B&B")
    parser.add_argument("--ga-limit", type=float, default=60.0, help="time limit (s) for the genetic algorithm")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--out", default="results/part2_results.csv")
    args = parser.parse_args()

    instances = [i for i in INSTANCES if not args.only or i[0] in args.only]
    with ProcessPoolExecutor(args.workers) as pool:
        futures = [pool.submit(run_instance, i, args.exact_limit, args.ga_limit, args.seed) for i in instances]
        results = []
        for f in futures:
            r = f.result()
            results.append(r)
            print("  ".join(f"{k}={r[k]}" for k in COLUMNS), flush=True)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(results)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
