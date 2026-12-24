"""Finding models: by name for an app that wants one, by search for a person looking through them; and what a person
decides about one. Functions take the caller's `Session` and answer `ApiModel`s, which the routes declare."""

import datetime
import os
from typing import Literal

from sqlalchemy import Select, case, exists, func, or_, select
from sqlalchemy.orm import Session
from strata_python.contracts import ApiModel, Page
from strata_python.db.writes import lock_row
from strata_python.files import write_bytes_atomic

from threedee import gltf, settings, thumbs
from threedee.models import Alias, Concept, Model, Pack

Status = Literal["candidate", "approved", "rejected", "superseded"]
Decision = Literal["approved", "rejected"]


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


def clean_name(text: str) -> str:
    """A name as it is stored: lower case, single spaces."""
    return " ".join((text or "").lower().replace("_", " ").split())


def named(db: Session, text: str) -> tuple[Concept, str] | None:
    """The concept a name or alias means, and the variant the alias asks for ("double bed": bed, double)."""
    key = clean_name(text)
    concept = db.scalar(select(Concept).where(Concept.name == key))
    if concept is not None:
        return concept, ""
    alias = db.scalar(select(Alias).where(Alias.text == key))
    if alias is None:
        return None
    return db.get_one(Concept, alias.concept_id), alias.variant


def find(db: Session, name: str, variant: str | None = None) -> ModelDetail:
    """The model an app gets for a name. A named variant must exist; without one, the plain thing, else whichever there
    is. KeyError (a 404) when there is none, so the caller can use a picture instead."""
    found = named(db, name)
    if found is None:
        raise KeyError(f"There is no model of {clean_name(name)!r}.")
    concept, meant = found
    wanted = clean_name(variant) if variant is not None else meant
    q = select(Model).where(Model.concept_id == concept.id, Model.status == "approved")
    if wanted:
        q = q.where(Model.variant == wanted)
    row = db.scalar(q.order_by(case((Model.variant == wanted, 0), else_=1), Model.preferred.desc(), Model.id).limit(1))
    if row is None:
        raise KeyError(f"There is no approved model of {concept.name!r}{f' ({wanted})' if wanted else ''}.")
    return detail(db, row.id)


def _matching(q: str, category: str, pack: str, status: Status) -> Select[Model, Concept, Pack]:
    s = select(Model, Concept, Pack).join(Concept, Concept.id == Model.concept_id).join(Pack, Pack.id == Model.pack_id)
    s = s.where(Model.status == status)
    if category:
        s = s.where(Concept.category == category)
    if pack:
        s = s.where(Pack.slug == pack)
    for word in clean_name(q).split():  # every word somewhere: "red car", "chopped carrot"
        # An alias that means one variant ("double bed") finds that one, not every bed.
        said = exists().where(
            Alias.concept_id == Concept.id,
            Alias.variant.in_(("", Model.variant)),
            Alias.text.contains(word, autoescape=True),
        )
        places = (Concept.name, Concept.category, Model.variant, Model.tags)
        s = s.where(or_(*(c.contains(word, autoescape=True) for c in places), said))
    return s


def _summary(m: Model, c: Concept, p: Pack) -> ModelSummary:
    return ModelSummary(id=m.id, name=c.name, variant=m.variant, category=c.category, status=_status(m), pack=p.slug)


def _status(m: Model) -> Status:
    known: dict[str, Status] = {
        "candidate": "candidate",
        "approved": "approved",
        "rejected": "rejected",
        "superseded": "superseded",
    }
    return known[m.status]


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
    s = _matching(q, category, pack, status).order_by(Model.id).limit(limit + 1)
    if after is not None:
        s = s.where(Model.id > after)
    rows = [_summary(m, c, p) for m, c, p in db.execute(s)]
    return Page[ModelSummary](items=rows[:limit], next=str(rows[limit - 1].id) if len(rows) > limit else None)


def _get(db: Session, model_id: int) -> Model:
    row = db.get(Model, model_id)
    if row is None:
        raise KeyError(f"There is no model {model_id}.")
    return row


def detail(db: Session, model_id: int) -> ModelDetail:
    m = _get(db, model_id)
    c, p = db.get_one(Concept, m.concept_id), db.get_one(Pack, m.pack_id)
    # SQLite keeps no zone, so its times come back naive; Postgres's in the session's zone. Both are answered in UTC.
    at = m.created
    return ModelDetail(
        **_summary(m, c, p).model_dump(),
        aliases=list(db.scalars(select(Alias.text).where(Alias.concept_id == c.id).order_by(Alias.text))),
        meaning=c.meaning,
        tags=m.tags.split(),
        preferred=m.preferred,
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
        created=at.replace(tzinfo=datetime.UTC) if at.tzinfo is None else at.astimezone(datetime.UTC),
    )


def facets(db: Session) -> Facets:
    approved = Model.status == "approved"
    per_category = (
        select(Concept.category, func.count())
        .join(Model, Model.concept_id == Concept.id)
        .where(approved)
        .group_by(Concept.category)
        .order_by(Concept.category)
    )
    per_pack = select(Pack, func.count(Model.id)).outerjoin(Model, (Model.pack_id == Pack.id) & approved)
    categories = {str(name): n for name, n in db.execute(per_category)}
    return Facets(
        models=sum(categories.values()),
        concepts=db.scalar(select(func.count(Model.concept_id.distinct())).where(approved)) or 0,
        categories=categories,
        packs=[
            PackOut(slug=p.slug, title=p.title, author=p.author, licence=p.licence, home=p.home, models=n)
            for p, n in db.execute(per_pack.group_by(Pack.id).order_by(Pack.title))
        ],
    )


def decide(db: Session, model_id: int, status: Decision) -> ModelDetail:
    """A person approves or rejects a model. A superseded one is history: its replacement is what to decide on."""
    row = _get(db, model_id)
    lock_row(db, Model, model_id)
    if row.status == "superseded":
        raise ValueError("A newer version replaced this model; decide on that one.")
    row.status = status
    db.commit()
    return detail(db, model_id)


def prefer(db: Session, model_id: int) -> ModelDetail:
    """Make this the model its name (and variant) is answered with."""
    row = _get(db, model_id)
    if row.status != "approved":
        raise ValueError("Approve the model before choosing it for its name.")
    lock_row(db, Concept, row.concept_id)  # two choices at once would otherwise leave two
    for m in db.scalars(select(Model).where(Model.concept_id == row.concept_id, Model.variant == row.variant)):
        m.preferred = m.id == model_id
    db.commit()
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
