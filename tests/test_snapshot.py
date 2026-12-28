import csv
import hashlib
import os
import subprocess
import sys
from datetime import date
from decimal import Decimal

import duckdb
import pytest

from trace_clinical.contracts import (
    HEADERS, PRESET_ID, Audit, Capability, Condition, Ingredient,
    Medication, Observation, Outcome, Patient, SourceRow,
)
from trace_clinical.intake import read_rows, source_fingerprint
from trace_clinical.snapshot import SOURCE_VERIFICATION_SCOPE, SnapshotError, publish_snapshot, state_lock

KEY_FINGERPRINT = hashlib.sha256(b"test-only key identity").hexdigest()
PATIENT_KEY = hashlib.sha256(b"test-only patient key").hexdigest()
DAY = date(2020, 1, 2)
EXACT = Decimal("12345678901234567890.123456789012345678")


def make_source(data_dir, n_obs=2):
    data_dir.mkdir()
    lengths = {"patients": 1, "conditions": 1, "medications": 1, "observations": n_obs}
    for source, headers in HEADERS.items():
        with (data_dir / f"{source}.csv").open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            for i in range(lengths[source]):
                writer.writerow([f"TEST_ONLY_PRIVATE_CANARY-{i}"] + [""] * (len(headers) - 1))
            if source == "observations":
                writer.writerow(["TEST_ONLY_PRIVATE_CANARY-0"] + [""] * (len(headers) - 1))
                writer.writerow(["bad-record"])


def typed_rows(data_dir):
    def outcomes(source):
        for item in read_rows(data_dir, source):
            if isinstance(item, Audit):
                yield item
                continue
            if source == "patients":
                outcome = Outcome(Patient(PATIENT_KEY, DAY))
            elif source == "conditions":
                outcome = Outcome(Condition(PATIENT_KEY, "44054006", DAY, None),
                                  capabilities=(Capability("diagnosis", "44054006", "", False),))
            elif source == "medications":
                outcome = Outcome(Medication(item.ordinal, PATIENT_KEY, "860975", DAY, None),
                                  ingredients=(Ingredient(item.ordinal, "metformin"),),
                                  capabilities=(Capability("ingredient", "metformin", "", False),),
                                  hits=("stop_cleared", "stop_cleared"))
            else:
                # Preserve same-day distinct rows; the exact full-size decimal is intentional.
                outcome = Outcome(Observation(PATIENT_KEY, "4548-4", DAY, "numeric",
                                              EXACT, None, "%"),
                                  capabilities=(Capability("lab", "4548-4", "%", item.ordinal == 2),))
            yield item, outcome

    return {source: outcomes(source) for source in HEADERS}


def publish(data_dir, state, **kwargs):
    before = source_fingerprint(data_dir)
    with state_lock(state) as lock:
        return publish_snapshot(lock, data_dir=data_dir, source_fingerprint_before=before,
                                rows=kwargs.pop("rows", typed_rows(data_dir)),
                                key_fingerprint=kwargs.pop("key_fingerprint", KEY_FINGERPRINT),
                                rules_version="1", **kwargs)


def check(path):
    with duckdb.connect(str(path), read_only=True) as db:
        metadata = dict(db.execute("SELECT name,value FROM metadata").fetchall())
        accounting = db.execute("SELECT * FROM accounting ORDER BY source").fetchall()
        ledger = db.execute("SELECT * FROM audit ORDER BY source,ordinal").fetchall()
        capabilities = db.execute("SELECT * FROM capabilities ORDER BY kind,target").fetchall()
        hits = db.execute("SELECT * FROM rule_hits ORDER BY source,rule").fetchall()
        counts = db.execute("SELECT count(*) FROM observations").fetchone()[0]
        values = db.execute("SELECT numeric_value::VARCHAR FROM observations").fetchall()
        schema = db.execute("SELECT table_name,column_name FROM information_schema.columns").fetchall()
    return metadata, accounting, ledger, capabilities, hits, counts, values, schema


