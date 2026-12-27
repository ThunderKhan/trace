from datetime import date

import pytest

from trace_clinical.contracts import Capability, Condition, Patient, SourceRow
from trace_clinical.diagnoses import normalize_condition


PATIENT = Patient("d"*64, date(2000, 1, 2))
KNOWN = {"001": PATIENT}


def event(source_id="001", code="44054006", start="2020-05-02", stop=""):
    return SourceRow("conditions", 1, {"PATIENT":source_id, "START":start, "STOP":stop,
        "CODE":code, "ENCOUNTER":"PRIVATE_ENCOUNTER_CANARY","DESCRIPTION":"PRIVATE_NAME_CANARY"})


def test_valid_diagnosis_is_linked_without_carrying_other_identifiers():
    result = normalize_condition(event(), KNOWN)
    assert result.record == Condition(PATIENT.patient_key,"44054006",date(2020,5,2),None)
    assert result.capabilities == (Capability("diagnosis","44054006","",False),)
    assert result.hits == ("missing_optional",)
    assert "PRIVATE_" not in repr(result)
    assert tuple(Condition._fields) == ("patient_key","code","start_date","stop_date")


def test_diagnosis_uses_written_dates_and_does_not_filter_relative_to_other_events():
    result = normalize_condition(event(start="2000-01-02T00:00:00+14:00",
        stop="2001-01-01T23:59:00-12:00"), KNOWN)
    assert result.record.start_date == PATIENT.birth_date
    assert result.record.stop_date == date(2001,1,1)
    assert result.hits == ("date_normalized",)


@pytest.mark.parametrize("bad", ["", " 001", "001\n"])
def test_invalid_id_precedes_invalid_date_and_has_no_capability(bad):
    result = normalize_condition(event(source_id=bad,start="bad"), KNOWN)
    assert result.reason == "invalid_id"
    assert not result.capabilities


def test_source_id_not_coerced_and_orphan_is_structural_rejection():
    result = normalize_condition(event(source_id="1",start="invalid"), KNOWN)
    assert result.reason == "orphan_patient"
    assert not result.capabilities


@pytest.mark.parametrize("start,stop,reason", [
    ("bad", "", "invalid_date"), ("", "", "invalid_date"),
    ("2020-02-30", "", "invalid_date"),
    ("2020-01-01", " ", "invalid_date"),
    ("2020-01-01", "2020-01-01T23:59:60Z", "invalid_date"),
    ("1999-12-31", "", "before_birth"),
    ("2020-01-01", "2019-12-31", "invalid_interval"),
])
def test_credible_linked_code_date_ambiguity_blocks_capability(start, stop, reason):
    result = normalize_condition(event(start=start, stop=stop), KNOWN)
    assert result.reason == reason
    assert result.capabilities == (Capability("diagnosis","44054006","",True),)


@pytest.mark.parametrize("bad", ["", " 44054006", "44054006 ", "a,b", "x"*41, "💊"])
def test_invalid_code_is_rejected_without_guessing_target(bad):
    result = normalize_condition(event(code=bad), KNOWN)
    assert result.reason == "invalid_code"
    assert not result.capabilities


def test_date_rejection_precedes_invalid_code():
    result = normalize_condition(event(start="invalid",code=" "), KNOWN)
    assert result.reason == "invalid_date"
    assert not result.capabilities


def test_condition_code_is_exact_string_and_same_day_stop_valid():
    outcome = normalize_condition(event(code="001",stop="2020-05-02"), KNOWN)
    assert outcome.record.code == "001"
    assert outcome.record.start_date == outcome.record.stop_date
    assert outcome.capabilities == (Capability("diagnosis","001","",False),)
