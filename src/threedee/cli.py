"""Command line. From strata-python: `doctor`, `set`, `serve` and `openapi`. The app's own: `packs` lists the packs that
can be imported, `import` brings them in, `search` and `get` find models, `taxonomy load` ties their names to the words the other apps use
and `taxonomy coverage` lists the key concepts still without a model."""

import argparse
import dataclasses
import json
import shutil
import sys
from collections.abc import Sequence
from typing import TYPE_CHECKING

from strata_python import cli as shared
from strata_python.clients.taxonomy import Rejected, TaxonomyClient, Unavailable

from threedee import __version__, coverage, db, importer, library, settings, taxonomy

if TYPE_CHECKING:
    from fastapi import FastAPI


def run_server(host: str, port: int) -> None:
    from threedee.server import app as server_app  # here, so the other commands do not import FastAPI's routes

    server_app.main(["--host", host, "--port", str(port)])


def create_app() -> "FastAPI":
    from threedee.server.app import create_app as create  # only when `openapi` runs

    return create()


def cmd_packs(_args: argparse.Namespace) -> int:
    for slug, m in importer.packs().items():
        print(f"  {slug:20} {len(m.models):4} models  {m.licence:10} {m.title}, by {m.author}")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    known = importer.packs()
    chosen: list[str] = args.pack or list(known)
    unknown = [slug for slug in chosen if slug not in known]
    if unknown:
        sys.exit(f"There is no pack {unknown[0]!r}; the packs are {', '.join(known)}.")
    if args.folder and len(chosen) != 1:
        sys.exit("--folder is one pack's checkout, so name the one pack to import.")
    skipped = 0
    with db.session() as s:
        for slug in chosen:
            m = known[slug]
            read = importer.from_folder(m, args.folder) if args.folder else importer.from_github(m)
            r = importer.load(s, slug, m, read)
            print(f"{slug}: {r.added} added, {r.replaced} replaced, {r.already_there} already there")
            for line in r.skipped:
                print(f"  skipped {line}", file=sys.stderr)
            skipped += len(r.skipped)
    return 1 if skipped else 0


def cmd_taxonomy_load(_args: argparse.Namespace) -> int:
    client = TaxonomyClient(app="threedee")
    with db.session() as s:
        try:
            r = taxonomy.load(s, client)
        except (Unavailable, Rejected) as e:
            sys.exit(f"strata-taxonomy at {client.url()} did not answer, so nothing was changed: {e}")
    print(f"{r.concepts} things: {r.meanings} have a meaning, {r.names} other names")
    for line in r.unknown:
        print(f"  no meaning for {line!r}", file=sys.stderr)
    for line in r.taken:
        print(f"  {line}", file=sys.stderr)
    return 0


def cmd_taxonomy_coverage(args: argparse.Namespace) -> int:
    client = TaxonomyClient(app="threedee")
    try:
        words = client.word_list(coverage.LIST)
    except (Unavailable, Rejected) as e:
        sys.exit(f"strata-taxonomy at {client.url()} did not answer, so nothing was changed: {e}")
    with db.session() as s:
        r = coverage.measure(s, words.items, args.level)
    if args.json:
        print(json.dumps({"list": words.name, "version": words.version, **dataclasses.asdict(r)}, indent=1))
        return 0
    for level, n in r.levels.items():
        print(f"level {level}: {n.covered}/{n.total} covered")
    for group, missing in r.missing.items():
        print(f"missing {group} ({len(missing)}): {', '.join(missing)}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    with db.session() as s:
        found = library.page(s, " ".join(args.words), limit=args.limit)
    for m in found.items:
        print(f"  #{m.id:<4} {m.name}{f' ({m.variant})' if m.variant else '':20} {m.category:10} {m.pack}")
    if not found.items:
        print("  (none)")
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    with db.session() as s:
        try:
            m = library.find(s, args.name, args.variant)
            if args.out:
                shutil.copyfile(library.glb_path(m.sha256), args.out)
        except KeyError as e:
            sys.exit(str(e.args[0]))
    print(args.out or json.dumps(m.model_dump(mode="json"), indent=1))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="threedee")
    sub = p.add_subparsers(dest="cmd", required=True)
    needs = ("fastapi", "uvicorn", "pydantic", "sqlalchemy", "numpy", "PIL", "strata_python")
    shared.add_doctor(sub, "threedee", __version__, needs)
    sub.add_parser("packs", help="list the packs that can be imported").set_defaults(fn=cmd_packs)
    i = sub.add_parser("import", help="bring packs into the library (all of them, or those named)")
    i.add_argument("pack", nargs="*")
    i.add_argument("--folder", help="read from a checkout of the pack's repository instead of GitHub")
    i.set_defaults(fn=cmd_import)
    t = sub.add_parser("taxonomy", help="the names and meanings the strata apps share")
    tsub = t.add_subparsers(dest="taxonomy_cmd", required=True)
    tl = tsub.add_parser("load", help="take each thing's meaning and other names from strata-taxonomy")
    tl.set_defaults(fn=cmd_taxonomy_load)
    tc = tsub.add_parser("coverage", help="the key concepts that have no model yet")
    tc.add_argument("--level", type=int, help="only the words of this level (1 the most basic)")
    tc.add_argument("--json", action="store_true", help="answer as JSON")
    tc.set_defaults(fn=cmd_taxonomy_coverage)
    f = sub.add_parser("search", help="find approved models by words")
    f.add_argument("words", nargs="*")
    f.add_argument("--limit", type=int, default=60)
    f.set_defaults(fn=cmd_search)
    g = sub.add_parser("get", help="the model a name is answered with")
    g.add_argument("name")
    g.add_argument("--variant", default="", help='how it differs from the plain thing, such as "chopped"')
    g.add_argument("-o", "--out", help="write its GLB file here")
    g.set_defaults(fn=cmd_get)
    shared.add_set(sub, settings.SETTINGS)
    shared.add_serve(sub, run_server, default_port=8379)
    shared.add_openapi(sub, create_app)
    a = p.parse_args(argv)
    return a.fn(a)
