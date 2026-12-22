// Builds Sakiev-Zhunusov_presentation.pptx from results/part1_results.csv and results/part2_results.csv.
// Run: node presentation/build_deck.js   (needs the pptxgenjs package)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.join(__dirname, "..");
const OUT = path.join(__dirname, "Sakiev-Zhunusov_presentation.pptx");

const INK = "1E2B2B", DARK = "0F3D3E", CARD = "E6EFED", AMBER = "F2A900", TEAL = "1F7A6E",
  RUST = "C4572C", GREY = "5E7472", EDGE = "AFC4C0", GREEN = "2F8A57", WHITE = "FFFFFF",
  RULE = "D5E0DE", ZEBRA = "F4F8F7", HIGHLIGHT = "FCEFC7";
const HEAD = "Cambria", BODY = "Calibri", CODE = "Courier New";

function readCsv(file) {
  const [header, ...lines] = fs.readFileSync(path.join(ROOT, file), "utf8").trim().split(/\r?\n/);
  const keys = header.split(",");
  return lines.map((line) => Object.fromEntries(line.split(",").map((v, i) => [keys[i], v])));
}

const mvc = readCsv("results/part1_results.csv");
const tsp = readCsv("results/part2_results.csv");

const isOptimal = (r) => +r.MVC === +r["Optimal MVC"];
const greedyOptimal = (r) => +r["Greedy MVC (baseline)"] === +r["Optimal MVC"];
const mean = (xs) => xs.reduce((a, b) => a + b, 0) / xs.length;
const P1 = {
  total: mvc.length,
  optimal: mvc.filter(isOptimal).length,
  greedyOptimal: mvc.filter(greedyOptimal).length,
  proven: mvc.filter((r) => r["Proven optimal"] === "yes").length,
  ratio: mean(mvc.map((r) => +r["Approx ratio (MVC/opt)"])).toFixed(4),
  greedyRatio: mean(mvc.map((r) => r["Greedy MVC (baseline)"] / r["Optimal MVC"])).toFixed(4),
};
const bbSolved = tsp.filter((r) => r["Branch and Bound Distance"] !== "timed out");
const P2 = {
  total: tsp.length,
  bbSolved,
  bruteSolved: tsp.filter((r) => r["Brute Force Distance"] !== "timed out").length,
  gaBeatsNN: tsp.filter((r) => +r["GA Distance"] < +r["Nearest Neighbor Distance"]).length,
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Asylbek Zhunusov, Emir Sakiev";
pres.title = "The Sakiev-Zhunusov algorithm: making greedy exact for Minimum Vertex Cover";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

pres.defineSlideMaster({ title: "DARK", background: { color: DARK } });
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontFace: HEAD, fontSize: 36, bold: true, color: DARK, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "Sakiev-Zhunusov algorithm · Minimum Vertex Cover and TSP", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontFace: BODY, fontSize: 10, color: GREY, margin: 0 } } },
  ],
  slideNumber: { x: 12.1, y: 7.0, w: 0.6, h: 0.3, fontFace: BODY, fontSize: 10, color: GREY, align: "right" },
});

function text(slide, content, o) {
  slide.addText(content, { isTextBox: true, margin: 0, fontFace: BODY, color: INK, valign: "top", ...o });
}

function card(slide, x, y, w, h, color = CARD) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color }, line: { color, width: 0 } });
}

function line(slide, [x1, y1], [x2, y2], { color = TEAL, width = 1.75, arrow = false } = {}) {
  slide.addShape(pres.shapes.LINE, {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1,
    line: { color, width, ...(arrow ? { endArrowType: "triangle" } : {}) },
  });
}

// Graph drawing: nodes maps name -> [cx, cy]; chosen nodes are amber (in the cover).
function graph(slide, nodes, edges, chosen, d, fontSize = 12) {
  for (const [a, b] of edges) line(slide, nodes[a], nodes[b], { color: EDGE, width: 2.5 });
  for (const [name, [cx, cy]] of Object.entries(nodes)) {
    const on = chosen.includes(name);
    slide.addShape(pres.shapes.OVAL, { x: cx - d / 2, y: cy - d / 2, w: d, h: d, fill: { color: on ? AMBER : WHITE }, line: { color: on ? AMBER : TEAL, width: 2 } });
    text(slide, name, { x: cx - d / 2, y: cy - d / 2, w: d, h: d, align: "center", valign: "middle", fontSize, bold: true });
  }
}

function bullets(items, fontSize, color = INK) {
  return items.map((t, i) => ({ text: t, options: { bullet: { indent: 14 }, fontSize, color, paraSpaceAfter: 4, breakLine: i < items.length - 1 } }));
}

function heading(t, fontSize, color = DARK, last = false) {
  return { text: t, options: { bold: true, fontSize, color, breakLine: !last, paraSpaceAfter: 4 } };
}

function contentSlide(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}

function stat(slide, x, y, w, value, label, size, labelSize, labelColor = GREY) {
  text(slide, value, { x, y, w, h: size / 60, fontFace: HEAD, fontSize: size, bold: true, color: TEAL, valign: "middle" });
  text(slide, label, { x, y: y + size / 60 + 0.05, w, h: 0.9, fontSize: labelSize, color: labelColor });
}

