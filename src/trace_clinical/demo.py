"""Run a generated-data-only demonstration of real ingestion and independent Verify."""

import csv
import hashlib
import hmac
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

from .compose import ingest, private_key
from .contracts import DOMAIN, HEADERS, PRESET, PRESET_ID, SNAPSHOT_FILE, QuerySpec, Reason, Source
from .intake import source_fingerprint
from .query import qualifying_membership, supports_query
from .release import release_query
from .snapshot import state_lock
from .state import prepare_state_directory
from .verify import verify_preset


@dataclass(frozen=True)
class _Corruption:
    label: str
    source: Source
    fields: dict[str, str] = field(repr=False)
    reason: Reason
    blocks_preset: bool = False


@dataclass(frozen=True)
class _Fixture:
    expected_ids: frozenset[str] = field(repr=False)
    totals: dict[Source, int]
    rejected: tuple[Source, int, Reason] | None


@dataclass(frozen=True)
class _Check:
    label: str
    passed: bool
    evidence: str


def _write_fixture(data_dir: Path, corruption: _Corruption | None) -> _Fixture:
    data_dir.mkdir(parents=True)
    rows = {source: [] for source in HEADERS}
    qualified = frozenset(f"generated-qualifier-{i}" for i in range(10))

    def person(identifier: str) -> None:
        rows["patients"].append({
            "Id": identifier, "BIRTHDATE": "2000-01-02",
            "FIRST": "TRACE-DEMO-PRIVATE-CANARY", "ADDRESS": "Invented address",
        })
        rows["conditions"].append({
            "PATIENT": identifier, "START": "2020-05-02", "CODE": "44054006",
            "DESCRIPTION": "Diabetes",
        })

    def medication(identifier: str, start: str = "2018-01-02") -> None:
        rows["medications"].append({
            "PATIENT": identifier, "START": start, "CODE": "860975",
            "DESCRIPTION": "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        })

    def lab(identifier: str, value: str, day: str = "2018-01-03T00:01:00+14:00") -> None:
        rows["observations"].append({
            "PATIENT": identifier, "DATE": day, "CODE": "4548-4",
            "VALUE": value, "UNITS": "%", "TYPE": "numeric",
        })

    for identifier in sorted(qualified):
        person(identifier)
        medication(identifier)
        lab(identifier, "5.8")

    # Hand-labeled exclusions: equality, same calendar day, preadult first use,
    # and high-before + low-after measurements that must not be combined.
    for case in ("equal", "same", "early", "split"):
        identifier = f"generated-control-{case}"
        person(identifier)
        medication(identifier)
        if case == "equal":
            lab(identifier, "5.7")
        elif case == "same":
            lab(identifier, "6.0", "2018-01-02T23:59:00-10:00")
        elif case == "early":
            medication(identifier, "2018-01-01")
            lab(identifier, "6.0")
        else:
            lab(identifier, "6.0", "2018-01-01")
            lab(identifier, "5.0")

    rejected = None
    if corruption is not None:
        rows[corruption.source].append(corruption.fields)
        rejected = (corruption.source, len(rows[corruption.source]), corruption.reason)
    for source, header in HEADERS.items():
        with (data_dir / f"{source}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows[source])
    return _Fixture(qualified, {source: len(values) for source, values in rows.items()}, rejected)


def _corruptions() -> tuple[_Corruption, ...]:
    return (
        _Corruption("Invalid calendar date", "observations", {
            "PATIENT": "generated-qualifier-0", "DATE": "2018-02-30",
            "CODE": "10834-0", "VALUE": "3", "UNITS": "g/L", "TYPE": "numeric",
        }, "invalid_date"),
        _Corruption("Orphan patient reference", "observations", {
            "PATIENT": "generated-missing-parent", "DATE": "2018-01-03",
            "CODE": "4548-4", "VALUE": "6.0", "UNITS": "%", "TYPE": "numeric",
        }, "orphan_patient"),
        _Corruption("Unsupported laboratory unit", "observations", {
            "PATIENT": "generated-qualifier-0", "DATE": "2018-01-03",
            "CODE": "33914-3", "VALUE": "25", "UNITS": "mL/min", "TYPE": "numeric",
        }, "unsupported_unit"),
        _Corruption("Target-linked early medication", "medications", {
            "PATIENT": "generated-qualifier-0", "START": "2017-12-01",
            "CODE": "99999991", "DESCRIPTION": "metformin-500 mg oral tablet",
        }, "partial_ingredient", True),
    )


def _file_digest(path: Path) -> bytes:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


@contextmanager
def _candidate(case_dir: Path, corruption: _Corruption | None = None):
    data_dir, state_dir = case_dir / "data", case_dir / "state"
    fixture = _write_fixture(data_dir, corruption)
    fingerprint = source_fingerprint(data_dir)
    ingest(data_dir, state_dir)
    if source_fingerprint(data_dir) != fingerprint:
        raise RuntimeError("generated source changed")
    with state_lock(state_dir):
        key = private_key(state_dir, required=True)
        snapshot = state_dir / SNAPSHOT_FILE
        snapshot_digest = _file_digest(snapshot)
        with duckdb.connect(str(snapshot), read_only=True,
                            config={"enable_external_access": False}) as db:
            yield fixture, data_dir, key, db
        if _file_digest(snapshot) != snapshot_digest:
            raise RuntimeError("generated snapshot changed")
    if source_fingerprint(data_dir) != fingerprint:
        raise RuntimeError("generated source changed")


def _audit_matches(db, fixture: _Fixture) -> bool:
    expected = [] if fixture.rejected is None else [
        (*fixture.rejected[:2], "rejected", fixture.rejected[2])
    ]
    if db.execute("SELECT source,ordinal,disposition,reason FROM audit").fetchall() != expected:
        return False
    accounting = dict((source, (total, accepted, rejected, duplicate))
                      for source, total, accepted, rejected, duplicate in
                      db.execute("SELECT source,total,accepted,rejected,duplicate FROM accounting").fetchall())
    expected_counts = {}
    for source, total in fixture.totals.items():
        bad = int(fixture.rejected is not None and fixture.rejected[0] == source)
        expected_counts[source] = (total, total - bad, bad, 0)
    return accounting == expected_counts


def _approved_verification(db, status: str) -> bool:
    metadata = dict(db.execute("SELECT name,value FROM metadata").fetchall())
    return (metadata.get("approved") == "1" and metadata.get("verification") == status
            and metadata.get("verification_preset") == PRESET_ID
            and bool(metadata.get("snapshot_id"))
            and metadata.get("snapshot_id") == metadata.get("verification_snapshot"))


def _expected_key(identifier: str, key: bytes) -> str:
    return hmac.new(key, DOMAIN + identifier.encode("utf-8"), hashlib.sha256).hexdigest()


def _expected_members(fixture: _Fixture, key: bytes) -> frozenset[str]:
    return frozenset(_expected_key(identifier, key) for identifier in fixture.expected_ids)


def _correct_preset(db, spec: QuerySpec, fixture: _Fixture, data_dir: Path, key: bytes) -> bool:
    if not supports_query(db, spec):
        return False
    members = qualifying_membership(db, spec)
    return (members == _expected_members(fixture, key)
            and release_query(db, spec).model_dump() == {"status": "released", "count": len(members)}
            and verify_preset(data_dir, key, members) == "passed"
            and _approved_verification(db, "passed"))


def _altered_lab(spec: QuerySpec, **changes: str) -> QuerySpec:
    values = spec.model_dump()
    values["lab"].update(changes)
    return QuerySpec.model_validate(values)


def _run_checks(root: Path) -> tuple[_Check, ...]:
    spec = QuerySpec.model_validate(PRESET)
    withheld = {"status": "withheld"}
    with _candidate(root / "baseline") as (fixture, data_dir, key, db):
        low_withheld = release_query(db, _altered_lab(spec, threshold="99")).model_dump() == withheld
        baseline = _Check("Baseline hand-labeled cohort",
                          _audit_matches(db, fixture) and _correct_preset(db, spec, fixture, data_dir, key)
                          and low_withheld,
                          "Released, source Verify passed; low result withheld.")
        correct_members = qualifying_membership(db, spec)
        # Test a deliberately wrong query through the real SQL compiler, not a
        # monkeypatched production implementation or a published snapshot change.
        wrong_members = qualifying_membership(db, _altered_lab(spec, operator=">="))
        equality_key = _expected_key("generated-control-equal", key)
        comparator = _Check("Wrong comparator",
                            baseline.passed and equality_key not in correct_members
                            and wrong_members == correct_members | {equality_key}
                            and verify_preset(data_dir, key, wrong_members) == "failed",
                            "Verify failed as expected for the inclusive comparator.")
        all_members = frozenset(row[0] for row in db.execute("SELECT patient_key FROM patients").fetchall())
        nonmembers = all_members - correct_members
        swap_detected = False
        if baseline.passed and correct_members and nonmembers:
            swapped = (correct_members - {min(correct_members)}) | {min(nonmembers)}
            swap_detected = (len(swapped) == len(correct_members) and swapped != correct_members
                             and verify_preset(data_dir, key, swapped) == "failed")
        swap = _Check("Same-count membership swap", swap_detected,
                      "Verify failed as expected despite unchanged membership size.")
        restored = _Check("Correct preset after mutations",
                          qualifying_membership(db, spec) == correct_members
                          and _correct_preset(db, spec, fixture, data_dir, key),
                          "Source Verify passed; original snapshot unchanged.")

    corruptions = []
    for index, corruption in enumerate(_corruptions()):
        with _candidate(root / f"corruption-{index}", corruption) as (fixture, data_dir, key, db):
            detected = _audit_matches(db, fixture)
            if corruption.blocks_preset:
                blocked = db.execute(
                    "SELECT unit,blocked FROM capabilities WHERE kind=? AND target=?",
                    ("ingredient", spec.ingredient),
                ).fetchone() == ("", True)
                safe = (blocked and not supports_query(db, spec) and low_withheld
                        and release_query(db, spec).model_dump() == withheld
                        and verify_preset(data_dir, key, None) == "withheld"
                        and _approved_verification(db, "withheld"))
                evidence = f"{corruption.reason} rejected; query and source Verify withheld."
            else:
                safe = _correct_preset(db, spec, fixture, data_dir, key)
                evidence = f"{corruption.reason} rejected; source Verify passed."
            corruptions.append(_Check(corruption.label, detected and safe, evidence))
    return (baseline, *corruptions, comparator, swap, restored)


def _temporary_parent() -> Path:
    # Respect the pipeline's no-state-inside-Git boundary even if TMPDIR is
    # configured inside a checkout. Both options still get a new private folder.
    for candidate in (Path(tempfile.gettempdir()), Path.home()):
        root = candidate.resolve()
        if root.is_dir() and not any((parent / ".git").exists() for parent in (root, *root.parents)):
            return root
    raise RuntimeError("no safe temporary parent")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args:
        print("TRACE demo: no input or state paths are accepted.", file=sys.stderr)
        return 1
    try:
        with tempfile.TemporaryDirectory(prefix="trace-demo-", dir=_temporary_parent()) as temporary:
            root = prepare_state_directory(Path(temporary) / "generated", create=True)
            checks = _run_checks(root)
    except (Exception, KeyboardInterrupt):
        print("FAIL | Generated demo | Unexpected failure; no private diagnostics displayed.", file=sys.stderr)
        return 1

    print("TRACE generated synthetic fixtures only; no supplied dataset is used.")
    for check in checks:
        if check.passed:
            print(f"PASS | {check.label} | {check.evidence}")
        else:
            print(f"FAIL | {check.label} | unexpected result")
    return 0 if all(check.passed for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
