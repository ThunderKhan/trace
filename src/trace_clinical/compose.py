"""One producer pipeline. The snapshot writer remains the only publication owner."""
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
import re

import duckdb

from .contracts import Audit, Outcome, Patient, PRESET, PRESET_ID, QuerySpec, RULES_VERSION, SCHEMA_VERSION, SNAPSHOT_FILE, SourceRow, Verification
from .diagnoses import normalize_condition
from .identity import key_fingerprint, load_or_create_key, normalize_patients
from .intake import read_rows, source_fingerprint
from .medications import MedicationProfile, process_medication
from .observations import normalize_observation
from .query import qualifying_membership, supports_query
from .snapshot import RowResult, StateLock, publish_snapshot, state_lock
from .state import StateError, prepare_state_directory
from .verify import verify_preset


def approved_key_fingerprint(state: Path, *, required: bool = False) -> str | None:
    path = state / SNAPSHOT_FILE
    if not path.exists():
        if required:
            raise StateError("approved snapshot unavailable")
        return None
    try:
        with duckdb.connect(str(path), read_only=True, config={"enable_external_access": False}) as db:
            metadata = dict(db.execute("SELECT name,value FROM metadata").fetchall())
        fingerprint = metadata.get("key_fingerprint", "")
        if (metadata.get("approved") != "1" or metadata.get("schema_version") != SCHEMA_VERSION
                or not re.fullmatch(r"[0-9a-f]{64}", fingerprint)):
            raise StateError("approved snapshot unavailable")
        if required and (
            metadata.get("rules_version") != RULES_VERSION
            or metadata.get("verification") not in ("passed", "withheld")
            or metadata.get("verification_preset") != PRESET_ID
            or not metadata.get("snapshot_id")
            or metadata.get("verification_snapshot") != metadata["snapshot_id"]
        ):
            raise StateError("snapshot verification is stale or unavailable; ingest again")
        return fingerprint
    except duckdb.Error:
        raise StateError("approved snapshot unavailable") from None


def private_key(state: Path, *, required: bool = False) -> bytes:
    fingerprint = approved_key_fingerprint(state, required=required)
    try:
        return load_or_create_key(state, fingerprint)
    except ValueError:
        raise StateError("linkage key unavailable or inconsistent") from None


def _patient_stream(
    rows: Iterable[SourceRow | Audit], key: bytes,
) -> tuple[Mapping[str, Patient], Iterator[RowResult]]:
    inputs = list(rows)
    known, outcomes = normalize_patients(
        (row for row in inputs if isinstance(row, SourceRow)), key,
    )
    classified = iter(outcomes)
    return known, (row if isinstance(row, Audit) else next(classified) for row in inputs)


def _event_stream(
    rows: Iterable[SourceRow | Audit], normalize: Callable[[SourceRow], Outcome],
) -> Iterator[RowResult]:
    for row in rows:
        yield row if isinstance(row, Audit) else (row, normalize(row))


def _verify(candidate: Path, data_dir: Path, key: bytes) -> Verification:
    spec = QuerySpec.model_validate(PRESET)
    with duckdb.connect(str(candidate), read_only=True, config={"enable_external_access": False}) as db:
        members = qualifying_membership(db, spec) if supports_query(db, spec) else None
    return verify_preset(data_dir, key, members)


def _build_snapshot_locked(data_dir: Path, lock: StateLock) -> None:
    key = private_key(lock.directory)
    source_hash = source_fingerprint(data_dir)
    patients, patient_rows = _patient_stream(read_rows(data_dir, "patients"), key)
    profile = MedicationProfile()
    for row in read_rows(data_dir, "medications"):
        # Unlinked rows are still audited, but cannot define accepted product identity.
        if isinstance(row, SourceRow) and row.fields["PATIENT"] in patients:
            profile.observe(row)
    rows = {
        "patients": patient_rows,
        "conditions": _event_stream(read_rows(data_dir, "conditions"),
                                    lambda row: normalize_condition(row, patients)),
        "medications": _event_stream(read_rows(data_dir, "medications"),
                                     lambda row: process_medication(row, patients, profile)),
        "observations": _event_stream(read_rows(data_dir, "observations"),
                                       lambda row: normalize_observation(row, patients)),
    }
    publish_snapshot(
        lock, data_dir=data_dir, source_fingerprint_before=source_hash,
        rows=rows, key_fingerprint=key_fingerprint(key), rules_version=RULES_VERSION,
        verify=lambda candidate: _verify(candidate, data_dir, key),
    )


@contextmanager
def ingested_snapshot(data_dir: Path, state_dir: Path) -> Iterator[Path]:
    """Build the current input and retain only the private state lock through serving."""
    data_dir = data_dir.resolve()
    state = prepare_state_directory(state_dir, create=True, data_dir=data_dir)
    with state_lock(state) as lock:
        _build_snapshot_locked(data_dir, lock)
        yield state


def ingest(data_dir: Path, state_dir: Path) -> None:
    with ingested_snapshot(data_dir, state_dir):
        pass
