"""Independent end-to-end proof of the four-protocol gate on generated CSVs.

No organizer inputs or external terminology/network dependency. The expected
cohorts below derive from fixture labels, not either production evaluator.
"""
import csv
from copy import deepcopy
from datetime import date
from decimal import Decimal
import hashlib
import hmac
import random

import duckdb
import pytest
from fastapi.testclient import TestClient

from trace_clinical import compose
from trace_clinical.api import create_app
from trace_clinical.cli import serve
from trace_clinical.contracts import KEY_FILE, PRESET, PRESET_ID, RULES_VERSION, SCOPE, SNAPSHOT_FILE, QuerySpec
from trace_clinical.operator_audit import operator_report
from trace_clinical.query import qualifying_membership, supports_query
from trace_clinical.snapshot import SOURCE_VERIFICATION_SCOPE, SnapshotError
from trace_clinical.snapshot_verify import AcceptedSnapshotOracle
from trace_clinical.state import StateError
from trace_clinical.verify import reference_protocol_memberships
from tests.support.fixture_contract import build_fixture


PROTOCOLS = {
    "official": PRESET,
    "diagnosis": {"diagnosisCode": "44054006"},
    "medication": {"ingredient": "metformin"},
    "lab": {"lab": {"code": "4548-4", "operator": ">", "threshold": "5.7", "unit": "%", "timing": "any"}},
}
CONTROL = {"fixture-early", "fixture-equal", "fixture-same", "fixture-split"}
MARKER = "source_verification_scope"
CANARY = "TEST_ONLY_PRIVATE_CANARY"


def pseudo(identifier, key):
    return hmac.new(key, b"trace:v1:patient\x00" + identifier.encode(), hashlib.sha256).hexdigest()


def expected(qualifying, key):
    members = {f"fixture-{i:02d}" for i in range(1, qualifying + 1)}
    all_members = members | CONTROL
    labels = {"official": members, "diagnosis": all_members, "medication": all_members,
              "lab": all_members - {"fixture-equal"}}
    return {name: frozenset(pseudo(item, key) for item in values) for name, values in labels.items()}


def append_row(path, fields):
    with path.open(encoding="utf-8", newline="") as stream:
        header = next(csv.reader(stream))
    with path.open("a", encoding="utf-8", newline="") as stream:
        csv.DictWriter(stream, fieldnames=header).writerow(fields)


def client(state):
    return TestClient(create_app(state), base_url="http://127.0.0.1")


def private_memberships(state):
    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True, config={"enable_external_access": False}) as db:
        result = {}
        for label, payload in PROTOCOLS.items():
            spec = QuerySpec.model_validate(payload)
            result[label] = qualifying_membership(db, spec) if supports_query(db, spec) else None
        return result


def metadata(state):
    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True, config={"enable_external_access": False}) as db:
        return dict(db.execute("SELECT name,value FROM metadata").fetchall())


def assert_public(state, expected_members):
    with client(state) as api:
        assert api.get("/health").json() == {"status": "ready"}
        official = expected_members["official"]
        assert api.get("/quality").json() == {
            "scope": SCOPE, "preset": PRESET_ID,
            "verification": "passed" if official is not None and len(official) >= 10 else "withheld",
        }
        for name, payload in PROTOCOLS.items():
            members = expected_members[name]
            for route in ("/query", "/query/verified"):
                response = api.post(route, json=payload)
                assert response.status_code == 200
                assert response.headers["cache-control"] == "no-store"
                body = response.json()
                assert CANARY not in response.text and MARKER not in response.text
                if members is None or len(members) < 10:
                    assert body == {"status": "withheld"}
                    continue
                if route == "/query":
                    assert body == {"status": "released", "count": len(members)}
                    continue
                assert set(body) == {"status", "count", "receipt"}
                assert body["status"] == "released" and body["count"] == len(members)
                receipt = body["receipt"]
                assert set(receipt) == {"receiptVersion", "snapshotRef", "rulesVersion", "query", "count", "scope", "verification"}
                assert receipt["receiptVersion"] == "1" and receipt["rulesVersion"] == RULES_VERSION
                assert receipt["count"] == body["count"] and receipt["scope"] == SCOPE
                assert receipt["query"] == payload
                assert receipt["verification"] == {"status": "passed", "method": "accepted-snapshot-query-equivalence-v1"}
                assert not any(member in response.text for member in members)
        invalid = api.post("/query/verified", json={"patient": CANARY})
        assert invalid.status_code == 422 and invalid.json() == {"status": "invalid"}
        assert CANARY not in invalid.text


