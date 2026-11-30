"""The extension check (issue #18): reduced models, extending them, and how far the shared nodes move."""

import libsbml
import pytest

from layout_benchmark.graph import read_sbml

from .conftest import make_sbml


@pytest.fixture
def chain(tmp_path):
    """r0..r9 over S0..S10, a cofactor X in every reaction."""
    return make_sbml(tmp_path / "chain.xml", [(f"r{i}", [f"S{i}", "X"], [f"S{i + 1}"], []) for i in range(10)])


@pytest.fixture
def two_parts(tmp_path):
    """Two chains of three reactions that share no species."""
    reactions = [(f"a{i}", [f"P{i}"], [f"P{i + 1}"], []) for i in range(3)]
    reactions += [(f"b{i}", [f"Q{i}"], [f"Q{i + 1}"], []) for i in range(3)]
    return make_sbml(tmp_path / "two.xml", reactions)


def test_random_removal_is_reproducible(chain):
    from layout_benchmark.extend import reactions_to_remove

    p = read_sbml(chain)
    first = reactions_to_remove(p, "random", 0.2, seed=0)
    assert first == reactions_to_remove(p, "random", 0.2, seed=0)
    assert len(first) == 2 and set(first) <= set(p.reactions)
    assert first != reactions_to_remove(p, "random", 0.2, seed=1)


def test_tail_removes_a_connected_end(chain):
    from layout_benchmark.extend import reactions_to_remove

    removed = sorted(reactions_to_remove(read_sbml(chain), "tail", 0.3, seed=0), key=lambda r: int(r[1:]))
    numbers = [int(r[1:]) for r in removed]
    assert len(numbers) == 3
    assert numbers == list(range(numbers[0], numbers[0] + 3))  # consecutive: X (in 10 reactions) links nothing
    assert numbers[0] == 0 or numbers[-1] == 9


def test_tail_continues_into_another_part(two_parts):
    from layout_benchmark.extend import reactions_to_remove

    assert len(reactions_to_remove(read_sbml(two_parts), "tail", 0.8, seed=0)) == 5


def test_an_unknown_scenario_is_refused(chain):
    from layout_benchmark.extend import reactions_to_remove

    with pytest.raises(ValueError, match="scenario"):
        reactions_to_remove(read_sbml(chain), "middle", 0.2, seed=0)


def test_reduced_sbml_drops_orphan_species_and_keeps_ids(chain, tmp_path):
    from layout_benchmark.extend import write_reduced

    out = write_reduced(chain, {"r0"}, tmp_path / "reduced.xml")
    p = read_sbml(out)
    assert sorted(p.reactions) == sorted(f"r{i}" for i in range(1, 10))
    assert "S0" not in p.species and {"S1", "X", "S10"} <= set(p.species)
    again = write_reduced(chain, {"r0"}, tmp_path / "again.xml")
    assert out.read_bytes() == again.read_bytes()


def test_reduced_sbml_keeps_no_glyph_of_a_removed_reaction(chain, tmp_path):
    from layout_benchmark.extend import write_reduced

    doc = libsbml.readSBMLFromFile(str(chain))
    doc.enablePackage(libsbml.LayoutExtension.getXmlnsL3V1V1(), "layout", True)
    layout = doc.getModel().getPlugin("layout").createLayout()
    layout.setId("L")
    layout.setDimensions(libsbml.Dimensions(libsbml.LayoutPkgNamespaces(3, 2), 100.0, 100.0))
    for r in doc.getModel().getListOfReactions():
        glyph = layout.createReactionGlyph()
        glyph.setId(f"g_{r.getId()}")
        glyph.setReactionId(r.getId())
    with_layout = tmp_path / "with_layout.xml"
    libsbml.writeSBMLToFile(doc, str(with_layout))

    reduced = libsbml.readSBMLFromFile(str(write_reduced(with_layout, {"r0"}, tmp_path / "reduced.xml")))
    plugin = reduced.getModel().getPlugin("layout")
    glyphs = [
        g.getReactionId()
        for lay in (plugin.getListOfLayouts() if plugin else [])
        for g in lay.getListOfReactionGlyphs()
    ]
    assert "r0" not in glyphs
