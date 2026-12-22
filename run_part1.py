"""Part 1: run the Sakiev-Zhunusov algorithm on every benchmark of the slide table and write results/part1_results.csv.

For a clique benchmark the slide's "Optimal MVC" is n - omega(DIMACS graph), i.e. the MVC of the
DIMACS graph's complement, so the input graph G is always that complement. Files named
"clq-compliment" already hold it; the others hold the original DIMACS graph and are complemented
(this covers the red rows and also keller4, brock200_x and hamming).
"""
import argparse
import csv
import os
from concurrent.futures import ProcessPoolExecutor

from graph_io import hamming_graph, is_clique, is_independent_set, read_edge_list
from greedy_dp import greedy_cover, solve_mvc_dp

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Benchamarks")

# (name on the slide, source, complement first?, |V|, optimal MVC)
BENCHMARKS = [
    ("johnson8-2-4", "johnson8-2-4.clq-compliment.xlsx", False, 28, 24),
    ("graph50-6", "graph50-06.xlsx", False, 50, 38),
    ("graph50-10", "graph50-10.xlsx", False, 50, 35),
    ("hamming6-2", "hamming:6:2", True, 64, 32),
    ("hamming6-4", "hamming:6:4", True, 64, 60),
    ("johnson8-4-4", "johnson8-4-4.clq-compliment.xlsx", False, 70, 56),
    ("graph100-1", "graph100-01.xlsx", False, 100, 60),
    ("graph100-10", "graph100-10.xlsx", False, 100, 70),
    ("johnson16-2-4", "johnson16-2-4.clq-compliment.xlsx", False, 120, 112),
    ("C125.9", "C125.9.clq-compliment.xlsx", False, 125, 91),
    ("keller4", "keller4.xlsx", True, 171, 160),
    ("graph200-5", "graph200-05.xlsx", False, 200, 150),
    ("brock200_2", "broc 200-2.xlsx", True, 200, 188),
    ("brock200_4", "broc 200-4.xlsx", True, 200, 183),
    ("c-fat200-1", "c-fat200-1.clq-compliment.xlsx", False, 200, 188),
    ("c-fat200-2", "c-fat200-2.clq-compliment.xlsx", False, 200, 176),
    ("c-fat200-5", "c-fat200-5.clq-compliment.xlsx", False, 200, 142),
    ("gen200_p0.9_44", "gen200_p0.9_44.b.xlsx", True, 200, 156),
    ("sanr200_0.7", "sanr200_0.7.clq-compliment.xlsx", False, 200, 182),
    ("C250.9", "C250.9.clq-compliment.xlsx", False, 250, 206),
    ("hamming8-2", "hamming:8:2", True, 256, 128),
    ("hamming8-4", "hamming8-4.xlsx", True, 256, 240),
    ("p_hat300-1", "phat300-1.xlsx", True, 300, 292),
    ("p_hat300-2", "phat300-2.xlsx", True, 300, 275),
    ("MANN_a27", "MANN_a27.clq.b.xlsx", True, 378, 252),
    ("sanr400_0.5", "sanr400_0.5.clq-compliment.xlsx", False, 400, 387),
    ("sanr400_0.7", "sanr400_0.7.clq-compliment.xlsx", False, 400, 379),
    ("johnson32-2-4", "johnson32-2-4.clq-compliment.xlsx", False, 496, 480),
    ("graph500-1", "graph500-01.xlsx", False, 500, 350),
    ("graph500-2", "graph500-02.xlsx", False, 500, 400),
    ("graph500-5", "graph500-05.xlsx", False, 500, 290),
    ("c-fat500-1", "c-fat500-1.clq-compliment.xlsx", False, 500, 486),
]

COLUMNS = [
    "Benchmark", "|V|", "|E| (input G)", "Complemented", "Optimal MVC",
    "Greedy MVC (baseline)", "Greedy ratio",
    "MVC", "MIS", "MC", "Approx ratio (MVC/opt)", "Lower bound", "Proven optimal", "MC proven optimal",
    "Time MVC (s)", "Time to best (s)", "Time MC (s)",
]


def load_input_graph(source, complement, n):
    if source.startswith("hamming:"):
        _, bits, distance = source.split(":")
        graph = hamming_graph(int(bits), int(distance))
    else:
        graph = read_edge_list(os.path.join(DATA, source), n=n)
    if graph.n != n:
        raise ValueError(f"{source}: expected {n} vertices, found {graph.n}")
    return graph.complement() if complement else graph


def run_benchmark(row, time_limit):
    name, source, complement, n, optimum = row
    g = load_input_graph(source, complement, n)
    greedy = len(greedy_cover(g))

    mvc = solve_mvc_dp(g, time_limit)
    in_cover = set(mvc.cover)
    independent = [v for v in range(n) if v not in in_cover]
    assert is_independent_set(g, independent)

    g_bar = g.complement()
    mvc_bar = solve_mvc_dp(g_bar, time_limit)  # MC(G) = n - MVC(G')
    in_cover_bar = set(mvc_bar.cover)
    clique = [v for v in range(n) if v not in in_cover_bar]
    assert is_clique(g, clique)

    if len(mvc.cover) < optimum:
        print(f"WARNING {name}: found cover {len(mvc.cover)} < listed optimum {optimum}; check the input graph")
    return {
        "Benchmark": name, "|V|": n, "|E| (input G)": g.m, "Complemented": "yes" if complement else "no",
        "Optimal MVC": optimum, "Greedy MVC (baseline)": greedy, "Greedy ratio": f"{greedy / optimum:.4f}",
        "MVC": len(mvc.cover), "MIS": len(independent), "MC": len(clique),
        "Approx ratio (MVC/opt)": f"{len(mvc.cover) / optimum:.4f}",
        "Lower bound": mvc.lower_bound, "Proven optimal": "yes" if mvc.proven_optimal else "no",
        "MC proven optimal": "yes" if mvc_bar.proven_optimal else "no",
        "Time MVC (s)": f"{mvc.seconds:.3f}", "Time to best (s)": f"{mvc.seconds_to_best:.3f}",
        "Time MC (s)": f"{mvc_bar.seconds:.3f}",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--time-limit", type=float, default=60.0, help="seconds per solver run")
    parser.add_argument("--workers", type=int, default=1, help="parallel benchmarks (1 keeps timings fair)")
    parser.add_argument("--only", nargs="*", help="benchmark names to run (default: all)")
    parser.add_argument("--out", default="results/part1_results.csv")
    args = parser.parse_args()

    rows = [b for b in BENCHMARKS if not args.only or b[0] in args.only]
    with ProcessPoolExecutor(args.workers) as pool:
        futures = [pool.submit(run_benchmark, r, args.time_limit) for r in rows]
        results = []
        for f in futures:
            results.append(f.result())
            r = results[-1]
            print(f"{r['Benchmark']:16s} n={r['|V|']:4d} opt={r['Optimal MVC']:4d} "
                  f"greedy={r['Greedy MVC (baseline)']:4d} MVC={r['MVC']:4d} "
                  f"MIS={r['MIS']:4d} MC={r['MC']:4d} ratio={r['Approx ratio (MVC/opt)']} "
                  f"LB={r['Lower bound']:4d} proven={r['Proven optimal']:3s} t={r['Time MVC (s)']}s", flush=True)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(results)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
