"""Single-writer snapshot publication; all data and evidence stay local."""
import os
import re
import stat
import tempfile
import uuid
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from importlib.resources import files
from pathlib import Path

import duckdb

from .contracts import (
    HEADERS, LOCK_FILE, PRESET_ID, SCHEMA_VERSION, SNAPSHOT_FILE, Accounting,
    Audit, Capability, Condition, Medication, Observation, Outcome, Patient,
    Source, SourceRow, Verification,
)
from .intake import count_records, source_fingerprint
from .state import private_file_owner, protect_candidate_directory
from .validation import exact_decimal

BATCH_SIZE = 8192
SOURCE_VERIFICATION_SCOPE = "four-fixed-protocols-v1"
RECORD_TYPES = {
    "patients": Patient, "conditions": Condition,
    "medications": Medication, "observations": Observation,
}
RowResult = Audit | tuple[SourceRow, Outcome]


class SnapshotError(RuntimeError):
    """A safe failure; no raw rows, private paths or underlying exception text."""


@dataclass(slots=True)
class StateLock:
    directory: Path
    _active: bool = False


@contextmanager
def state_lock(state_dir: Path) -> Iterator[StateLock]:
    """Use this same nonblocking process lock for ingestion and serving."""
    with private_file_owner(), _state_lock(state_dir) as lock:
        yield lock


@contextmanager
def _state_lock(state_dir: Path) -> Iterator[StateLock]:
    fd = None
    lock = StateLock(state_dir.absolute())
    try:
        lock.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = lock.directory.stat()
        if not stat.S_ISDIR(info.st_mode):
            raise SnapshotError("state directory is not a directory")
        if os.name == "posix" and (
            info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o077
        ):
            raise SnapshotError("state directory must be owner-private")
        path = lock.directory / LOCK_FILE
        fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
                     | getattr(os, "O_BINARY", 0), 0o600)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise SnapshotError("invalid state lock")
        if os.name == "posix" and (
            info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o077
        ):
            raise SnapshotError("state lock must be owner-private")
        if info.st_size == 0:
            os.write(fd, b"\0")
        os.lseek(fd, 0, os.SEEK_SET)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SnapshotError("state is busy") from None
        lock._active = True
    except OSError:
        if fd is not None:
            os.close(fd)
        raise SnapshotError("cannot open private state lock") from None
    except BaseException:
        if fd is not None:
            os.close(fd)
        raise
    try:
        yield lock
    finally:
        lock._active = False
        os.close(fd)


class _Batches:
    def __init__(self, conn: duckdb.DuckDBPyConnection):
        self.conn = conn
        self.buffers: dict[str, list[tuple]] = {}

    def add(self, table: str, row: tuple) -> None:
        pending = self.buffers.setdefault(table, [])
        pending.append(row)
        if len(pending) >= BATCH_SIZE:
            self.flush(table)

    def flush(self, table: str) -> None:
        if table == "medication_ingredients":
            self.flush("medications")
        pending = self.buffers.get(table)
        if not pending:
            return
        appender = self.conn.appender(table)
        appender.append_rows(pending)
        appender.flush()
        pending.clear()

    def flush_all(self) -> None:
        for table in self.buffers:
            self.flush(table)


def _fold_capability(
    folded: dict[tuple[str, str], Capability], value: Capability
) -> None:
    key = (value.kind, value.target)
    previous = folded.get(key)
    if previous is None:
        folded[key] = value
        return
    if previous.unit and value.unit and previous.unit != value.unit:
        raise SnapshotError("conflicting canonical capability units")
    folded[key] = Capability(
        value.kind, value.target, previous.unit or value.unit,
        previous.blocked or value.blocked,
    )


def _validated_record(
    record: Patient | Condition | Medication | Observation,
) -> Patient | Condition | Medication | Observation:
    if not isinstance(record.patient_key, str) or not re.fullmatch(r"[0-9a-f]{64}", record.patient_key):
        raise SnapshotError("invalid typed patient key")
    if isinstance(record, Patient):
        days = (record.birth_date,)
    elif isinstance(record, Observation):
        days = (record.day,)
        if record.kind == "numeric":
            if not isinstance(record.numeric_value, Decimal):
                raise SnapshotError("numeric record must contain an exact decimal")
            # The appender can round decimals with excess insignificant trailing digits.
            record = record._replace(numeric_value=exact_decimal(str(record.numeric_value)))
    else:
        days = (record.start_date,) if record.stop_date is None else (record.start_date, record.stop_date)
    if any(type(day) is not date for day in days):
        raise SnapshotError("record dates must be calendar dates")
    return record


