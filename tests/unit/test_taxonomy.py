"""The words are strata-taxonomy's: what a pack tells it, what it says wins, and what happens without it."""

import pytest
from fastapi.testclient import TestClient
from shapes import ENTRIES, a_pack, reader
from sqlalchemy.orm import Session
from strata_python.clients.taxonomy import Concept, ConceptName
from strata_python.clients.taxonomy_memory import MemoryTaxonomy

from threedee import cli, importer, library


def test_a_model_is_filed_under_the_thing_already_known(db_session: Session, taxonomy: MemoryTaxonomy):
    taxonomy.put(Concept(7, "automobile", meaning="car-n", names=(ConceptName("car"),)))
    assert importer.load(db_session, "shapes", a_pack(), reader()).skipped == []
    car = library.find(db_session, "car")
    assert (car.name, car.meaning) == ("automobile", "car-n")
    assert {"car", "motor car"} <= set(car.aliases)
    assert taxonomy.held[7].category == "vehicle"  # a blank filled from the pack


def test_a_name_that_means_something_else_is_left_and_told(db_session: Session, taxonomy: MemoryTaxonomy):
    taxonomy.put(Concept(1, "tram", names=(ConceptName("motor car"),)))
    skipped = importer.load(db_session, "shapes", a_pack(), reader()).skipped
    assert any("'motor car' already means tram" in line for line in skipped)


def test_a_name_that_stands_for_a_variant_tags_the_model(db_session: Session, taxonomy: MemoryTaxonomy):
    taxonomy.put(Concept(1, "carrot", names=(ConceptName("baby carrot", "small", "catalogue"),)))
    entry = ENTRIES[0].model_copy(update={"name": "baby carrot"})
    importer.load(db_session, "more", a_pack(models=[entry]), reader())
    assert library.find(db_session, "carrot", "small").name == "carrot"


def test_without_the_service_a_new_process_says_so(stocked: TestClient, taxonomy: MemoryTaxonomy):
    taxonomy.down = True
    library.VOCABULARY.use(taxonomy)  # as a process that has read nothing yet
    assert stocked.get("/api/v1/models/car/meta").status_code == 503
    with pytest.raises(SystemExit, match="strata-taxonomy did not answer"):
        cli.main(["search", "car"])
