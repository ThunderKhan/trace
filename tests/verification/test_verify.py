"""Hand expectations and mutations for the independent source oracle.

Every fixture record is invented from the documented source schema.
"""
import csv
import hashlib
import hmac
import json
from importlib.resources import files
import random
from pathlib import Path

import pytest

from trace_clinical.verify import ReferenceError, reference_preset, compare_membership, verify_preset
from tests.support.fixture_contract import TEST_KEY, build_fixture


def pseudo(source_id: str) -> str:
    return hmac.new(TEST_KEY, b"trace:v1:patient\x00" + source_id.encode(), hashlib.sha256).hexdigest()


def edit_rows(path: Path, edit):
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header, rows = next(reader), list(reader)
    header, rows = edit(header, rows)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def add(path: Path, fields: dict):
    edit_rows(path, lambda header, rows: (header, rows+[[fields.get(name, "") for name in header]]))


@pytest.mark.parametrize("n", [0, 9, 10, 13])
def test_hand_label_sets_and_public_threshold(tmp_path, n):
    source = tmp_path/"input"
    labels = build_fixture(source, qualifying=n)
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids)
    reference = reference_preset(source, TEST_KEY)
    assert reference.members == expected
    assert verify_preset(source, TEST_KEY, expected) == ("passed" if n >= 10 else "withheld")
    assert pseudo("fixture-01") == "e28e602a65d011cd3b1a04b32b5f08adabb52443cf9e56cde10a6ea828b5f564"


def test_mutant_membership_even_when_count_identical(tmp_path):
    source = tmp_path/"input"
    expected = frozenset(pseudo(i) for i in build_fixture(source).qualifying_ids)
    reference = reference_preset(source, TEST_KEY)
    for incorrectly_admitted in ("fixture-early", "fixture-equal", "fixture-same", "fixture-split"):
        # E.g. first adult prescription, inclusive threshold, same day,
        # or separate events accidentally satisfy value and date criteria.
        false_positive = pseudo(incorrectly_admitted)
        assert false_positive not in reference.members
        assert compare_membership(reference, expected | {false_positive}) == "failed"
        assert compare_membership(reference, (expected-{pseudo("fixture-01")}) | {false_positive}) == "failed"
    assert compare_membership(reference, expected) == "passed"


def test_shuffle_headers_rows_and_add_exact_duplicates(tmp_path):
    source = tmp_path/"input"
    expected = frozenset(pseudo(i) for i in build_fixture(source).qualifying_ids)
    rng = random.Random(7)
    for path in source.glob("*.csv"):
        def transform(header, rows):
            duplicated = rows + rows[:2]
            rng.shuffle(duplicated)
            return header[::-1], [row[::-1] for row in duplicated]
        edit_rows(path, transform)
    assert reference_preset(source, TEST_KEY).members == expected


def test_opaque_drug_does_not_prove_absence_but_linked_conflict_blocks(tmp_path):
    source = tmp_path/"input"
    build_fixture(source, target_conflict=True)
    reference = reference_preset(source, TEST_KEY)
    assert reference.members is None
    assert compare_membership(reference, None) == "withheld"
    assert compare_membership(reference, {pseudo("fixture-01")}) == "failed"
    assert "fixture-" not in repr(reference)


def test_leap_birthday_and_offset_boundary(tmp_path):
    source = tmp_path/"input"
    labels = build_fixture(source)
    pid = "fixture-leap"
    add(source/"patients.csv", {"Id":pid,"BIRTHDATE":"2004-02-29"})
    add(source/"conditions.csv", {"PATIENT":pid,"CODE":"44054006","START":"2023-01-01"})
    add(source/"medications.csv", {"PATIENT":pid,"CODE":"860975","DESCRIPTION":"24 HR metformin hydrochloride 500 MG Extended Release Oral Tablet","START":"2022-03-01T23:59:59-12:00"})
    add(source/"observations.csv", {"PATIENT":pid,"CODE":"4548-4","DATE":"2022-03-02T00:00:00+14:00","VALUE":"5.700000000000000001","UNITS":"%","TYPE":"numeric"})
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids | {pid})
    assert reference_preset(source, TEST_KEY).members == expected


