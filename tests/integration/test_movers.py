"""Every moving model in the `movers` pack still builds and passes its own checks with today's kit."""

import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_the_movers_build_and_are_the_packs_files(tmp_path: Path):
    ran = subprocess.run(
        [sys.executable, str(ROOT / "movers/build.py"), str(tmp_path)], capture_output=True, text=True, check=False
    )
    assert ran.returncode == 0, ran.stdout
    listed = tomllib.loads((ROOT / "src/threedee/packs/movers.toml").read_text("utf-8"))["models"]
    assert sorted(p.stem for p in tmp_path.glob("*.glb")) == sorted(m["file"] for m in listed)
