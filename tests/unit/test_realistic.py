import io
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image
from shapes import box
from strata_python.model3d import gltf

from threedee import realistic


def boxed(tmp_path: Path) -> str:
    files = box()
    path = tmp_path / "box.glb"
    path.write_bytes(gltf.pack(files["box.gltf"], files.__getitem__))
    return str(path)


def test_without_blender_it_says_what_to_set(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv(realistic.ENV, raising=False)
    with pytest.raises(ValueError, match=realistic.ENV):
        realistic.draw("box.glb")


def test_a_python_without_bpy_is_reported(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv(realistic.ENV, sys.executable)
    with pytest.raises(ValueError, match="did not draw"):
        realistic.draw(boxed(tmp_path))


def test_the_picture_blender_wrote_is_returned_without_its_veil(monkeypatch: pytest.MonkeyPatch):
    def blender(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:  # Blender is the true external
        veil, shadow, paint = (0, 0, 0, 12), (0, 0, 0, 200), (200, 40, 40, 255)
        im = Image.new("RGBA", (3, 1))
        for x, pixel in enumerate((veil, shadow, paint)):
            im.putpixel((x, 0), pixel)
        im.save(command[3], "PNG")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setenv(realistic.ENV, "python-with-bpy")
    monkeypatch.setattr(subprocess, "run", blender)
    with Image.open(io.BytesIO(realistic.draw("box.glb"))) as im:
        alphas = [im.getpixel((x, 0))[3] for x in range(3)]  # pyright: ignore[reportOptionalSubscript,reportIndexIssue]
    assert alphas == [0, 193, 255]


@pytest.mark.skipif(not os.environ.get(realistic.ENV), reason=f"needs Blender; set {realistic.ENV} to run it")
def test_blender_draws_it(tmp_path: Path):
    assert realistic.draw(boxed(tmp_path), 64)[:4] == b"\x89PNG"