def test_conflicting_parent_removed_regardless_of_row_order(tmp_path):
    source = tmp_path/"input"
    labels = build_fixture(source)
    target = "fixture-01"
    add(source/"patients.csv", {"Id":target,"BIRTHDATE":"1990-03-01"})
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids-{target})
    assert reference_preset(source, TEST_KEY).members == expected
    edit_rows(source/"patients.csv", lambda h,r:(h,r[::-1]))
    assert reference_preset(source, TEST_KEY).members == expected


@pytest.mark.parametrize("file", ["patients","conditions","medications","observations"])
def test_invalid_framing_raises_sanitized(tmp_path, file):
    source = tmp_path/"input"
    build_fixture(source)
    with (source/f"{file}.csv").open("a", encoding="utf-8") as f:
        f.write('"IDENTIFIER_CANARY\n')
    with pytest.raises(ReferenceError) as caught:
        reference_preset(source, TEST_KEY)
    assert "CANARY" not in str(caught.value)
    assert verify_preset(source, TEST_KEY, None) == "failed"


def test_alternate_product_code_and_explicit_combination_changes_first_start(tmp_path):
    source = tmp_path/"input"
    labels = build_fixture(source)
    # Earlier underage exposure is independent of the canonical metformin product code.
    add(source/"medications.csv", {"PATIENT":"fixture-01","CODE":"999995",
        "START":"2018-01-01","DESCRIPTION":"metformin hydrochloride 500 MG / aspirin 81 MG Oral Tablet"})
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids-{"fixture-01"})
    assert reference_preset(source, TEST_KEY).members == expected
    assert verify_preset(source, TEST_KEY, expected) == "withheld"


@pytest.mark.parametrize(("table","row"), [
    ("medications", {"CODE":"999995","START":"2018-01-01","DESCRIPTION":"metformin / MysteryBrand"}),
    ("medications", {"CODE":"860975","START":"2018-01-01","DESCRIPTION":"Aspirin 81 MG Oral Tablet"}),
    ("medications", {"CODE":"860975","START":"2018-01-01","DESCRIPTION":"MysteryBrand"}),
    ("conditions", {"CODE":"44054006","START":"2020-01-01","STOP":"2019-01-01"}),
    ("observations", {"CODE":"4548-4","DATE":"2020-01-01","TYPE":"numeric","VALUE":"5.8","UNITS":"mmol/L"}),
    ("observations", {"CODE":"4548-4","DATE":"2020-01-01","TYPE":"text","VALUE":"5.8","UNITS":"%"}),
    ("observations", {"CODE":"4548-4","DATE":"2020-01-01","TYPE":"numeric","VALUE":"NaN","UNITS":"%"}),
    ("observations", {"CODE":"4548-4","DATE":"2020-01-01","TYPE":"numeric","VALUE":"1e-19","UNITS":"%"}),
    ("observations", {"CODE":"4548-4","DATE":"2020-01-01T12:30:00+01:72","TYPE":"numeric","VALUE":"6","UNITS":"%"}),
])
def test_target_linked_errors_block_globally_not_just_selected_patients(tmp_path,table,row):
    source = tmp_path/"input"
    labels = build_fixture(source)
    add(source/f"{table}.csv", {"PATIENT":"fixture-early", **row})
    assert reference_preset(source, TEST_KEY).members is None
    assert verify_preset(source, TEST_KEY, None) == "withheld"
    assert verify_preset(source, TEST_KEY, {pseudo(i) for i in labels.qualifying_ids}) == "failed"