def _write_source(
    writer: _Batches, source: Source, results: Iterable[RowResult],
    capabilities: dict[tuple[str, str], Capability],
) -> Accounting:
    total = accepted = rejected = duplicate = 0
    hits: Counter[str] = Counter()
    for result in results:
        total += 1
        if isinstance(result, Audit):
            row = result
            if row.source != source or row.ordinal != total:
                raise SnapshotError("source row ordinals do not reconcile")
        else:
            supplied, outcome = result
            if supplied.source != source or supplied.ordinal != total:
                raise SnapshotError("source row ordinals do not reconcile")
            for capability in outcome.capabilities:
                _fold_capability(capabilities, capability)
            hits.update(set(outcome.hits))
            if outcome.record is not None:
                if not isinstance(outcome.record, RECORD_TYPES[source]):
                    raise SnapshotError("typed record does not match its source")
                if source == "medications" and outcome.record.exposure_id != total:
                    raise SnapshotError("medication exposure does not match source ordinal")
                writer.add(source, _validated_record(outcome.record))
                for ingredient in outcome.ingredients:
                    writer.add("medication_ingredients", ingredient)
                accepted += 1
                continue
            row = Audit(source, total, "rejected", outcome.reason)
        if row.disposition == "duplicate":
            duplicate += 1
        elif row.disposition == "rejected":
            rejected += 1
        else:
            raise SnapshotError("invalid terminal disposition")
        writer.add("audit", row)
    writer.flush_all()
    for rule, count in sorted(hits.items()):
        writer.add("rule_hits", (source, rule, count))
    accounting = Accounting(source, total, accepted, rejected, duplicate)
    writer.add("accounting", accounting)
    return accounting


def _validate_candidate(
    path: Path, metadata: Mapping[str, str], accounting: Mapping[Source, Accounting],
) -> None:
    with duckdb.connect(str(path), read_only=True) as conn:
        observed_metadata = dict(conn.execute("SELECT name,value FROM metadata").fetchall())
        if observed_metadata != metadata:
            raise SnapshotError("candidate metadata failed verification")
        all_counts = {row[0]: Accounting(*row) for row in conn.execute(
            "SELECT source,total,accepted,rejected,duplicate FROM accounting"
        ).fetchall()}
        if all_counts != accounting or set(all_counts) != set(HEADERS):
            raise SnapshotError("candidate accounting failed verification")
        for source, counts in accounting.items():
            accepted = conn.execute(f"SELECT count(*) FROM {source}").fetchone()[0]
            rejected, duplicate = conn.execute(
                """SELECT count(*) FILTER (WHERE disposition='rejected'),
                          count(*) FILTER (WHERE disposition='duplicate')
                   FROM audit WHERE source=?""", (source,),
            ).fetchone()
            bad_ordinal = conn.execute(
                "SELECT count(*) FROM audit WHERE source=? AND ordinal>?",
                (source, counts.total),
            ).fetchone()[0]
            bad_rule_count = conn.execute(
                "SELECT count(*) FROM rule_hits WHERE source=? AND count>?",
                (source, counts.total),
            ).fetchone()[0]
            if (accepted, rejected, duplicate) != (
                counts.accepted, counts.rejected, counts.duplicate
            ) or counts.total != accepted + rejected + duplicate or bad_ordinal or bad_rule_count:
                raise SnapshotError("candidate rows failed reconciliation")


def _check_previous(path: Path, key_fingerprint: str) -> None:
    if not path.exists():
        return
    with duckdb.connect(str(path), read_only=True) as conn:
        identity = dict(conn.execute(
            "SELECT name,value FROM metadata WHERE name IN ('approved','key_fingerprint')"
        ).fetchall())
    if identity.get("approved") != "1" or identity.get("key_fingerprint") != key_fingerprint:
        raise SnapshotError("existing snapshot key or approval mismatch")


