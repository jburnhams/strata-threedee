# Changelog

Newest first, grouped by day. One entry per change, in the same commit or PR as the change.

## 2026-12-25

**Export to Quake 2 and OBJ** — Jonathan: add Quake 2 model export for players and monsters, as part of general export, with the common code in strata-python.

- **new** `src/threedee/export.py`, `tests/unit/test_export.py`: a model as `strata_python.model3d`'s formats; the `quake2_palette` setting in `settings.py`.
- `cli.py`: `export`. `server/app.py`: `/api/models/{id}/export` and `/api/v1/models/{name}/export`. `web/src/screens/ModelScreen.tsx`, `api.ts`: three download buttons.
- `src/threedee/gltf.py` and its test moved to strata-python (1.2.2), so the imports and `pyproject.toml` changed.
- `README.md`, `AGENTS.md`, `tests/README.md`, `tests/unit/README.md`, `web/openapi.json`, `web/src/api.generated.ts`.

**Real sizes, draft-spec physics and rigged animals** — Jonathan: use the draft glTF physics spec, give the assets
correct scale, and import riggings for the ones we have.

- **new** `src/threedee/sizes.txt`: the real size in metres and weight of every model in every pack. These are typical
  values written by Claude from general knowledge, not measured; a wrong one is a one-line fix.
- **new** `src/threedee/real.py`: scales a model to that size, stands it on the floor, and writes
  `KHR_implicit_shapes` and the draft `KHR_physics_rigid_bodies` (mass, a box or sphere collider, a surface). Neither
  is listed as required, so viewers that do not know them are unaffected.
- `src/threedee/packs/low-poly.toml`: 19 animals, fish and dinosaurs now come from the same maker's rigged, animated
  versions (CC0), through a new per-model `url` pinned to a commit. The bee's rigged copy has broken weights, so it
  stays still; so do the llama, pug, zebra, bat, dragon and robot, for which no rigged copy was found.
- `src/threedee/gltf.py`: measures and draws rigged models where their joints put them.
- `src/threedee/importer.py`: applies the sizes; a replaced model keeps the concept a person gave it and, if it was
  waiting, keeps waiting (before, its new version was approved).
- Tests in `tests/unit/test_real.py` (**new**) and `test_importer.py`.

**Models for the new concepts** — strata-taxonomy gave more key-concept words a concept of their own.

- **new** `made/models/km_new_words.py`: letter, knife, pin, suitcase, uniform, helmet, chocolate, pea, sausage, cart,
  puzzle, planet, island and dinosaur.
- `src/threedee/packs/made.toml`: lists them.
- chocolate, dinosaur and knife are concepts of their own now, so the other packs no longer give those words as
  other names for their chocolate bar, tyrannosaurus and kitchen knife, and ours are listed.

**More key-concept models** — asked: see which other key concepts have no asset and add them.

- **new** `made/models/km_actions.py`, `km_people.py`, `km_things.py`, `km_world.py`, `km_more.py`: models for the
  key-concept words that had none, under their own name or another: actions, people, body parts, food, home things,
  clothes, places, nature, materials, toys, animals, transport, tools and shapes.
- `src/threedee/packs/made.toml`: lists them.
- `made/README.md`: what is still left out. This reverses the earlier choice to leave out some body parts, uncle, aunt
  and ceiling.

## 2026-12-24: the words live in strata-taxonomy

Jonathan: strata-taxonomy owns the words and concepts, so the app keeps none; each model references its entry.

- `concepts` is now `(id, ref)` and the `aliases` table is gone; `threedee taxonomy load` is gone with them. The migrations are one new one: the app had not been deployed.
- Names, search, categories and variants come from strata-taxonomy (`strata_python.assets.referenced`); an import tells it of things and names it lacks. It must be running; the API answers 503 when it never has.
- Python 3.13 or later, as strata-python now requires.

## 2026-12-24

**Our own models, built by script** — asked: parity with Etch, "for every etch concept with a picture, see if we have a 3d model or if not create one"; then the key-concepts list first.

