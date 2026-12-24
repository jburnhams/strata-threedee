"""User settings: one JSON file, `~/.threedee/settings.json` (the folder moves with the THREEDEE_HOME environment variable).

There is nothing to choose yet: the declaration names the home folder, the variables and the database file. The file
handling, precedence and the `GET`/`PUT /api/settings` routes are
[strata_python.settings](https://github.com/jburnhams/strata-python)."""

import os

from strata_python.files import BlobStore
from strata_python.settings import Settings

SETTINGS = Settings("threedee", [])


def files() -> BlobStore:
    """The models' GLB files, named by their SHA-256. On disk rather than in the database (they are megabytes, and a
    browser streams them) and never in git (the repository is public and code only). Read each time, so a test's
    THREEDEE_HOME is followed."""
    return BlobStore(os.path.join(SETTINGS.home(), "models"))


def stills() -> str:
    """The folder of drawn thumbnails: a cache, remade from the models whenever a file is missing."""
    return os.path.join(SETTINGS.home(), "stills")
