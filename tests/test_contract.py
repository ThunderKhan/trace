"""The shared preconditions and wire shapes, independently of any implementation slice."""
import csv
import hashlib
import hmac
from datetime import date
from decimal import Decimal
from importlib.resources import files

import duckdb
import pytest
from pydantic import ValidationError

from trace_clinical.contracts import (
    Accounting, Audit, Capability, Condition, ErrorEnvelope, Health, Ingredient,
    Medication, Observation, Patient, Quality, QuerySpec, Released, Withheld,
    DOMAIN, HEADERS, SCHEMA_VERSION, SCOPE, PRESET, PRESET_ID,
)
from trace_clinical.validation import written_day, exact_decimal, opaque_id, completed_age
from tests.support.fixture_contract import build_fixture, TEST_KEY


@pytest.mark.parametrize("s", ["2019-02-29", "2000-01-01junk", "2000-01-01T25:15:00Z",
                               "2020-01-01T00:00:00+01:60", "2020-01-01T00:00:00-24:00",
                               " 2020-01-01", "2020-W01-1"])
def test_reject_whole_invalid_date(s):
    with pytest.raises(ValueError):
        written_day(s)


def test_written_day_and_age():
    assert written_day("2024-01-02T00:01:00+14:00") == date(2024, 1, 2)
    assert written_day("2000-02-29") == date(2000, 2, 29)
    born = date(2004, 2, 29)
    assert completed_age(born, date(2022, 2, 28)) == 17
    assert completed_age(born, date(2022, 3, 1)) == 18
    with pytest.raises(ValueError):
        completed_age(born, date(2000, 1, 1))


@pytest.mark.parametrize("s", ["NaN", "Infinity", "", "1_000", "5x", "1e99999",
                               "123456789012345678901", "0.0000000000000000001"])
def test_no_silent_rounding(s):
    with pytest.raises(ValueError):
        exact_decimal(s)


def test_exact_values_and_ids():
    for s in ["5.7001", "5.700", "-1.2345e-12", "0", "12.000000000000000000000"]:
        assert exact_decimal(s) == Decimal(s)
    assert opaque_id("001") == "001"
    for s in ("", " 001", "001 ", "a\nb", "\x00a"):
        with pytest.raises(ValueError):
            opaque_id(s)


def test_requests():
    assert QuerySpec.model_validate(PRESET).model_dump(exclude_none=True) == PRESET
    for query in ({"diagnosisCode":"44054006"}, {"ingredient":"metformin"}, {"lab":{
            "code":"4548-4", "unit":"%", "operator":">", "threshold":"5.7"}}):
        QuerySpec.model_validate(query)
    lab = PRESET["lab"]
    invalid = [{}, {"ingredient":""}, {"ingredient":"metformin","minAgeAtFirstUse":True},
               {"diagnosisCode":"44054006","minAgeAtFirstUse":18}, {"lab":lab},
               {"patient":"test"}, {"ingredient":"metformin","lab":{**lab,"threshold":5.7}},
               {"ingredient":"metformin","lab":{**lab,"threshold":"nan"}},
               {"lab":{**lab,"operator":";","timing":"any"}}]
    for query in invalid:
        with pytest.raises(ValidationError):
            QuerySpec.model_validate(query)


def test_wire_shapes():
    assert Withheld().model_dump() == {"status":"withheld"}
    for n in [9, -1, True]:
        with pytest.raises(ValidationError):
            Released(count=n)
    assert Released(count=10).model_dump() == {"status":"released","count":10}
    with pytest.raises(ValidationError):
        Withheld(count=9)
    assert ErrorEnvelope(status="invalid").model_dump() == {"status":"invalid"}
    assert Health(status="ready").model_dump() == {"status":"ready"}
    assert Quality(verification="not_run").model_dump() == {
        "scope":SCOPE, "verification":"not_run", "preset":PRESET_ID}


