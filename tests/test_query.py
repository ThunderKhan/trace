from decimal import Decimal
from importlib.resources import files

import duckdb
import pytest

from trace_clinical.contracts import PRESET, QuerySpec
from trace_clinical.query import qualifying_membership, supports_query
from trace_clinical.release import release_query


def seed(db, n=10):
    """Hand-labeled normalized synthetic records; each nonmember fails a distinct rule."""
    db.execute(files("trace_clinical").joinpath("schema.sql").read_text())
    ids = {f"PSEUDO-TEST-{i}" for i in range(n)}
    keys = sorted(ids) + ["early", "equal", "same", "split", "other_dx", "other_drug", "leap"]
    for i, key in enumerate(keys, 1):
        born = "2004-02-29" if key == "leap" else "2000-01-02"
        start = "2022-02-28" if key == "leap" else "2018-01-02"
        code = "99999" if key == "other_dx" else "44054006"
        ingredient = "aspirin" if key == "other_drug" else "metformin"
        db.execute("INSERT INTO patients VALUES (?,?)", [key, born])
        db.execute("INSERT INTO conditions VALUES (?,?,?,NULL)", [key, code, "2025-01-01"])
        db.execute("INSERT INTO medications VALUES (?,?,?,?,NULL)", [i, key, "test", start])
        db.execute("INSERT INTO medication_ingredients VALUES (?,?)", [i, ingredient])
        day = {"same":"2018-01-02", "split":"2018-01-01", "leap":"2022-03-02"}.get(key, "2018-01-03")
        value = Decimal("5.7" if key == "equal" else "5.7001")
        db.execute("INSERT INTO observations VALUES (?,?,?,'numeric',?,NULL,'%')", [key,"4548-4",day,value])
        if key in ids:
            db.execute("INSERT INTO observations VALUES (?,?,?,'numeric',?,NULL,'%')",
                       [key,"4548-4","2018-01-01",Decimal("5.7001")])
    db.execute("INSERT INTO medications VALUES (1001,'early','test','2018-01-01',NULL)")
    db.execute("INSERT INTO medication_ingredients VALUES (1001,'metformin')")
    db.execute("INSERT INTO observations VALUES ('split','4548-4','2018-01-03','numeric',5.0,NULL,'%')")
    if ids:
        key = min(ids)
        db.execute("INSERT INTO conditions VALUES (?,'44054006','2025-02-02',NULL)",[key])
        db.execute("INSERT INTO observations VALUES (?,'4548-4','2018-01-03','numeric',6.1,NULL,'%')",[key])
        db.execute("INSERT INTO medications VALUES (1002,?,'refill','2018-04-03',NULL)",[key])
        db.execute("INSERT INTO medication_ingredients VALUES (1002,'metformin')")
    db.executemany("INSERT INTO capabilities VALUES (?,?,?,?)", [
        ("diagnosis","44054006","",False), ("diagnosis","99999","",False),
        ("ingredient","metformin","",False), ("ingredient","aspirin","",False),
        ("ingredient","unrelated","",True), ("lab","4548-4","%",False),
        ("lab","33914-3","",True),
    ])
    return frozenset(ids)


@pytest.fixture
def normalized():
    with duckdb.connect(config={"threads": 1}) as db:
        yield db, seed(db)


def query(**values):
    return QuerySpec.model_validate(values)


def test_preset_private_membership_and_distinct(normalized):
    db, expected = normalized
    spec = QuerySpec.model_validate(PRESET)
    assert supports_query(db, spec)
    assert qualifying_membership(db, spec) == expected
    assert release_query(db, spec).model_dump() == {"status":"released","count":10}


def test_standalone_and_alternate_questions(normalized):
    db, expected = normalized
    lab = {**PRESET["lab"], "timing":"any"}
    definitions = [
        (query(diagnosisCode="44054006"), 16),
        (query(ingredient="metformin"),16),
        (query(lab=lab),16),
        (query(diagnosisCode="44054006", ingredient="metformin"),15),
        (query(diagnosisCode="44054006", lab=lab),15),
        (query(ingredient="metformin", lab={**lab,"timing":"before"}),11),
        (query(ingredient="metformin", lab={**lab,"timing":"after"}),13),
    ]
    for spec, count in definitions:
        assert supports_query(db, spec)
        assert release_query(db, spec).model_dump() == {"status":"released","count":count}
    assert qualifying_membership(db, query(lab={**lab,"operator":"="})) == {"equal"}
    assert qualifying_membership(db, query(ingredient="aspirin")) == {"other_drug"}


