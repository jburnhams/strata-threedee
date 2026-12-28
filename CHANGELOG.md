# Changelog

Newest first, grouped by day. One entry per change, in the same commit or PR as the change.

## 2026-12-28

**Fuller houses.** Asked: improve the house models, keeping their design.

- **new** `made/models/storybook_houses.py`: `storybook` variants of house, cottage and cabin.

## 2026-12-27 (read real sizes directly from strata-taxonomy)

- `pyproject.toml`, `uv.lock`: upgraded `strata-python` to `>=1.7.0,<2` (which prefers the newest equal-standing approved asset over the oldest).
- `src/threedee/real.py`, `src/threedee/importer.py`: read real-world dimensions and masses directly from `strata-taxonomy` world facts via `VOCABULARY.all()` (`sizes_from_concepts`, `FLAG_SIZE` default for flags), removing the duplicate bundled `src/threedee/sizes.txt`.
- `README.md`, `docs/overview.md`: updated sizing docs and noted newest-wins tie-breaking for approved models.
- `tests/unit/test_real.py`, `tests/unit/test_detail.py`, `tests/unit/test_importer.py`, `tests/unit/test_library.py`: updated sizing tests to seed `MemoryTaxonomy` world facts and aligned tie-break assertions with `strata-python 1.7.0`.

## 2026-12-26 (push anything on wheels)

**Take strata-react 3.14.0 (branch `claude/project-thread-db51p5`).** Asked: a general vehicle mode.

