# Contributing

Thanks for helping with the layout benchmark. Setup (Python environment, the JavaScript layouts, Graphviz and the
external tools) is in the README under [Setup](README.md#setup); the project's decisions and the code map are in
[`CLAUDE.md`](CLAUDE.md).

## Before a pull request

- `uv run pytest` (the unit tests need no external tools).
- ruff, as CI runs it: `pre-commit run --all-files` (the pinned ruff check and format from `.pre-commit-config.yaml`).
- One change per pull request, with the issue it closes.

## How to add a layout, a model or a metric

Results are local: after each addition, update `results/all` with the commands below (one command per folder at a
time) and check the report; the published report on `gh-pages` is updated by the maintainers.

**A layout**
1. A function `(pathway, seed) -> positions or Drawing`: positions `{node id: (x, y)}` (y up, the tool's own
   units), or a `Drawing` when the tool draws more (clones, routes, compartment boxes, its own node sizes as
   `own_width`/`own_height`/`own_shape`). Library or cytoscape.js layouts in `layouts.py` (the `_graphviz`,
   `_igraph`, `_networkx`, `_cytoscape` factories; a new cytoscape.js extension also in `js/package.json` and
   `js/layout.mjs`). A tool with its own environment: clone it into `.tools/<folder>/` with its own uv `.venv`, a
   function in `external.py`; a tool writing Escher maps goes through `_run_tool(folder, args, out_glob, pathway)`
   (`sbml2map()` is the shortest example), anything else is read into a `Drawing` (as `sbmlnet.py` does).
   Keep the tool's output as is: no rescaling or rerouting (see Decisions in `CLAUDE.md`).
2. One `LayoutSpec(name, run, group, link, sizes, tool, packages)` in `REGISTRY`, at its place in the expected order:
   `sizes` "given" (we give it node sizes and it lays out around them), "escher" (Escher circles), or None (its
   `Drawing` carries its sizes, or it has none); `tool`: the `.tools/` folder, or None (then the per-layout test
   runs it; it needs no other change); `packages`: the libraries whose versions are recorded with each run
   (`"py:<name>"`, `"npm:<name>"`; a `.tools/` tool's own version comes from `tool`).
3. README: a row in the Layouts table, setup commands under Setup for an external tool, its limits (what it leaves
   out) under Layouts, Known limits; `CLAUDE.md`: the tool under Code (and Tool notes for anything its adapter works around).
4. `uv run pytest`; then `run benchmark.yaml -o results/all --append --layouts <name>` (the other layouts' rows and
   the references are kept) and `score results/all --manifest benchmark.yaml --layouts <name> --jobs 6`.

**A model (or a set of models)**
1. An entry in `benchmark.yaml` (format in `manifest.py`'s docstring): in an existing set, or a new set with
   `name`, `description`, `credit` and `licence` (check the source's licence page in full first: whatever is in
   the manifest is published). A model is a URL, a GitHub glob, a local path, or an entry (`name`, `url`,
   `reference`, `files`, `page`). References: per model (`reference:` URL), per set (`"{stem}.sbgn"`,
   `"{stem}.escher.json"`, `layout` for the model's own SBML Layout, or one shared file with `reference_kind`);
   Escher maps without SBML: `convert: escher`.
2. A new reference format: a reader in `reference.py` returning a `Drawing` matched to the model's ids (as
   `brenda_map_drawing`), a `reference_kind` in `manifest.py` (and `SHARED_REFERENCES` if one file serves a whole
   set), and a test.
3. `uv run layout-benchmark fetch benchmark.yaml` (downloads, updates `data/manifest.lock.json`; data_shared needs
   the GitHub token); `run benchmark.yaml -o results/all --append --only <names>`, then
   `score results/all --manifest benchmark.yaml --only <names> --jobs 6`. Leave out models too large to lay out
   (the whole PSS, Human2, CKN: hours per layout, mostly timeouts).
4. README: the Input section (sources, references, licences); `CLAUDE.md`: Licences under Decisions.

**A metric**
1. A function in `metrics.py` on the drawing as shown (`Drawing` in the tool's own coordinates; `segment_graph`
   for routes as drawn, `stub_graph` for angles at nodes, `own_sizes` for node sizes); use gdMetriX where it has
   the metric. Return None where it doesn't apply (no boxes, no sizes), never a made-up value; nothing that
   depends on our common picture scale.
2. Call it from `all_metrics` (or `general_metrics`), and add a `Metric(column, label, group, better,
   description, source, how)` to `METRICS`, next to the metrics of its source (the report's header bands follow
   that order): `better` "lower"/"higher" ranks it in the summary and marks the best value, None shows it unranked;
   `source` a key of `SOURCES` (gdMetriX, its definition in our code, our pathway-map metrics, the comparison with
   the reference); `how` how it is calculated, precisely (shown on the summary page). The report's tables and
   summary take their columns from `METRICS`, so nothing else changes there.
3. A test with a drawing whose value is known; the README Metrics table (rule, metric, column, direction) and, for
   a decision about it, Decisions in `CLAUDE.md`.
4. `score results/all --manifest benchmark.yaml --jobs 6` (all drawings: the new column for every model; about
   an hour with `--jobs 6`), then check the report.
