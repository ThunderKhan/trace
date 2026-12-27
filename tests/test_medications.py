from collections import Counter
from datetime import date

import pytest
from trace_clinical.contracts import Capability, Ingredient, Medication, Patient, SourceRow
from trace_clinical.medications import MedicationProfile, classify_description, process_medication


PEOPLE = {"fixture": Patient("test-pseudonym", date(2000, 1, 2))}
METFORMIN = "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"


def row(description=METFORMIN, code="860975", start="2018-01-02", stop="",
        patient="fixture", ordinal=1):
    return SourceRow("medications", ordinal, {"DESCRIPTION": description, "CODE": code,
        "START": start, "STOP": stop, "PATIENT": patient})


def process(*rows):
    profile = MedicationProfile()
    for event in rows:
        profile.observe(event)
    return [process_medication(event, PEOPLE, profile) for event in rows]


@pytest.mark.parametrize(("label", "names"), [
    ("MeTFORMIN hydrochloride 500 MG Oral Tablet", {"metformin"}),
    ("24hr nicotine transdermal patch", {"nicotine"}),
    ("NDA020503 200 ACTUAT Albuterol 0.09 MG/ACTUAT Metered Dose Inhaler", {"albuterol"}),
    ("1 ML heparin sodium  porcine 5000 UNT/ML Injection", {"heparin"}),
    ("Carbamazepine[Tegretol]", {"carbamazepine"}),
    ("Pulmozyme (Dornase Alfa)", {"dornase alfa"}),
    ("168 HR Ethinyl Estradiol 0.00146 MG/HR / norelgestromin 0.00625 MG/HR Transdermal System",
        {"ethinyl estradiol", "norelgestromin"}),
    ("Acetaminophen/Hydrocodone", {"acetaminophen", "hydrocodone"}),
    ("Acetaminophen 325 MG / HYDROcodone Bitartrate 7.5 MG Oral Tablet",
        {"acetaminophen", "hydrocodone"}),
    ("5 ML hyaluronidase-oysk 2000 UNT/ML / trastuzumab 120 MG/ML Injection",
        {"hyaluronidase-oysk", "trastuzumab"}),
    ("metformin 500 MG / aspirin 81 MG Oral Tablet", {"metformin", "aspirin"}),
])
def test_explicit_source_grammar(label, names):
    evidence = classify_description(label)
    assert evidence.tier == "explicit"
    assert set(evidence.ingredients) == names


@pytest.mark.parametrize("label", [
    "OpaqueBrand", "NuvaRing 0.12/0.015 MG per 24HR 21 Day Vaginal Ring",
    "CompletelyNewProduct 500 MG Oral Tablet", "Methylmetforminin 5 MG",
    "metforminx 500 mg", "",
])
def test_opaque_ingredients_not_guessed(label):
    evidence = classify_description(label)
    assert evidence.tier == "opaque"
    assert evidence.ingredients == ()


@pytest.mark.parametrize("label", [
    "Metformin hydrochloride 500 MG / UnknownBrand 5 MG Oral Tablet",
    "Metformin 500 MG / ", "Metformin hydrochloride (unknown mixture)",
    "Metformin 500 MG Oral Tablet [aspirin]", "metformin? 5 MG",
    "metformin 500 MG strange suffix",
])
def test_target_linked_partial(label):
    evidence = classify_description(label)
    assert evidence.tier == "partial"
    assert "metformin" in evidence.ingredients


def test_combination_one_exposure_one_bridge_per_ingredient():
    event = row("Metformin 500 MG / acetaminophen 300 MG / Metformin 500 MG Oral Tablet",
                code="123456", ordinal=7)
    outcome, = process(event)
    assert outcome.record == Medication(7, "test-pseudonym", "123456", date(2018, 1, 2), None)
    assert set(outcome.ingredients) == {Ingredient(7, "metformin"), Ingredient(7, "acetaminophen")}
    assert len(outcome.ingredients) == 2
    assert set(outcome.capabilities) == {
        Capability("ingredient", "metformin", "", False),
        Capability("ingredient", "acetaminophen", "", False),
    }
    assert "ingredient_normalized" in outcome.hits


