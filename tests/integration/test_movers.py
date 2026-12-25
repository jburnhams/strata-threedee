"""Every moving model in the `movers` pack still builds and passes its own checks with today's kit."""

import subprocess
import sys
import tomllib
from pathlib import Path

from strata_python.model3d import gltf

from threedee import detail

ROOT = Path(__file__).resolve().parents[2]


def test_the_movers_build_and_are_the_packs_files(tmp_path: Path):
    ran = subprocess.run(
        [sys.executable, str(ROOT / "movers/build.py"), str(tmp_path)], capture_output=True, text=True, check=False
    )
    assert ran.returncode == 0, ran.stdout
    listed = tomllib.loads((ROOT / "src/threedee/packs/movers.toml").read_text("utf-8"))["models"]
    assert sorted(p.stem for p in tmp_path.glob("*.glb")) == sorted(m["file"] for m in listed)
    for model in tmp_path.glob("*.glb"):
        data = model.read_bytes()
        full, medium, low = (shapes(b) for b in (data, detail.lighten(data, "medium"), detail.lighten(data, "low")))
        assert all(f >= m >= c for f, m, c in zip(full, medium, low, strict=True)), model.stem
        sizes = [len(data), len(detail.lighten(data, "medium")), len(detail.lighten(data, "low"))]
        assert sizes == sorted(sizes, reverse=True), model.stem


def shapes(data: bytes) -> list[int]:
    """Each shape's triangles."""
    doc = gltf.Glb(data).doc
    return [sum(doc["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"]) for m in doc["meshes"]]