function table(slide, header, rows, o) {
  const head = header.map((h) => ({ text: h, options: { bold: true, color: WHITE, fill: { color: DARK }, align: "center" } }));
  const body = rows.map(({ cells, highlight }, i) =>
    cells.map((c, j) => ({ text: c, options: { fill: { color: highlight ? HIGHLIGHT : i % 2 ? ZEBRA : WHITE }, align: j === 0 ? "left" : "center" } })));
  slide.addTable([head, ...body], {
    fontFace: BODY, color: INK, valign: "middle", margin: [0.02, 0.05, 0.02, 0.05],
    border: { type: "solid", pt: 0.5, color: RULE }, ...o,
  });
}

// 1. Title
{
  pres.addSection({ title: "Overview" });
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Overview" });
  const n = { a: [10.0, 1.5], b: [11.3, 1.1], c: [12.5, 1.6], d: [10.4, 2.8], e: [11.8, 2.7], f: [12.4, 3.8] };
  for (const [p, q] of [["a", "b"], ["b", "c"], ["a", "d"], ["b", "e"], ["d", "e"], ["c", "e"], ["e", "f"]]) line(s, n[p], n[q], { color: GREY, width: 2.5 });
  for (const [k, [cx, cy]] of Object.entries(n)) {
    const on = "bde".includes(k);
    s.addShape(pres.shapes.OVAL, { x: cx - 0.21, y: cy - 0.21, w: 0.42, h: 0.42, fill: { color: on ? AMBER : DARK }, line: { color: on ? AMBER : CARD, width: 2 } });
  }
  text(s, "The Sakiev-Zhunusov algorithm: making greedy exact for Minimum Vertex Cover", { x: 0.8, y: 1.3, w: 8.4, h: 2.6, fontFace: HEAD, fontSize: 40, bold: true, color: WHITE, valign: "bottom" });
  text(s, [
    { text: "Our own algorithm for MVC, MIS and MC on DIMACS benchmarks, plus four classic TSP algorithms", options: { breakLine: true, paraSpaceAfter: 6 } },
    { text: "Asylbek Zhunusov, Emir Sakiev · December 2026" },
  ], { x: 0.8, y: 4.1, w: 8.4, h: 1.5, fontSize: 20, color: CARD });
  s.addNotes("Two parts: Part 1 is our own algorithm for Minimum Vertex Cover, the Sakiev-Zhunusov algorithm; MIS and Maximum Clique follow by reduction. Part 2 compares four TSP algorithms. The small graph shows a vertex cover: the amber vertices touch every edge.");
}

// 2. Problem and reductions
{
  pres.addSection({ title: "Part 1 · Sakiev-Zhunusov" });
  const s = contentSlide("Vertex Cover: one algorithm, three problems", "Part 1 · Sakiev-Zhunusov");
  const n = { 1: [2.55, 1.75], 2: [3.6, 2.5], 3: [3.2, 3.65], 4: [1.9, 3.65], 5: [1.5, 2.5] };
  graph(s, n, [["1", "2"], ["2", "3"], ["3", "4"], ["4", "5"], ["5", "1"]], ["1", "3", "4"], 0.5, 13);
  text(s, "Amber vertices {1, 3, 4} touch all 5 edges: a cover of size 3, and no cover of size 2 exists", { x: 0.7, y: 4.05, w: 3.8, h: 0.6, fontSize: 12, color: GREY });
  card(s, 4.9, 1.45, 7.8, 3.05);
  text(s, [
    heading("The task", 18),
    { text: "Choose vertices so that every edge touches at least one chosen vertex, using as few vertices as possible.", options: { fontSize: 14, breakLine: true, paraSpaceAfter: 10 } },
    heading("Why it is hard", 18),
    ...bullets([
      "Checking a proposed cover is easy: look at every edge once.",
      "Finding the smallest one is NP-hard; the yes/no version is NP-complete (Karp, 1972).",
      "A 500-vertex graph has 2^500 subsets, so trying them all is impossible.",
    ], 14),
  ], { x: 5.2, y: 1.65, w: 7.2, h: 2.7 });
  const three = [
    ["Minimum Vertex Cover", "MVC(G)", "Our algorithm finds a cover C"],
    ["Maximum Independent Set", "MIS(G) = n − MVC(G)", "The vertices outside C have no edge between them"],
    ["Maximum Clique", "MC(G) = n − MVC(G′)", "A clique in G is an independent set in the complement G′"],
  ];
  three.forEach(([label, formula, desc], i) => {
    const x = 0.6 + i * 4.15;
    card(s, x, 4.8, 3.85, 1.45);
    text(s, label, { x: x + 0.25, y: 4.92, w: 3.4, h: 0.3, fontSize: 14, bold: true, color: TEAL });
    text(s, formula, { x: x + 0.25, y: 5.22, w: 3.4, h: 0.42, fontFace: HEAD, fontSize: 20, bold: true, color: DARK, valign: "middle" });
    text(s, desc, { x: x + 0.25, y: 5.68, w: 3.4, h: 0.5, fontSize: 12 });
  });
  text(s, "For DIMACS clique benchmarks the table’s “Optimal MVC” is n − ω, the MVC of the complement of the DIMACS graph. So files stored as the original clique graph are complemented first; files named “clq-compliment” are used as given.", { x: 0.6, y: 6.35, w: 12.1, h: 0.55, fontSize: 12, color: GREY });
  s.addNotes("We chose Minimum Vertex Cover among the four NP-hard problems, because the benchmark table's reference column is the optimal MVC. A vertex cover is a set of vertices that touches every edge: picture guards on junctions, each watching every road leaving it. Checking a cover is fast; finding the smallest is NP-hard. One run of our algorithm fills the MVC and MIS columns; one more run on the complement fills MC. For clique benchmarks the optimal MVC in the table is n minus the clique number, which is why the input graph is the complement of the DIMACS graph.");
}