def test_unrelated_conflict_and_wrong_unit_orphans_do_not_block(tmp_path):
    source = tmp_path/"input"
    labels = build_fixture(source)
    add(source/"medications.csv", {"PATIENT":"fixture-01","CODE":"833036","START":"2018-01-01",
                                 "DESCRIPTION":"Captopril 25 MG Oral Tablet"})
    add(source/"observations.csv", {"PATIENT":"no-parent","CODE":"4548-4","DATE":"2020-01-01",
                                 "TYPE":"numeric","VALUE":"NaN","UNITS":"bad-unit"})
    add(source/"medications.csv", {"PATIENT":"no-parent","CODE":"860975","START":"bad-date",
                                 "DESCRIPTION":"24 HR metformin hydrochloride 500 MG Extended Release Oral Tablet"})
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids)
    assert reference_preset(source, TEST_KEY).members == expected


def test_controlled_predicate_mutations(tmp_path):
    from datetime import date
    from decimal import Decimal

    source = tmp_path/"input"
    labels = build_fixture(source)
    reference = reference_preset(source, TEST_KEY)
    birthday = date(2018, 1, 2)  # 18th birthday for all four boundary fixture patients.
    later, early = date(2018, 1, 3), date(2018, 1, 1)
    histories = {
        "fixture-early": ([early, birthday], [(later, Decimal("5.7001"))]),
        "fixture-equal": ([birthday], [(later, Decimal("5.7"))]),
        "fixture-same": ([birthday], [(birthday, Decimal("5.7001"))]),
        "fixture-split": ([birthday], [(early, Decimal("5.7001")), (later, Decimal("5.0"))]),
    }

    for fault, false_positive in {
        "adult_first":"fixture-early", "inclusive_value":"fixture-equal",
        "inclusive_date":"fixture-same", "split_event":"fixture-split",
    }.items():
        claimed = set(labels.qualifying_ids)
        for identifier,(starts, measurements) in histories.items():
            event = min(starts if fault != "adult_first" else [d for d in starts if d >= birthday])
            if event < birthday:
                continue
            def day_ok(day):
                return day >= event if fault == "inclusive_date" else day > event
            def value_ok(value):
                return value >= Decimal("5.7") if fault == "inclusive_value" else value > Decimal("5.7")
            if fault == "split_event":
                eligible = any(day_ok(day) for day,_ in measurements) and any(value_ok(value) for _,value in measurements)
            else:
                eligible = any(day_ok(day) and value_ok(value) for day,value in measurements)
            if eligible:
                claimed.add(identifier)
        assert claimed-labels.qualifying_ids == {false_positive}
        assert compare_membership(reference, {pseudo(i) for i in claimed}) == "failed"


def test_all_declared_generic_aliases_and_product_forms_are_supported_independently(tmp_path):
    source = tmp_path/"input"
    labels = build_fixture(source)
    vocabulary = json.loads(files("trace_clinical").joinpath("medication_vocabulary.json").read_text())
    products = [f"METFORMIN HYDROCHLORIDE 500 MG / {alias} 50 MG Oral Tablet"
                for alias in vocabulary["aliases"]]
    products += [f"metformin 500 mg / amlodipine 5 mg {form}".strip()
                 for form in vocabulary["forms"]]
    products += [
        "abuse-deterrent NDA12345 24HR Metformin hydrochloride 5MG / Hydrocodone bitartrate 2.5 MG/ML Oral Solution [KnownBrand]",
        "10 ML metformin 5 MG / ML / losartan potassium 3MG/HR injectable solution",
        "5 ACTUAT metformin 500 MG/ACTUAT / insulin human isophane 10 UNT/ML Pen Injector",
        "5 ML metformin 5 MG/ML oral solution [metformin]",
    ]
    assert len(products) > 100

    def append_products(headers, rows):
        for i, name in enumerate(products):
            fields = {"PATIENT":"fixture-01","START":"2018-01-01","CODE":str(9123450+i),
                      "DESCRIPTION": name}
            rows.append([fields.get(header, "") for header in headers])
        return headers, rows

    edit_rows(source/"medications.csv", append_products)
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids-{"fixture-01"})
    assert reference_preset(source, TEST_KEY).members == expected


