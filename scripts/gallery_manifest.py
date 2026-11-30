"""Print the metabolismregulation gallery's maps as entries for benchmark.yaml (one-off: run again when the gallery
changes, and paste the output into the gallery set).

    uv run python scripts/gallery_manifest.py > gallery.yaml

Per map: its official SBML download (``downloads/<map>-SBML.xml``, as the map's page links it), which carries the
map's own layout (SBML Layout, the same as its SBGN-ML map) and SBO terms, and its page on the gallery site. The
set's reference is the model's own layout (``reference: layout`` in the manifest). A map's page is the project page
(``_projects/*.md``, its ``permalink``) that links the map's number.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import PurePosixPath

REPO = "metabolismregulation/metabolismregulation.github.io"
# The gallery's commit the maps are taken from (2026-11-30): pinned, so a run downloads the same files later
REF = "cb9e50cd3fd7107275eb87a4effbe0a7c6a67354"
SITE = "https://metabolismregulation.github.io"
SUFFIX = "-SBML.xml"


def get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=15) as r:
        return r.read()


def gallery_maps(paths: list[str]) -> dict[str, str]:
    """Per map (by name): the path of its official SBML download."""
    return {
        PurePosixPath(p).name[: -len(SUFFIX)]: p
        for p in sorted(paths)
        if p.startswith("downloads/") and p.endswith(SUFFIX)
    }


def project_pages(texts: list[str]) -> dict[str, str]:
    """Map number (F001) -> the page of the project that links it."""
    pages = {}
    for text in texts:
        permalink = re.search(r"^permalink:\s*(\S+)", text, re.MULTILINE)
        if permalink:
            for number in sorted(set(re.findall(r"\b(F\d{3})-", text))):
                pages.setdefault(number, SITE + permalink.group(1))
    return pages


def main() -> None:
    tree = json.loads(get(f"https://api.github.com/repos/{REPO}/git/trees/{REF}?recursive=1"))["tree"]
    paths = [t["path"] for t in tree]
    maps = gallery_maps(paths)
    projects = [p for p in paths if p.startswith("_projects/") and p.endswith(".md")]
    pages = project_pages([get(f"https://raw.githubusercontent.com/{REPO}/{REF}/{p}").decode() for p in projects])
    blob = f"https://github.com/{REPO}/blob/{REF}"
    for stem, path in sorted(maps.items()):
        page = pages.get(stem[:4])
        if page is None:
            print(f"{stem}: no project page", file=sys.stderr)
        print(f"      - name: {stem}")
        print(f"        url: {blob}/{path}")
        print(f"        page: {page or SITE + '/gallery/'}")


if __name__ == "__main__":
    main()
