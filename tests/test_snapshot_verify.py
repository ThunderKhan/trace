"""Hand-labeled fixtures for the independent accepted-snapshot query evaluator."""
from decimal import Decimal

import duckdb
import pytest

from trace_clinical.contracts import PRESET, QuerySpec
from trace_clinical.release import release_query, verified_count
from trace_clinical.query import qualifying_membership
from trace_clinical.snapshot_verify import AcceptedSnapshotOracle
from tests.test_query import seed
from tests.test_api import make_snapshot, client


def spec(**fields):
    return QuerySpec.model_validate(fields)


def lab(op=">", timing="any", threshold="5.7", unit="%"):
    return {"code":"4548-4", "unit":unit, "operator":op, "threshold":threshold, "timing":timing}


@pytest.fixture
def snapshot():
    with duckdb.connect(config={"threads":1}) as db:
        expected = seed(db)
        yield db, expected


def test_hand_expected_operators_and_relative_timing(snapshot):
    db, ids = snapshot
    oracle = AcceptedSnapshotOracle.from_db(db)
    all_ids = ids | {"early","equal","same","split","other_dx","other_drug","leap"}
    expected_any = {
        "<":{"split"}, "<=":{"equal","split"}, "=":{"equal"},
        ">":all_ids-{"equal"}, ">=":all_ids,
    }
    expected_before = {"<":set(),"<=":set(),"=":set(),">":ids|{"split"},">=":ids|{"split"}}
    expected_after = {
        "<":{"split"}, "<=":{"split","equal"}, "=":{"equal"},
        ">":ids|{"early","other_dx","leap"}, ">=":ids|{"early","other_dx","leap","equal"},
    }
    for op, members in expected_any.items():
        q = spec(lab=lab(op))
        assert oracle.membership(q) == qualifying_membership(db,q) == members
    for timing, outcomes in [("before",expected_before),("after",expected_after)]:
        for op,members in outcomes.items():
            q = spec(ingredient="metformin",lab=lab(op,timing))
            assert oracle.membership(q) == qualifying_membership(db,q) == members


def test_hand_filter_intersections_and_birthdays(snapshot):
    db, ids = snapshot
    oracle = AcceptedSnapshotOracle.from_db(db)
    all_ids = ids|{"early","equal","same","split","other_dx","other_drug","leap"}
    assert oracle.membership(spec(diagnosisCode="44054006")) == all_ids-{"other_dx"}
    assert oracle.membership(spec(ingredient="metformin")) == all_ids-{"other_drug"}
    assert oracle.membership(spec(ingredient="metformin", minAgeAtFirstUse=0)) == all_ids-{"other_drug"}
    assert oracle.membership(spec(ingredient="metformin", minAgeAtFirstUse=18)) == all_ids-{"early","leap","other_drug"}
    assert oracle.membership(spec(ingredient="metformin", minAgeAtFirstUse=150)) == set()
    assert oracle.membership(spec(ingredient="metformin",diagnosisCode="44054006")) == all_ids-{"other_dx","other_drug"}
    assert oracle.membership(spec(diagnosisCode="44054006",lab=lab())) == all_ids-{"other_dx","equal"}
    assert oracle.membership(QuerySpec.model_validate(PRESET)) == ids


def test_exact_decimal_same_event_and_leap_anniversary(snapshot):
    db, ids = snapshot
    high = "99999999999999999999.999999999999999999"
    lower = "99999999999999999999.999999999999999998"
    db.execute("UPDATE medications SET start_date='2022-03-01' WHERE patient_key='leap'")
    db.execute("INSERT INTO observations VALUES ('equal','4548-4','2019-01-01','numeric',?,NULL,'%')",[Decimal(high)])
    # A high result in the wrong unit or as text must not satisfy the % query.
    db.execute("INSERT INTO observations VALUES ('same','4548-4','2019-01-01','numeric',6.8,NULL,'g/L')")
    # Raw source text violates the certified redaction constraint; accepted categorical metadata remains nonnumeric.
    with pytest.raises(duckdb.ConstraintException):
        db.execute("INSERT INTO observations VALUES ('same','4548-4','2019-01-01','text',NULL,'6.8','%')")
    db.execute("INSERT INTO observations VALUES ('same','4548-4','2019-01-01','text',NULL,'<redacted>','%')")
    oracle = AcceptedSnapshotOracle.from_db(db)
    assert oracle.membership(spec(lab=lab("=",threshold=high))) == {"equal"}
    assert oracle.membership(spec(lab=lab(">",threshold=lower))) == {"equal"}
    assert oracle.membership(spec(lab=lab(">",threshold=high))) == set()
    assert oracle.membership(QuerySpec.model_validate(PRESET)) == ids|{"leap","equal"}


