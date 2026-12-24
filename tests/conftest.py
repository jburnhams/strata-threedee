"""Fixtures both suites share. Most come from the strata-python pytest plugin, configured in pyproject.toml: a fresh
home and settings folder for every test (`isolated_env`), no outbound network, `http_server` and `live_app` for real
HTTP, the `integration` marker under tests/integration, and, because the app declares its database
(`[tool.strata-db]`), `db_session`, `db_engine`, `db_url` and `db_env` on a freshly migrated SQLite copy (or a
throwaway Postgres with `--pg`)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from shapes import a_pack, reader
from sqlalchemy.orm import Session
from strata_python.clients.taxonomy_memory import MemoryTaxonomy


@pytest.fixture(autouse=True)
def taxonomy(monkeypatch: pytest.MonkeyPatch) -> Iterator[MemoryTaxonomy]:
    """An empty strata-taxonomy for each test, in this process and over HTTP for a command run as a subprocess."""
    from threedee.library import VOCABULARY

    memory = MemoryTaxonomy()
    before = VOCABULARY.client
    VOCABULARY.use(memory)
    with memory.serve() as url:
        monkeypatch.setenv("STRATA_TAXONOMY_URL", url)
        yield memory
    VOCABULARY.use(before)


@pytest.fixture
def client(db_env: str) -> Iterator[TestClient]:
    """The HTTP API on a fresh migrated test database. Used as a context manager so the server's lifespan runs, as
    under uvicorn: the engine is disposed when the test ends (a SQLite file left open cannot be removed on Windows)."""
    from threedee.server.app import create_app

    with TestClient(create_app()) as c:
        yield c


@pytest.fixture
def stocked(client: TestClient) -> TestClient:
    """`client` over a library holding `shapes.a_pack()`: ids 1 to 4 are carrot, carrot (chopped), car and car (estate)."""
    from threedee import db, importer

    with db.session() as s:
        assert importer.load(s, "shapes", a_pack(), reader()).skipped == []
    return client


@pytest.fixture
def library_db(db_session: Session) -> Session:
    """`db_session` holding the same four models."""
    from threedee import importer

    assert importer.load(db_session, "shapes", a_pack(), reader()).skipped == []
    return db_session