// 3. Greedy trap and the recurrence
{
  const s = contentSlide("Greedy can fail, so each choice gets one alternative", "Part 1 · Sakiev-Zhunusov");
  card(s, 0.6, 1.4, 12.1, 0.85, DARK);
  text(s, "MVC(R) = min( 1 + MVC(R − v),   |N(v)| + MVC(R − N[v]) )", { x: 0.9, y: 1.4, w: 11.5, h: 0.85, fontFace: HEAD, fontSize: 26, bold: true, color: WHITE, align: "center", valign: "middle" });
  text(s, "Greedy takes the busiest vertex", { x: 0.6, y: 2.5, w: 5.8, h: 0.35, fontSize: 16, bold: true, color: DARK });
  text(s, "Sakiev-Zhunusov also tries the one alternative", { x: 6.9, y: 2.5, w: 5.8, h: 0.35, fontSize: 16, bold: true, color: DARK });
  const trap = (ox) => {
    const k = 0.5, at = (x, y) => [ox + x * k, 3.2 + y * k];
    return { "A′": at(0, 0), A: at(1.2, 0), X: at(2.4, 1.1), B: at(3.6, 0), "B′": at(4.8, 0), "C′": at(0, 2.2), C: at(1.2, 2.2), D: at(3.6, 2.2), "D′": at(4.8, 2.2) };
  };
  const trapEdges = [["A", "X"], ["B", "X"], ["C", "X"], ["D", "X"], ["A′", "A"], ["B′", "B"], ["C′", "C"], ["D′", "D"]];
  graph(s, trap(0.85), trapEdges, ["A", "B", "C", "D", "X"], 0.4, 11);
  graph(s, trap(3.85), trapEdges, ["A", "B", "C", "D"], 0.4, 11);
  text(s, [heading("Plain greedy: 5 vertices", 14, RUST), { text: "X has the most edges (4), so greedy takes it first. The four outer edges still need one vertex each.", options: { fontSize: 12 } }], { x: 0.6, y: 4.65, w: 2.85, h: 1.5 });
  text(s, [heading("Optimal: 4 vertices", 14, GREEN), { text: "{A, B, C, D} covers the edges to X and the outer edges at the same time.", options: { fontSize: 12 } }], { x: 3.6, y: 4.65, w: 2.85, h: 1.5 });
  const star = (cx) => ({ v: [cx, 3.75], a: [cx - 0.55, 3.25], b: [cx + 0.55, 3.25], c: [cx - 0.55, 4.25], d: [cx + 0.55, 4.25] });
  const starEdges = [["v", "a"], ["v", "b"], ["v", "c"], ["v", "d"]];
  graph(s, star(8.25), starEdges, ["v"], 0.4, 11);
  graph(s, star(11.3), starEdges, ["a", "b", "c", "d"], 0.4, 11);
  const option = (x, title, desc, budget) => text(s, [heading(title, 14), { text: desc, options: { fontSize: 12, breakLine: true, paraSpaceAfter: 4 } }, { text: budget, options: { fontSize: 12, bold: true, color: TEAL } }], { x, y: 4.65, w: 2.75, h: 1.55 });
  option(6.9, "Option A: the greedy choice", "v goes into the cover. Solve the rest without v, with a budget of one less.", "Budget: k − 1");
  option(9.95, "Option B: the correction", "v stays out, so every neighbour of v must go in, or an edge at v stays uncovered.", "Budget: k − deg(v)");
  text(s, "R = remaining vertices, N(v) = neighbours of v, N[v] = v and its neighbours", { x: 0.6, y: 6.4, w: 12.1, h: 0.35, fontSize: 12, color: GREY });
  s.addNotes("Greedy alone is not enough. X looks like the best choice because it has the most edges, but taking it forces four more vertices; greedy never reconsiders a decision. The fix: for any vertex v there are only two possibilities. Either v is in the cover, or it is not, and then all its neighbours are. Greedy always takes option A. The Sakiev-Zhunusov algorithm also checks option B and keeps the smaller answer, which is what makes it exact. In the trap graph, option B for X gives A, B, C, D.");
}