def test_independent_capability_values(snapshot):
    db, _ = snapshot
    db.execute("UPDATE capabilities SET blocked=true WHERE kind='ingredient' AND target='metformin'")
    oracle = AcceptedSnapshotOracle.from_db(db)
    for q in (spec(ingredient="not present"),spec(ingredient="metformin"),
              spec(diagnosisCode="123456"),spec(lab=lab(unit="bad")), QuerySpec.model_validate(PRESET)):
        assert oracle.membership(q) is None
        assert verified_count(db,q,oracle=oracle) is None
    assert verified_count(db,spec(diagnosisCode="44054006"),oracle=oracle)==16


def test_same_count_membership_mutation_and_no_unverified_legacy_path(snapshot,monkeypatch):
    db, ids = snapshot
    oracle = AcceptedSnapshotOracle.from_db(db)
    q = QuerySpec.model_validate(PRESET)
    wrong = (ids-{min(ids)})|{"early"}
    monkeypatch.setattr("trace_clinical.release.qualifying_membership",lambda *_:wrong)
    assert verified_count(db,q,oracle=oracle) is None
    assert release_query(db,q,oracle=oracle).model_dump() == {"status":"withheld"}
    assert release_query(db,q).model_dump() == {"status":"withheld"}


def test_low_count_still_compared(monkeypatch):
    with duckdb.connect(config={"threads":1}) as db:
        seed(db,9)
        oracle = AcceptedSnapshotOracle.from_db(db)
        memberships=[]
        sql_sets=[]
        original=AcceptedSnapshotOracle.membership
        def spy(self,query):
            result=original(self,query)
            memberships.append(result)
            return result
        def sql_spy(connection,query):
            members=qualifying_membership(connection,query)
            sql_sets.append(members)
            return members
        monkeypatch.setattr(AcceptedSnapshotOracle,"membership",spy)
        monkeypatch.setattr("trace_clinical.release.qualifying_membership",sql_spy)
        assert release_query(db,QuerySpec.model_validate(PRESET),oracle=oracle).model_dump()=={"status":"withheld"}
        assert len(memberships)==1 and len(memberships[0])==9
        assert sql_sets==memberships


def test_oracle_bound_to_exact_connection(snapshot):
    db,_=snapshot
    oracle=AcceptedSnapshotOracle.from_db(db)
    with duckdb.connect(config={"threads":1}) as other:
        seed(other)
        q=QuerySpec.model_validate(PRESET)
        assert verified_count(other,q,oracle=oracle) is None


def test_structural_orphan_fails_safe(snapshot):
    db,_=snapshot
    oracle=AcceptedSnapshotOracle.from_db(db)
    # Simulate a damaged accepted store without FK constraint.
    db.execute("CREATE TABLE loose AS SELECT * FROM observations")
    db.execute("DROP TABLE observations")
    db.execute("ALTER TABLE loose RENAME TO observations")
    db.execute("INSERT INTO observations VALUES ('PRIVATE_ORPHAN_CANARY','4548-4','2018-01-04','numeric',6.9,NULL,'%')")
    assert release_query(db,QuerySpec.model_validate(PRESET),oracle=oracle).model_dump()=={"status":"withheld"}


def test_api_index_created_once_and_all_queries_checked(tmp_path,monkeypatch):
    make_snapshot(tmp_path)
    calls={"build":0,"evaluate":0}
    constructor=AcceptedSnapshotOracle.from_db.__func__
    evaluate=AcceptedSnapshotOracle.membership
    def build(cls,db):
        calls["build"]+=1
        return constructor(cls,db)
    def spy(self,q):
        calls["evaluate"]+=1
        return evaluate(self,q)
    monkeypatch.setattr(AcceptedSnapshotOracle,"from_db",classmethod(build))
    monkeypatch.setattr(AcceptedSnapshotOracle,"membership",spy)
    with client(tmp_path) as c:
        assert c.get("/health").json()=={"status":"ready"}
        assert c.get("/quality").json()["verification"]=="passed"
        startup=calls["evaluate"]
        assert c.post("/query",json={"ingredient":"metformin"}).json()=={"status":"released","count":16}
        assert c.post("/query",json={"lab":lab()}).json()=={"status":"released","count":16}
        assert calls["build"]==1 and calls["evaluate"]==startup+2


def test_api_mismatch_and_verifier_failure_uniform_withheld(tmp_path,monkeypatch,caplog):
    make_snapshot(tmp_path)
    with client(tmp_path) as c:
        normal=c.post("/query",json={"ingredient":"not present"})
        assert normal.status_code==200 and normal.json()=={"status":"withheld"}
        monkeypatch.setattr(AcceptedSnapshotOracle,"membership",lambda *_:frozenset({"wrong"}))
        mismatch=c.post("/query",json={"ingredient":"metformin"})
        assert mismatch.status_code==normal.status_code and mismatch.content==normal.content
        def failure(*args):
            raise RuntimeError("PRIVATE_VERIFIER_CANARY")
        monkeypatch.setattr(AcceptedSnapshotOracle,"membership",failure)
        result=c.post("/query",json={"ingredient":"metformin"})
        assert result.status_code==normal.status_code and result.content==normal.content
        assert "PRIVATE_VERIFIER_CANARY" not in result.text
    assert "PRIVATE_VERIFIER_CANARY" not in caplog.text


