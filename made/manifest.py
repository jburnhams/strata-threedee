"""Writes `src/threedee/packs/made.toml`, the list the library imports our own models by, from a full build.

    uv run python made/manifest.py build/ [categories.json]
    uv run threedee import made --folder build/

It needs the report of a whole build (`build.py` with no modules and no `--only`, nothing failed). A model already listed
keeps its category; `categories.json`, {name: category}, sets others, else "object" (flags are "flag"). A flag also
answers to "flag of <country>", so a search for the country finds it. A name another pack already has (its own or an
alias) is left to that pack."""

import json
import re
import sys
import tomllib
from pathlib import Path

PACKS = Path(__file__).resolve().parent.parent / "src" / "threedee" / "packs"
HEAD = """# Our own models, built by the scripts in made/ (made/README.md). Written by made/manifest.py from a full build;
# `threedee import made --folder <build>` reads them from there.
title = "Our own models"
author = "strata-threedee"
licence = "CC0-1.0"
home = "https://github.com/jburnhams/strata-threedee/tree/main/made"
ext = ".glb"

models = [
"""


def main(build: Path, categories: Path | None = None) -> None:
    listed = PACKS / "made.toml"
    category: dict[str, str] = {}
    if listed.exists():
        category = {e["name"]: e["category"] for e in tomllib.loads(listed.read_text("utf-8"))["models"]}
    if categories:
        category |= json.loads(categories.read_text("utf-8"))
    taken: set[str] = set()
    for path in PACKS.glob("*.toml"):
        pack = tomllib.loads(path.read_text("utf-8"))
        if path.stem != "made" and not pack.get("review"):  # a pack still waiting for a person takes no name from us
            for e in pack["models"]:
                taken |= {e["name"], *e.get("aliases", [])}
    built: dict[str, dict[str, str]] = json.loads((build / "report-all.json").read_text("utf-8"))
    lines = []
    for slug, m in sorted(built.items(), key=lambda kv: (kv[1]["name"], kv[1]["variant"])):
        name = m["name"]
        if name in taken:
            continue
        kind = "flag" if name.startswith("flag:") else category.get(name, "object")
        kind = re.sub(r"[^a-z0-9]+", " ", kind.lower()).strip()
        entry = {"name": name, "file": slug, "category": kind} | ({"variant": m["variant"]} if m["variant"] else {})
        if name.startswith("flag:"):
            entry["aliases"] = [f"flag of {name.removeprefix('flag:')}"]
        pairs = ", ".join(f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in entry.items())
        lines.append(f"    {{ {pairs} }},\n")
    (PACKS / "made.toml").write_text(HEAD + "".join(lines) + "]\n", "utf-8")
    print(f"{len(lines)} models listed")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:3]))
