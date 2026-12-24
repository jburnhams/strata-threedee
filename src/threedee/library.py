"""Finding models: by name for an app that wants one, by search for a person looking through them; and what a person
decides about one. Functions take the caller's `Session` and answer `ApiModel`s, which the routes declare."""

import datetime
import os
from typing import Literal, cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from strata_python.assets.store import AssetLibrary, DecisionOut, Status, as_utc
from strata_python.contracts import ApiModel, Page
from strata_python.files import write_bytes_atomic

from threedee import gltf, settings, thumbs
from threedee.models import Alias, Concept, Decision, Model, Pack

Action = Literal["approve", "reject", "reopen", "prefer"]

# Finding, searching and deciding, as Etch does it. One version of a pack's file is in use at a time; two packs' chairs
# are both approved, and a person prefers one.
MODELS = AssetLibrary(Concept, Alias, Model, Decision, noun="model", slot=(Model.pack_id, Model.source_ref))


class ModelSummary(ApiModel):
    """A model in a list. Its file and its still are at `/api/models/{id}/model.glb` and `/api/models/{id}/still.png`."""

    id: int
    name: str
    variant: str
    category: str
    status: Status
    pack: str


class ModelDetail(ModelSummary):
    """One model with where it came from and what is in it."""

    aliases: list[str]
    meaning: str  # an Open English WordNet id, the same one in every strata app; empty when nobody has said
    tags: list[str]
    preferred: bool
    answers: bool  # whether an app that asks for its name (and variant) is given this one
    sha256: str
    size_bytes: int
    triangles: int
    width: float
    height: float
    depth: float
    real_size: bool
    author: str
    source: str
    pack_title: str
    licence: str
    created: datetime.datetime
    decisions: list[DecisionOut]


class PackOut(ApiModel):
    slug: str
    title: str
    author: str
    licence: str
    home: str
    models: int


class Facets(ApiModel):
    """What the library holds, for its filters. Counts are of approved models."""

    models: int
    concepts: int
    categories: dict[str, int]
    packs: list[PackOut]


def find(db: Session, name: str, variant: str = "") -> ModelDetail:
    """The model an app gets for a name, and for a variant of it when it asks for one. KeyError (a 404) when there is
    none, so the caller can use a picture instead."""
    return detail(db, MODELS.find(db, name, [variant]).id)


def variant_words(tags: str) -> str:
    """A model's variant as a person reads it, and as `find` takes it: "with cushions"."""
    return tags.replace("-", " ")


def _summary(m: Model, c: Concept, p: Pack) -> ModelSummary:
    return ModelSummary(
        id=m.id,
        name=c.name,
        variant=variant_words(m.tags),
        category=c.category,
        status=cast("Status", m.status),
        pack=p.slug,
    )


def page(
    db: Session,
    q: str = "",
    category: str = "",
    pack: str = "",
    status: Status = "approved",
    after: int | None = None,
    limit: int = 60,
) -> Page[ModelSummary]:
    """One page of the library, in the order models came in, after the one with id `after`."""
    s = select(Model, Concept, Pack).join(Concept, Concept.id == Model.concept_id).join(Pack, Pack.id == Model.pack_id)
    s = s.where(Model.status == status)
    if category:
        s = s.where(Concept.category == category)
    if pack:
        s = s.where(Pack.slug == pack)
    return MODELS.page(db, MODELS.matching(s, q), make=lambda row: _summary(*row), after=after, limit=limit)


def _get(db: Session, model_id: int) -> Model:
    row = db.get(Model, model_id)
    if row is None:
        raise KeyError(f"There is no model {model_id}.")
    return row


def detail(db: Session, model_id: int) -> ModelDetail:
    m = _get(db, model_id)
    c, p = db.get_one(Concept, m.concept_id), db.get_one(Pack, m.pack_id)
    given = MODELS.best(db, c, m.tags)
    return ModelDetail(
        **_summary(m, c, p).model_dump(),
        aliases=list(db.scalars(select(Alias.text).where(Alias.concept_id == c.id).order_by(Alias.text))),
        meaning=c.meaning,
        tags=c.tags.split(),
        preferred=m.preferred,
        answers=given is not None and given.id == m.id,
        sha256=m.sha256,
        size_bytes=m.size_bytes,
        triangles=m.triangles,
        width=m.width,
        height=m.height,
        depth=m.depth,
        real_size=m.real_size,
        author=m.author,
        source=m.source,
        pack_title=p.title,
        licence=p.licence,
        created=as_utc(m.created),
        decisions=MODELS.decisions(db, m.id),
    )


def facets(db: Session) -> Facets:
    approved = Model.status == "approved"
    per_pack = select(Pack, func.count(Model.id)).outerjoin(Model, (Model.pack_id == Pack.id) & approved)
    categories = {c.name: c.count for c in MODELS.counts(db, Concept.category, approved)}
    return Facets(
        models=sum(categories.values()),
        concepts=db.scalar(select(func.count(Model.concept_id.distinct())).where(approved)) or 0,
        categories=categories,
        packs=[
            PackOut(slug=p.slug, title=p.title, author=p.author, licence=p.licence, home=p.home, models=n)
            for p, n in db.execute(per_pack.group_by(Pack.id).order_by(Pack.title))
        ],
    )


def decide(db: Session, model_id: int, action: Action, note: str = "") -> ModelDetail:
    """A person approves, rejects or reopens a model, or prefers it: gives it for its name."""
    if action == "prefer":
        MODELS.prefer(db, model_id)
    else:
        {"approve": MODELS.approve, "reject": MODELS.reject, "reopen": MODELS.reopen}[action](db, model_id, note)
    return detail(db, model_id)


def glb_path(sha256: str) -> str:
    """The model's file. KeyError (a 404) when the record outlived it: the folder was not restored with the database."""
    path = settings.files().path(sha256, ".glb")
    if not os.path.isfile(path):
        raise KeyError("The model's file is not in the library's folder; import its pack again.")
    return path


def still_path(sha256: str) -> str:
    """The model's thumbnail, drawn the first time it is asked for."""
    path = os.path.join(settings.stills(), f"{sha256}-v{thumbs.VERSION}.png")
    if not os.path.isfile(path):
        with open(glb_path(sha256), "rb") as f:
            write_bytes_atomic(path, thumbs.draw(gltf.Glb(f.read())))
    return path


def sha_of(db: Session, model_id: int) -> str:
    return _get(db, model_id).sha256
