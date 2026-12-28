import subprocess
import sys

import duckdb
import pytest
from fastapi.testclient import TestClient

from trace_clinical.api import create_app
from trace_clinical.compose import RULES_VERSION
from trace_clinical.contracts import PRESET, PRESET_ID, SCOPE, SNAPSHOT_FILE
from trace_clinical.receipt import ResearchReceipt
from trace_clinical.snapshot import SOURCE_VERIFICATION_SCOPE
from tests.support.fixture_contract import build_fixture
from tests.test_query import seed

SNAPSHOT = "1234567890ab4def8abc0123456789ab"


def make_snapshot(directory, *, count=10, blocked=False, snapshot_ref=SNAPSHOT,
                  rules_version=RULES_VERSION):
    with duckdb.connect(str(directory / SNAPSHOT_FILE), config={"threads": 1}) as db:
        seed(db, count)
        db.executemany("INSERT INTO metadata VALUES (?,?)", [
            ("schema_version", "1"), ("rules_version", rules_version),
            ("key_fingerprint", "a" * 64), ("source_fingerprint", "b" * 64),
            ("snapshot_id", snapshot_ref), ("approved", "1"),
            ("verification", "passed"), ("verification_preset", PRESET_ID),
            ("verification_snapshot", snapshot_ref),
            ("source_verification_scope", SOURCE_VERIFICATION_SCOPE),
        ])
        if blocked:
            db.execute("UPDATE capabilities SET blocked=true WHERE kind='ingredient' AND target='metformin'")


def client(directory):
    return TestClient(create_app(directory), base_url="http://127.0.0.1")


def test_real_ingest_and_receipt_matches_verified_query(tmp_path):
    folder = tmp_path / "input"
    labels = build_fixture(folder)
    state = tmp_path / "state"
    command = subprocess.run(
        [sys.executable, "-m", "trace_clinical", "ingest", "--data-dir", str(folder),
         "--state-dir", str(state)], capture_output=True, text=True, timeout=60,
    )
    assert command.returncode == 0
    assert command.stdout.strip() == "TRACE: snapshot published."
    assert not command.stderr
    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True) as db:
        metadata = dict(db.execute("SELECT name,value FROM metadata").fetchall())
    with client(state) as c:
        base = c.post("/query", json=PRESET)
        response = c.post("/query/verified", json=PRESET)
        assert base.status_code == response.status_code == 200
        assert base.json() == labels.response
        assert response.headers["cache-control"] == "no-store"
        body = response.json()
        receipt = ResearchReceipt.model_validate(body["receipt"])
        assert body == {"status": "released", "count": labels.response["count"],
                        "receipt": receipt.model_dump(mode="json", exclude_none=True)}
        assert receipt.count == body["count"]
        assert receipt.query.model_dump(exclude_none=True) == PRESET
        assert receipt.scope == SCOPE
        assert receipt.snapshotRef == metadata["snapshot_id"]
        assert receipt.rulesVersion == RULES_VERSION
        assert receipt.verification.status == "passed"
        assert receipt.verification.method == "accepted-snapshot-query-equivalence-v1"
        assert metadata["source_fingerprint"] not in response.text
        assert metadata["key_fingerprint"] not in response.text
        assert "fixture-" not in response.text
        assert "TEST_ONLY_PRIVATE_CANARY" not in response.text


def test_equivalent_query_serialization_and_default_timing_same_receipt(tmp_path):
    make_snapshot(tmp_path)
    examples = [
        {"diagnosisCode": "44054006", "lab": {**PRESET["lab"], "timing": "any"}},
        {"diagnosisCode": "44054006", "lab": {
            key: ("5700e-3" if key == "threshold" else value)
            for key, value in PRESET["lab"].items() if key != "timing"
        }},
    ]
    with client(tmp_path) as c:
        first, second = [c.post("/query/verified", json=q) for q in examples]
        assert first.status_code == second.status_code == 200
        assert first.content == second.content
        assert first.json()["count"] == 15
        query = first.json()["receipt"]["query"]
        assert set(query) == {"diagnosisCode", "lab"}
        assert query["lab"]["threshold"] == "5.7"
        assert query["lab"]["timing"] == "any"


