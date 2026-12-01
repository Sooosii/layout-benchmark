# Configuration file for the Sphinx documentation builder.
#
# This file only contains a selection of the most common options. For a full
# list see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html


# -- Project information -----------------------------------------------------

project = "layout-benchmark"
copyright = "2026, Carissa Bleker"
author = "Carissa Bleker"

# -- General configuration ---------------------------------------------------

# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
extensions = [
    "sphinx_mdinclude",
    "sphinx.ext.autodoc",
    "sphinx_rtd_theme",
]

# Add any paths that contain templates here, relative to this directory.
templates_path = []

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns = []

# -- Options for HTML output -------------------------------------------------

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.
#
html_theme = "sphinx_rtd_theme"

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = []


def _readme_anchor(app, env, node, contnode):
    """The README (included in intro) links to its own sections by GitHub's anchors (``[Setup](#setup)``), which
    sphinx_mdinclude turns into references Sphinx can't find. docutils gives a section the same id as GitHub's anchor,
    or, when another element has that name too (a link text "licence" in a table), the same (duplicate) name: a
    reference to a section's id or name on the page it is on goes to that section."""
    from docutils import nodes

    if node.get("refdomain") != "std" or node.get("reftype") != "ref" or not node.get("refdoc"):
        return None
    target = node.get("reftarget", "")
    for section in env.get_doctree(node["refdoc"]).findall(nodes.section):
        if target in (*section["ids"], *section["names"], *section.get("dupnames", [])):
            return nodes.reference("", "", contnode, internal=True, refuri="#" + section["ids"][0])
    return None


def setup(app):
    app.connect("missing-reference", _readme_anchor)
