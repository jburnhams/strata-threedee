from collections.abc import Callable
from pathlib import Path

import pytest
from strata_python.testing import CliResult

from threedee import settings

Cli = Callable[..., CliResult]  # the `cli` fixture (tests/integration/conftest.py)


def test_doctor_reports_the_environment(cli: Cli):
    r = cli("doctor", check=False)
    assert "threedee 0.1.0" in r.stdout
    assert "numpy" in r.stdout
    assert r.code == 0


@pytest.mark.usefixtures("stocked_home")
def test_records_and_files_live_in_the_home(cli: Cli):
    home = Path(settings.SETTINGS.home())
    assert (home / "threedee.db").is_file()  # no database configured: SQLite, migrated on first use
    assert len(list((home / "models").glob("*/*.glb"))) == 4
    assert "#4    car (estate)" in cli("search", "estate").stdout


def test_the_committed_schema_check_passes(cli: Cli):
    # What CI runs on the Python side, so a stale web/openapi.json fails without Node.
    assert cli("openapi", "--check").code == 0


def test_the_command_line_runs_as_a_real_process(cli_subprocess: Cli):
    assert "threedee 0.1.0" in cli_subprocess("doctor").stdout
    assert "kaykit-restaurant" in cli_subprocess("packs").stdout
    r = cli_subprocess("get", "apple", check=False)
    assert (r.code, r.stderr.strip()) == (1, "There is no model of 'apple'.")