def publish_snapshot(
    lock: StateLock, *, data_dir: Path, source_fingerprint_before: str,
    rows: Mapping[Source, Iterable[RowResult]], key_fingerprint: str,
    rules_version: str, verify: Callable[[Path], Verification] | None = None,
    verify_protocols: Callable[[Path], Verification] | None = None,
) -> Path:
    """Build, reconcile, independently verify, then atomically replace under lock."""
    if verify is not None and verify_protocols is not None:
        raise SnapshotError("choose one candidate verification scope")
    if not lock._active:
        raise SnapshotError("active state lock required")
    if set(rows) != set(HEADERS):
        raise SnapshotError("four source streams required")
    if not re.fullmatch(r"[0-9a-f]{64}", key_fingerprint):
        raise SnapshotError("invalid key fingerprint")
    if not re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", rules_version):
        raise SnapshotError("invalid rules version")
    destination = lock.directory / SNAPSHOT_FILE
    try:
        _check_previous(destination, key_fingerprint)
        if source_fingerprint(data_dir) != source_fingerprint_before:
            raise SnapshotError("source changed before candidate build")
        metadata = {
            "schema_version": SCHEMA_VERSION, "rules_version": rules_version,
            "key_fingerprint": key_fingerprint, "source_fingerprint": source_fingerprint_before,
            "snapshot_id": uuid.uuid4().hex, "approved": "0", "verification": "not_run",
            "verification_preset": "", "verification_snapshot": "",
        }
        with tempfile.TemporaryDirectory(
            dir=lock.directory, prefix=".candidate-", ignore_cleanup_errors=True
        ) as temporary:
            candidate_directory = Path(temporary)
            protect_candidate_directory(candidate_directory, created=True)
            candidate = candidate_directory / SNAPSHOT_FILE
            with duckdb.connect(str(candidate)) as conn:
                protect_candidate_directory(candidate_directory, created=False)
                conn.execute("BEGIN TRANSACTION")
                conn.execute(files("trace_clinical").joinpath("schema.sql").read_text("utf-8"))
                writer = _Batches(conn)
                folded: dict[tuple[str, str], Capability] = {}
                accounting = {
                    source: _write_source(writer, source, rows[source], folded)
                    for source in HEADERS
                }
                for capability in sorted(folded.values()):
                    writer.add("capabilities", capability)
                for item in sorted(metadata.items()):
                    writer.add("metadata", item)
                writer.flush_all()
                protect_candidate_directory(candidate_directory, created=False)
                conn.execute("COMMIT")
                conn.execute("CHECKPOINT")
            for source, counts in accounting.items():
                if count_records(data_dir, source) != counts.total:
                    raise SnapshotError("source rows failed reconciliation")
            _validate_candidate(candidate, metadata, accounting)
            verifier = verify_protocols if verify_protocols is not None else verify
            if verifier is not None:
                status = verifier(candidate)
                if status not in ("passed", "withheld"):
                    raise SnapshotError("candidate verification did not succeed")
                metadata.update(
                    verification=status, verification_preset=PRESET_ID,
                    verification_snapshot=metadata["snapshot_id"],
                )
                if verify_protocols is not None:
                    metadata["source_verification_scope"] = SOURCE_VERIFICATION_SCOPE
            metadata["approved"] = "1"
            with duckdb.connect(str(candidate)) as conn:
                conn.execute("BEGIN TRANSACTION")
                for name in ("verification", "verification_preset", "verification_snapshot", "approved"):
                    conn.execute("UPDATE metadata SET value=? WHERE name=?", (metadata[name], name))
                if "source_verification_scope" in metadata:
                    conn.execute("INSERT INTO metadata VALUES (?,?)",
                                 ("source_verification_scope", SOURCE_VERIFICATION_SCOPE))
                conn.execute("COMMIT")
                conn.execute("CHECKPOINT")
            _validate_candidate(candidate, metadata, accounting)
            if source_fingerprint(data_dir) != source_fingerprint_before:
                raise SnapshotError("source changed during candidate build")
            protect_candidate_directory(candidate_directory, created=False)
            os.replace(candidate, destination)
        return destination
    except SnapshotError:
        raise
    except Exception:
        raise SnapshotError("candidate build or publication failed") from None
