import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from shapes import box
from strata_python.model3d import gltf

from modelkit import Material, Model, cylinder, glb, sphere
from threedee import db, detail, importer, settings

RED = Material("red", (0.8, 0.1, 0.1))


def a_toy() -> bytes:
    """A ball on a turning rod: two parts, one joint, far more triangles than it needs."""
    m = Model("toy")
    base = m.part("base", mass=1)
    base.add(sphere(0.2), RED, at=(0, 0, 0.2), name="ball")
    top = m.part("top", mass=0.1)
    top.add(cylinder(0.002, 0.3), RED, at=(0, 0, 0.5), name="rod")
    m.joint("turn", "spin", "base", "top", origin=(0, 0, 0.4), axis=(0, 0, 1))
    return glb.export(m)


def triangles(data: bytes) -> int:
    return gltf.Glb(data).triangles


@pytest.mark.parametrize("scaled", [False, True])
def test_a_lighter_copy_keeps_the_shape_the_joints_and_the_movement(scaled: bool):
    data = a_toy()
    if scaled:  # as an imported model is sized: by a node above the meshes
        doc, binary = gltf.split_glb(data)
        roots = doc["scenes"][0]["nodes"]
        doc["nodes"].append({"name": "scaled", "scale": [10, 10, 10], "children": roots})
        doc["scenes"][0]["nodes"] = [len(doc["nodes"]) - 1]
        data = gltf.join_glb(doc, binary)
    medium, low = detail.lighten(data, "medium"), detail.lighten(data, "low")
    assert triangles(low) < triangles(medium) < triangles(data)
    assert len(low) < len(medium) < len(data)
    full = gltf.Glb(data)
    for copy in (medium, low):
        read = gltf.Glb(copy)
        assert read.size == pytest.approx(full.size, rel=0.03)  # the thin rod is still there
        assert [n.get("name") for n in read.doc["nodes"]] == [n.get("name") for n in full.doc["nodes"]]
        assert read.doc["extensions"] == full.doc["extensions"]
        assert read.clips == full.clips
        assert read.posed(0, 1.0)[1].points.mean(axis=0) == pytest.approx(
            full.posed(0, 1.0)[1].points.mean(axis=0), abs=0.02 * max(full.size)
        )
    assert detail.lighten(data, "low") == low  # the same model gives the same bytes


def test_a_level_that_collapses_a_shape_keeps_the_finer_levels_copy(monkeypatch: pytest.MonkeyPatch):
    data = a_toy()
    monkeypatch.setitem(detail.LEVELS, "low", (10.0, 100.0))  # so coarse that nothing is left of a shape
    assert triangles(detail.lighten(data, "low")) <= triangles(detail.lighten(data, "medium")) < triangles(data)


def test_a_level_is_never_a_larger_file_than_the_one_above():
    doc, binary = gltf.split_glb(a_toy())
    for mesh in doc["meshes"]:
        mesh["primitives"][0]["attributes"].pop("NORMAL")  # nothing to simplify is worth the normals it would add
        doc["accessors"][mesh["primitives"][0]["indices"]]["count"] -= 3
    data = gltf.join_glb(doc, binary)
    assert len(detail.lighten(data, "low")) <= len(detail.lighten(data, "medium")) <= len(data)


def test_a_shape_that_is_not_a_solid_is_kept():
    doc, binary = gltf.split_glb(a_toy())
    for mesh in doc["meshes"]:
        accessor = doc["accessors"][mesh["primitives"][0]["indices"]]
        accessor["count"] -= 3  # a triangle missing: the surface has a hole
    data = gltf.join_glb(doc, binary)
    assert triangles(detail.lighten(data, "low")) == triangles(data)


def test_a_model_with_a_texture_has_no_levels():
    files = box()
    data = gltf.pack(files["box.gltf"], files.__getitem__)
    assert not detail.plain(json.loads(json.dumps(gltf.split_glb(data)[0])))
    with pytest.raises(ValueError, match="only its full detail"):
        detail.lighten(data, "low")


