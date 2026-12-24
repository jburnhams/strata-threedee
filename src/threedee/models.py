"""The library's records: SQLAlchemy models, migrated by Alembic (`src/threedee/migrations/`, declared in `strata-db.toml`).

- `packs`: where models came from, with the maker and the licence each use has to respect.
- `concepts` and `aliases`: what a model shows, by the names people ask for. The names are Etch's (one concept per
  thing, synonyms as aliases, "sliced" as a variant), so one word finds a picture there and a model here.
- `models`: one immutable GLB of a concept, kept on disk under its hash (`settings.files`).

Each model change comes with a reviewed revision (`uv run strata-db revision -m "..."`), and `uv run strata-db check`
(CI) fails when they disagree. Types stay generic so the same code runs on SQLite and on the shared Postgres."""

import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, MetaData, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedAsDataclass, mapped_column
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


class Concept(Base):
    """What a model shows, by the name it is asked for: lower case, singular, British ("bin lorry")."""

    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, init=False)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    category: Mapped[str] = mapped_column(String(40), index=True)
    # What it is in Open English WordNet ("oewn-02961779-n"), as strata-taxonomy says: the id every strata app shares.
    # Empty until `threedee taxonomy load`, and for a thing it does not know.
    meaning: Mapped[str] = mapped_column(String(40), default="", server_default="", index=True)


class Alias(Base):
    """Another name for a concept. A text means one concept only, so a lookup never has to choose."""

    __tablename__ = "aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, init=False)
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(String(120), unique=True)
    # "double bed" is a bed, and the double one: the alias then finds that variant.
    variant: Mapped[str] = mapped_column(String(60), default="")
    # Who says so: "pack" (its manifest) or "taxonomy", whose names are replaced as a whole on each load.
    source: Mapped[str] = mapped_column(String(20), default="pack", server_default="pack")


class Model(Base):
    """One GLB of a concept. The file and what was measured in it never change; `status` and `preferred` do. Ids grow
    and are never reused, so a URL with an id always means the same bytes: hence AUTOINCREMENT on SQLite."""

    __tablename__ = "models"
    __table_args__ = (
        UniqueConstraint("pack_id", "source_ref", "sha256", name="uq_models_pack_source_sha"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, init=False)
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id"), index=True)
    pack_id: Mapped[int] = mapped_column(ForeignKey("packs.id"), index=True)
    source_ref: Mapped[str] = mapped_column(String(200))  # the file's name in its pack
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    variant: Mapped[str] = mapped_column(
        String(60)
    )  # how it differs from the plain thing: "sliced"; "" is the plain thing
    tags: Mapped[str] = mapped_column(String(200))  # space-separated words, for search
    author: Mapped[str] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(300))  # a page where a person can check where it came from
    status: Mapped[str] = mapped_column(String(20), index=True)  # candidate, approved, rejected or superseded
    preferred: Mapped[bool] = mapped_column(Boolean)  # what the concept's name (and variant) is answered with
    size_bytes: Mapped[int] = mapped_column(Integer)
    triangles: Mapped[int] = mapped_column(Integer)
    # In the file's units, which glTF calls metres; `real_size` says whether the maker meant it.
    width: Mapped[float] = mapped_column(Float)
    height: Mapped[float] = mapped_column(Float)
    depth: Mapped[float] = mapped_column(Float)
    real_size: Mapped[bool] = mapped_column(Boolean)
    created: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True))
