"""User settings: one JSON file, `~/.threedee/settings.json` (the folder moves with the THREEDEE_HOME environment variable).

One thing to choose: `quake2_palette`, where the owner's copy of Quake 2's palette is (see `export`). The file
handling, precedence and the `GET`/`PUT /api/settings` routes are
[strata_python.settings](https://github.com/jburnhams/strata-python)."""

import os

from strata_python.files import BlobStore
from strata_python.settings import Setting, Settings, absolute_path

SETTINGS = Settings(
    "threedee",
    # pics/colormap.pcx, or the .pak holding it; empty: an exported skin carries a palette of its own.
    [Setting("quake2_palette", default=lambda: "", normalise=lambda v: absolute_path(v) if v.strip() else "")],
)


def files() -> BlobStore:
    """The models' GLB files, named by their SHA-256. On disk rather than in the database (they are megabytes, and a
    browser streams them) and never in git (the repository is public and code only). Read each time, so a test's
    THREEDEE_HOME is followed."""
    return BlobStore(os.path.join(SETTINGS.home(), "models"))


def stills() -> str:
    """The folder of drawn thumbnails and lighter copies: a cache, remade from the models whenever a file is missing."""
    return os.path.join(SETTINGS.home(), "stills")