def a_toy_pack() -> importer.Manifest:
    return importer.Manifest.model_validate(
        {
            "title": "Toys",
            "author": "Ada",
            "licence": "CC0-1.0",
            "home": "https://example.org",
            "ext": ".glb",
            "real_size": True,
            "own_physics": True,
            "models": [{"name": "toy", "file": "toy", "category": "toy"}],
        }
    )


def test_the_server_gives_each_level_and_compares_candidates(stocked: TestClient, taxonomy):
    from strata_python.clients.taxonomy import Concept, WorldFacts

    taxonomy.put(Concept(99, "toy", world=WorldFacts(measure="h", size_m=99.0, mass_kg=500.0)))
    data = a_toy()
    with db.session() as s:
        assert importer.load(s, "toys", a_toy_pack(), lambda _: data).skipped == []
        assert importer.load(s, "more", a_toy_pack(), lambda _: detail.lighten(data, "low")).skipped == []
    stocked.post("/api/models/5/decision", json={"action": "prefer"})
    levels = stocked.get("/api/models/5").json()["levels"]
    assert [v["level"] for v in levels] == ["full", "medium", "low"]
    assert levels[2]["triangles"] < levels[0]["triangles"]
    assert gltf.Glb(stocked.get("/api/models/5/model.glb", params={"detail": "full"}).content).size == pytest.approx(
        gltf.Glb(data).size
    )  # own_physics packs keep their original dimensions even when Taxonomy has a size for the concept
    for path in ("/api/models/5/model.glb", "/api/v1/models/toy/model.glb"):
        assert triangles(stocked.get(path, params={"detail": "low"}).content) == levels[2]["triangles"]
        assert triangles(stocked.get(path, params={"detail": "full"}).content) == levels[0]["triangles"]
        assert triangles(stocked.get(path).content) == levels[1]["triangles"]  # a viewer is sent medium unasked
    textured = stocked.get("/api/models/1/model.glb")  # no levels: the file as it is, not an error
    assert textured.content == stocked.get("/api/models/1/model.glb", params={"detail": "full"}).content
    for path in ("/api/models/5/still.png", "/api/v1/models/toy/still.png"):
        assert stocked.get(path, params={"detail": "medium"}).content[:4] == b"\x89PNG"
    for path in ("/api/models/5/export", "/api/v1/models/toy/export"):
        assert stocked.get(path, params={"format": "obj", "detail": "low"}).status_code == 200
    assert stocked.get("/api/models/1").json()["levels"] == []  # textured
    assert stocked.get("/api/models/1/model.glb", params={"detail": "low"}).status_code == 400

    stocked.post("/api/models/6/decision", json={"action": "reopen"})
    found = stocked.get("/api/models/5/candidates").json()
    assert [(c["id"], c["status"], c["answers"]) for c in found] == [(5, "approved", True), (6, "candidate", False)]
    things = stocked.get("/api/compare").json()
    assert things[0] == {"name": "toy", "category": "toy", "models": 2, "waiting": 1, "ids": [5, 6]}
    assert [(t["name"], t["models"]) for t in things[1:]] == [("car", 2), ("carrot", 2)]
    stocked.post("/api/models/6/decision", json={"action": "reject"})
    assert [t["name"] for t in stocked.get("/api/compare").json()] == ["car", "carrot"]


def test_what_the_simplifier_does_not_read_is_left_alone():
    doc, binary = gltf.split_glb(a_toy())
    # A sheet with no volume, and nodes placed by a matrix, as some exporters write them.
    doc["nodes"][0]["matrix"] = [2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 1]
    assert triangles(detail.lighten(gltf.join_glb(doc, binary), "low")) < triangles(a_toy())
    flat = gltf.split_glb(a_toy())
    for mesh in flat[0]["meshes"]:
        del mesh["primitives"][0]["attributes"]["NORMAL"]
        accessor = flat[0]["accessors"][mesh["primitives"][0]["indices"]]
        accessor["count"] = 3  # one triangle
    data = gltf.join_glb(*flat)
    assert triangles(detail.lighten(data, "low")) == triangles(data)


def test_a_model_whose_file_is_gone_still_has_a_page(stocked: TestClient):
    for path in (Path(settings.SETTINGS.home()) / "models").rglob("*.glb"):
        path.unlink()
    assert stocked.get("/api/models/1").json()["levels"] == []
