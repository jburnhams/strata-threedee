"""The real server: the app under uvicorn on a loopback port (the plugin's `live_app`), answering real HTTP requests,
over the SQLite fallback database and the files in the test's home folder, which the CLI shares."""

import json
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager

import pytest
from fastapi import FastAPI
from strata_python.model3d import gltf
from strata_python.testing import CliResult

Cli = Callable[..., CliResult]  # the `cli` fixture (tests/integration/conftest.py)


@pytest.fixture
def server(live_app: Callable[[FastAPI], AbstractContextManager[str]], stocked_home: None) -> Iterator[str]:
    from threedee.server.app import create_app

    with live_app(create_app()) as base:
        yield base


def call(base: str, method: str, path: str, body: object = None) -> tuple[int, bytes]:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})  # noqa: S310 - loopback
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 - loopback
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_an_app_gets_a_model_by_name_or_is_told_there_is_none(server: str):
    status, data = call(server, "GET", "/api/v1/models/motor%20car/model.glb")
    assert (status, gltf.Glb(data).triangles) == (200, 12)
    status, data = call(server, "GET", "/api/v1/models/apple/model.glb")
    assert (status, json.loads(data)["detail"]) == (404, "There is no model of 'apple'.")


def test_a_decision_over_http_is_seen_by_the_cli(server: str, cli: Cli):
    for action in ("reopen", "reject"):
        assert call(server, "POST", "/api/models/3/decision", {"action": action})[0] == 200
    assert '"id": 4' in cli("get", "car").stdout
    assert json.loads(call(server, "GET", "/api/system")[1])["models"] == 3


def test_a_reload_on_any_screen_gets_the_app(server: str):
    status, page = call(server, "GET", "/models/3?tab=about")
    assert (status, '<base href="../">' in page.decode()) == (200, True)