- **new** `made/`: `kit.py`, `build.py`, `flags.json`, `README.md` and `models/*.py`: 1,217 low-poly models (CC0).
- **new** `made/manifest.py` and `src/threedee/packs/made.toml`: the list they are imported by.
- `src/threedee/importer.py`, `cli.py`: a pack may have no repository (read with `--folder`, left out of a plain `threedee import`); names may have `:` and accents, as Etch's do. Tests in `tests/unit/test_importer.py`.
- `src/threedee/packs/low-poly.toml`: 13 more files of the collection that are things Etch has pictures of.
- `pyproject.toml`: in `made/**` only, ruff allows seeded `random` and curly apostrophes, and the flag fetch and `rsvg-convert` call.

**What the library has no model of (branch `claude/project-thread-iesqfr`)**
Asked: strata-taxonomy should serve a list of key concepts, and each app read it to check it has them.

- `src/threedee/taxonomy.py`, `cli.py`: **new** command `threedee taxonomy missing [--group G]`: the things on `key-concepts` with no approved model, compared by meaning (run `taxonomy load` first). Actions, describing words and weather are left out unless asked for.
- `tests/unit/test_taxonomy.py`; `README.md`, `AGENTS.md`: the command.
- `pyproject.toml`, `uv.lock`, `.github/workflows/unit.yml`: strata-python 1.1.1 for `clients.taxonomy.missing`, which needs Python 3.13 or later.

**The library's names are tied to the shared word lists (branch `claude/project-thread-iesqfr`)**
Asked: get the word lists in, so this app, Etch and Flashtap use the same names. The names were typed by hand into each pack; now each thing also has the meaning and the name the other apps know it by.

- **new** `src/threedee/taxonomy.py`, `cli.py`: `threedee taxonomy load` asks strata-taxonomy about every thing here and keeps its WordNet meaning and Etch's name for it. A pack's own names always win, a name that already means something else is left and printed, and a service that stops half way changes nothing.
- `models.py` and a migration: `Concept.meaning`. A load's names have the source `taxonomy`, so it replaces only its own.
- `importer.py`: a pack's name takes the place of one a load gave, so importing gives the same library before and after a load.
- `library.py`, `web/openapi.json`, `web/src/api.generated.ts`, `web/src/mocks/fixtures.ts`: a model's answer has `meaning`.
- `uv.lock`: strata-python 1.0.38.
- **new** `tests/unit/test_taxonomy.py`; README, AGENTS.md and the test ledger.

**The library of 3D models (branch `claude/project-thread-g4qog6`)**
Asked: something like Etch for 3D objects and scenes, starting with simple objects for Flashtap and Etch from openly licensed packs, shown in the browser with three.js. This turns the template into that app and drops its sample (greetings, the log, the settings form). The template's own changelog is in python-app-template.

- `src/app/` is now `src/threedee/`, the command `threedee`, the port 8379 and the environment prefix `THREEDEE`.
- **new** `src/threedee/gltf.py`: packs a glTF and its files into one GLB, reads its geometry, and refuses what the viewer could not show.
- **new** `thumbs.py`: stills drawn in numpy, in the viewer's opening view and light.
- **new** `importer.py`, `packs/*.toml`: four CC0 packs, 160 models, each at a pinned commit.
- **new** `library.py`, `models.py`, `migrations/`: concepts, aliases, variants, packs, models and decisions, over `strata_python.assets`, which Etch is to use too.
- `server/app.py`, `cli.py`: the library's routes, `/api/v1/models/{name}/...` for other apps, and `packs`, `import`, `search` and `get`.
- `web/`: **new** Library and Model screens on strata-react 3's `AssetLibrary`, `ReviewActions` and `ModelViewer`; strata-react's default look in place of the template's palette and faces; every baseline rewritten.
- `web/.npmrc`, `.github/dependabot.yml`: third-party releases wait 48 hours, as in the other apps.
- README, AGENTS.md, NOTICE, `docs/`, `tests/README.md` and the suites' notes: rewritten for the app.
