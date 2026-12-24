# Unit tests

Shared commands, layout, hermetic setup and file-ownership rules are in [`tests/README.md`](../README.md); read that first. This file is owned by unit-test work.

Fast and isolated: synthetic data, a migrated SQLite copy per test for the records; no external services, no network. `pytest tests/unit --cov` is what CI gates on (`fail_under` in `pyproject.toml`).

## Where things are tested

| Module | Tests | Coverage | Status | Notes |
| --- | --- | --- | --- | --- |
| `settings.py` | `test_settings.py` | 100% | done | the files follow the home folder |
| `gltf.py` | `test_gltf.py` | 99% | done | packing, references away from the model, transforms and mirrors, materials, every refusal with its reason |
| `thumbs.py` | `test_thumbs.py` | 97% | done | fit, light, texture, depth, back faces, colours on points |
| `importer.py` | `test_importer.py` | 100% | done | the shipped packs are whole; first import, re-import, replaced and rejected models, skipped files, licences, aliases; fetching over real HTTP |
| `library.py` | `test_library.py` | 100% | done | names, aliases and variants, search, paging, facets, decisions, stills |
| `taxonomy.py` | `test_taxonomy.py` | 100% | done | meanings and shared names over real HTTP, a second load, names already taken, a service that stops |
| `coverage.py` | `test_coverage.py` | 100% | done | covered by meaning, name or alias, approved models only, levels, JSON, a service that does not answer |
| `models.py`, `migrations/` | `test_database.py` | 100% | done | strata-python's standard tests: migrations up and down, schema matches the models |
| `system.py` | `test_system.py` | 100% | done | folder sizes (files that vanish mid-walk) |
| `cli.py`, `db.py` | `test_cli.py` | 100% | done | packs, import from a folder, search, get, doctor, serve delegation, openapi |
| `server/app.py` | `test_server.py` | 99% | done | the committed `openapi.json`, landing/static index with its relative `<base>`, the library's routes, files and their caching, decisions, `main` |