def test_schema_matches_records_and_types():
    table_types = {"patients":Patient, "conditions":Condition, "medications":Medication,
                   "medication_ingredients":Ingredient, "observations":Observation,
                   "capabilities":Capability, "audit":Audit, "accounting":Accounting}
    with duckdb.connect() as db:
        db.execute(files("trace_clinical").joinpath("schema.sql").read_text())
        for table, typ in table_types.items():
            assert tuple(x[0] for x in db.execute(f"describe {table}").fetchall()) == typ._fields
        assert "DECIMAL(38,18)" in [x[1] for x in db.execute("describe observations").fetchall()]
        db.execute("insert into patients values (?,?)", ["pseudo", date(2000,2,29)])
        db.execute("insert into observations values (?,?,?,?,?,?,?)",
                   ["pseudo","4548-4",date(2024,1,1),"numeric",Decimal("5.7001"),None,"%"])
        assert db.execute("select numeric_value from observations").fetchone()[0] == Decimal("5.7001")
        with pytest.raises(duckdb.ConstraintException):
            db.execute("insert into observations values ('pseudo','4548-4','2024-01-01','numeric',NULL,NULL,'%')")
        assert SCHEMA_VERSION == "1"


def test_fixture_hand_labels_and_independent_variants(tmp_path):
    for n,blocked in [(10,False),(9,False),(10,True)]:
        folder = tmp_path/f"{n}-{blocked}"
        labels = build_fixture(folder, qualifying=n, target_conflict=blocked)
        assert len(labels.qualifying_ids) == n
        assert labels.response == ({"status":"withheld"} if n<10 or blocked else {"status":"released","count":n})
        for source, header in HEADERS.items():
            with (folder/f"{source}.csv").open(newline="") as stream:
                reader = csv.reader(stream)
                assert tuple(next(reader)) == header
                assert sum(1 for row in reader) == labels.accounting[source][0]
                total, *terminal = labels.accounting[source]
                assert total == sum(terminal)
        assert (folder/"observations.csv").read_text().count("fixture-orphan") == 1
    assert hmac.new(TEST_KEY, DOMAIN+b"fixture-01", hashlib.sha256).hexdigest() == EXPECTED_VECTOR


EXPECTED_VECTOR = "e28e602a65d011cd3b1a04b32b5f08adabb52443cf9e56cde10a6ea828b5f564"


def test_native_appender_flush_round_trips_maximum_exact_decimals():
    with duckdb.connect() as db:
        db.execute("CREATE TABLE v(n DECIMAL(38,18))")
        values = [exact_decimal(s) for s in ("5.7001", "1e-18",
            "99999999999999999999.999999999999999999",
            "-99999999999999999999.999999999999999999")]
        db.execute("BEGIN")
        appender = db.appender("v")
        appender.append_rows((v,) for v in values)
        appender.flush()
        db.execute("COMMIT")
        assert sorted(r[0] for r in db.execute("SELECT n FROM v").fetchall()) == sorted(values)
        db.execute("BEGIN")
        second = db.appender("v")
        second.append_rows([(Decimal("42"),)])
        second.flush()
        db.execute("ROLLBACK")
        assert db.execute("SELECT count(*) FROM v").fetchone() == (4,)


def test_accounting_and_audit_constraints():
    with duckdb.connect() as db:
        db.execute(files("trace_clinical").joinpath("schema.sql").read_text())
        db.execute("INSERT INTO accounting VALUES ('patients',4,2,1,1)")
        for sql in ["INSERT INTO accounting VALUES ('conditions',3,2,1,1)",
                    "INSERT INTO audit VALUES ('patients',1,'rejected','exact_duplicate')",
                    "INSERT INTO audit VALUES ('patients',2,'rejected','unreviewed raw value')",
                    "INSERT INTO rule_hits VALUES ('medications','unknown label',1)"]:
            with pytest.raises(duckdb.ConstraintException):
                db.execute(sql)
