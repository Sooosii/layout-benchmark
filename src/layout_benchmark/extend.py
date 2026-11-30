"""Building on a previous layout (issue #18): a model with some reactions removed is laid out, then extended to the
full model, and the nodes both drawings have are compared: how far they moved, in the tools' own coordinates.

Reduced models are made from the benchmark's own models, in two scenarios:

- ``tail``: a connected piece at one end of the map, closest to "the map grew";
- ``random``: reactions picked at random.

Both are reproducible from the seed.
"""

import random
from collections import deque
from pathlib import Path

import libsbml
import networkx as nx
import numpy as np
from scipy.spatial import procrustes

from .drawing import Positions
from .graph import REACTION, Pathway
from .reproducibility import shifts

SCENARIOS = ("tail", "random")
UNMOVED_BELOW = 1e-6  # a shift (share of the diagonal) at most this: the node stayed where it was
LINKING_MAX_REACTIONS = 4  # a species in more reactions (a cofactor: ATP, NAD) doesn't link them for ``tail``


def reactions_to_remove(pathway: Pathway, scenario: str, fraction: float, seed: int) -> list[str]:
    """The reactions a reduced model leaves out: ``max(1, round(fraction * reactions))`` of them, picked by
    ``scenario`` (``SCENARIOS``) with ``seed``."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}: one of {', '.join(SCENARIOS)}")
    reactions = sorted(n for n, d in pathway.graph.nodes(data=True) if d["kind"] == REACTION)
    target = max(1, round(fraction * len(reactions)))
    rng = random.Random(seed)
    if scenario == "random":
        return rng.sample(reactions, target)
    return _tail(_reaction_graph(pathway, reactions), target, rng)


def _reaction_graph(pathway: Pathway, reactions: list[str]) -> nx.Graph:
    """Reactions linked when they share a species that takes part in at most ``LINKING_MAX_REACTIONS`` reactions."""
    g = pathway.graph
    by_species: dict[str, set[str]] = {}
    for r in reactions:
        for s in set(g.predecessors(r)) | set(g.successors(r)):
            by_species.setdefault(s, set()).add(r)
    links = nx.Graph()
    links.add_nodes_from(reactions)
    for rs in by_species.values():
        if len(rs) <= LINKING_MAX_REACTIONS:
            members = sorted(rs)
            links.add_edges_from((a, b) for i, a in enumerate(members) for b in members[i + 1 :])
    return links


def _tail(links: nx.Graph, target: int, rng: random.Random) -> list[str]:
    """``target`` reactions from one end of the map: a breadth-first search from one of the farthest reactions of the
    largest part (``rng`` picks among equally far ones); when that part runs out, the next largest part."""
    taken: list[str] = []
    left = links.copy()
    while len(taken) < target:
        part = left.subgraph(min(nx.connected_components(left), key=lambda c: (-len(c), min(c))))
        eccentricity = nx.eccentricity(part)
        farthest = max(eccentricity.values())
        start = rng.choice(sorted(n for n, e in eccentricity.items() if e == farthest))
        seen, queue = {start}, deque([start])
        while queue and len(taken) < target:
            node = queue.popleft()
            taken.append(node)
            for nb in sorted(part.neighbors(node)):
                if nb not in seen:
                    seen.add(nb)
                    queue.append(nb)
        left.remove_nodes_from(seen & set(taken))
    return taken


def write_reduced(source: Path, remove: set[str], out: Path) -> Path:
    """The SBML model at ``source`` without the reactions in ``remove`` and the species no longer in any reaction,
    written to ``out``. Ids are kept. The SBML Layout package is turned off: the model's own layout would keep glyphs
    of what was removed."""
    doc = libsbml.readSBMLFromFile(str(source))
    model = doc.getModel()
    for rid in sorted(remove):
        model.removeReaction(rid)
    used = set()
    for r in model.getListOfReactions():
        for refs in (r.getListOfReactants(), r.getListOfProducts(), r.getListOfModifiers()):
            used.update(ref.getSpecies() for ref in refs)
    for sid in sorted(s.getId() for s in model.getListOfSpecies() if s.getId() not in used):
        model.removeSpecies(sid)
    plugin = model.getPlugin("layout")
    if plugin is not None:
        doc.enablePackage(plugin.getURI(), "layout", False)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not libsbml.writeSBMLToFile(doc, str(out)):
        raise RuntimeError(f"could not write {out}")
    return out


def compare_extension(reduced: Positions, extended: Positions) -> dict[str, object]:
    """How a drawing of the reduced model and its extension to the full model compare, on the drawn nodes both have
    (``shifts``, as the reproducibility check measures them): ``max_shift`` and ``median_shift`` (fractions of the
    larger drawing's diagonal), ``unmoved_share`` (shared nodes that moved at most ``UNMOVED_BELOW``),
    ``procrustes`` (what remains after the best alignment: whether the shared part kept its shape, even if moved),
    and how many drawn nodes are shared, only in the extension (``nodes_new``) or only in the reduced drawing
    (``nodes_lost``). The shift columns are None with fewer than three shared nodes."""
    nodes, a, b, shift = shifts(reduced, extended)
    result: dict[str, object] = {
        "max_shift": None,
        "median_shift": None,
        "unmoved_share": None,
        "procrustes": None,
        "nodes_compared": len(nodes),
        "nodes_new": len(set(extended) - set(reduced)),
        "nodes_lost": len(set(reduced) - set(extended)),
    }
    if shift is None:
        return result
    result.update(
        max_shift=float(shift.max()),
        median_shift=float(np.median(shift)),
        unmoved_share=float(np.mean(shift <= UNMOVED_BELOW)),
    )
    try:
        result["procrustes"] = float(procrustes(a, b)[2])
    except ValueError:  # one drawing puts every shared node at one point
        pass
    return result
