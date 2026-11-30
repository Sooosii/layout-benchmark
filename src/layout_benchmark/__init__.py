"""Benchmark of automatic layout algorithms for pathway maps in SBML (BioHackathon Europe 2026, project 22).

Every model is laid out with every algorithm, drawn the same way, and scored: general graph-drawing metrics,
the project's pathway-map rules and the similarity to a hand-drawn reference. The command line is
``layout-benchmark`` (``__main__``); the modules are listed in the API docs.
"""

from importlib import metadata

__version__ = metadata.version(__package__)
del metadata