def test_api_oracle_startup_failure_unavailable(tmp_path,monkeypatch,caplog):
    make_snapshot(tmp_path)
    def fail(*args):
        raise RuntimeError("PRIVATE_INDEX_CANARY")
    monkeypatch.setattr(AcceptedSnapshotOracle,"from_db",classmethod(fail))
    with client(tmp_path) as c:
        for response in (c.get("/health"),c.get("/quality"),c.post("/query",json=PRESET)):
            assert response.status_code==503 and response.json()=={"status":"unavailable"}
    assert "PRIVATE_INDEX_CANARY" not in caplog.text


def test_age_zero_150_and_calendar_overflow(snapshot):
    db,_=snapshot
    cases = [
        ("old-enough","1850-01-02","2000-01-02"),
        ("one-day-short","1850-01-02","2000-01-01"),
        ("newborn","2020-01-01","2020-01-01"),
        ("calendar-edge","9900-01-01","9999-12-31"),
    ]
    for i,(key,birth,first) in enumerate(cases,5000):
        db.execute("INSERT INTO patients VALUES (?,?)",[key,birth])
        db.execute("INSERT INTO medications VALUES (?,?,?, CAST(? AS DATE),NULL)",[i,key,"product",first])
        db.execute("INSERT INTO medication_ingredients VALUES (?,?)",[i,"metformin"])
    oracle=AcceptedSnapshotOracle.from_db(db)
    assert oracle.membership(spec(ingredient="metformin",minAgeAtFirstUse=150)) == {"old-enough"}
    for key,_,_ in cases:
        assert key in oracle.membership(spec(ingredient="metformin",minAgeAtFirstUse=0))


def test_combination_bridge_and_distinct_earliest_per_ingredient(snapshot):
    db,ids=snapshot
    key=min(ids)
    db.execute("INSERT INTO medications VALUES (3000,?,'combined','2018-01-01',NULL)",[key])
    db.executemany("INSERT INTO medication_ingredients VALUES (?,?)",
                   [(3000,"metformin"),(3000,"aspirin")])
    oracle=AcceptedSnapshotOracle.from_db(db)
    assert oracle.membership(spec(ingredient="aspirin")) == {"other_drug",key}
    assert oracle.membership(spec(ingredient="aspirin",minAgeAtFirstUse=18)) == {"other_drug"}
    assert oracle.membership(QuerySpec.model_validate(PRESET)) == ids-{key}


def test_custom_same_count_mutation(snapshot,monkeypatch):
    db,ids=snapshot
    oracle=AcceptedSnapshotOracle.from_db(db)
    q=spec(diagnosisCode="44054006",lab=lab(">"))
    correct=oracle.membership(q)
    assert len(correct)>=10 and "equal" not in correct
    wrong=(correct-{min(ids)})|{"equal"}
    assert len(wrong)==len(correct)
    monkeypatch.setattr("trace_clinical.release.qualifying_membership",lambda *_:wrong)
    assert verified_count(db,q,oracle=oracle) is None


def test_startup_rejects_structural_link_without_echo(snapshot):
    db,_=snapshot
    db.execute("CREATE TABLE invalid AS SELECT * FROM conditions")
    db.execute("DROP TABLE conditions")
    db.execute("ALTER TABLE invalid RENAME TO conditions")
    db.execute("INSERT INTO conditions VALUES ('PRIVATE_DX_ORPHAN','44054006','2025-01-01',NULL)")
    with pytest.raises(ValueError) as error:
        AcceptedSnapshotOracle.from_db(db)
    assert "PRIVATE_DX_ORPHAN" not in str(error.value)


def test_deliberately_wrong_sql_predicate_cannot_release(snapshot,monkeypatch):
    db,_=snapshot
    oracle=AcceptedSnapshotOracle.from_db(db)
    q=QuerySpec.model_validate(PRESET)
    for change in ({"operator":">="},{"timing":"any"}):
        def wrong_query(connection,query):
            mutant=query.model_copy(update={"lab":query.lab.model_copy(update=change)})
            return qualifying_membership(connection,mutant)
        assert wrong_query(db,q)!=oracle.membership(q)
        monkeypatch.setattr("trace_clinical.release.qualifying_membership",wrong_query)
        assert release_query(db,q,oracle=oracle).model_dump()=={"status":"withheld"}