def test_reconciliation_readonly_reopen_and_logical_rerun(tmp_path, capsys):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    first = publish(data, state)
    metadata, accounting, ledger, capabilities, hits, counts, values, schema = check(first)
    assert metadata["approved"] == "1"
    assert metadata["verification"] == "not_run"
    assert "source_verification_scope" not in metadata
    assert metadata["source_fingerprint"] == source_fingerprint(data)
    assert accounting == [
        ("conditions", 1, 1, 0, 0), ("medications", 1, 1, 0, 0),
        ("observations", 4, 2, 1, 1), ("patients", 1, 1, 0, 0),
    ]
    assert ledger == [
        ("observations", 3, "duplicate", "exact_duplicate"),
        ("observations", 4, "rejected", "bad_width"),
    ]
    assert ("lab", "4548-4", "%", True) in capabilities
    assert hits == [("medications", "stop_cleared", 1)]
    assert counts == 2
    assert values == [(str(EXACT),), (str(EXACT),)]
    assert {table for table, _ in schema} == {
        "patients", "conditions", "medications", "medication_ingredients",
        "observations", "capabilities", "audit", "accounting", "rule_hits", "metadata",
    }
    assert b"TEST_ONLY_PRIVATE_CANARY" not in first.read_bytes()
    assert b"bad-record" not in first.read_bytes()
    before = source_fingerprint(data)
    next_path = publish(data, state)
    after = check(next_path)
    assert before == source_fingerprint(data)
    assert metadata["snapshot_id"] != after[0]["snapshot_id"]
    assert after[1:] == (accounting, ledger, capabilities, hits, counts, values, schema)
    assert "TEST_ONLY_PRIVATE_CANARY" not in capsys.readouterr().out


def test_independent_verification_reads_unapproved_closed_candidate(tmp_path):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)

    def verify(candidate):
        with duckdb.connect(str(candidate), read_only=True) as db:
            m = dict(db.execute("SELECT name,value FROM metadata").fetchall())
            assert m["approved"] == "0"
            assert m["verification"] == "not_run"
            assert db.execute("SELECT count(*) FROM patients").fetchone() == (1,)
        return "passed"

    path = publish(data, state, verify=verify)
    m = check(path)[0]
    assert m["verification"] == "passed"
    assert m["verification_preset"] == PRESET_ID
    assert m["verification_snapshot"] == m["snapshot_id"]
    assert "source_verification_scope" not in m  # legacy verifier must never certify the new suite


@pytest.mark.parametrize("status", ["passed", "withheld"])
def test_protocol_scope_marker_written_only_after_explicit_gate(tmp_path, status):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    calls = 0

    def verify_protocols(candidate):
        nonlocal calls
        calls += 1
        with duckdb.connect(str(candidate), read_only=True) as db:
            metadata = dict(db.execute("SELECT name,value FROM metadata").fetchall())
            assert metadata["approved"] == "0"
            assert metadata["verification"] == "not_run"
            assert "source_verification_scope" not in metadata
        return status

    published = publish(data, state, verify_protocols=verify_protocols)
    metadata = check(published)[0]
    assert calls == 1
    assert metadata["approved"] == "1"
    assert metadata["verification"] == status
    assert metadata["verification_snapshot"] == metadata["snapshot_id"]
    assert metadata["source_verification_scope"] == SOURCE_VERIFICATION_SCOPE
    prior = published.read_bytes()
    with pytest.raises(SnapshotError, match="verification scope"):
        publish(data, state, verify=lambda _: "passed", verify_protocols=verify_protocols)
    assert calls == 1
    assert published.read_bytes() == prior
    with pytest.raises(SnapshotError, match="verification did not succeed"):
        publish(data, state, verify_protocols=lambda _: "failed")
    assert published.read_bytes() == prior


def test_failures_preserve_previous_snapshot_bytes(tmp_path, monkeypatch):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    previous = publish(data, state)
    prior = previous.read_bytes()
    with pytest.raises(SnapshotError):
        publish(data, state, verify=lambda _: "failed")
    assert previous.read_bytes() == prior

    broken = typed_rows(data)
    broken["observations"] = iter(())
    with pytest.raises(SnapshotError):
        publish(data, state, rows=broken)
    assert previous.read_bytes() == prior

    def bad_outcome():
        for row in read_rows(data, "conditions"):
            yield row, Outcome(Condition("unknown-test-key", "44054006", DAY, None))

    broken = typed_rows(data)
    broken["conditions"] = bad_outcome()
    with pytest.raises(SnapshotError):
        publish(data, state, rows=broken)
    assert previous.read_bytes() == prior

    def locked_replace(*args):
        raise PermissionError("PRIVATE_CANARY")
    monkeypatch.setattr(os, "replace", locked_replace)
    with pytest.raises(SnapshotError) as error:
        publish(data, state)
    assert "PRIVATE_CANARY" not in str(error.value)
    assert previous.read_bytes() == prior


