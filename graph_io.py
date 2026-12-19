"""Loading the benchmark graphs (2-column edge lists in .xlsx or .txt) and building derived graphs."""
import re
import zipfile


class Graph:
    """Undirected simple graph on vertices 0..n-1."""

    def __init__(self, n, edges):
        self.n = n
        self.edges = sorted(edges)
        self.adj = [[] for _ in range(n)]
        for u, v in self.edges:
            if not (0 <= u < v < n):
                raise ValueError(f"bad edge {(u, v)} for n={n}")
            self.adj[u].append(v)
            self.adj[v].append(u)

    @property
    def m(self):
        return len(self.edges)

    def complement(self):
        present = set(self.edges)
        return Graph(self.n, [(u, v) for u in range(self.n) for v in range(u + 1, self.n) if (u, v) not in present])


def read_edge_list(path, n=None):
    """Read 1-based edges 'u v' from a .xlsx (first sheet) or whitespace-separated .txt file."""
    rows = _xlsx_rows(path) if path.endswith(".xlsx") else _txt_rows(path)
    edges = set()
    for row in rows:
        if len(row) < 2:
            raise ValueError(f"{path}: row without two vertex ids: {row}")
        u, v = int(float(row[0])) - 1, int(float(row[1])) - 1
        if u != v:
            edges.add((min(u, v), max(u, v)))
    max_id = max(v for _, v in edges) + 1
    return Graph(n if n is not None else max_id, edges)


def _txt_rows(path):
    with open(path) as f:
        return [line.split() for line in f if line.strip() and not line.startswith("#")]


def _xlsx_rows(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("xl/worksheets/sheet1.xml").decode()
    if 't="s"' in xml:
        raise ValueError(f"{path}: text cells are not supported, expected numeric vertex ids")
    return [re.findall(r"<v>([^<]*)</v>", row) for row in re.findall(r"<row[^>]*>(.*?)</row>", xml)]


def hamming_graph(bits, distance):
    """DIMACS hammingB-D: B-bit words, adjacent when their Hamming distance is at least D."""
    n = 1 << bits
    return Graph(n, [(u, v) for u in range(n) for v in range(u + 1, n) if (u ^ v).bit_count() >= distance])


def is_vertex_cover(graph, vertices):
    chosen = set(vertices)
    return all(u in chosen or v in chosen for u, v in graph.edges)


def is_independent_set(graph, vertices):
    chosen = set(vertices)
    return not any(u in chosen and v in chosen for u, v in graph.edges)


def is_clique(graph, vertices):
    vs = sorted(set(vertices))
    present = set(graph.edges)
    return all((vs[i], vs[j]) in present for i in range(len(vs)) for j in range(i + 1, len(vs)))
