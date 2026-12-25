import io

from fastapi.testclient import TestClient
from PIL import Image


def test_one_model_is_reached_by_concept_and_instance(stocked: TestClient) -> None:
    meta = stocked.get("/api/v1/models/car/meta").json()
    concept = stocked.get(f"/api/v1/concepts/{meta['concept_id']}/model.glb")
    instance = stocked.get(f"/api/v1/instances/{meta['id']}/model.glb")
    assert concept.content == instance.content == stocked.get(f"/api/models/{meta['id']}/model.glb").content
    assert "immutable" in instance.headers["cache-control"]
    assert "max-age=300" in concept.headers["cache-control"]
    assert stocked.get(f"/api/v1/concepts/{meta['concept_id']}/meta").json() == meta
    assert stocked.get(f"/api/v1/instances/{meta['id']}/meta").json() == meta


def test_a_still_comes_in_the_size_asked(stocked: TestClient) -> None:
    meta = stocked.get("/api/v1/models/car/meta").json()
    for path in (f"/api/v1/concepts/{meta['concept_id']}", f"/api/v1/instances/{meta['id']}", "/api/v1/models/car"):
        small = stocked.get(f"{path}/still.png", params={"size": 64})
        assert Image.open(io.BytesIO(small.content)).size == (64, 64)
        assert stocked.get(f"{path}/still.png", params={"size": 4000}).status_code == 400


def test_what_is_not_approved_or_not_there_is_not_served(stocked: TestClient) -> None:
    meta = stocked.get("/api/v1/models/car/meta").json()
    assert stocked.post(f"/api/models/{meta['id']}/decision", json={"action": "reopen"}).status_code == 200
    other = stocked.get(f"/api/v1/concepts/{meta['concept_id']}/meta")
    assert other.status_code == 404 or other.json()["id"] != meta["id"]
    for path in (
        f"/api/v1/instances/{meta['id']}/model.glb",
        "/api/v1/concepts/999999/meta",
        "/api/v1/instances/999999/still.png",
    ):
        assert stocked.get(path).status_code == 404, path
