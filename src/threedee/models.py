"""The library's records: SQLAlchemy models, migrated by Alembic (`src/threedee/migrations/`, declared in `strata-db.toml`).

- `packs`: where models came from, with the maker and the licence each use has to respect.
- `concepts` and `aliases`: what a model shows, by the names people ask for. The names are Etch's (one concept per
  thing, synonyms as aliases, "sliced" as a variant), so one word finds a picture there and a model here.
- `models`: one immutable GLB of a concept, kept on disk under its hash (`settings.files`).
- `decisions`: what was decided about a model, and by whom.

The columns every library of assets has, and what is done with them, are `strata_python.assets.store`'s.

Each model change comes with a reviewed revision (`uv run strata-db revision -m "..."`), and `uv run strata-db check`
(CI) fails when they disagree. Types stay generic so the same code runs on SQLite and on the shared Postgres."""

from sqlalchemy import Boolean, Float, ForeignKey, Integer, MetaData, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedAsDataclass, mapped_column
from strata_python.assets.store import AliasRow, AssetRow, ConceptRow, DecisionRow
from strata_python.db import NAMING_CONVENTION

TAXONOMY = "taxonomy"  # the source of a name strata-taxonomy gave; a pack's own names always win over one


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


class Concept(ConceptRow, Base):
    """What a model shows, by the name it is asked for: lower case, singular, British ("bin lorry"). `tags` are words its
    packs file it under ("vegetable"), for search."""

    __tablename__ = "concepts"

    # What it is in Open English WordNet ("oewn-02961779-n"), as strata-taxonomy says: the id every strata app shares.
    # Empty until `threedee taxonomy load`, and for a thing it does not know.
    meaning: Mapped[str] = mapped_column(String(40), default="", server_default="", index=True)


class Alias(AliasRow, Base):
    """Another name for a concept. A text means one concept only, so a lookup never has to choose. One can stand for a
    variant: "double bed" is a bed, tagged double. `source` is "pack", or `TAXONOMY` for what a load gave and replaces."""

    __tablename__ = "aliases"
    __table_args__ = (UniqueConstraint("text", name="uq_aliases_text"),)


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
