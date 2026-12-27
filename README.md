# strata-threedee

The strata apps' library of 3D models. It holds openly licensed models under plain names ("carrot", "chair", "tree, autumn"), checks and packs each into one GLB file, draws a thumbnail, and serves both to any app that asks by name. A person looks through the library in the browser, turns a model round, and approves or rejects it. It is to 3D objects what [Etch](https://github.com/jburnhams/strata-etch) is to pictures.

Today it has 1,390 low-detail models, all CC0 (most built by its own scripts, [made/](made/README.md)): food, kitchen, furniture, street, vehicles, animals and plants. Another 50 are chosen assets of NVIDIA's [USDCraft-10K](https://huggingface.co/datasets/nvidia/USDCraft-10K) (Apache 2.0), many with joints, which wait for a person to approve them. A new model can also be written as a program and checked by [modelkit/](modelkit/README.md). Models made by agents and whole scenes come next: [docs/implementation-plan.md](docs/implementation-plan.md).

## Levels of detail and comparing

A model with no textures or skeleton (ours from the kit, and the USDCraft ones) can be had lighter. Which level is chosen by use: a file is sent medium (it is for a web viewer), while stills, which are rendered here, and exports are made from the full model. `?detail=full`, `medium` or `low` on a file, still or export asks for one, as do the two Detail switches on its page (what is shown, and what is taken away). The Compare page shows every model of one thing side by side.

## Export (Quake 2, OBJ)

A model's page has download buttons, and the command line does the same with more choices:

```sh
./threedee export cow --kind player -o ~/quake2/baseq2            # players/cow/: 198 frames, skin, icon
./threedee export wolf --kind monster --like infantry/tris.md2 -o mod/   # in place of a stock monster
./threedee export chair --format obj -o chair.zip
./threedee set quake2_palette /home/ada/quake2/baseq2/pak0.pak    # for the original game's colours
```