@pytest.mark.parametrize("verification_keyword", ["verify", "verify_protocols"])
def test_source_mutation_during_verification_preserves_old_snapshot(tmp_path, verification_keyword):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    path = publish(data, state)
    old = path.read_bytes()

    def mutate_source(_):
        with (data / "observations.csv").open("ab") as stream:
            stream.write(b"\n")
        return "passed"

    with pytest.raises(SnapshotError, match="source changed"):
        publish(data, state, **{verification_keyword: mutate_source})
    assert path.read_bytes() == old


def test_os_backed_lock_blocks_second_process_and_releases(tmp_path):
    state = tmp_path / "state"
    script = """import sys
from pathlib import Path
from trace_clinical.snapshot import state_lock
with state_lock(Path(sys.argv[1])):
    print("acquired")
"""
    # Check an actual independent process, not merely a lockfile's presence.
    with state_lock(state):
        attempt = subprocess.run([sys.executable, "-c", script, str(state)],
                                 capture_output=True, text=True, timeout=10)
        assert attempt.returncode != 0
        assert "state is busy" in attempt.stderr
    attempt = subprocess.run([sys.executable, "-c", script, str(state)],
                             capture_output=True, text=True, timeout=10)
    assert attempt.returncode == 0
    assert attempt.stdout.strip() == "acquired"


def test_changed_key_fails_before_replacement(tmp_path):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    path = publish(data, state)
    old = path.read_bytes()
    with pytest.raises(SnapshotError, match="key"):
        publish(data, state, key_fingerprint="0" * 64)
    assert path.read_bytes() == old


def test_batch_boundary_preserves_all_rows_and_duplicate_accounting(tmp_path):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data, n_obs=16_385)
    path = publish(data, state)
    with duckdb.connect(str(path), read_only=True) as db:
        assert db.execute("SELECT count(*) FROM observations").fetchone() == (16_385,)
        assert db.execute("SELECT total,accepted,rejected,duplicate FROM accounting "
                          "WHERE source='observations'").fetchone() == (16_387, 16_385, 1, 1)


def test_rejected_domain_row_still_blocks_capability_and_has_safe_audit(tmp_path):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    streams = typed_rows(data)

    def rejected_medications():
        for row in read_rows(data, "medications"):
            yield row, Outcome(reason="invalid_date",
                               capabilities=(Capability("ingredient", "metformin", "", True),),
                               hits=("stop_cleared",))

    streams["medications"] = rejected_medications()
    path = publish(data, state, rows=streams)
    with duckdb.connect(str(path), read_only=True) as db:
        assert db.execute("SELECT total,accepted,rejected,duplicate FROM accounting "
                          "WHERE source='medications'").fetchone() == (1, 0, 1, 0)
        assert db.execute("SELECT * FROM audit WHERE source='medications'").fetchall() == [
            ("medications", 1, "rejected", "invalid_date")
        ]
        assert db.execute("SELECT blocked FROM capabilities WHERE kind='ingredient' "
                          "AND target='metformin'").fetchone() == (True,)


@pytest.mark.parametrize("invalid", [Decimal("0.0000000000000000001"), 5.7, "5.7"])
def test_no_implicit_decimal_conversion_or_rounding(tmp_path, invalid):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    streams = typed_rows(data)

    def invalid_observations():
        for row in read_rows(data, "observations"):
            if isinstance(row, Audit):
                yield row
            else:
                yield row, Outcome(Observation(PATIENT_KEY, "4548-4", DAY, "numeric",
                                               invalid, None, "%"))

    streams["observations"] = invalid_observations()
    with pytest.raises(SnapshotError):
        publish(data, state, rows=streams)
    assert not (state / "snapshot.duckdb").exists()


def test_decimal_with_insignificant_zeros_roundtrips_exactly(tmp_path):
    data, state = tmp_path / "input", tmp_path / "state"
    make_source(data)
    streams = typed_rows(data)
    trailing_zeroes = Decimal("12345678901234567890.1234567890123456780000")

    def observations():
        for row in read_rows(data, "observations"):
            if isinstance(row, Audit):
                yield row
            else:
                yield row, Outcome(Observation(PATIENT_KEY, "4548-4", DAY, "numeric",
                                               trailing_zeroes, None, "%"))

    streams["observations"] = observations()
    path = publish(data, state, rows=streams)
    with duckdb.connect(str(path), read_only=True) as db:
        assert db.execute("SELECT numeric_value::VARCHAR FROM observations").fetchall() == [
            ("12345678901234567890.123456789012345678",),
            ("12345678901234567890.123456789012345678",),
        ]
