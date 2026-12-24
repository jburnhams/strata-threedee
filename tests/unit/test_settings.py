from pathlib import Path

import pytest

from threedee import settings


def test_the_files_follow_the_home_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("THREEDEE_HOME", str(tmp_path))
    sha = settings.files().put(b"a model", ".glb")
    assert (tmp_path / "models" / sha[:2] / f"{sha}.glb").read_bytes() == b"a model"
    assert settings.stills() == str(tmp_path / "stills")