@pytest.mark.parametrize("qualifying", [0, 9, 10])
def test_actual_publication_compares_all_private_sets_before_threshold(tmp_path, monkeypatch, qualifying):
    source, state = tmp_path / "input", tmp_path / "state"
    build_fixture(source, qualifying=qualifying)
    raw_calls, sql_calls = [], {}
    reference = compose.reference_protocol_memberships
    candidate_membership = compose.qualifying_membership

    def observe_reference(path, key):
        result = reference(path, key)
        raw_calls.append(result)
        return result

    def observe_sql(db, spec):
        result = candidate_membership(db, spec)
        name = next(label for label, payload in PROTOCOLS.items() if spec == QuerySpec.model_validate(payload))
        sql_calls[name] = result
        return result

    monkeypatch.setattr(compose, "reference_protocol_memberships", observe_reference)
    monkeypatch.setattr(compose, "qualifying_membership", observe_sql)
    compose.ingest(source, state)
    key = compose.private_key(state, required=True)
    hand = expected(qualifying, key)
    assert raw_calls == [hand] and sql_calls == hand
    assert metadata(state)[MARKER] == SOURCE_VERIFICATION_SCOPE
    assert private_memberships(state) == hand
    assert_public(state, hand)


def test_same_count_wrong_diagnosis_outside_official_cohort_refuses_publication(tmp_path, monkeypatch, capsys):
    source, state = tmp_path / "input", tmp_path / "state"
    build_fixture(source)
    append_row(source / "patients.csv", {"Id": "fixture-undx", "BIRTHDATE": "1999-01-01"})
    compose.ingest(source, state)
    snapshot, key_path = state / SNAPSHOT_FILE, state / KEY_FILE
    old, old_key = snapshot.read_bytes(), key_path.read_bytes()
    hand = expected(10, old_key)
    wrongly_removed = pseudo("fixture-equal", old_key)
    wrongly_added = pseudo("fixture-undx", old_key)
    assert wrongly_removed in hand["diagnosis"] - hand["official"]
    assert wrongly_added not in hand["diagnosis"] | hand["official"]
    correct_sql = compose.qualifying_membership
    witnessed = []

    def mutant(db, spec):
        members = correct_sql(db, spec)
        if spec == QuerySpec.model_validate(PROTOCOLS["diagnosis"]):
            wrong_set = (members - {wrongly_removed}) | {wrongly_added}
            assert len(wrong_set) == len(members) and wrong_set != members
            witnessed.append(True)
            return wrong_set
        return members

    monkeypatch.setattr(compose, "qualifying_membership", mutant)
    with pytest.raises(SnapshotError) as failed:
        compose.ingest(source, state)
    assert witnessed == [True]
    assert snapshot.read_bytes() == old and key_path.read_bytes() == old_key
    assert CANARY not in str(failed.value) and wrongly_added not in str(failed.value)
    captured = capsys.readouterr()
    assert CANARY not in captured.out + captured.err
    assert not list(state.glob(".candidate-*"))
    assert_public(state, hand)


@pytest.mark.parametrize(("protocol", "file", "row"), [
    ("diagnosis", "conditions", {"PATIENT": "fixture-equal", "CODE": "44054006", "START": "2020-02-30"}),
    ("medication", "medications", {"PATIENT": "fixture-equal", "CODE": "860975", "START": "2020-02-30",
        "DESCRIPTION": "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"}),
    ("lab", "observations", {"PATIENT": "fixture-equal", "CODE": "4548-4", "DATE": "2018-01-03",
        "VALUE": "6.0", "TYPE": "numeric", "UNITS": "mmol/L"}),
])
def test_selective_block_agrees_without_suppressing_unrelated_protocols(tmp_path, protocol, file, row):
    source, state = tmp_path / "input", tmp_path / "state"
    build_fixture(source)
    append_row(source / f"{file}.csv", row)
    compose.ingest(source, state)
    key = compose.private_key(state, required=True)
    hand = expected(10, key)
    hand["official"] = hand[protocol] = None
    assert reference_protocol_memberships(source, key) == private_memberships(state) == hand
    assert metadata(state)[MARKER] == SOURCE_VERIFICATION_SCOPE
    assert_public(state, hand)


