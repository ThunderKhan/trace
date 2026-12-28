"""Patient-link scope must govern medication evidence before query release."""
import csv
import hashlib
import hmac

import duckdb
from fastapi.testclient import TestClient
import pytest

from tests.support.fixture_contract import build_fixture
from trace_clinical.cli import main, research_app
from trace_clinical.contracts import KEY_FILE, PRESET, QuerySpec, SNAPSHOT_FILE
from trace_clinical.query import qualifying_membership, supports_query
from trace_clinical.verify import reference_preset


@pytest.mark.parametrize(("patient_id", "rejection", "blocked"), [
    ("no-parent", "orphan_patient", False),
    (" no-parent ", "invalid_id", False),
    ("fixture-equal", "drug_conflict", True),
])
def test_contradictory_medication_evidence_requires_accepted_patient(
    tmp_path, patient_id, rejection, blocked,
):
    data = tmp_path / "input"
    state = tmp_path / "private"
    labels = build_fixture(data)
    medications = data / "medications.csv"
    with medications.open(newline="", encoding="utf-8") as stream:
        header = next(csv.reader(stream))
    # Same product code as the eligible patients' metformin, contradictory
    # explicit ingredient. A known but nonqualifying patient still blocks it.
    row = {"PATIENT": patient_id, "CODE": "860975", "START": "2020-01-01",
           "DESCRIPTION": "Aspirin 81 MG Oral Tablet"}
    with medications.open("a", newline="", encoding="utf-8") as stream:
        csv.DictWriter(stream, fieldnames=header).writerow(row)

    assert main(["ingest", "--data-dir", str(data), "--state-dir", str(state)]) == 0
    status = "withheld" if blocked else "passed"
    expected_public = {"status": "withheld"} if blocked else {"status": "released", "count": 10}
    with TestClient(research_app(state), base_url="http://127.0.0.1") as client:
        result = client.post("/query", json=PRESET)
        assert result.status_code == 200
        assert result.json() == expected_public
        assert client.get("/quality").json()["verification"] == status

    key = (state / KEY_FILE).read_bytes()
    expected_members = None if blocked else frozenset(
        hmac.new(key, b"trace:v1:patient\x00" + identifier.encode(), hashlib.sha256).hexdigest()
        for identifier in labels.qualifying_ids
    )
    assert reference_preset(data, key).members == expected_members
    spec = QuerySpec.model_validate(PRESET)
    total, accepted, rejected, duplicate = labels.accounting["medications"]
    expected_audit_count = accepted + 1 if blocked else 1
    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True) as db:
        assert db.execute(
            "SELECT count(*) FROM audit WHERE source='medications' AND reason=?",
            [rejection],
        ).fetchone() == (expected_audit_count,)
        assert db.execute(
            "SELECT total, accepted, rejected, duplicate FROM accounting WHERE source='medications'",
        ).fetchone() == (total + 1, 0 if blocked else accepted, rejected + expected_audit_count, duplicate)
        assert supports_query(db, spec) == (not blocked)
        if not blocked:
            assert qualifying_membership(db, spec) == expected_members