The model's clips fill the game's frames (`--clip run=Gallop` picks one); a model with no rig is moved as one piece, so it can still lunge and fall. To replace a stock monster pass its own `tris.md2` (from your copy of the game) as `--like`: the frame numbers are fixed in the game's code. An MD2 export of more than 2048 points or 4096 triangles is refused. The formats are [strata-python's `model3d`](https://github.com/jburnhams/strata-python#3d-models). Over HTTP: `GET /api/v1/models/{name}/export?format=md2&kind=player`.

## Sounds

A thing's sounds are WAV files a person has listened to, one action each (`idle`, `walk`, `run`, `attack`, `pain`, `death`, `jump`, `crouch`). The model page plays them with the matching movement (`--at` seconds into it), and a Quake 2 export carries them (the game starts one sound with the movement, so sounds at different times are mixed into it): a player's under the names the game asks for (death, pain and jump), any other model's under `sound/<name>/`, which only a mod plays.

```bash
./threedee sound add cow death moo.wav --source "stable-audio-3-small-sfx: a dying cow" --licence "Stability AI Community"
./threedee sound list cow
```

## Quick start

```bash
uv sync                              # creates .venv from uv.lock (install uv: https://docs.astral.sh/uv/)
uv run threedee import               # fetch every pack from GitHub, at a pinned commit (about a minute)
uv run threedee get "double bed" -o bed.glb
cd web && npm ci && npm run build    # the web app
uv run threedee serve                # http://127.0.0.1:8379/
```

The words are [strata-taxonomy](https://github.com/jburnhams/strata-taxonomy)'s: it holds each thing's names, variants, category and meaning, and this app keeps only its id beside each model. So it has to be running (`STRATA_TAXONOMY_URL`, default `http://127.0.0.1:8378`); the words are read once and held in memory, so a short stop goes unnoticed.
`threedee picture NAME --look flat -o name.png` draws one. `realistic` is path traced by Blender, which the app does not install: set `THREEDEE_BLENDER_PYTHON` to a Python that has `bpy` ([made/README.md](made/README.md) makes one).
`threedee taxonomy missing` lists the key things there is no model of.

The `movers` pack, moving objects our own agent wrote as kit programs ([movers/](movers/)), is built the same way and waits for review: `uv run python movers/build.py build/movers`, then `uv run threedee import movers --folder build/movers` (it needs the `kit` dependency group).

The `usdcraft` pack is built first, from the files `assets/picks.toml` names:

```bash
uv run python -m assets.fetch --out build/usdcraft
uv run threedee import usdcraft --folder build/usdcraft   # filed as candidates, for review
```

A model with its own `url` in a pack is fetched from there even with `--folder`, and one with no size in `strata-taxonomy` goes in as it is. Every import writes each sized model to its real size with draft glTF physics ([docs/overview.md](docs/overview.md)), so a new model in a pack needs world facts in `strata-taxonomy` (or `sizes()` text passed directly). `threedee import SLUG --folder DIR` reads a pack from a checkout instead. `threedee packs` lists the packs and `threedee search chopped carrot` looks through what was imported.

## For another app

| Ask | Answer |
|---|---|
| `GET /api/v1/models/{name}/model.glb?variant=` | the GLB |
| `GET /api/v1/models/{name}/still.png?variant=&look=` | a picture on a transparent ground: `standard` (320 px), `toon`, `flat` (320 px) or `realistic` (1024 px) |
| `GET /api/v1/concepts/{id}/still.png`, `model.glb`, `meta` | the same by strata-taxonomy's concept id; follows approvals within five minutes |
| `GET /api/v1/instances/{id}/still.png`, `model.glb`, `meta` | one exact model, never changes |
| `...still.png?size=` | from 16 up to the look's own size |
| `GET /api/v1/models/{name}/meta?variant=` | its id, size, author, licence and source, as JSON |
| `GET /api/v1/match?name=&limit=` | the things with a model here nearest to a name in meaning, for a name nothing is called (strata-taxonomy judges) |

The name may be any the thing goes by ("aeroplane" or "airplane"). With no variant the plain one is given; a name with no approved model answers 404 with a sentence. Full files by id (`/api/models/{id}/model.glb?detail=full`) never change, so an app that must not see a model swapped keeps the id from `meta`. In React, draw one with `ModelViewer` from `strata-react/model`. A model whose file declares a vehicle (today the USDCraft bicycle) can also be ridden on its page, with `ScenePlayer` from `strata-react/interactive`.

## Where things are kept

Models are files in the app's home (`~/.threedee/models/`, moved with `THREEDEE_HOME`), named by their SHA-256; what is known about them is in a database: SQLite in the same folder, unless `STRATA_DB_URL` or `THREEDEE_DATABASE_URL` names another. No model is in git: the packs are lists (`src/threedee/packs/*.toml`) of which files to take from which commit, under which names; our own pack is built from the scripts in [made/](made/README.md) and imported with `--folder`.

## Documentation

| Document | What it is |
|---|---|
| [docs/overview.md](docs/overview.md) | The design: what is stored, how a name finds a model, how packs come in. |
| [docs/implementation-plan.md](docs/implementation-plan.md) | What is built and what is next, in order. |
| [docs/progress.md](docs/progress.md) | What was tried, measured and decided. |
| [docs/deploying.md](docs/deploying.md) | Running it as a service. |
| [AGENTS.md](AGENTS.md) | Repository conventions and commands (for people and coding agents). |

## Tests

```bash
scripts/check                           # the whole gate (strata-check from strata-python): lockfile, ruff lint + format, pyright strict, ty, unit tests + coverage
uv run pytest tests/integration -n auto        # CLI and HTTP API end-to-end
uv run pytest tests/unit --pg                  # the unit suite on a throwaway Postgres (needs Postgres installed)
uv run strata-db check                         # the migrations match the models
cd web && npm run lint                  # Vite+: Oxfmt check, then Oxlint with type information (vp check)
cd web && npm run api-types:check       # api.generated.ts matches web/openapi.json
cd web && npm run test:coverage:gate    # web unit + jsdom integration tests against coverage-floor.json
cd web && npm run storybook             # every screen in every server state, on :6006
cd web && npm run test:visual           # build the app and Storybook, then screenshot both light and dark against tests/visual/baselines/
```

The web app needs Node 26 (`.nvmrc`). See [tests/README.md](tests/README.md) and [web/tests/README.md](web/tests/README.md) for the test layout.

## Licences

The code is this repository's. Each model keeps its maker's licence, stored with it and shown on its page; only CC0 1.0, CC BY 4.0 and Apache 2.0 are accepted. The makers of the first packs, all CC0, are in [NOTICE](NOTICE).
