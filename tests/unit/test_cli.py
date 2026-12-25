import json
from pathlib import Path

import pytest
from shapes import a_pack, pack_files

from threedee import cli, importer
from threedee.server import app as server_app


@pytest.fixture
def checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, db_env: str) -> str:
    """A checkout of the test pack, which is the only pack there is."""
    monkeypatch.setattr(importer, "packs", lambda: {"shapes": a_pack()})
    folder = tmp_path / "checkout" / "models"
    folder.mkdir(parents=True)
    for name, data in pack_files().items():
        (folder / name).write_bytes(data)
    return str(tmp_path / "checkout")


def test_packs_are_listed(capsys: pytest.CaptureFixture[str]):
    assert cli.main(["packs"]) == 0
    assert "KayKit Furniture Bits, by Kay Lousberg" in capsys.readouterr().out


def test_import_then_find_and_take_a_model(checkout: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    assert cli.main(["search"]) == 0
    assert "(none)" in capsys.readouterr().out
    assert cli.main(["import", "shapes", "--folder", checkout]) == 0
    assert "shapes: 4 added, 0 replaced, 0 already there" in capsys.readouterr().out
    assert cli.main(["search", "chopped", "carrot"]) == 0
    assert "#2    carrot (chopped)" in capsys.readouterr().out
    assert cli.main(["get", "estate car"]) == 0
    assert json.loads(capsys.readouterr().out)["id"] == 4
    out = tmp_path / "car.glb"
    assert cli.main(["get", "car", "-o", str(out)]) == 0
    assert out.read_bytes()[:4] == b"glTF"
    with pytest.raises(SystemExit, match="no model of 'apple'"):
        cli.main(["get", "apple"])


def test_import_says_what_it_could_not_do(checkout: str, capsys: pytest.CaptureFixture[str]):
    (Path(checkout) / "models" / "car.gltf").write_bytes(b"{}")
    assert cli.main(["import", "--folder", checkout]) == 1
    assert "skipped car: The model has no triangles to draw." in capsys.readouterr().err
    with pytest.raises(SystemExit, match="no pack 'nope'; the packs are shapes"):
        cli.main(["import", "nope"])


def test_a_folder_is_one_packs(monkeypatch: pytest.MonkeyPatch):
    with pytest.raises(SystemExit, match="name the one pack"):
        cli.main(["import", "--folder", "."])


def test_import_reads_github_unless_told_otherwise(checkout: str, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(importer, "from_github", lambda m: importer.from_folder(m, checkout))
    assert cli.main(["import"]) == 0


def test_doctor_serve_and_openapi(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    assert cli.main(["doctor"]) == 0
    assert "numpy" in capsys.readouterr().out
    called: list[list[str]] = []
    monkeypatch.setattr(server_app, "main", lambda argv: called.append(argv))
    assert cli.main(["serve", "--host", "0.0.0.0", "--port", "9000"]) == 0
    assert called == [["--host", "0.0.0.0", "--port", "9000"]]
    out = tmp_path / "openapi.json"
    assert cli.main(["openapi", "-o", str(out)]) == 0
    assert '"/api/v1/models/{name}/meta"' in out.read_text(encoding="utf8")


def test_a_model_is_written_out_for_quake(checkout: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    assert cli.main(["import", "shapes", "--folder", checkout]) == 0
    assert cli.main(["export", "car", "--kind", "player", "-o", str(tmp_path / "baseq2")]) == 0
    assert (tmp_path / "baseq2" / "players" / "car" / "tris.md2").is_file()
    assert "198 frames" in capsys.readouterr().out
    out = tmp_path / "car.zip"
    assert cli.main(["export", "car", "--format", "obj", "--as", "beetle", "-o", str(out)]) == 0
    assert out.is_file()
    # Matched on what was said, so a flag the parser stopped knowing cannot pass as a refusal.
    for wrong, said in (
        (["apple"], "apple"),
        (["car", "--clip", "run"], "--clip"),
        (["car", "--clip", "run=Fly"], "Fly"),
        (["car", "--like", "gone.md2"], "gone.md2"),
    ):
        capsys.readouterr()
        with pytest.raises(SystemExit) as stopped:
            cli.main(["export", *wrong, "-o", str(out)])
        refusal = f"{stopped.value}{capsys.readouterr().err}"
        assert said in refusal
        assert "unrecognized arguments" not in refusal


def test_a_picture_in_a_look(checkout: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("THREEDEE_BLENDER_PYTHON", raising=False)
    assert cli.main(["import", "shapes", "--folder", checkout]) == 0
    out = tmp_path / "car.png"
    assert cli.main(["picture", "car", "--look", "flat", "-o", str(out)]) == 0
    assert out.read_bytes()[:4] == b"\x89PNG"
    with pytest.raises(SystemExit, match="Blender"):
        cli.main(["picture", "car", "--look", "realistic", "-o", str(out)])
