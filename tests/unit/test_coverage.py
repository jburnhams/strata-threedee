"""The key concepts without a model, asked over real HTTP of a small stand-in for strata-taxonomy."""

import json
from collections.abc import Callable
from contextlib import AbstractContextManager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from threedee import cli, db, library
from threedee.models import Concept

Live = Callable[..., AbstractContextManager[str]]


def _item(word: str, group: str, level: int, meaning: str) -> dict[str, object]:
    fields = {"group": group, "level": str(level)}
    return {"id": word, "label": word, "meaning": meaning, "fields": fields}


ITEMS = [
    _item("carrot", "food", 1, "carrot-n"),  # by name
    _item("auto", "vehicles", 1, "car-n"),  # by meaning only
    _item("motor car", "vehicles", 2, "other-n"),  # by alias
    _item("run", "actions", 2, "run-v"),
    _item("big", "describing", 3, "big-a"),
]


def _service() -> FastAPI:
    app = FastAPI()

    @app.get("/api/v1/lists/key-concepts")
    def key_concepts() -> dict[str, object]:
        return {"name": "key-concepts", "version": "v1", "items": ITEMS}

    return app


def _run(capsys: pytest.CaptureFixture[str], *args: str) -> str:
    assert cli.main(["taxonomy", "coverage", *args]) == 0
    return capsys.readouterr().out


@pytest.fixture
def taxonomy_url(stocked: TestClient, live_app: Live, monkeypatch: pytest.MonkeyPatch):
    with db.session() as s:
        car = library.MODELS.named(s, "car")
        assert car is not None
        s.get_one(Concept, car[0].id).meaning = "car-n"
        s.commit()
    with live_app(_service()) as url:
        monkeypatch.setenv("STRATA_TAXONOMY_URL", url)
        yield url


@pytest.mark.usefixtures("taxonomy_url")
def test_levels_are_counted_and_missing_words_grouped(capsys: pytest.CaptureFixture[str]):
    assert _run(capsys).splitlines() == [
        "level 1: 2/2 covered",
        "level 2: 1/2 covered",
        "level 3: 0/1 covered",
        "missing actions (1): run",
        "missing describing (1): big",
    ]
    assert json.loads(_run(capsys, "--level", "2", "--json")) == {
        "list": "key-concepts",
        "version": "v1",
        "levels": {"2": {"covered": 1, "total": 2}},
        "missing": {"actions": ["run"]},
    }


@pytest.mark.usefixtures("taxonomy_url")
def test_a_model_that_is_not_approved_covers_nothing(stocked: TestClient, capsys: pytest.CaptureFixture[str]):
    with db.session() as s:
        for model_id in (3, 4):  # both cars
            library.decide(s, model_id, "reopen")
    assert _run(capsys, "--level", "1").splitlines() == ["level 1: 1/2 covered", "missing vehicles (1): auto"]


@pytest.mark.parametrize("answer", ["no such list", "nobody listening"])
def test_a_service_that_does_not_answer_is_told(answer: str, live_app: Live, monkeypatch: pytest.MonkeyPatch):
    with live_app(FastAPI()) as url:
        if answer == "no such list":
            monkeypatch.setenv("STRATA_TAXONOMY_URL", url)
            with pytest.raises(SystemExit, match="did not answer, so nothing was changed"):
                cli.main(["taxonomy", "coverage"])
    if answer == "nobody listening":
        monkeypatch.setenv("STRATA_TAXONOMY_URL", url)
        with pytest.raises(SystemExit, match="did not answer, so nothing was changed"):
            cli.main(["taxonomy", "coverage"])
