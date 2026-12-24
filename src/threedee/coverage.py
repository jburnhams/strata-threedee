"""What the library still lacks, against strata-taxonomy's `key-concepts`: the things a picture or model library
should cover, graded by level (1 the most basic). Read only; nothing here is kept."""

from collections import Counter
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session
from strata_python.clients.taxonomy import ListItem

from threedee.library import MODELS
from threedee.models import Concept, Model

LIST = "key-concepts"


@dataclass
class Count:
    covered: int = 0
    total: int = 0


@dataclass
class Coverage:
    levels: dict[int, Count] = field(default_factory=dict[int, Count])
    missing: dict[str, list[str]] = field(default_factory=dict[str, list[str]])  # words by group, in the list's order


def _meanings(db: Session) -> set[str]:
    """The meanings of the things that have an approved model."""
    approved = select(Model.concept_id).where(Model.status == "approved")
    return set(db.scalars(select(Concept.meaning).where(Concept.id.in_(approved), Concept.meaning != "")))


def _answers(db: Session, word: str) -> bool:
    """Whether an app asking for the word is given a model, by the same rule as `get`."""
    try:
        MODELS.find(db, word)
    except KeyError:
        return False
    return True


def measure(db: Session, items: tuple[ListItem, ...], level: int | None = None) -> Coverage:
    """Which of the list's items (all, or one level's) have a model: of the same meaning, or answering to the word."""
    meanings = _meanings(db)
    covered, total = Counter[int](), Counter[int]()
    out = Coverage()
    for item in items:
        at = int(item.fields["level"])
        if level is not None and at != level:
            continue
        total[at] += 1
        if item.meaning in meanings or _answers(db, item.label):
            covered[at] += 1
        else:
            out.missing.setdefault(item.fields["group"], []).append(item.label)
    out.levels = {at: Count(covered[at], total[at]) for at in sorted(total)}
    return out
