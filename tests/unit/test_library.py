import os

import pytest
from shapes import ENTRIES, a_pack, reader
from sqlalchemy.orm import Session

from threedee import importer, library, settings


def names(db: Session, *args, **kw) -> list[int]:
    return [m.id for m in library.page(db, *args, **kw).items]


@pytest.mark.parametrize(
    ("asked", "variant", "got"),
    [
        ("carrot", None, 1),
        (" Carrot ", None, 1),
        ("carrot", "Chopped", 2),
        ("motor_car", None, 3),
        ("estate car", None, 4),  # an alias can mean a variant
        ("estate car", "", 3),  # unless the caller says which
    ],
)
def test_a_name_finds_its_model(library_db: Session, asked: str, variant: str | None, got: int):
    assert library.find(library_db, asked, variant).id == got


def test_a_name_with_no_model_says_so(library_db: Session):
    with pytest.raises(KeyError, match="no model of 'apple'"):
        library.find(library_db, "apple")
    with pytest.raises(KeyError, match=r"no approved model of 'carrot' \(sliced\)"):
        library.find(library_db, "carrot", "sliced")


def test_a_rejected_model_is_not_answered_with(library_db: Session):
    library.decide(library_db, 1, "rejected")
    assert library.find(library_db, "carrot").id == 2  # better a chopped carrot than none
    library.decide(library_db, 2, "rejected")
    with pytest.raises(KeyError, match="no approved model of 'carrot'"):
        library.find(library_db, "carrot")
    assert library.decide(library_db, 1, "approved").status == "approved"
    assert library.find(library_db, "carrot").id == 1


def test_a_person_chooses_which_model_a_name_gets(library_db: Session):
    importer.load(library_db, "more", a_pack(models=[ENTRIES[0]]), reader())
    assert library.find(library_db, "carrot").id == 1
    assert library.prefer(library_db, 5).preferred
    assert library.find(library_db, "carrot").id == 5
    assert not library.detail(library_db, 1).preferred
    assert library.detail(library_db, 2).preferred  # the chopped one is chosen apart
    library.decide(library_db, 1, "rejected")
    with pytest.raises(ValueError, match="Approve the model"):
        library.prefer(library_db, 1)


def test_search_wants_every_word_somewhere(library_db: Session):
    assert names(library_db) == [1, 2, 3, 4]
    assert names(library_db, "car") == [1, 2, 3, 4]
    assert names(library_db, "chopped carrot") == [2]
    assert names(library_db, "motor") == [3, 4]
    assert names(library_db, "vegetable") == [1, 2]
    assert names(library_db, "100%") == []  # a wildcard is a character
    assert names(library_db, category="vehicle") == [3, 4]
    assert names(library_db, pack="other") == []
    library.decide(library_db, 3, "rejected")
    assert names(library_db, status="rejected") == [3]


def test_pages_follow_the_last_one_held(library_db: Session):
    first = library.page(library_db, limit=3)
    assert ([m.id for m in first.items], first.next) == ([1, 2, 3], "3")
    rest = library.page(library_db, after=3, limit=3)
    assert ([m.id for m in rest.items], rest.next) == ([4], None)


def test_facets_count_what_is_approved(library_db: Session):
    library.decide(library_db, 1, "rejected")
    library.decide(library_db, 2, "rejected")
    f = library.facets(library_db)
    assert (f.models, f.concepts, f.categories) == (2, 1, {"vehicle": 2})
    assert [(p.slug, p.models) for p in f.packs] == [("shapes", 2)]


def test_a_superseded_model_is_history(library_db: Session):
    from shapes import box, pack_files

    importer.load(library_db, "shapes", a_pack(), reader(pack_files() | box("car", {"scale": [1, 9, 1]})))
    with pytest.raises(ValueError, match="newer version"):
        library.decide(library_db, 3, "approved")
    with pytest.raises(KeyError, match="no model 99"):
        library.detail(library_db, 99)


def test_a_still_is_drawn_once_and_a_lost_file_is_said(library_db: Session, monkeypatch: pytest.MonkeyPatch):
    sha = library.sha_of(library_db, 1)
    path = library.still_path(sha)
    drawn = os.stat(path).st_mtime_ns
    os.remove(settings.files().path(sha, ".glb"))
    assert library.still_path(sha) == path
    assert os.stat(path).st_mtime_ns == drawn
    with pytest.raises(KeyError, match="import its pack again"):
        library.glb_path(sha)