// 4. Six steps and HAS_COVER
{
  const s = contentSlide("Sakiev-Zhunusov: six steps and the DP question inside", "Part 1 · Sakiev-Zhunusov");
  const steps = [
    ["Greedy start", "Take the vertex with the most edges until none are left. This first answer is best."],
    ["Reduce", "Drop isolated vertices. Take a vertex that dominates a neighbour (incl. the leaf rule)."],
    ["Lower bound", "Split into cliques: a cover needs n − (number of cliques) vertices at least."],
    ["DP question", "Is there a cover one vertex smaller than best? Answered by the recurrence."],
    ["Repeat or stop", "Yes: new best, ask again. No: best is proven optimal. Time limit: best found."],
    ["Derive", "MIS from the cover, MC from a run on the complement. Verify every set."],
  ];
  line(s, [0.875, 1.7], [0.6 + 5 * 2.04 + 0.275, 1.7], { color: EDGE, width: 2 });
  steps.forEach(([name, desc], i) => {
    const x = 0.6 + i * 2.04;
    s.addShape(pres.shapes.OVAL, { x, y: 1.425, w: 0.55, h: 0.55, fill: { color: AMBER }, line: { color: AMBER, width: 0 } });
    text(s, String(i + 1), { x, y: 1.425, w: 0.55, h: 0.55, fontSize: 16, bold: true, align: "center", valign: "middle" });
    text(s, name, { x, y: 2.1, w: 1.9, h: 0.35, fontSize: 15, bold: true, color: DARK });
    text(s, desc, { x, y: 2.48, w: 1.9, h: 1.1, fontSize: 12 });
  });
  text(s, "Inside step 4: HAS_COVER(R, k) asks “is there a cover of R with at most k vertices?”", { x: 0.6, y: 3.72, w: 12.1, h: 0.35, fontSize: 16, bold: true, color: DARK });
  const inside = [
    ["Reduce", "Isolated vertices out; for a degree-1 vertex take its neighbour (k − 1)."],
    ["Memo", "Subgraph already proven to need more than k? Answer NONE at once. This is the DP table."],
    ["Pieces", "If the graph fell apart, solve each piece on its own and add the sizes."],
    ["Bound", "Clique lower bound above k? No cover can fit, so cut the branch."],
    ["Branch", "v = most edges. Try A (v in, k − 1); if that fails, B (neighbours in, k − deg v)."],
  ];
  inside.forEach(([name, desc], i) => {
    const x = 0.6 + i * 2.48;
    card(s, x, 4.15, 2.18, 1.75);
    s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 4.28, w: 0.38, h: 0.38, fill: { color: AMBER }, line: { color: AMBER, width: 0 } });
    text(s, String(i + 1), { x: x + 0.15, y: 4.28, w: 0.38, h: 0.38, fontSize: 12, bold: true, align: "center", valign: "middle" });
    text(s, name, { x: x + 0.65, y: 4.28, w: 1.45, h: 0.38, fontSize: 14, bold: true, color: DARK, valign: "middle" });
    text(s, desc, { x: x + 0.15, y: 4.78, w: 1.9, h: 1.05, fontSize: 12 });
    if (i < inside.length - 1) line(s, [x + 2.21, 5.02], [x + 2.45, 5.02], { arrow: true });
  });
  card(s, 0.6, 6.05, 12.1, 0.78);
  text(s, [
    { text: "Always a valid cover: ", options: { bold: true, color: DARK } },
    { text: "when step 5 says “no” it is proven optimal; the time limit makes the algorithm anytime. " },
    { text: "Exact when it finishes: ", options: { bold: true, color: DARK } },
    { text: "the two branches cover every case, the reductions never lose the optimum, the clique bound never overestimates, and the memo stores only proven failures." },
  ], { x: 0.85, y: 6.05, w: 11.6, h: 0.78, fontSize: 12, valign: "middle" });
  s.addNotes("Step 1 is plain greedy. Steps 2 and 3 are cheap preparation: safe reductions and a lower bound. Step 4 is the heart: can we do one better? Step 5 repeats until the answer is no, which proves optimality, or until the time limit. Step 6 fills the MIS and MC columns. Inside step 4, each call first shrinks the graph, then checks the memo table, splits into pieces, applies the bound, and only then branches: greedy choice first, then the alternative. If both fail, the subgraph goes into the memo so it is never searched again.");
}

// 5. Pseudocode
{
  const s = contentSlide("Pseudocode: main loop and HAS_COVER", "Part 1 · Sakiev-Zhunusov");
  const code = (lines) => lines.flatMap((ln, i) => {
    const brk = i < lines.length - 1;
    const at = ln.indexOf("#");
    if (at < 0) return [{ text: ln || " ", options: { breakLine: brk } }];
    return [{ text: ln.slice(0, at) }, { text: ln.slice(at), options: { italic: true, color: TEAL, breakLine: brk } }];
  });
  const main = [
    "GREEDY-DP(G, time_limit):",
    "    best ← GREEDY(G)",
    "    (F, K) ← REDUCE(G)      # F forced in, K the rest",
    "    if |F| + LOWER_BOUND(K) = |best|:",
    "        return best, \"optimal\"",
    "    loop:                   # can we do one better?",
    "        C ← HAS_COVER(K, |best| − |F| − 1)",
    "        if time is up: return best, \"best found\"",
    "        if C = NONE:   return best, \"optimal\"",
    "        best ← F ∪ C",
    "",
    "GREEDY(G):",
    "    C ← ∅",
    "    while G has an edge:",
    "        v ← vertex with the most edges",
    "        C ← C ∪ {v};  delete v",
    "    return C",
    "",
    "LOWER_BOUND(R):",
    "    put each vertex in the first clique of its",
    "      neighbours, else open a new clique",
    "    return |R| − (number of cliques)",
  ];
  const hasCover = [
    "HAS_COVER(R, k):    # cover of G[R], ≤ k vertices, or NONE",
    "    if k < 0: return NONE",
    "    T ← ∅",
    "    repeat until nothing changes:   # safe reductions",
    "        isolated v: delete v",
    "        v with one neighbour u:",
    "            T ← T ∪ {u}; delete u, v; k ← k − 1",
    "    if k < 0: return NONE",
    "    if R has no edges: return T",
    "    if MEMO[R] ≥ k: return NONE     # proven impossible",
    "    if R splits into pieces:",
    "        result ← smallest cover of each piece,",
    "                 NONE if total > k",
    "    else if LOWER_BOUND(R) > k: result ← NONE",
    "    else:",
    "        v ← vertex of R with the most edges",
    "        result ← HAS_COVER(R − v, k − 1) ∪ {v}  # greedy",
    "        if result = NONE:                   # alternative",
    "            result ← HAS_COVER(R − N[v], k − |N(v)|) ∪ N(v)",
    "    if result = NONE: MEMO[R] ← k; return NONE",
    "    return result ∪ T",
  ];
  card(s, 0.6, 1.4, 5.55, 5.45);
  card(s, 6.35, 1.4, 6.35, 5.45);
  text(s, "Main loop", { x: 0.85, y: 1.55, w: 5, h: 0.35, fontSize: 14, bold: true, color: DARK });
  text(s, "HAS_COVER: the DP question", { x: 6.6, y: 1.55, w: 5.8, h: 0.35, fontSize: 14, bold: true, color: DARK });
  text(s, code(main), { x: 0.85, y: 1.98, w: 5.2, h: 4.75, fontFace: CODE, fontSize: 11 });
  text(s, code(hasCover), { x: 6.6, y: 1.98, w: 6.0, h: 4.75, fontFace: CODE, fontSize: 11 });
  s.addNotes("The main loop starts from the greedy answer and keeps asking HAS_COVER for one vertex fewer. NONE means nothing smaller exists, so the current best is optimal. HAS_COVER is the recurrence evaluated depth-first. The memo line is the dynamic-programming part: a subgraph proven to need more than k vertices is never searched again with budget k or less.");
}