def test_case_variant_and_alt_code():
    a, b = process(row(METFORMIN, ordinal=1), row("metformin 250 mg oral tablet", code="123", ordinal=2))
    assert a.record and b.record
    assert a.ingredients == (Ingredient(1, "metformin"),)
    assert b.ingredients == (Ingredient(2, "metformin"),)


def test_product_contradictions_order_invariant():
    a = row("metformin 500 MG Oral Tablet", code="555", ordinal=1)
    b = row("aspirin 81 MG Oral Tablet", code="555", ordinal=2)
    forward = process(a, b)
    reverse = process(b, a)
    assert forward == reverse[::-1]
    for outcome in forward:
        assert outcome.reason == "drug_conflict"
        assert outcome.record is None and not outcome.ingredients
        assert set(outcome.capabilities) == {
            Capability("ingredient", "metformin", "", True),
            Capability("ingredient", "aspirin", "", True),
        }


def test_partial_and_code_linked_opaque_block_globally():
    events = (
        row("metformin 500 MG Oral Tablet", code="111", ordinal=1),
        row("OpaqueBrand", code="111", start="2017-01-01", ordinal=2),
        row("OpaqueBrand", code="999", ordinal=3),
        row("metformin 500 MG / MysteryBrand 10 MG Oral Tablet", code="555", ordinal=4),
    )
    known, linked, unrelated, partial = process(*events)
    assert known.record is not None
    assert linked.reason == "unknown_ingredient"
    assert linked.capabilities == (Capability("ingredient", "metformin", "", True),)
    assert unrelated.reason == "unknown_ingredient" and unrelated.capabilities == ()
    assert partial.reason == "partial_ingredient"
    assert partial.capabilities == (Capability("ingredient", "metformin", "", True),)


def test_known_captopril_conflict_no_metformin_gating():
    conflict, valid = process(row("Captopril 25 MG Oral Tablet", code="833036", ordinal=1),
                              row(METFORMIN, ordinal=2))
    assert conflict.reason == "drug_conflict"
    assert conflict.capabilities == (Capability("ingredient", "captopril", "", True),)
    assert valid.record is not None and valid.capabilities == (Capability("ingredient", "metformin", "", False),)


@pytest.mark.parametrize("stop", ["2017-01-01", "2018-99-10", "2018-02-01T00:00:00+99:00"])
def test_optional_stop_corrected_without_first_start_change(stop):
    early, refill = process(row(start="2017-12-01T22:30:00-10:00", stop=stop, ordinal=1),
                            row(start="2018-01-02", ordinal=2))
    assert early.record.start_date == date(2017, 12, 1)
    assert early.record.stop_date is None
    assert "stop_cleared" in early.hits
    assert refill.record.start_date == date(2018, 1, 2)


def test_later_timezone_preserves_written_date():
    outcome, = process(row(start="2018-01-02T23:59:59-10:00",
                           stop="2018-01-03T00:00:00+14:00"))
    assert outcome.record.start_date == date(2018, 1, 2)
    assert outcome.record.stop_date == date(2018, 1, 3)
    assert Counter(outcome.hits)["date_normalized"] == 1


@pytest.mark.parametrize(("patient", "start", "code", "reason", "blocked"), [
    (" fixture", "2018-99-01", "?", "invalid_id", False),
    ("absent", "2018-99-01", "?", "orphan_patient", False),
    ("fixture", "2018-99-01", "?", "invalid_date", True),
    ("fixture", "1999-12-31", "?", "before_birth", True),
    ("fixture", "2018-01-02", "?", "invalid_code", True),
])
def test_rejection_precedence_and_target_capability(patient, start, code, reason, blocked):
    outcome, = process(row(patient=patient, start=start, code=code))
    assert outcome.reason == reason
    assert outcome.record is None and not outcome.ingredients
    assert bool(outcome.capabilities) is blocked
    if blocked:
        assert outcome.capabilities == (Capability("ingredient", "metformin", "", True),)


