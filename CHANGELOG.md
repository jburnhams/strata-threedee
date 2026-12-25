# Changelog

Newest first, grouped by day. One entry per change, in the same commit or PR as the change.

## 2026-12-25

**The bicycle in parts, so that it can move.** Asked: try physics and make the bicycle work fully, then keep it.

- **new** `made/motion/bicycle.py`: builds it as seven jointed nodes with `Ride` and `Pedal` clips, draft
  KHR_physics_rigid_bodies joints and a KHR_interactivity tap. Not imported into the library.
- **new** `made/motion/bicycle-ride.json`: 16 seconds ridden in Havok, recorded so building needs no physics engine.
- `made/README.md`: says so.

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
