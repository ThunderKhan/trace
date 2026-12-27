from datetime import date
import hashlib
import hmac
import os
from stat import S_IMODE

import pytest

from trace_clinical import identity
from trace_clinical.contracts import KEY_FILE, SNAPSHOT_FILE, Patient, SourceRow
from tests.support.fixture_contract import TEST_KEY


def patient(ordinal, source_id, birth="2000-01-02", first="SECRET_NAME_CANARY"):
    return SourceRow("patients", ordinal, {
        "Id": source_id, "BIRTHDATE": birth, "FIRST": first,
        "ADDRESS": "SECRET_ADDRESS_CANARY", "SSN": "SECRET_SSN_CANARY",
    })


def private_state(tmp_path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    return state


def test_pseudonym_known_vector_and_domain_separation():
    assert identity.pseudonym("fixture-01", TEST_KEY) == (
        "e28e602a65d011cd3b1a04b32b5f08adabb52443cf9e56cde10a6ea828b5f564")
    assert identity.key_fingerprint(TEST_KEY) == hashlib.sha256(
        b"trace:v1:key-check\x00" + TEST_KEY).hexdigest()
    assert identity.pseudonym("fixture-01", TEST_KEY) != hmac.digest(
        TEST_KEY, b"trace:v1:encounter\x00fixture-01", "sha256").hex()
    assert identity.pseudonym("fixture-01", TEST_KEY) != identity.pseudonym(
        "fixture-01", bytes(reversed(TEST_KEY)))


def test_opaque_ids_are_not_coerced_and_output_drops_pii():
    ids = ["001", "1", "A", "a", "a b", "ü"]
    known, outcomes = identity.normalize_patients(
        [patient(i, value) for i, value in enumerate(ids, 1)], TEST_KEY)
    assert set(known) == set(ids)
    assert len({p.patient_key for p in known.values()}) == len(ids)
    assert all(value == Patient(identity.pseudonym(key, TEST_KEY), date(2000, 1, 2))
               for key, value in known.items())
    assert all(outcome.record == known[row.fields["Id"]] for row, outcome in outcomes)
    assert tuple(Patient._fields) == ("patient_key", "birth_date")
    assert "SECRET_" not in repr(outcomes)


@pytest.mark.parametrize("bad", ["", " ", " 1", "1 ", "a\n", "a\x00b"])
def test_invalid_id_has_priority_and_no_raw_message(bad):
    row = patient(1, bad, "2019-02-30")
    known, outcomes = identity.normalize_patients([row], TEST_KEY)
    assert known == {}
    assert outcomes[0][1].reason == "invalid_id"
    with pytest.raises(ValueError, match="^invalid identifier$"):
        identity.pseudonym(bad, TEST_KEY)


@pytest.mark.parametrize("bad", ["", "2000-02-30", "2000-01-02garbage"])
def test_invalid_birth_date_is_rejected(bad):
    known, outcomes = identity.normalize_patients([patient(1, "fixture", bad)], TEST_KEY)
    assert known == {}
    assert outcomes[0][1].reason == "invalid_date"


def test_birth_timestamp_keeps_written_day():
    known, outcomes = identity.normalize_patients(
        [patient(1, "fixture", "2000-01-02T00:01:00+14:00")], TEST_KEY)
    assert known["fixture"].birth_date == date(2000, 1, 2)
    assert outcomes[0][1].hits == ("date_normalized",)


def test_all_conflicting_canonical_patient_rows_are_rejected_independent_of_order():
    rows = [patient(1, "fixture"), patient(2, "fixture", "not-a-date"),
            patient(3, "other"), patient(4, "other", first="OTHER_CANARY"),
            patient(5, "valid")]
    for ordering in (rows, list(reversed(rows))):
        known, outcomes = identity.normalize_patients(iter(ordering), TEST_KEY)
        assert set(known) == {"valid"}
        assert {row.ordinal: outcome.reason for row,outcome in outcomes} == {
            1:"conflicting_patient", 2:"conflicting_patient", 3:"conflicting_patient",
            4:"conflicting_patient", 5:None}


def test_collision_aborts_whole_mapping_without_identifiers(monkeypatch):
    monkeypatch.setattr(identity, "pseudonym", lambda *_: "0"*64)
    with pytest.raises(ValueError, match="^patient pseudonym collision$"):
        identity.normalize_patients([patient(1, "private-one"), patient(2, "private-two")],
                                    TEST_KEY)


def test_invalid_key_rejected_even_for_empty_dataset():
    with pytest.raises(ValueError, match="^invalid linkage key$"):
        identity.normalize_patients([], b"bad")


def test_key_created_once_and_reused_without_snapshot(tmp_path):
    state = tmp_path / "state"
    key = identity.load_or_create_key(state)
    assert len(key) == 32
    assert (state / KEY_FILE).read_bytes() == key
    assert identity.load_or_create_key(state) == key
    assert identity.load_or_create_key(tmp_path / "another-state") != key
    assert set(p.name for p in state.iterdir()) == {KEY_FILE}
    if os.name == "posix":
        assert S_IMODE(state.stat().st_mode) & 0o077 == 0
        assert S_IMODE((state / KEY_FILE).stat().st_mode) & 0o077 == 0


def test_snapshot_missing_key_refuses_regeneration(tmp_path):
    state = private_state(tmp_path)
    (state / SNAPSHOT_FILE).touch()
    with pytest.raises(ValueError, match="^existing snapshot requires linkage key fingerprint$"):
        identity.load_or_create_key(state)
    with pytest.raises(ValueError, match="^linkage key missing$"):
        identity.load_or_create_key(state, identity.key_fingerprint(TEST_KEY))
    assert not (state / KEY_FILE).exists()


def test_established_snapshot_key_fingerprint_verified(tmp_path):
    state = private_state(tmp_path)
    key = identity.load_or_create_key(state)
    (state / SNAPSHOT_FILE).touch()
    with pytest.raises(ValueError, match="^existing snapshot requires linkage key fingerprint$"):
        identity.load_or_create_key(state)
    assert identity.load_or_create_key(state, identity.key_fingerprint(key)) == key
    with pytest.raises(ValueError, match="^linkage key fingerprint mismatch$"):
        identity.load_or_create_key(state, identity.key_fingerprint(bytes(reversed(key))))
    assert (state / KEY_FILE).read_bytes() == key


def test_truncated_key_fails_and_is_not_replaced(tmp_path):
    state = private_state(tmp_path)
    path = state / KEY_FILE
    path.write_bytes(b"bad")
    if os.name == "posix":
        path.chmod(0o600)
    with pytest.raises(ValueError, match="^invalid linkage key$"):
        identity.load_or_create_key(state)
    assert path.read_bytes() == b"bad"


def test_failed_publication_leaves_no_partial_key(tmp_path, monkeypatch):
    state = private_state(tmp_path)
    def fail(*args):
        raise OSError("PRIVATE_PATH_CANARY")
    monkeypatch.setattr(identity.os, "link", fail)
    with pytest.raises(ValueError, match="^linkage key could not be created$") as exc:
        identity.load_or_create_key(state)
    assert exc.value.__cause__ is None
    assert not list(state.iterdir())


@pytest.mark.skipif(os.name != "posix", reason="POSIX owner-only permission checks")
def test_insecure_state_or_key_fails(tmp_path):
    state = private_state(tmp_path)
    state.chmod(0o755)
    with pytest.raises(ValueError, match="^state directory is not private$"):
        identity.load_or_create_key(state)
    state.chmod(0o700)
    key = state / KEY_FILE
    key.write_bytes(TEST_KEY)
    key.chmod(0o644)
    with pytest.raises(ValueError, match="^linkage key is not private$"):
        identity.load_or_create_key(state)


@pytest.mark.skipif(os.name != "posix", reason="Linux symlink and special-file checks")
def test_key_symlink_and_fifo_fail(tmp_path):
    state = private_state(tmp_path)
    outside = tmp_path / "elsewhere"
    outside.write_bytes(TEST_KEY)
    outside.chmod(0o600)
    key = state / KEY_FILE
    key.symlink_to(outside)
    with pytest.raises(ValueError, match="^linkage key is not private$"):
        identity.load_or_create_key(state)
    key.unlink()
    os.mkfifo(key, mode=0o600)
    with pytest.raises(ValueError, match="^linkage key is not private$"):
        identity.load_or_create_key(state)