@pytest.mark.parametrize("count,blocked", [(0, False), (1, False), (9, False), (10, True)])
def test_receipt_withheld_envelope_is_identical(tmp_path, count, blocked):
    make_snapshot(tmp_path, count=count, blocked=blocked)
    variants = [
        PRESET, {"ingredient": "unrelated"}, {"ingredient": "not present"},
        {"lab": {**PRESET["lab"], "unit": "g/L", "timing": "any"}},
    ]
    with client(tmp_path) as c:
        for query in variants:
            base = c.post("/query", json=query)
            receipt = c.post("/query/verified", json=query)
            assert receipt.status_code == base.status_code == 200
            assert receipt.content == base.content == b'{"status":"withheld"}'


@pytest.mark.parametrize("options", [
    {"rules_version": "TEST_ONLY_PRIVATE_CANARY"},
    {"snapshot_ref": "TEST_ONLY_PRIVATE_CANARY"},
    {"snapshot_ref": "a" * 64},
])
def test_metadata_cannot_be_echoed_as_receipt(tmp_path, options):
    make_snapshot(tmp_path, **options)
    with client(tmp_path) as c:
        r = c.post("/query/verified", json=PRESET)
        assert r.status_code == 503
        assert r.content == b'{"status":"unavailable"}'


def test_invalid_unavailable_no_leak(tmp_path):
    with client(tmp_path) as c:
        unavailable = c.post("/query/verified", json=PRESET)
        assert unavailable.status_code == 503
        assert unavailable.content == b'{"status":"unavailable"}'
        invalid = c.post("/query/verified", json={"patient_key": "TEST_ONLY_PRIVATE_CANARY"})
        assert invalid.status_code == 422
        assert invalid.content == b'{"status":"invalid"}'


def test_all_supported_shapes_use_one_verification_and_canonical_receipt(tmp_path, monkeypatch):
    from trace_clinical import release

    make_snapshot(tmp_path)
    lab = {**PRESET["lab"], "timing": "any"}
    questions = [
        ({"diagnosisCode": "44054006"}, 16),
        ({"ingredient": "metformin"}, 16),
        ({"lab": lab}, 16),
        ({"diagnosisCode": "44054006", "ingredient": "metformin"}, 15),
        ({"diagnosisCode": "44054006", "lab": lab}, 15),
        ({"ingredient": "metformin", "lab": {**lab, "timing": "before"}}, 11),
        ({"ingredient": "metformin", "lab": {**lab, "timing": "after"}}, 13),
        (PRESET, 10),
    ]
    real_verified_count = release.verified_count
    calls = []

    def record_call(db, spec, *, oracle=None):
        calls.append(oracle)
        return real_verified_count(db, spec, oracle=oracle)

    with client(tmp_path) as c:
        monkeypatch.setattr(release, "verified_count", record_call)
        for question, count in questions:
            prior = len(calls)
            base = c.post("/query", json=question)
            assert base.status_code == 200
            assert base.json() == {"status": "released", "count": count}
            assert len(calls) == prior + 1
            result = c.post("/query/verified", json=question)
            assert result.status_code == 200
            assert len(calls) == prior + 2
            payload = result.json()
            assert set(payload) == {"status", "count", "receipt"}
            assert payload["status"] == "released"
            assert payload["count"] == payload["receipt"]["count"] == count
            assert payload["receipt"]["query"] == question
        assert calls[0] is not None and all(oracle is calls[0] for oracle in calls)


def test_same_count_wrong_membership_withholds_both_routes(tmp_path, monkeypatch):
    from trace_clinical import release

    make_snapshot(tmp_path)
    real_membership = release.qualifying_membership

    def wrong_membership(db, spec):
        actual = real_membership(db, spec)
        if not actual:
            return actual
        return (actual - {next(iter(actual))}) | {"TEST_ONLY_MUTATED_MEMBER"}

    with client(tmp_path) as c:
        assert c.post("/query/verified", json=PRESET).json()["count"] == 10
        monkeypatch.setattr(release, "qualifying_membership", wrong_membership)
        for route in ("/query", "/query/verified"):
            result = c.post(route, json=PRESET)
            assert result.status_code == 200
            assert result.content == b'{"status":"withheld"}'
