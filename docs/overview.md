# Design

## What it is for

Apps such as Flashtap and Etch need simple 3D objects by name: to turn round on a page, or to draw a picture of from any side. This service holds them, says where each came from, and lets a person decide which may be used.

## What is stored

- **Model**: one GLB file, immutable, named by its SHA-256 (`models.py`, `settings.files()`). Textures and buffers are packed inside it (`gltf.pack`), so one request fetches everything. Files that need a Draco, Meshopt or KTX2 decoder are refused at import, because `ModelViewer` has none.
- **Concept**: the thing a model shows, stored only as its id in strata-taxonomy, which holds its names, variants, category and meaning, the same ones Etch reads (`strata_python.assets.referenced`). A pack's names are sent there on import; what is already said there is left alone.
- **Variant**: a difference within a concept (chopped, small, autumn), a tag on the model. A synonym is another name, never a second concept.
- **Pack**: where models came from, with its licence, repository and commit.
- **Status**: `candidate`, `approved`, `rejected`, `superseded`. Only approved models are given by name. A waiting model is approved or rejected; an approved or rejected one goes back to waiting first; a superseded one can be brought back. Each decision is kept. `preferred` marks the one a person chose for a name; until then it gets the plain model that has been there longest.

## How a pack comes in

`importer.load` reads a manifest (`packs/*.toml`), fetches each file at the pinned commit, packs it, measures it, and files it. Packs in the repository were looked through by a person first, so their models start approved. Run again, the same bytes change nothing. New bytes for the same file make a new model and supersede the old, whose id keeps answering with the old bytes; if the old one had been rejected, the new one waits as a candidate. Only CC0-1.0 and CC-BY-4.0 are accepted.

Every model with a size in `sizes.txt` (all of the packs here, which a test checks; give a new one its line) is rewritten to it (`sizes.txt`, `real.py`): metres, centred, standing on the floor, under three new nodes, `model` over `scaled` and `collider` (a rigged model's skinned mesh nodes stay at the scene root, as glTF places a skin by its joints, which are under `scaled`). Physics is the draft [KHR_physics_rigid_bodies](https://github.com/KhronosGroup/glTF/pull/2424) with `KHR_implicit_shapes`: a mass for things that move, none for buildings and landscape, a box collider (a sphere for round things) over the rest pose. It is a draft, so it may have to change when ratified; re-importing writes new models. A pack entry may have its own `url`, used for the rigged versions of animals whose pack copy is still. Animation clips are kept in the file; the viewer does not play them yet.

Our own models are the pack `made`, with no repository: it is read from a folder built by the scripts in `made/` ([made/README.md](../made/README.md)).

To add a pack: write the TOML with a commit, a licence and the plain names, import it into a scratch home (`THREEDEE_HOME=...`), look at every still, drop what cannot be recognised, then commit the TOML.

## Pictures

`thumbs.py` draws the stills in numpy, with no GPU and no Blender, from the view `ModelViewer` opens on and in the same light, so a page does not jump when the model takes over from its still. They are cached beside the models and can be deleted. `look=toon` and `look=flat` are drawn the same way with an ink outline, as `ModelViewer`'s looks of those names. `look=realistic` is Blender's (`realistic.py`), run as a separate Python on the CPU and cached like the rest; a model made of plain colours stays plain however it is lit.

## Web

Library (search and filters in the URL, stills only: a browser allows about sixteen live WebGL views), Model (the viewer, the decision, how to ask for it, its source), System and Settings. Built on [strata-react](https://github.com/jburnhams/strata-react) with its default look; the viewer and its controls are strata-react's `ModelViewer`, over the `SceneViewport` its other 3D views use, with three.js reading the file.
