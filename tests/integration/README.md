# Integration tests

Shared commands, layout, hermetic setup and file-ownership rules are in [`tests/README.md`](../README.md); read that first. This file is owned by integration-test work.

These run the program's boundaries end to end: the command line (in-process and as a subprocess) and the real server on a loopback port, over the real settings file and the SQLite fallback database in the test's home.

## Fixtures (`conftest.py`)

| Fixture | What it gives you |
| --- | --- |
| `cli` | `cli('get', 'car')` -> `CliResult(stdout, stderr, code, out)`, **in process** (fast; `strata_python.testing.run_cli`). Raises with the output on a non-zero exit unless `check=False`. |
| `cli_subprocess` | The same through a real `python -m threedee` process (`run_module`): entry-point smoke test, and anything that must not share this process's state. |
| `stocked_home` | Four small models imported into the home the CLI and the server share. |
| `server` (in `test_server_api.py`) | The app under uvicorn on a free loopback port (the plugin's `live_app`); its base URL. |

## Coverage

Not gated. `pytest tests/integration -n auto --cov --cov-fail-under=0 --cov-report=term-missing`.

| Area | Tests |
| --- | --- |
| `cli.py` | `test_cli.py`: doctor, records and files in the app home, `openapi --check`, real subprocess |
| `server/app.py` | `test_server_api.py`: a model by name, a decision over HTTP seen by the CLI, error bodies, a reload on any screen |
