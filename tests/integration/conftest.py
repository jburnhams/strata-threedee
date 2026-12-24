"""Integration-suite fixtures: the CLI in this process and as a real `python -m threedee` process
(strata_python.testing's runners), over the real settings file and the SQLite fallback database in the test's own home."""

from collections.abc import Callable
from pathlib import Path

import pytest
from shapes import a_pack, pack_files
from strata_python.testing import CliResult, run_cli, run_module

SRC = str(Path(__file__).parents[2] / "src")

Cli = Callable[..., CliResult]


@pytest.fixture
def cli() -> Cli:
    """`cli("get", "car")` -> CliResult(stdout, stderr, code); AssertionError on a non-zero exit unless `check=False`."""
    from threedee import cli as app_cli

    return lambda *args, check=True: run_cli(app_cli.main, *args, check=check)


@pytest.fixture
def cli_subprocess(isolated_env: Path) -> Cli:
    """The same through a real process: the entry-point smoke test and anything that must not share this process's state."""
    return lambda *args, check=True: run_module("threedee", *args, src=SRC, check=check)


@pytest.fixture
def stocked_home(isolated_env: Path) -> None:
    """The test pack imported into the home the CLI and the server share."""
    from threedee import db, importer

    with db.session() as s:
        importer.load(s, "shapes", a_pack(), pack_files().__getitem__)