// 6. Flowchart
{
  const s = contentSlide("Flowchart: overall process", "Part 1 · Sakiev-Zhunusov");
  const box = (x, y, w, h, t, fill = CARD, color = INK, bold = false) => {
    card(s, x, y, w, h, fill);
    text(s, t, { x: x + 0.1, y, w: w - 0.2, h, fontSize: 13, color, bold, align: "center", valign: "middle" });
  };
  const diamond = (x, y, w, h, t) => {
    s.addShape(pres.shapes.DIAMOND, { x, y, w, h, fill: { color: WHITE }, line: { color: TEAL, width: 1.5 } });
    text(s, t, { x: x + w * 0.15, y, w: w * 0.7, h, fontSize: 13, bold: true, align: "center", valign: "middle" });
  };
  const label = (x, y, t) => text(s, t, { x, y, w: 1.1, h: 0.3, fontSize: 12, italic: true, color: GREY });
  box(0.5, 1.55, 1.9, 0.9, "Benchmark graph", DARK, WHITE, true);
  diamond(2.85, 1.45, 2.1, 1.1, "Stored as clique graph?");
  box(2.95, 2.95, 1.9, 0.6, "Take complement");
  box(5.45, 1.55, 2.5, 0.9, "GREEDY: max-degree vertex until no edges → best");
  box(8.45, 1.55, 2.4, 0.9, "REDUCE + LOWER BOUND (clique partition)");
  box(8.45, 3.9, 2.4, 1.0, "DP question: a cover one vertex smaller than best?");
  diamond(11.2, 3.85, 1.75, 1.1, "Answer?");
  box(11.05, 2.75, 2.05, 0.6, "best ← new cover");
  box(11.1, 5.45, 1.95, 0.65, "Proven optimal", GREEN, WHITE, true);
  box(8.55, 5.45, 2.2, 0.65, "Best found so far");
  box(4.6, 5.35, 3.4, 0.85, "MVC = size of best\nMIS = n − MVC,  MC = n − MVC(G′)");
  box(1.0, 5.4, 2.9, 0.75, "Verify sets, record times", DARK, WHITE, true);
  label(4.98, 1.65, "no");
  label(4.0, 2.55, "yes");
  label(12.15, 3.4, "found");
  label(12.15, 4.98, "none");
  label(9.75, 4.98, "time limit");
  const arrows = [
    [[2.4, 2.0], [2.85, 2.0]], [[4.95, 2.0], [5.45, 2.0]], [[3.9, 2.55], [3.9, 2.95]], [[6.7, 3.25], [6.7, 2.45]],
    [[7.95, 2.0], [8.45, 2.0]], [[9.65, 2.45], [9.65, 3.9]], [[10.85, 4.4], [11.2, 4.4]], [[12.075, 3.85], [12.075, 3.35]],
    [[10.25, 3.05], [10.25, 3.9]], [[12.075, 4.95], [12.075, 5.45]], [[9.65, 4.9], [9.65, 5.45]], [[8.55, 5.775], [8.0, 5.775]],
    [[7.3, 6.5], [7.3, 6.2]], [[4.6, 5.775], [3.9, 5.775]],
  ];
  const segments = [[[4.85, 3.25], [6.7, 3.25]], [[11.05, 3.05], [10.25, 3.05]], [[12.075, 6.1], [12.075, 6.5]], [[12.075, 6.5], [7.3, 6.5]]];
  for (const [a, b] of segments) line(s, a, b);
  for (const [a, b] of arrows) line(s, a, b, { arrow: true });
  s.addNotes("Read from the top left. The graph is complemented if needed, greedy gives the first answer, reductions and the bound prepare the search, and the DP question loops while it keeps finding smaller covers. It ends either proven optimal or with the best cover found in the time limit; then MIS and MC are derived and every set is verified.");
}

