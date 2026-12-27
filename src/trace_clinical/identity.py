"""Private, stable patient linkage and key lifecycle."""
from collections import Counter
from collections.abc import Iterable
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import stat
import tempfile

from .contracts import DOMAIN, KEY_CHECK_DOMAIN, KEY_FILE, SNAPSHOT_FILE, Outcome, Patient, SourceRow
from .validation import opaque_id, written_day


def _valid_key(key: bytes) -> None:
    if not isinstance(key, bytes) or len(key) != 32:
        raise ValueError("invalid linkage key")


def pseudonym(source_id: str, key: bytes) -> str:
    _valid_key(key)
    return hmac.digest(key, DOMAIN + opaque_id(source_id).encode("utf-8"), "sha256").hex()


def key_fingerprint(key: bytes) -> str:
    _valid_key(key)
    return hashlib.sha256(KEY_CHECK_DOMAIN + key).hexdigest()


def _private(info: os.stat_result, *, directory: bool) -> bool:
    mode = info.st_mode
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return False
    if directory:
        if not stat.S_ISDIR(mode):
            return False
    elif not stat.S_ISREG(mode) or info.st_nlink != 1:
        return False
    return os.name != "posix" or (info.st_uid == os.getuid() and mode & 0o077 == 0)


def _read_key(path: Path) -> bytes:
    before = path.lstat()
    if not _private(before, directory=False):
        raise ValueError("linkage key is not private")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not _private(opened, directory=False) or not os.path.samestat(before, opened):
            raise ValueError("linkage key is not private")
        key = stream.read(33)
    _valid_key(key)
    return key


def _create_key(path: Path) -> bytes:
    key = secrets.token_bytes(32)
    pending = None
    try:
        fd, pending = tempfile.mkstemp(prefix=".linkage-", dir=path.parent)
        with os.fdopen(fd, "wb") as stream:
            stream.write(key)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(pending, path)
    except OSError:
        raise ValueError("linkage key could not be created") from None
    finally:
        if pending is not None:
            try:
                os.unlink(pending)
            except OSError:
                raise ValueError("linkage key staging cleanup failed") from None
    return key


def load_or_create_key(state_dir: Path, expected_fingerprint: str | None = None) -> bytes:
    """Call under the shared state lock in an owner-private directory.

    Windows callers must establish private ACLs; POSIX ownership and mode are checked here.
    """
    directory = Path(state_dir)
    try:
        if expected_fingerprint is None:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not _private(directory.lstat(), directory=True):
            raise ValueError("state directory is not private")
        if expected_fingerprint is None and os.path.lexists(directory / SNAPSHOT_FILE):
            raise ValueError("existing snapshot requires linkage key fingerprint")
        path = directory / KEY_FILE
        try:
            key = _read_key(path)
        except FileNotFoundError:
            if expected_fingerprint is not None:
                raise ValueError("linkage key missing") from None
            key = _create_key(path)
        if expected_fingerprint is not None:
            if (not isinstance(expected_fingerprint, str) or not expected_fingerprint.isascii()
                    or not hmac.compare_digest(key_fingerprint(key), expected_fingerprint)):
                raise ValueError("linkage key fingerprint mismatch")
        return key
    except FileNotFoundError:
        raise ValueError("linkage key missing") from None
    except OSError:
        raise ValueError("linkage key or state directory unavailable") from None


def normalize_patients(
    rows: Iterable[SourceRow], key: bytes,
) -> tuple[dict[str, Patient], list[tuple[SourceRow, Outcome]]]:
    """Classify canonical patient rows and retain the raw-to-pseudo map privately.

    Full-row duplicates were removed by intake; remaining same-ID rows all conflict.
    """
    _valid_key(key)
    rows = list(rows)
    ids: list[str | None] = []
    for row in rows:
        try:
            ids.append(opaque_id(row.fields["Id"]))
        except ValueError:
            ids.append(None)
    counts = Counter(source_id for source_id in ids if source_id is not None)
    known: dict[str, Patient] = {}
    keys: set[str] = set()
    outcomes: list[tuple[SourceRow, Outcome]] = []
    for row, source_id in zip(rows, ids, strict=True):
        if source_id is None:
            outcome = Outcome(reason="invalid_id")
        elif counts[source_id] > 1:
            outcome = Outcome(reason="conflicting_patient")
        else:
            raw_birth = row.fields["BIRTHDATE"]
            try:
                birth = written_day(raw_birth)
            except ValueError:
                outcome = Outcome(reason="invalid_date")
            else:
                patient_key = pseudonym(source_id, key)
                if patient_key in keys:
                    raise ValueError("patient pseudonym collision")
                keys.add(patient_key)
                record = Patient(patient_key, birth)
                known[source_id] = record
                hits = ("date_normalized",) if raw_birth != birth.isoformat() else ()
                outcome = Outcome(record=record, hits=hits)
        outcomes.append((row, outcome))
    return known, outcomes