def test_private_canary_never_in_outcome_repr():
    outcome, = process(row("METFORMIN 500 MG / TEST_PRIVATE_CANARY", patient="fixture"))
    assert outcome.reason == "partial_ingredient"
    assert "TEST_PRIVATE_CANARY" not in repr(outcome)


def test_same_combination_different_order_and_strength_does_not_conflict():
    a, b = process(
        row("Metformin 500 MG / aspirin 81 MG Oral Tablet", code="555", ordinal=1),
        row("ASPIRIN 100 MG / METFORMIN hydrochloride 250 MG Oral Tablet", code="555", ordinal=2),
    )
    assert a.record is not None and b.record is not None
    assert {i.ingredient for i in a.ingredients} == {i.ingredient for i in b.ingredients} == {"aspirin", "metformin"}
    assert all(not capability.blocked for result in (a, b) for capability in result.capabilities)


@pytest.mark.parametrize("target_conflict", [False, True])
def test_shared_fixture_medication_accounting(tmp_path, target_conflict):
    import csv

    from tests.support.fixture_contract import build_fixture

    folder = tmp_path / "fixture"
    labels = build_fixture(folder, target_conflict=target_conflict)
    with (folder / "patients.csv").open(encoding="utf-8", newline="") as stream:
        patients = {
            fields["Id"]: Patient(fields["Id"], date.fromisoformat(fields["BIRTHDATE"]))
            for fields in csv.DictReader(stream)
        }
    with (folder / "medications.csv").open(encoding="utf-8", newline="") as stream:
        rows = [SourceRow("medications", ordinal, fields)
                for ordinal, fields in enumerate(csv.DictReader(stream), 1)]
    profile = MedicationProfile()
    for event in rows:
        profile.observe(event)
    results = [process_medication(event, patients, profile) for event in rows]
    accepted = sum(outcome.record is not None for outcome in results)
    assert (len(rows), accepted, len(rows) - accepted, 0) == labels.accounting["medications"]
    assert any(cap.target == "metformin" and cap.blocked
               for outcome in results for cap in outcome.capabilities) is target_conflict


def test_declarative_vocabulary_every_alias_supports_alternate_combinations():
    import json
    from importlib.resources import files

    vocabulary = json.loads(
        files("trace_clinical").joinpath("medication_vocabulary.json").read_text(encoding="utf-8")
    )
    aliases = vocabulary["aliases"]
    assert aliases["metformin hydrochloride"] == "metformin"
    assert aliases["amiodarone hydrocholoride"] == "amiodarone"
    for alias, generic in aliases.items():
        left = classify_description(f"METFORMIN 500 MG / {alias} 1 MG Oral Tablet")
        right = classify_description(f"{alias} 1 MG/ML / Metformin hydrochloride 500 MG/ML Injection")
        expected = {"metformin", generic}
        assert left.tier == right.tier == "explicit", alias
        assert set(left.ingredients) == set(right.ingredients) == expected, alias


def test_declarative_vocabulary_forms_are_supported():
    import json
    from importlib.resources import files

    vocabulary = json.loads(
        files("trace_clinical").joinpath("medication_vocabulary.json").read_text(encoding="utf-8")
    )
    for form in vocabulary["forms"]:
        evidence = classify_description(f"metformin 500 mg {form}".strip())
        assert evidence.tier == "explicit", form
        assert evidence.ingredients == ("metformin",)


@pytest.mark.parametrize("label", [
    "metformin-500 mg oral tablet", "metformin_500 mg oral tablet",
    "metformin500 mg oral tablet", "x-metformin 500 mg oral tablet",
])
def test_name_adjacent_punctuation_or_strength_blocks_earliest_target(label):
    accepted, unresolved = process(row(METFORMIN, code="111", ordinal=1),
                                   row(label, code="222", start="2017-01-01", ordinal=2))
    assert accepted.record is not None
    assert unresolved.reason == "partial_ingredient"
    assert unresolved.capabilities == (Capability("ingredient", "metformin", "", True),)