// 7. Worked example, correctness, complexity
{
  const s = contentSlide("Worked example, correctness and complexity", "Part 1 · Sakiev-Zhunusov");
  const n = { 1: [2.1, 1.8], 2: [3.15, 2.55], 3: [2.75, 3.75], 4: [1.45, 3.75], 5: [1.05, 2.55] };
  graph(s, n, [["1", "2"], ["2", "3"], ["3", "4"], ["4", "5"], ["5", "1"]], [], 0.45, 12);
  text(s, [{ text: "Greedy gives 3 vertices. ", options: { bold: true } }, { text: "Cliques {1,2}, {3,4}, {5} give a lower bound of 5 − 3 = 2, so we ask: is there a cover of size 2?" }], { x: 0.6, y: 4.25, w: 3.1, h: 1.6, fontSize: 13 });
  const box = (x, y, w, t, fill = CARD, color = INK, bold = false) => {
    card(s, x, y, w, 0.6, fill);
    text(s, t, { x: x + 0.08, y, w: w - 0.16, h: 0.6, fontSize: 12, color, bold, align: "center", valign: "middle" });
  };
  box(4.25, 1.45, 3.2, "Cover of size ≤ 2?  Branch on vertex 1", DARK, WHITE, true);
  box(3.95, 2.45, 1.75, "A: take 1\n(budget 1)");
  box(5.95, 2.45, 1.75, "B: 1 out, take 2 and 5\n(budget 0)");
  box(3.95, 3.45, 1.75, "Leaf 2: take 3\n(budget 0)");
  box(5.95, 3.45, 1.75, "Leaf 3: take 4\n(budget −1) ✗");
  box(3.95, 4.45, 1.75, "Leaf 4: take 5\n(budget −1) ✗");
  box(3.95, 5.45, 3.75, "Both fail → memo; NONE → 3 is proven optimal", GREEN, WHITE, true);
  for (const [a, b] of [[[5.6, 2.05], [4.825, 2.45]], [[6.1, 2.05], [6.825, 2.45]], [[4.825, 3.05], [4.825, 3.45]], [[6.825, 3.05], [6.825, 3.45]], [[4.825, 4.05], [4.825, 4.45]], [[4.825, 5.05], [5.3, 5.45]], [[6.825, 4.05], [6.4, 5.45]]]) line(s, a, b, { arrow: true });
  card(s, 8.05, 1.45, 4.65, 2.15);
  text(s, [heading("Correctness", 16), ...bullets([
    "Options A and B cover every case for v.",
    "Reductions never lose the optimum.",
    "The clique bound never overestimates.",
    "The memo stores only proven failures.",
    "Every output set is checked against the graph.",
  ], 12)], { x: 8.3, y: 1.58, w: 4.2, h: 1.95 });
  card(s, 8.05, 3.75, 4.65, 2.3);
  text(s, [heading("Complexity", 16), ...bullets([
    "Greedy start: O(n²) bitset operations.",
    "Search: T(k) ≤ T(k − 1) + T(k − 2), so O(1.62^k · poly(n)) in the worst case (k = cover size).",
    "Exponential worst case is unavoidable for an exact method on an NP-hard problem.",
    "The time limit makes it anytime: always valid, optimal when it finishes.",
  ], 12)], { x: 8.3, y: 3.88, w: 4.2, h: 2.1 });
  card(s, 0.6, 6.25, 12.1, 0.58, DARK);
  text(s, [{ text: "Verified: ", options: { bold: true, color: AMBER } }, { text: "matches the brute-force optimum on 150 random small graphs, and every benchmark cover, independent set and clique is checked edge by edge.", options: { color: WHITE } }], { x: 0.85, y: 6.25, w: 11.6, h: 0.58, fontSize: 13, valign: "middle" });
  s.addNotes("No reduction applies to a 5-cycle, so the DP has to branch. The leaf rule: if a vertex has only one neighbour, take the neighbour. Option A takes vertex 1, and the leaf rule then forces vertices 3 and 5, which exceeds the budget. Option B takes both neighbours of 1, and the leaf rule then forces vertex 4, again over budget. Both fail, so no cover of size 2 exists and greedy's 3 is proven optimal. On the right: after the reductions every vertex has at least two neighbours, so each branch removes at least one or two cover vertices; that gives the 1.62 to the k bound. Since the problem is NP-hard we cannot avoid an exponential worst case, so we add a time limit and return the best cover found.");
}

// 8. Results summary
{
  const s = contentSlide(`Results: optimal on ${P1.optimal} of ${P1.total} benchmarks`, "Part 1 · Sakiev-Zhunusov");
  stat(s, 0.6, 1.5, 3.9, `${P1.optimal}/${P1.total}`, `benchmarks solved optimally (greedy alone: ${P1.greedyOptimal}/${P1.total})`, 54, 14);
  stat(s, 0.6, 3.25, 3.9, String(P1.proven), "of them proven optimal by the algorithm itself", 54, 14);
  stat(s, 0.6, 5.0, 3.9, P1.ratio, `mean approximation ratio (greedy alone: ${P1.greedyRatio})`, 54, 14);
  const gap = mvc.filter((r) => !greedyOptimal(r))
    .map((r) => ({ name: r.Benchmark, greedy: r["Greedy MVC (baseline)"] - r["Optimal MVC"], dp: r.MVC - r["Optimal MVC"] }))
    .sort((a, b) => a.greedy - b.greedy);
  s.addChart(pres.charts.BAR, [
    { name: "Sakiev-Zhunusov", labels: gap.map((g) => g.name), values: gap.map((g) => g.dp) },
    { name: "Plain greedy", labels: gap.map((g) => g.name), values: gap.map((g) => g.greedy) },
  ], {
    x: 4.8, y: 1.4, w: 7.9, h: 5.4, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 40,
    chartColors: [TEAL, RUST], showLegend: true, legendPos: "t", legendFontSize: 11, legendFontFace: BODY, legendColor: INK,
    showTitle: true, title: "Vertices above the optimum, where greedy is not optimal", titleFontSize: 14, titleFontFace: BODY, titleColor: DARK,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 10, dataLabelFontFace: BODY, dataLabelColor: INK,
    catAxisLabelColor: GREY, valAxisLabelColor: GREY, catAxisLabelFontSize: 10, valAxisLabelFontSize: 10,
    catAxisLabelFontFace: BODY, valAxisLabelFontFace: BODY, valGridLine: { color: RULE, size: 0.5 }, catGridLine: { style: "none" },
    valAxisMinVal: 0, valAxisMajorUnit: 2,
  });
  s.addNotes(`With a 60 second limit per graph, the Sakiev-Zhunusov algorithm reaches the known optimum on ${P1.optimal} of ${P1.total} benchmarks and proves optimality itself on ${P1.proven}. The chart shows the rows where plain greedy is not optimal: the DP correction removes almost all of the gap. The three misses are the densest clique instances, where the exact search runs out of time.`);
}