def test_supported_empty_distinct_from_unsupported_and_atomic_mismatch(tmp_path, monkeypatch):
    source, state = tmp_path / "input", tmp_path / "state"
    build_fixture(source)
    path = source / "observations.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    assert fields is not None
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(dict(row, VALUE="5.7") if row["CODE"] == "4548-4" else row for row in rows)
    compose.ingest(source, state)
    key = compose.private_key(state, required=True)
    hand = expected(10, key)
    hand["lab"] = hand["official"] = frozenset()
    assert reference_protocol_memberships(source, key) == private_memberships(state) == hand
    assert_public(state, hand)
    prior = (state / SNAPSHOT_FILE).read_bytes()
    original = compose.reference_protocol_memberships

    def none_for_empty(path, linkage):
        result = original(path, linkage)
        assert result["lab"] == frozenset()
        return dict(result, lab=None)

    with monkeypatch.context() as patch:
        patch.setattr(compose, "reference_protocol_memberships", none_for_empty)
        with pytest.raises(SnapshotError):
            compose.ingest(source, state)
    assert (state / SNAPSHOT_FILE).read_bytes() == prior
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(row for row in rows if row["CODE"] != "4548-4")
    compose.ingest(source, state)
    hand["lab"] = hand["official"] = None
    assert reference_protocol_memberships(source, key) == private_memberships(state) == hand
    assert_public(state, hand)


@pytest.mark.parametrize("marker", [None, "unsupported-marker"])
def test_stale_scope_fails_closed_and_rebuild_preserves_key(tmp_path, monkeypatch, marker):
    source, state = tmp_path / "input", tmp_path / "state"
    build_fixture(source)
    compose.ingest(source, state)
    key = (state / KEY_FILE).read_bytes()
    previous = metadata(state)["snapshot_id"]
    with duckdb.connect(str(state / SNAPSHOT_FILE)) as db:
        if marker is None:
            db.execute("DELETE FROM metadata WHERE name=?", [MARKER])
        else:
            db.execute("UPDATE metadata SET value=? WHERE name=?", [marker, MARKER])
    with pytest.raises(StateError):
        compose.private_key(state, required=True)
    with pytest.raises(StateError):
        operator_report(state)
    monkeypatch.setattr("trace_clinical.cli.uvicorn.run", lambda *a, **kw: pytest.fail("stale snapshot served"))
    with pytest.raises(StateError):
        serve(state, 8000)
    with client(state) as api:
        for response in (api.get("/health"), api.get("/quality"),
                         api.post("/query", json=PRESET), api.post("/query/verified", json=PRESET)):
            assert response.status_code == 503 and response.json() == {"status": "unavailable"}
            assert MARKER not in response.text and CANARY not in response.text
    compose.ingest(source, state)
    assert (state / KEY_FILE).read_bytes() == key
    current = metadata(state)
    assert current[MARKER] == SOURCE_VERIFICATION_SCOPE and current["snapshot_id"] != previous
    assert_public(state, expected(10, key))


def test_seeded_generated_source_transformations_preserve_protocol_memberships(tmp_path):
    source, state = tmp_path / "input", tmp_path / "state"
    build_fixture(source)
    compose.ingest(source, state)
    key = compose.private_key(state, required=True)
    original = expected(10, key)
    rng = random.Random(22026)
    for path in sorted(source.glob("*.csv")):
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        assert fields is not None
        for row in rows:
            for column in ("START", "DATE"):
                try:
                    day = date.fromisoformat(row.get(column, "")[:10])
                except ValueError:
                    continue  # Actual deliberately invalid fixture row stays invalid.
                row[column] = day.isoformat() + "T23:59:59-12:00"
            if row.get("CODE") == "4548-4" and row["VALUE"]:
                # Equivalent exact decimal, not a different clinical threshold.
                row["VALUE"] = format(Decimal(row["VALUE"]), "f") + "000"
        rows += [dict(row) for row in rows[:2]]
        rng.shuffle(rows)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields[::-1])
            writer.writeheader()
            writer.writerows(rows)
    compose.ingest(source, state)
    assert compose.private_key(state, required=True) == key
    assert reference_protocol_memberships(source, key) == private_memberships(state) == original
    assert_public(state, original)
    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True, config={"enable_external_access": False}) as db:
        oracle = AcceptedSnapshotOracle.from_db(db)
        def members(**changes):
            spec = QuerySpec.model_validate(changes)
            actual = qualifying_membership(db, spec)
            assert oracle.membership(spec) == actual
            return actual
        def variant(**lab_changes):
            query = deepcopy(PRESET)
            query["lab"].update(lab_changes)
            return members(**query)
        strict = original["official"]
        assert strict | variant(operator="=") == variant(operator=">=")
        assert strict <= variant(timing="any") and variant(timing="before") <= variant(timing="any")
        assert strict <= members(**dict(PRESET, minAgeAtFirstUse=0))
        assert strict <= original["diagnosis"] & original["medication"] & original["lab"]
