"""The library's records: SQLAlchemy models, migrated by Alembic (`src/threedee/migrations/`, declared in `strata-db.toml`).

- `packs`: where models came from, with the maker and the licence each use has to respect.
- `concepts`: what a model shows, only as a reference to strata-taxonomy, which holds the names, variants and meaning
  every strata app shares, so one word finds a picture there and a model here.
- `models`: one immutable GLB of a concept, kept on disk under its hash (`settings.files`).
- `decisions`: what was decided about a model, and by whom.

The columns every library of assets has, and what is done with them, are `strata_python.assets.store`'s.

Each model change comes with a reviewed revision (`uv run strata-db revision -m "..."`), and `uv run strata-db check`
(CI) fails when they disagree. Types stay generic so the same code runs on SQLite and on the shared Postgres."""

from sqlalchemy import Boolean, Float, ForeignKey, Integer, MetaData, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedAsDataclass, mapped_column
from strata_python.assets.referenced import RefRow
from strata_python.assets.store import AssetRow, DecisionRow
from strata_python.db import NAMING_CONVENTION


class Base(MappedAsDataclass, DeclarativeBase):
    # Written out rather than `make_base()`: ty refuses a function's result as a base class. The shared naming convention
    # gives every constraint the same name on every app and engine, so migrations never drift on a name.
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Pack(Base):
    """A set of models published together, at the revision last imported."""

    __tablename__ = "packs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, init=False)
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    author: Mapped[str] = mapped_column(String(120))
    licence: Mapped[str] = mapped_column(String(40))  # an SPDX id: "CC0-1.0"
    home: Mapped[str] = mapped_column(String(300))
    revision: Mapped[str] = mapped_column(String(80))


class Concept(RefRow, Base):
    """Which thing models show, as strata-taxonomy's id for it. Its names, variants, category and meaning are there."""

    __tablename__ = "concepts"


class Model(AssetRow, Base, kw_only=True):
    """One GLB of a concept. The file and what was measured in it never change; `status` and `preferred` do. `tags` is
    how it differs from the plain thing ("chopped"), nothing for the plain thing; `source_ref` is its name in its pack.
    Ids grow and are never reused, so a URL with an id always means the same bytes: hence AUTOINCREMENT on SQLite."""

    __tablename__ = "models"
    __table_args__ = (
        UniqueConstraint("pack_id", "source_ref", "sha256", name="uq_models_pack_source_sha"),
        {"sqlite_autoincrement": True},
    )

    pack_id: Mapped[int] = mapped_column(ForeignKey("packs.id"), index=True)
    sha256: Mapped[str] = mapped_column(String(64), index=True)  # of the file, which is named by it
    author: Mapped[str] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(300))  # a page where a person can check where it came from
    size_bytes: Mapped[int] = mapped_column(Integer)
    triangles: Mapped[int] = mapped_column(Integer)
    # In the file's units, which glTF calls metres; `real_size` says whether the maker meant it.
    width: Mapped[float] = mapped_column(Float)
    height: Mapped[float] = mapped_column(Float)
    depth: Mapped[float] = mapped_column(Float)
    real_size: Mapped[bool] = mapped_column(Boolean)


class Decision(DecisionRow, Base):
    """What a person, or an import that brought a newer version, decided about a model."""

    __tablename__ = "decisions"

    asset_id: Mapped[int] = mapped_column(ForeignKey("models.id", ondelete="CASCADE"), index=True)


class Sound(Base, kw_only=True):
    """A sound a thing makes when it does one of the game actions ("death": its groan), for every model of the thing. A
    person adds it, having listened, so there is no candidate state. The file is named by its hash, like a model's."""

    __tablename__ = "sounds"
    __table_args__ = (UniqueConstraint("concept_id", "action", "at", "sha256", name="uq_sounds_use"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, init=False)
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id"), index=True)
    action: Mapped[str] = mapped_column(String(20))
    at: Mapped[float] = mapped_column(Float)  # seconds into the movement
    sha256: Mapped[str] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(String(300))  # the model and prompt, or the recording's page and author
    licence: Mapped[str] = mapped_column(String(80))