// 9. Full MVC table
{
  const s = contentSlide(`All ${P1.total} benchmarks: MVC, MIS and MC`, "Part 1 · Sakiev-Zhunusov");
  const header = ["Benchmark", "|V|", "Optimal MVC", "Greedy", "Sakiev-Zhunusov", "MIS", "MC", "Ratio", "Proven", "Time (s)"];
  const rows = mvc.map((r) => ({
    highlight: !isOptimal(r),
    cells: [r.Benchmark, r["|V|"], r["Optimal MVC"], r["Greedy MVC (baseline)"], r.MVC, r.MIS,
      r.MC + (r["MC proven optimal"] === "yes" ? "" : "*"), r["Approx ratio (MVC/opt)"], r["Proven optimal"], (+r["Time MVC (s)"]).toFixed(2)],
  }));
  const half = Math.ceil(rows.length / 2);
  const colW = [1.13, 0.4, 0.62, 0.56, 0.78, 0.42, 0.45, 0.55, 0.56, 0.48];
  const rowH = [0.42, ...Array(half).fill(0.28)];
  table(s, header, rows.slice(0, half), { x: 0.6, y: 1.35, w: 5.95, colW, rowH, fontSize: 10 });
  table(s, header, rows.slice(half), { x: 6.75, y: 1.35, w: 5.95, colW, rowH, fontSize: 10 });
  text(s, "Highlighted: below the optimum within 60 s.   * MC: best clique found within 60 s, not proven.   Time: one run of the Sakiev-Zhunusov algorithm for MVC on one 4.4 GHz core.   hamming6-2, 6-4 and 8-2 were generated from the DIMACS definition; the generator reproduces hamming8-4 exactly.", { x: 0.6, y: 6.32, w: 12.1, h: 0.55, fontSize: 11, color: GREY });
  s.addNotes("The full benchmark table, for reference; point at the highlighted rows rather than reading it. Greedy is the plain greedy alone; Sakiev-Zhunusov is our full algorithm. MIS is n minus MVC; MC comes from a second run on the complement. Times of 60 seconds mean the run hit the time limit and returned its best cover; the three highlighted rows are within one to three vertices of the optimum.");
}

// 10. TSP algorithms and findings
{
  pres.addSection({ title: "Part 2 · TSP" });
  const s = contentSlide("Part 2 · TSP: four algorithms and what they show", "Part 2 · TSP");
  const algos = [
    ["H", "Nearest neighbour", "Heuristic · fast, no guarantee", "Start at city 1 and always go to the nearest unvisited city. O(n²)."],
    ["H", "Genetic algorithm", "Heuristic · fast, no guarantee", "Population 150, tournament selection, order crossover, inversion mutation, 2 elites; 3000 generations or 60 s."],
    ["E", "Brute force", "Exact · optimal when it finishes", "Every tour with city 1 fixed, each direction once: (n − 1)!/2 tours. Time limit 120 s."],
    ["E", "Branch & bound", "Exact · optimal when it finishes", "Held–Karp 1-tree bound with subgradient optimisation, three-way edge branching, 2-opt start tour. 120\u00A0s."],
  ];
  algos.forEach(([badge, name, kind, desc], i) => {
    const x = 0.6 + i * 3.08;
    card(s, x, 1.4, 2.9, 2.6);
    const heuristic = badge === "H";
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: 1.58, w: 0.45, h: 0.45, fill: { color: heuristic ? AMBER : TEAL }, line: { color: heuristic ? AMBER : TEAL, width: 0 } });
    text(s, badge, { x: x + 0.2, y: 1.58, w: 0.45, h: 0.45, fontSize: 14, bold: true, color: heuristic ? INK : WHITE, align: "center", valign: "middle" });
    text(s, name, { x: x + 0.8, y: 1.58, w: 2.0, h: 0.45, fontSize: 16, bold: true, color: DARK, valign: "middle" });
    text(s, kind, { x: x + 0.2, y: 2.12, w: 2.55, h: 0.3, fontSize: 12, italic: true, color: GREY });
    text(s, desc, { x: x + 0.2, y: 2.5, w: 2.55, h: 1.4, fontSize: 12 });
  });
  const proofs = P2.bbSolved.map((r) => `${r.Name} in ${(+r["Time B&B (s)"]).toFixed(1)} s`).join(", ");
  stat(s, 0.6, 4.3, 1.85, String(P2.bbSolved.length), `optimal tours proven by branch & bound (${proofs})`, 40, 12, INK);
  stat(s, 2.65, 4.3, 1.85, String(P2.bruteSolved), "instances finished by brute force: 48 cities already means 47!/2 ≈ 1.3·10⁵⁹ tours", 40, 12, INK);
  stat(s, 4.7, 4.3, 1.85, `${P2.gaBeatsNN}/${P2.total}`, "files where the GA beats nearest neighbour (ties on the rest)", 40, 12, INK);
  card(s, 6.85, 4.2, 5.85, 2.65);
  text(s, [heading("Data notes", 14), ...bullets([
    "All TSP files except att48 hold only the first 100 cities, so the slide's optimal distances do not apply to them.",
    "att48 uses plain Euclidean distance (optimum 33523.67); the slide's 10628 uses TSPLIB's ATT distance.",
    "Several files are scaled so small that 2-decimal rounding makes many distances 0.00 (pcb3038: maximum 0.13, 30% zeros).",
  ], 12)], { x: 7.1, y: 4.33, w: 5.4, h: 2.45 });
  s.addNotes(`Part 2 compares four TSP algorithms on ${P2.total} instances: two heuristics, nearest neighbour and a genetic algorithm, and two exact methods, brute force and branch and bound, each with a time limit. Brute force times out everywhere: 48 cities already means about 10 to the 59 tours. Branch and bound, with the Held-Karp 1-tree lower bound, proves the optimal tour for ${proofs}. The GA beats nearest neighbour on ${P2.gaBeatsNN} of the ${P2.total} files. The data notes explain why the gap against the slide's optimal distances is not meaningful for these files.`);
}

