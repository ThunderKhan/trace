"""Hand-labelled, generated-only tests for the four independent raw protocols."""
import csv
import hashlib
import hmac
from pathlib import Path
import random

import pytest

from tests.support.fixture_contract import TEST_KEY, build_fixture
from trace_clinical import verify


def _members(*identifiers: str) -> frozenset[str]:
    return frozenset(hmac.new(TEST_KEY, b"trace:v1:patient\x00" + identifier.encode(),
                              hashlib.sha256).hexdigest() for identifier in identifiers)


def _edit(path: Path, transform) -> None:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        header, rows = reader.fieldnames, list(reader)
    header, rows = transform(header, rows)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


def _add(source: Path, table: str, **fields: str) -> None:
    _edit(source / f"{table}.csv", lambda header, rows: (header, rows + [fields]))


def _expected(qualifying: int) -> dict[str, frozenset[str]]:
    included = tuple(f"fixture-{i:02d}" for i in range(1, qualifying + 1))
    all_diagnosed_and_exposed = _members(*included, "fixture-early", "fixture-equal", "fixture-same", "fixture-split")
    return {
        "official": _members(*included),
        "diagnosis": all_diagnosed_and_exposed,
        "medication": all_diagnosed_and_exposed,
        "lab": _members(*included, "fixture-early", "fixture-same", "fixture-split"),
    }


@pytest.mark.parametrize("qualifying", [0, 9, 10, 13])
def test_raw_protocol_sets_and_threshold_independence(tmp_path, qualifying):
    source = tmp_path / "input"
    build_fixture(source, qualifying=qualifying)
    expected = _expected(qualifying)
    actual = verify.reference_protocol_memberships(source, TEST_KEY)
    assert tuple(actual) == ("official", "diagnosis", "medication", "lab")
    assert actual == expected
    # A supported cohort below the public minimum still has exact private members.
    assert verify.reference_preset(source, TEST_KEY).members == expected["official"]
    assert verify.verify_preset(source, TEST_KEY, expected["official"]) == (
        "passed" if qualifying >= 10 else "withheld"
    )


def test_members_outside_official_intersection_are_independently_verified(tmp_path):
    source = tmp_path / "input"
    build_fixture(source)
    baseline = _expected(10)
    for identifier in ("only-diagnosis", "only-metformin", "only-lab", "lab-equal", "unrelated"):
        _add(source, "patients", Id=identifier, BIRTHDATE="2008-01-02")
    _add(source, "conditions", PATIENT="only-diagnosis", CODE="44054006", START="2026-04-01")
    _add(source, "medications", PATIENT="only-metformin", CODE="860975", START="2009-01-02",
         DESCRIPTION="24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet")
    for identifier, value in (("only-lab", "5.700000000000000001"), ("lab-equal", "5.7")):
        _add(source, "observations", PATIENT=identifier, CODE="4548-4", VALUE=value,
             DATE="2009-01-01T23:59:59-12:00", UNITS="%", TYPE="numeric")
    expected = {**baseline, "diagnosis": baseline["diagnosis"] | _members("only-diagnosis"),
                "medication": baseline["medication"] | _members("only-metformin"),
                "lab": baseline["lab"] | _members("only-lab")}
    actual = verify.reference_protocol_memberships(source, TEST_KEY)
    assert actual == expected
    assert actual["official"] == baseline["official"]
    # Same-size wrong membership outside the official intersection cannot pass
    # the standalone exact set proof even though the old preset still agrees.
    wrong = (expected["lab"] - _members("only-lab")) | _members("lab-equal")
    assert len(wrong) == len(expected["lab"])
    assert verify.compare_membership(verify.ReferenceResult(actual["lab"]), wrong) == "failed"


@pytest.mark.parametrize("target,table,fields", [
    ("diagnosis", "conditions", {"CODE": "44054006", "START": "2026-02-30"}),
    ("medication", "medications", {"CODE": "860975", "START": "2000-01-01", "DESCRIPTION": "metformin"}),
    ("lab", "observations", {"CODE": "4548-4", "DATE": "2020-01-01", "VALUE": "6", "TYPE": "numeric", "UNITS": "mg/dL"}),
])
def test_only_target_linked_ambiguity_blocks_protocol(tmp_path, target, table, fields):
    source = tmp_path / "input"
    build_fixture(source)
    expected = _expected(10)
    _add(source, table, PATIENT="unknown-parent", **fields)
    assert verify.reference_protocol_memberships(source, TEST_KEY) == expected
    # Genuine linked evidence is globally target-blocking, even if this person
    # was outside the official cohort and would not match the other criteria.
    _add(source, "patients", Id="outside", BIRTHDATE="2000-01-02")
    _add(source, table, PATIENT="outside", **fields)
    assert verify.reference_protocol_memberships(source, TEST_KEY) == {
        **expected, "official": None, target: None,
    }


@pytest.mark.parametrize("target,table", [("diagnosis", "conditions"), ("medication", "medications"), ("lab", "observations")])
def test_missing_capability_does_not_block_unrelated_protocol(tmp_path, target, table):
    source = tmp_path / "input"
    build_fixture(source)
    _edit(source / f"{table}.csv", lambda header, rows: (header, []))
    assert verify.reference_protocol_memberships(source, TEST_KEY) == {
        **_expected(10), "official": None, target: None,
    }


def test_supported_empty_lab_remains_distinct_from_missing_capability(tmp_path):
    source = tmp_path / "input"
    build_fixture(source)
    _edit(source / "observations.csv", lambda header, rows: (
        header, [{**row, "VALUE": "5.7"} if row["CODE"] == "4548-4" else row for row in rows],
    ))
    assert verify.reference_protocol_memberships(source, TEST_KEY) == {
        **_expected(10), "official": frozenset(), "lab": frozenset(),
    }


def test_equivalent_input_order_and_duplicates_preserve_all_protocol_sets(tmp_path):
    source = tmp_path / "input"
    build_fixture(source)
    rng = random.Random(17)
    for path in source.glob("*.csv"):
        def transform(header, rows):
            shuffled = rows + rows[:2]
            rng.shuffle(shuffled)
            return header[::-1], shuffled
        _edit(path, transform)
    assert verify.reference_protocol_memberships(source, TEST_KEY) == _expected(10)


def test_protocols_use_the_existing_five_raw_scans(tmp_path, monkeypatch):
    source = tmp_path / "input"
    build_fixture(source)
    rows = verify._rows
    scans = []

    def tracked(directory, table, target_code=None):
        scans.append((table, target_code))
        return rows(directory, table, target_code)

    monkeypatch.setattr(verify, "_rows", tracked)
    assert verify.reference_protocol_memberships(source, TEST_KEY) == _expected(10)
    assert scans == [("patients", None), ("conditions", "44054006"),
                     ("medications", None), ("medications", None), ("observations", "4548-4")]