@pytest.mark.parametrize("n", [0, 1, 9, 10, 11])
def test_threshold_uniform(n):
    with duckdb.connect(config={"threads":1}) as db:
        expected = seed(db,n)
        spec = QuerySpec.model_validate(PRESET)
        assert qualifying_membership(db,spec) == expected
        assert release_query(db,spec).model_dump() == (
            {"status":"withheld"} if n<10 else {"status":"released","count":n}
        )


def test_capability_gating_precedes_filter(normalized):
    db, _ = normalized
    specs = [
        query(ingredient="not present"),
        query(ingredient="unrelated"),
        query(diagnosisCode="12345678"),
        query(lab={"code":"4548-4","unit":"mg/dL","operator":">","threshold":"5.7"}),
        query(lab={"code":"33914-3","unit":"mL/min","operator":">","threshold":"1"}),
        query(lab={"code":"1234-5","unit":"%","operator":">","threshold":"1"}),
    ]
    for spec in specs:
        assert not supports_query(db, spec)
        assert release_query(db, spec).model_dump() == {"status":"withheld"}
    db.execute("UPDATE capabilities SET blocked=true WHERE kind='ingredient' AND target='metformin'")
    for spec in [QuerySpec.model_validate(PRESET), query(ingredient="metformin"),
                 query(ingredient="metformin",diagnosisCode="99999")]:
        assert not supports_query(db,spec)
        assert release_query(db,spec).model_dump() == {"status":"withheld"}
    assert release_query(db,query(diagnosisCode="44054006")).model_dump() == {"status":"released","count":16}


def test_exact_decimal_comparisons_and_binding(normalized):
    db, _ = normalized
    high = "99999999999999999999.999999999999999999"
    lower = "99999999999999999999.999999999999999998"
    db.execute("INSERT INTO observations VALUES ('equal','4548-4','2019-01-01','numeric',?,NULL,'%')",[Decimal(high)])
    base = {"code":"4548-4","unit":"%","threshold":high}
    assert qualifying_membership(db,query(lab={**base,"operator":"="})) == {"equal"}
    assert not qualifying_membership(db,query(lab={**base,"operator":">"}))
    assert qualifying_membership(db,query(lab={**base,"operator":">","threshold":lower})) == {"equal"}
    assert release_query(db,query(ingredient="metformin' --")).model_dump() == {"status":"withheld"}


def test_calendar_leap_birthday_and_single_event_unit(normalized):
    db, expected = normalized
    db.execute("UPDATE medications SET start_date='2022-03-01' WHERE patient_key='leap'")
    spec = QuerySpec.model_validate(PRESET)
    assert qualifying_membership(db,spec) == expected | {"leap"}
    db.execute("INSERT INTO observations VALUES ('equal','4548-4','2018-01-03','numeric',6.0,NULL,'g/L')")
    assert qualifying_membership(db,spec) == expected | {"leap"}
    lab = {"code":"4548-4","unit":"%","threshold":"5.7"}
    assert qualifying_membership(db, query(lab={**lab,"operator":"<"})) == {"split"}
    assert qualifying_membership(db, query(lab={**lab,"operator":"<="})) == {"equal","split"}
    assert qualifying_membership(db, query(lab={**lab,"operator":">="})) == expected | {
        "early","equal","same","split","other_dx","other_drug","leap"}


def test_unsupported_capability_short_circuits_query(normalized, monkeypatch):
    db, _ = normalized

    calls = []

    def must_not_query(*args):
        calls.append("invoked")
        raise AssertionError("membership called for an unsupported target")

    monkeypatch.setattr("trace_clinical.release.qualifying_membership", must_not_query)
    monkeypatch.setattr("trace_clinical.release.AcceptedSnapshotOracle.from_db", must_not_query)
    assert release_query(db,query(ingredient="not present")).model_dump() == {"status":"withheld"}
    assert not calls