- `web/package.json`, `web/package-lock.json`: strata-react 3.14.0, whose Physics view pushes and steers a model with a wheel on the floor (jburnhams/strata-react#674).

## 2026-12-25 (grab a model on any screen)

**Take strata-react 3.13.0 (branch `claude/project-thread-db51p5`).** On screens with a device pixel ratio above 1, a drag in the Physics view turned the camera instead of taking hold.

- `web/package.json`, `web/package-lock.json`: strata-react 3.13.0, which fixes that and draws the view with WebGPU where the browser has it, WebGL otherwise (jburnhams/strata-react#672).

## 2026-12-25 (errors stay where they happen)

**`RouteError` on the root route (branch `claude/project-thread-738ib8`)**
Jonathan: apps should not die on one error.

- strata-react (already 3.12.0 on main) contains a render error to its own section and shows a notice with details.
- `web/src/routes.tsx`: `RouteError` as the root `errorElement`.

## 2026-12-25

**Level of detail chosen by use.** Asked: web viewing gets medium, server rendering can use full.

- `src/threedee/server/app.py`, `library.py`: every `model.glb` route (also under `/api/v1/`) sends medium when no `detail` is asked for, or the file itself for a model with no levels. Stills and exports still default to full.
- `web/`: viewers load medium; the model page has "Detail" (what is shown) and "Detail to take" (downloads, exports and the path for other apps, full unless chosen).
- `README.md`, `tests/unit/test_detail.py`, `web/tests/integration/ModelScreen.test.tsx`.

**Find a model by meaning.** Asked: strata-taxonomy should own the understanding of a request, and every app use it.

- `library.py`, `server/app.py`: `GET /api/v1/match` gives the things with a model here nearest to a name, as strata-taxonomy judges it.

**Physics on a model's page.** Jonathan: the bicycle ride as a general physics sandpit, on every object page it can be.

- `web/src/screens/ModelScreen.tsx`: a Physics view, in place of Ride, for any model whose file has a body with a mass: drag, throw and toss it, work its joints, ride it if it is a vehicle (strata-react's `ScenePlayer physics`).
- `src/threedee/library.py`: `ModelDetail.physics`; `web/openapi.json`, `web/src/api.generated.ts`, `web/src/mocks/fixtures.ts`.
- `tests/unit/test_library.py`, `web/tests/integration/ModelScreen.test.tsx`.

**A lower level of detail never has more triangles.** On the jointed door, low had 5,066 triangles and medium 1,854.

- `src/threedee/detail.py`: the coarser simplify could collapse a small shape to nothing, so it was kept in full; low now also considers medium's result. A lighter shape, and a level's whole file, is now kept only when it is fewer bytes, since splitting creases can make fewer triangles a larger file. Indices are two bytes where they reach. `VERSION` 3, so cached copies are made again.
- `web/strata-visual.config.ts`: two pages at once. The compare screenshots, drawn in software, were timing out in CI (on `main` too).
- `tests/unit/test_detail.py`; `tests/integration/test_movers.py` checks every shape of all ten movers.

**Sounds with a model's movements.** Asked: make sounds available with the animations.

- **new** `src/threedee/sounds.py`, the `sounds` table (`models.py` and its revision): a sound is of the thing (every model of it), for an action, with its source and licence.
- `cli.py`: `sound add|list|remove`. `server/app.py`: `GET /api/sounds/{id}.wav`; `library.py`: `ModelDetail.sounds`, each with the clip it goes with; `export.py`: Quake 2 exports carry them.
- `web/`: `ModelViewer` plays them with the movement, and the model page lists them. Takes strata-python 1.3.0 and strata-react 3.11.1 (whose screenshot runner waits for the models to be drawn).
- `tests/unit/test_sounds.py`, `web/tests/integration/ModelScreen.test.tsx`, mocks, `README.md`.

**Levels of detail, and candidates side by side.** Asked: export the USDCraft assets at different levels of complexity, with the choice in the UI, and show and compare several candidates for one concept.

- **new** `src/threedee/detail.py`: medium and low copies of a plain model (no textures, skins or vertex colours), made with `manifold3d` when first asked for and kept beside the stills. Parts, joints, physics and movements are unchanged. Over the 50 USDCraft assets: 1,070,000 triangles in full, 201,000 medium, 135,000 low. A shape that is not a closed solid (the bathtub, most of the crutch) is kept as it is.
- `src/threedee/library.py`, `export.py`, `server/app.py`: `detail=medium|low` on a model's file, still and export (also under `/api/v1/`, by name, concept id or model id), `levels` on a model, `GET /api/models/{id}/candidates`, `GET /api/compare`. `pyproject.toml`, `uv.lock`: `manifold3d` is now a server dependency.
- `web/`: a Detail switch on the model page; **new** `CompareScreen.tsx` (views turn together) and `ContestedScreen.tsx`, a Compare entry in the navigation, and "Compare with N others" in place of the model page's "Other models of" link. Newer strata-react, for `ModelViewer`'s shared view and `ReviewActions quiet`. Mocks, tests, stories, visual routes and baselines.
- **new** `tests/unit/test_detail.py`; `README.md`.

**The ten moving models, and a much faster kit.** Asked: bring the agent's moving models in as candidates, and see why they build so slowly.

- **new** `movers/` (ten programs and `build.py`) and `src/threedee/packs/movers.toml`: a pack that waits for review. The laptop, scissors and wheelbarrow are rewritten without generators or CadQuery.
- `modelkit/testing.py`, `modelkit/glb.py`: each shape's collision tree and smoothed surface are worked out once, and normals without scipy. The office chair's build fell from 227 s to 9 s, the desk fan's from 23 s to 8 s.
- **new** `tests/integration/test_movers.py`; `tests/unit/test_importer.py`.

**A model program can be built at three levels of detail.** Jonathan: generated model programs keep the ability to output different levels.

- `modelkit/__main__.py`: `build(detail="full")` is optional for a program; a full build also builds and checks medium and low (same parts, joints and tests) and writes `medium.glb`, `low.glb`; `--detail`.
- `modelkit/shapes.py`: segment arguments for `box` bevels, `sphere`, `capsule` and `torus`.
- `modelkit/README.md`, `tests/unit/test_modelkit.py`.

**The model kit runs in eryx.** Asked: rather than a second sandbox in strata-agent, build the kit's packages for eryx (WebAssembly), which has no scipy, bz2 or OpenCascade.

- `modelkit/__init__.py`, `modelkit/shapes.py`: **CadQuery and `from_cadquery` are gone**; new `hull(points)` (manifold3d) in their place, and a stand-in `bz2` where there is none, so networkx imports.
- `modelkit/testing.py`: whether a mesh is convex (and so checked as a solid) is worked out without scipy; the checks are otherwise unchanged.
- `modelkit/shapes.py`: **new** `fillet`, `chamfer`, `offset`, `shell`, `loft` and `sweep`, on manifold3d, for most of what CadQuery did; asked whether it could be replaced.
- `wheels/python-fcl`, `wheels/pillow`: built with `-O3` (they had no optimisation, which made the touching check several times slower).
- **new** `wheels/` and `.github/workflows/wheels.yml`: recipes that build manifold3d, python-fcl and Pillow for eryx, a check that builds the kit's examples inside it, and a release to keep the wheels.
- `pyproject.toml`, `uv.lock`: `cadquery` and `scipy` out of the `kit` group. `modelkit/README.md`, `tests/unit/test_modelkit.py`.

**A vehicle can be ridden on its page.** Asked: make the bicycle work fully, and play it in the browser.

- `src/threedee/library.py`: `ModelDetail.vehicle`, the kind of vehicle the model's own file declares; `web/openapi.json`, `web/src/api.generated.ts`.
- `web/src/screens/ModelScreen.tsx`: for such a model, Look and Ride; Ride is strata-react's `ScenePlayer` with live physics, fetched only when asked for.
- `web/package.json`, `web/package-lock.json`: the strata-react release with the player, and `@babylonjs/core`, `@babylonjs/loaders`, `@babylonjs/havok` (approved by Jonathan).
- `tests/unit/test_library.py`, `web/tests/integration/ModelScreen.test.tsx`, `web/src/mocks/fixtures.ts`.

**Models can be asked for by concept id or model id, with stills in a chosen size.** Jonathan: the asset libraries expose ids for concepts and instances, so an app such as Flashtap calls them directly.

- `src/threedee/library.py`: `concept_id` in a model's details; `of_concept`, `instance`; `still_path` takes a size.
- `src/threedee/server/app.py`: `/api/v1/concepts/{id}/…` and `/api/v1/instances/{id}/…`; `?size=` on stills.
- `tests/unit/test_by_id.py` (**new**), `web/openapi.json`, `web/src/api.generated.ts`, `README.md`.

**A model's movements play on its page.** Asked: motion for the models. `web/package.json` and `web/package-lock.json` take strata-react 3.8.0, whose `ModelViewer` lists a file's animation clips; no app code changes.

**A model kit of our own, and 50 USDCraft-10K assets for review** — Jonathan: take USDCraft's approach, libraries and assets, not its SDK, and have our own agent write models.

- **new** `modelkit/` (`README.md`, `model.py`, `shapes.py`, `testing.py`, `glb.py`, `lite.py`, `look.py`, `examples/`, `__main__.py`): a model as a Python program, built, checked and written to a GLB with mass, convex hull colliders, joints, a `move` clip and a `vehicle` record for a player; `lite.glb` is a simplified copy for a browser.
- `src/threedee/thumbs.py`: `draw` takes another camera.
- **new** `assets/` (`usd.py`, `fetch.py`, `picks.toml`): chosen dataset assets, pinned by commit and SHA-256, converted from OpenUSD.
- **new** `src/threedee/packs/usdcraft.toml`; `src/threedee/importer.py`: Apache-2.0 is accepted, a pack may be `review` (filed as candidates) and `own_physics` (not resized).
- `made/manifest.py`: a pack waiting for review takes no name from our own pack.
- `pyproject.toml`, `uv.lock`: the `kit` dependency group (cadquery, manifold3d, python-fcl, scipy, trimesh, usd-core, networkx); `modelkit` and `assets` are linted.
- **new** `tests/unit/test_modelkit.py`, `tests/unit/test_assets.py`; `test_importer.py`, `test_real.py`; `NOTICE`, `README.md`, `AGENTS.md`.

**The bicycle in parts, so that it can move.** Asked: try physics and make the bicycle work fully, then keep it.

- **new** `made/motion/bicycle.py`: builds it as seven jointed nodes with `Ride` and `Pedal` clips, draft
  KHR_physics_rigid_bodies joints and a KHR_interactivity tap. Not imported into the library.
- **new** `made/motion/bicycle-ride.json`: 16 seconds ridden in Havok, recorded so building needs no physics engine.
- `made/README.md`: says so.

**A look switch on the model page.** Standard, realistic, toon or flat in the viewer, kept in the address, with the picture to download.
- `web/src/screens/ModelScreen.tsx`, `web/src/api.ts`, `web/tests/integration/ModelScreen.test.tsx`, baselines; `strata-react` 3.7.

**Player and monster downloads get their own names** — both were saved as `<name>-md2.zip`, because the server's filename overrides the page's.

- `src/threedee/server/app.py`: an MD2 zip is named by kind (`-player`, `-monster`, `-model`); `tests/unit/test_export.py`.

**Export to Quake 2 and OBJ** — Jonathan: add Quake 2 model export for players and monsters, as part of general export, with the common code in strata-python.

- **new** `src/threedee/export.py`, `tests/unit/test_export.py`: a model as `strata_python.model3d`'s formats; the `quake2_palette` setting in `settings.py`.
- `cli.py`: `export`. `server/app.py`: `/api/models/{id}/export` and `/api/v1/models/{name}/export`. `web/src/screens/ModelScreen.tsx`, `api.ts`: three download buttons.
- `src/threedee/gltf.py` and its test moved to strata-python (1.2.2), so the imports and `pyproject.toml` changed; `made/build.py` and `made/README.md` too, as the model builder reads GLB.
- `README.md`, `AGENTS.md`, `tests/README.md`, `tests/unit/README.md`, `web/openapi.json`, `web/src/api.generated.ts`.

**Pictures of a model in four looks.** Asked: different rendering options, from super realistic to flattened 2D.
- `src/threedee/thumbs.py`: `toon` and `flat` beside the standard still, with an ink outline; standard is unchanged.
- **new** `src/threedee/realistic.py`, `src/threedee/blender/render.py`: a path-traced picture (Cycles, on the CPU) by a Python named in `THREEDEE_BLENDER_PYTHON`.
- `src/threedee/library.py`, `server/app.py`, `cli.py`: `still.png?look=` and `threedee picture NAME --look`.
- Tests in `tests/unit/`; `web/openapi.json` and the generated types; README, design and plan.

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
