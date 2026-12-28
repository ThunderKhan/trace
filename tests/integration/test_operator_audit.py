"""Operator audit is real ingestion accounting, not a researcher query endpoint."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

import duckdb
from fastapi.testclient import TestClient
import pytest

from trace_clinical.cli import main, research_app
from trace_clinical.contracts import HEADERS, KEY_FILE, PRESET, SNAPSHOT_FILE
from trace_clinical.snapshot import state_lock


_CANARY = "AUDIT-PRIVATE-SOURCE-ID"


@pytest.fixture
def approved(tmp_path):
    data, state = tmp_path / "input", tmp_path / "private"
    data.mkdir()
    patient = {"Id": _CANARY, "FIRST": "PRIVATE-NAME-CANARY", "BIRTHDATE": "2000-01-02"}
    globulin = {"PATIENT": _CANARY, "DATE": "2020-01-04", "CODE": "10834-0",
                "VALUE": "3", "UNITS": "g/dL", "TYPE": "numeric"}
    rows = {
        "patients": [patient, patient, {"Id": "OTHER-PATIENT", "BIRTHDATE": "2020-02-30"}],
        "conditions": [
            {"PATIENT": _CANARY, "START": "2020-01-02T10:00:00Z", "CODE": "44054006"},
            {"PATIENT": "ORPHAN-ID", "START": "2020-01-02", "CODE": "44054006"},
        ],
        "medications": [
            {"PATIENT": _CANARY, "START": "2018-01-02T00:00:00Z", "STOP": "2018-01-01",
             "CODE": "860975", "DESCRIPTION": "Metformin"},
            {"PATIENT": _CANARY, "START": "2018-01-01", "CODE": "123456",
             "DESCRIPTION": "PRIVATE-UNKNOWN-DRUG"},
        ],
        "observations": [
            {"PATIENT": _CANARY, "DATE": "2020-01-03T00:00:00Z", "CODE": "4548-4",
             "VALUE": "6.2", "UNITS": " % ", "TYPE": "Numeric"},
            globulin, globulin,
            {"PATIENT": _CANARY, "DATE": "2020-01-04", "CODE": "1751-7",
             "VALUE": "3", "UNITS": "PRIVATE-UNKNOWN-UNIT", "TYPE": "numeric"},
        ],
    }
    for source, header in HEADERS.items():
        with (data / f"{source}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows[source])
    assert main(["ingest", "--data-dir", str(data), "--state-dir", str(state)]) == 0
    return data, state


def _audit(state: Path):
    return subprocess.run(
        [sys.executable, "-m", "trace_clinical", "audit", "--state-dir", str(state)],
        capture_output=True, text=True, timeout=45,
    )


def _expected(total, accepted, rejected, duplicate, reasons, hits):
    return {
        "total": total, "accepted": accepted, "rejected": rejected, "duplicate": duplicate,
        "rejection_reasons": reasons, "duplicate_reasons": {"exact_duplicate": duplicate} if duplicate else {},
        "normalization_rule_hits": hits,
    }


def test_operator_audit_reports_exact_hand_labeled_row_counts_without_mutation(approved):
    data, state = approved
    snapshot, key = state / SNAPSHOT_FILE, state / KEY_FILE
    before = {path: path.read_bytes() for path in [snapshot, key, *data.glob("*.csv")]}
    expected = {
        "patients": _expected(3, 1, 1, 1, {"invalid_date": 1}, {}),
        "conditions": _expected(2, 1, 1, 0, {"orphan_patient": 1},
                                {"date_normalized": 1, "missing_optional": 1}),
        "medications": _expected(2, 1, 1, 0, {"unknown_ingredient": 1},
                                 {"case_normalized": 1, "date_normalized": 1,
                                  "ingredient_normalized": 1, "stop_cleared": 1}),
        "observations": _expected(4, 2, 1, 1, {"unsupported_unit": 1},
                                  {"case_normalized": 1, "date_normalized": 1,
                                   "unit_converted": 1, "unit_normalized": 1}),
    }
    result = _audit(state)
    assert result.returncode == 0 and result.stderr == ""
    report = json.loads(result.stdout)
    assert set(report) == {"scope", "notice", "sources"}
    assert report["scope"] == "operator-private"
    assert "Keep this operator report private" in report["notice"]
    assert report["sources"] == expected
    for forbidden in (_CANARY, "PRIVATE-NAME-CANARY", "OTHER-PATIENT", "ORPHAN-ID", "PRIVATE-UNKNOWN-DRUG",
                      "PRIVATE-UNKNOWN-UNIT", "ordinal", "patient_key", "fingerprint", str(data), str(state)):
        assert forbidden not in result.stdout
    assert _audit(state).stdout == result.stdout
    assert all(path.read_bytes() == contents for path, contents in before.items())

    with TestClient(research_app(state), base_url="http://127.0.0.1") as client:
        assert client.get("/audit").status_code == 404
        assert client.get("/static/audit.json").status_code == 404
        assert "sources" not in client.get("/quality").json()
        assert client.post("/query", json=PRESET).json() == {"status": "withheld"}


@pytest.mark.parametrize("statement", [
    "UPDATE metadata SET value='PRIVATE-STALE-SNAPSHOT' WHERE name='verification_snapshot'",
    "UPDATE metadata SET value='0' WHERE name='approved'",
    "UPDATE accounting SET total=total+1, accepted=accepted+1 WHERE source='patients'",
    "UPDATE rule_hits SET count=999 WHERE source='medications'",
    "DROP TABLE audit",
    "UPDATE audit SET ordinal=999 WHERE source='conditions'",
    "CREATE OR REPLACE TABLE rule_hits AS SELECT 'patients' AS source, 'PRIVATE-UNRECOGNIZED-RULE' AS rule, 1 AS count",
])
def test_audit_refuses_malformed_or_unapproved_snapshot_without_partial_report(approved, statement):
    _, state = approved
    with duckdb.connect(str(state / SNAPSHOT_FILE)) as db:
        db.execute(statement)
    result = _audit(state)
    assert result.returncode != 0 and result.stdout == ""
    assert "PRIVATE-" not in result.stderr and str(state) not in result.stderr


def test_audit_refuses_missing_key_busy_state_and_missing_directory(approved):
    _, state = approved
    with state_lock(state):
        result = _audit(state)
        assert result.returncode != 0 and result.stdout == ""
    key = state / KEY_FILE
    key.write_bytes(b"x" * 32)
    result = _audit(state)
    assert result.returncode != 0 and result.stdout == ""
    assert str(state) not in result.stderr
    key.unlink()
    result = _audit(state)
    assert result.returncode != 0 and result.stdout == ""
    assert not key.exists()
    missing = state.parent / "no-state"
    result = _audit(missing)
    assert result.returncode != 0 and result.stdout == ""
    assert not missing.exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX owner-privacy mode")
def test_audit_refuses_public_state(approved):
    _, state = approved
    state.chmod(0o755)
    try:
        result = _audit(state)
        assert result.returncode != 0 and result.stdout == ""
    finally:
        state.chmod(0o700)