@pytest.mark.parametrize("name", [
    "metformin-500 mg oral tablet",
    "metformin500 mg oral tablet",
    "metformin_500 mg oral tablet",
    "metformin + aspirin",
    "metformin 500 MG [aspirin]",
    "metformin 500 MG / unidentified",
    "metformin 500 MG unknown form",
])
def test_target_mentions_without_complete_supported_grammar_block(tmp_path, name):
    source = tmp_path/"input"
    build_fixture(source)
    add(source/"medications.csv", {"PATIENT":"fixture-early","CODE":"99999991",
        "START":"2019-01-01","DESCRIPTION":name})
    assert reference_preset(source, TEST_KEY).members is None


def test_profile_reordered_combination_and_salt_variant_not_conflict(tmp_path):
    source = tmp_path/"input"
    labels = build_fixture(source)
    for name in (
        "metformin hydrochloride 500 mg / losartan potassium 5 mg Oral Tablet",
        "losartan 5 mg / METFORMIN 500 MG Extended Release Oral Tablet",
    ):
        add(source/"medications.csv", {"PATIENT":"fixture-01","CODE":"99999992",
            "START":"2018-01-01","DESCRIPTION":name})
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids-{"fixture-01"})
    assert reference_preset(source, TEST_KEY).members == expected


def test_profile_different_complete_combination_binds_metformin_globally(tmp_path):
    source = tmp_path/"input"
    build_fixture(source)
    for partner in ("losartan", "carbamazepine"):
        add(source/"medications.csv", {"PATIENT":"fixture-early","CODE":"99999992",
            "START":"2019-01-01","DESCRIPTION":f"metformin 500 MG / {partner} 5 MG Oral Tablet"})
    assert reference_preset(source, TEST_KEY).members is None


def test_opaque_orphan_same_code_does_not_gate_valid_explicit_row(tmp_path):
    source = tmp_path/"input"
    labels = build_fixture(source)
    add(source/"medications.csv", {"PATIENT":"no-parent","CODE":"860975",
        "START":"bad-date","DESCRIPTION":"OpaqueBrand"})
    add(source/"medications.csv", {"PATIENT":"fixture-01","CODE":"99999991",
        "START":"2018-01-01","DESCRIPTION":"metforminx"})
    add(source/"medications.csv", {"PATIENT":"fixture-01","CODE":"99999992",
        "START":"2018-01-01","DESCRIPTION":"methylmetforminin"})
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids)
    assert reference_preset(source, TEST_KEY).members == expected


@pytest.mark.parametrize("description", [
    "Captopril 25 MG Oral Tablet", "captopril unknown form", "CaPToPrIL-25 mg",
])
@pytest.mark.parametrize("patient_id", ["no-parent", "fixture-equal"])
def test_documented_conflict_requires_accepted_patient(tmp_path, description, patient_id):
    source = tmp_path/"input"
    labels = build_fixture(source, qualifying=11)
    # The earlier prescription removes one patient; exactly ten remain.
    add(source/"medications.csv", {"PATIENT":"fixture-01","CODE":"833036",
        "START":"2018-01-01","DESCRIPTION":"Metformin 500 MG Oral Tablet"})
    expected = frozenset(pseudo(i) for i in labels.qualifying_ids-{"fixture-01"})
    assert reference_preset(source, TEST_KEY).members == expected
    add(source/"medications.csv", {"PATIENT":patient_id,"CODE":"833036",
        "START":"2018-01-01","DESCRIPTION":description})
    if patient_id == "no-parent":
        assert reference_preset(source, TEST_KEY).members == expected
        assert verify_preset(source, TEST_KEY, expected) == "passed"
    else:
        assert reference_preset(source, TEST_KEY).members is None
        assert verify_preset(source, TEST_KEY, None) == "withheld"
        assert verify_preset(source, TEST_KEY, expected) == "failed"
