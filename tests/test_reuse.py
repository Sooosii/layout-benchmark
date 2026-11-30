"""Reuse of existing maps: how much of a drawing is kept in place from another (the reference, or a previous map,
issue #18), and what Open Meta Maps reports about its reuse of curated maps."""


from layout_benchmark.external import map_reuse
from layout_benchmark.metrics import KEPT_TOLERANCE, kept_in_place, reference_similarity

REF = {"a": (0, 0), "b": (100, 0), "c": (100, 50), "d": (0, 50), "e": (50, 25)}


def test_a_scaled_and_moved_copy_is_kept_in_place():
    copy = {n: (3 * x + 700, 3 * y - 40) for n, (x, y) in REF.items()}
    assert kept_in_place(REF, copy, align=True) == {"kept_share": 1.0, "kept_nodes": 5.0}
    # without alignment only the coordinates as they are count
    assert kept_in_place(REF, copy)["kept_share"] == 0.0
    assert kept_in_place(REF, dict(REF))["kept_share"] == 1.0


def test_moved_nodes_turns_and_mirrors_are_not_kept():
    moved = dict(REF, e=(50, 40))  # one node moved by 15 (13% of the diagonal): 4 of 5 kept
    assert kept_in_place(REF, moved, align=True)["kept_share"] == 0.8
    # a copied part with the rest elsewhere: the copied part counts, at its own scale and place
    partly = {n: (2 * x + 10, 2 * y + 10) for n, (x, y) in REF.items()} | {"d": (999, -999), "e": (-500, 300)}
    assert kept_in_place(REF, partly, align=True)["kept_share"] == 0.6
    assert kept_in_place(REF, {n: (x, y + KEPT_TOLERANCE) for n, (x, y) in REF.items()})["kept_share"] == 1.0
    mirrored = {n: (-x, y) for n, (x, y) in REF.items()}
    assert kept_in_place(REF, mirrored, align=True)["kept_share"] < 0.5
    assert kept_in_place(REF, {"a": (0, 0)})["kept_share"] is None


def test_the_reference_comparison_says_how_much_is_kept():
    copy = {n: (2 * x, 2 * y) for n, (x, y) in REF.items()}
    assert reference_similarity(copy, REF)["reference_kept"] == 1.0


def test_map_reuse_from_open_meta_maps_provenance():
    provenance = [
        {"reaction": "A", "layout_provenance": "expert_exact", "transfer": {"source_kind": "escher"}},
        {"reaction": "B", "layout_provenance": "expert_exact", "transfer": {"source_kind": "escher"}},
        {"reaction": "C", "layout_provenance": "expert_topological", "transfer": {"source_kind": "brenda"}},
        {"reaction": "D", "layout_provenance": "de_novo", "transfer": None},
    ]
    assert map_reuse(provenance) == {"reused_share": 0.75, "reused_sources": "escher 2, brenda 1"}
    assert map_reuse([]) == {}


def test_the_report_shows_the_reuse(tmp_path):
    from layout_benchmark.report import write_report

    rows = [
        {"model": "m", "layout": "open-meta-maps", "seconds": "1", "reused_share": "0.7", "reused_sources": "escher 7"},
        {"model": "m", "layout": "graphviz-dot", "seconds": "1"},
    ]
    for r in rows:
        r.update(species="2", reactions="1", edges="2")
    index = write_report(tmp_path, rows).read_text()
    assert "layout of 70% of reactions from curated maps (escher 7)" in index
    summary = (tmp_path / "summary.html").read_text()
    assert ">reused</th>" in summary and "70% <span class=t>(1)</span>" in summary
