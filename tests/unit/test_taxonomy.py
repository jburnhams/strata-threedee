"""Loading names and meanings over real HTTP from a small stand-in for strata-taxonomy."""

from collections.abc import Callable
from contextlib import AbstractContextManager

import pytest
from fastapi import FastAPI, HTTPException
from shapes import ENTRIES, a_pack, reader
from sqlalchemy.orm import Session
from strata_python.clients.taxonomy import TaxonomyClient, Unavailable

from threedee import cli, db, importer, library, taxonomy

Live = Callable[..., AbstractContextManager[str]]


def _found(meaning: str | None, picture: str | None = None, by: str = "name", **more: str) -> dict[str, object]:
    pictures = [{"id": picture, "name": picture, "heading": picture, "by": by} | more] if picture else []
    meanings = [{"id": meaning, "part_of_speech": "noun", "words": [], "definition": "d"}] if meaning else []
    return {"pictures": pictures, "words": [], "meanings": meanings}


class _Service:
    def __init__(self, **answers: dict[str, object]) -> None:
        self.answers = answers

    def app(self) -> FastAPI:
        app = FastAPI()

        @app.get("/api/v1/find")
        def find(name: str) -> dict[str, object]:
            if name not in self.answers:
                raise HTTPException(400, "stopped half way")
            return {"name": name} | self.answers[name]

        return app


def test_things_gain_the_shared_meaning_and_name(library_db: Session, live_app: Live):
    service = _Service(
        carrot=_found("carrot-n", "carrot"), car=_found("car-n", "automobile", "meaning", relation="exact")
    )
    with live_app(service.app()) as url:
        client = TaxonomyClient(url)
        r = taxonomy.load(library_db, client)
        assert (r.concepts, r.meanings, r.names, r.unknown, r.taken) == (2, 2, 1, [], [])
        car = library.find(library_db, "Automobile")
        assert (car.name, car.meaning, car.aliases) == ("car", "car-n", ["automobile", "estate car", "motor car"])

        again = taxonomy.load(library_db, client)
        assert (again.names, again.taken) == (1, [])

        # What the taxonomy no longer says goes; what the pack says stays.
        service.answers["car"] = _found(None)
        assert taxonomy.load(library_db, client).unknown == ["car"]
    car = library.find(library_db, "car")
    assert (car.meaning, car.aliases) == ("", ["estate car", "motor car"])


@pytest.mark.parametrize(
    "picture",
    [
        _found("car-n", "vehicle", "meaning", relation="broad"),  # something wider than a car
        _found("car-n", "racing car", "chosen", variant_of="car"),  # one form of it
    ],
)
def test_a_picture_of_something_else_does_not_name_the_model(
    library_db: Session, live_app: Live, picture: dict[str, object]
):
    with live_app(_Service(carrot=_found("carrot-n"), car=picture).app()) as url:
        assert taxonomy.load(library_db, TaxonomyClient(url)).names == 0


def test_a_name_that_means_something_else_here_is_left_and_told(
    stocked: object, live_app: Live, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    with live_app(_Service(carrot=_found(None, "motor car"), car=_found("car-n", "car")).app()) as url:
        monkeypatch.setenv("STRATA_TAXONOMY_URL", url)
        assert cli.main(["taxonomy", "load"]) == 0
    said = capsys.readouterr()
    assert "2 things: 1 have a meaning, 0 other names" in said.out
    assert "no meaning for 'carrot'" in said.err
    assert "'motor car' already means car, so carrot does not take it." in said.err


def test_a_service_that_stops_half_way_changes_nothing(
    stocked: object, live_app: Live, monkeypatch: pytest.MonkeyPatch
):
    with live_app(_Service(carrot=_found("carrot-n", "orange root")).app()) as url:
        monkeypatch.setenv("STRATA_TAXONOMY_URL", url)
        with pytest.raises(SystemExit, match="nothing was changed"):
            cli.main(["taxonomy", "load"])
    with db.session() as s:
        carrot = library.find(s, "carrot")
        assert (carrot.meaning, carrot.aliases) == ("", [])
        with pytest.raises(Unavailable):
            taxonomy.load(s, TaxonomyClient(url, retries=0))


def test_a_pack_name_takes_the_place_of_one_the_taxonomy_gave(library_db: Session, live_app: Live):
    answers = {"carrot": _found("carrot-n", "bunny snack"), "car": _found("car-n", "automobile")}
    with live_app(_Service(**answers).app()) as url:
        assert taxonomy.load(library_db, TaxonomyClient(url)).names == 2
    entry = ENTRIES[0].model_copy(update={"name": "automobile", "aliases": ["bunny snack"]})
    r = importer.load(library_db, "more", a_pack(title="More", models=[entry]), reader())
    assert (r.added, r.skipped) == (1, [])
    # Its own thing, with the name the carrot had been given.
    assert [library.find(library_db, n).name for n in ("automobile", "bunny snack")] == ["automobile", "automobile"]