// 11. TSP table
{
  const s = contentSlide(`TSP results on ${P2.total} instances`, "Part 2 · TSP");
  const header = ["Name", "Cities", "Optimal (slide)", "NN", "NN (s)", "GA", "GA (s)", "Brute force", "B&B", "B&B (s)", "Best for file"];
  const rows = tsp.map((r) => {
    const best = r["Best known for this file"];
    const proven = best.includes("(optimal)");
    return {
      highlight: proven,
      cells: [r.Name, r["Cities in file"], r["Optimal Distance (slide)"], r["Nearest Neighbor Distance"], r["Time NN (s)"],
        r["GA Distance"], (+r["Time GA (s)"]).toFixed(1), r["Brute Force Distance"], r["Branch and Bound Distance"], r["Time B&B (s)"],
        proven ? best.replace(" (optimal)", " ✓") : best],
    };
  });
  table(s, header, rows, {
    x: 0.6, y: 1.35, w: 12.1, colW: [1.0, 0.7, 1.1, 1.25, 0.8, 1.25, 0.75, 1.05, 1.15, 0.8, 2.25],
    rowH: [0.3, ...Array(rows.length).fill(0.27)], fontSize: 10,
  });
  text(s, "✓ proven optimal by branch & bound (highlighted rows).   Times “>120” = timed out at the 120 s limit.   “Optimal (slide)” belongs to the full TSPLIB instance, not to these files.", { x: 0.6, y: 6.55, w: 12.1, h: 0.35, fontSize: 11, color: GREY });
  s.addNotes(`The full TSP table, for reference. Brute force times out everywhere. Branch and bound proves the optimal tour for ${proofsOf()}. The GA improves on nearest neighbour on ${P2.gaBeatsNN} of the ${P2.total} files.`);
}

function proofsOf() {
  return P2.bbSolved.map((r) => `${r.Name} in ${(+r["Time B&B (s)"]).toFixed(1)} seconds`).join(" and ");
}

// 12. Takeaways
{
  pres.addSection({ title: "Conclusion" });
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Conclusion" });
  text(s, "Takeaways", { x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontFace: HEAD, fontSize: 36, bold: true, color: WHITE, valign: "middle" });
  const items = [
    ["Greedy is a good start, not an answer", `Alone it is optimal on ${P1.greedyOptimal} of ${P1.total} benchmarks and can be fooled by a busy vertex.`],
    ["One alternative per choice makes it exact", "Checking “v out, all neighbours in” with memo, bound and reductions proves optimality."],
    [`${P1.optimal}/${P1.total} optimal, ${P1.proven} proven`, `Mean approximation ratio ${P1.ratio} within 60 s per graph. For TSP, branch & bound proves ${P2.bbSolved.length} optimal tours; the GA beats nearest neighbour on ${P2.gaBeatsNN}/${P2.total}.`],
  ];
  items.forEach(([head, body], i) => {
    const x = 0.6 + i * 4.15;
    s.addShape(pres.shapes.OVAL, { x, y: 1.75, w: 0.9, h: 0.9, fill: { color: AMBER }, line: { color: AMBER, width: 0 } });
    text(s, String(i + 1), { x, y: 1.75, w: 0.9, h: 0.9, fontFace: HEAD, fontSize: 28, bold: true, align: "center", valign: "middle" });
    text(s, head, { x, y: 3.0, w: 3.8, h: 1.2, fontSize: 24, bold: true, color: WHITE });
    text(s, body, { x, y: 4.3, w: 3.8, h: 1.8, fontSize: 18, color: CARD });
  });
  text(s, "Code, tests and results: github.com/iamthefamous/Asylbek-algorithm", { x: 0.6, y: 6.35, w: 12.1, h: 0.5, fontSize: 18, color: AMBER, valign: "middle" });
  s.addNotes("Summary: greedy alone is fast but can be fooled; adding the one alternative per decision, with memoization, a lower bound and reductions, makes it exact, and with a time limit it stays practical. For TSP, the exact methods show the limit of exhaustive search while the heuristics trade optimality for speed. Everything is in the GitHub repository.");
}

pres.writeFile({ fileName: OUT }).then(() => console.log(`Wrote ${OUT}`));
