"""Ties the library's things to the words and meanings every strata app shares, kept in strata-taxonomy.

A model keeps the name its pack gave it. What it gains is a meaning (an Open English WordNet id, the same one Etch's
picture of the thing has) and the name Etch knows it by, so another app finds the model by either app's name. Asked
for by hand (`threedee taxonomy load`) and kept here, so nothing waits on strata-taxonomy while answering a request."""

from collections.abc import Sequence
from dataclasses import dataclass, field

from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from strata_python.assets.names import clean_name
from strata_python.assets.store import NOT_NAMES
from strata_python.clients.taxonomy import Found, ListItem, TaxonomyClient, WordList
from strata_python.clients.taxonomy import missing as items_missing

from threedee.library import MODELS
from threedee.models import TAXONOMY, Alias, Concept, Model

KEY_CONCEPTS = "key-concepts"  # strata-taxonomy's list of what a picture or model library should be able to show
NOT_SOLID = ("actions", "describing", "weather")  # its groups that no single model could show


@dataclass
class LoadResult:
    concepts: int = 0
    meanings: int = 0
    names: int = 0
    unknown: list[str] = field(default_factory=list[str])  # things nobody has given a meaning
    taken: list[str] = field(default_factory=list[str])  # names that already mean something else here


def _shared_name(found: Found) -> str:
    """The name Etch has for the same thing, or "" when its picture is of something wider ("lamp" for a street lamp) or
    of one form of it, which would answer the plain name with the wrong model."""
    p = found.picture
    if p is None or p.variant_of or (p.by == "meaning" and p.relation != "exact"):
        return ""
    return clean_name(p.name)


def load(db: Session, client: TaxonomyClient) -> LoadResult:
    """Give every concept its meaning and shared name. Everything is read before anything is written, so a service that
    stops half way changes nothing."""
    answers = [(c, client.find(c.name)) for c in db.scalars(select(Concept).order_by(Concept.id))]
    out = LoadResult(concepts=len(answers))
    db.execute(delete(Alias).where(Alias.source == TAXONOMY))
    for concept, found in answers:
        meaning = found.meaning
        concept.meaning = meaning.id if meaning else ""
        if meaning:
            out.meanings += 1
        else:
            out.unknown.append(concept.name)
        name = _shared_name(found)
        if not name:
            continue
        holder = MODELS.named(db, name)
        if holder is None:
            db.add(Alias(concept_id=concept.id, text=name, source=TAXONOMY))
            db.flush()
            out.names += 1
        elif holder[0].id != concept.id:
            out.taken.append(f"{name!r} already means {holder[0].name}, so {concept.name} does not take it.")
    db.commit()
    return out


def missing(db: Session, wanted: WordList, groups: Sequence[str] = ()) -> tuple[int, tuple[ListItem, ...]]:
    """How many things on the list a model could show, and those that no approved model does. Compared by meaning first,
    so it is only as good as the last `load`. With `groups`, only those."""
    of = [i.fields.get("group", "") for i in wanted.items]
    items = [i for i, g in zip(wanted.items, of, strict=True) if (g in groups if groups else g not in NOT_SOLID)]
    shown = select(Concept).where(Concept.id.in_(select(Model.concept_id).where(Model.status == "approved")))
    held = {c.id: c for c in db.scalars(shown)}
    named = select(Alias).where(Alias.concept_id.in_(held), Alias.source.not_in(NOT_NAMES))
    names = {a.text.lower(): held[a.concept_id].meaning or None for a in db.scalars(named)}
    names |= {c.name.lower(): c.meaning or None for c in held.values()}  # its own name wins over another's alias
    return len(items), items_missing(items, meanings={c.meaning for c in held.values() if c.meaning}, names=names)
