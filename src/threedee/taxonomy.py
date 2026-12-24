"""Ties the library's things to the words and meanings every strata app shares, kept in strata-taxonomy.

A model keeps the name its pack gave it. What it gains is a meaning (an Open English WordNet id, the same one Etch's
picture of the thing has) and the name Etch knows it by, so another app finds the model by either app's name. Asked
for by hand (`threedee taxonomy load`) and kept here, so nothing waits on strata-taxonomy while answering a request."""

from dataclasses import dataclass, field

from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from strata_python.assets.names import clean_name
from strata_python.clients.taxonomy import Found, TaxonomyClient

from threedee.library import MODELS
from threedee.models import TAXONOMY, Alias, Concept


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
