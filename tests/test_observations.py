from datetime import date
from decimal import Decimal, localcontext
from importlib.resources import files

import duckdb
import pytest

from trace_clinical.contracts import Capability, Observation, Patient, SourceRow
from trace_clinical.observations import normalize_observation

PATIENTS = {"opaque-001": Patient("test-key", date(2000, 1, 1))}


def row(ordinal=1, **overrides):
    fields = {
        "PATIENT": "opaque-001",
        "DATE": "2024-01-02T00:01:00+14:00",
        "CODE": "4548-4",
        "DESCRIPTION": "PRIVATE_DESCRIPTION_CANARY",
        "ENCOUNTER": "PRIVATE_ENCOUNTER_CANARY",
        "VALUE": "5.7001",
        "TYPE": "numeric",
        "UNITS": "%",
        **overrides,
    }
    return SourceRow("observations", ordinal, fields)


def test_written_day_decimal_threshold_and_private_record():
    out = normalize_observation(row(), PATIENTS)
    assert out.record == Observation(
        "test-key", "4548-4", date(2024, 1, 2), "numeric", Decimal("5.7001"), None, "%"
    )
    assert out.capabilities == (Capability("lab", "4548-4", "%", False),)
    assert out.reason is None
    assert out.hits == ("date_normalized",)
    assert "PRIVATE_" not in repr(out)

    equal = normalize_observation(row(VALUE="5.7"), PATIENTS)
    assert equal.record.numeric_value == Decimal("5.7")
    assert out.record.numeric_value > equal.record.numeric_value


def test_source_lexemes_normalize_without_inventing_units():
    out = normalize_observation(row(TYPE="NUMERIC", UNITS=" % "), PATIENTS)
    assert out.record.unit == "%"
    assert set(out.hits) == {"date_normalized", "case_normalized", "unit_normalized"}
    assert normalize_observation(row(UNITS="percent"), PATIENTS).reason == "unsupported_unit"
    assert normalize_observation(row(VALUE=" 5.7"), PATIENTS).reason == "invalid_numeric"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("2.43", "24.3"),
        ("1e-18", "1e-17"),
        ("-0.123456789012345678", "-1.23456789012345678"),
        ("9999999999999999999.999999999999999999", "99999999999999999999.99999999999999999"),
        ("0", "0"),
    ],
)
def test_globulin_conversion_is_exact_even_with_low_decimal_context(source, expected):
    with localcontext() as ctx:
        ctx.prec = 6
        out = normalize_observation(row(CODE="10834-0", VALUE=source, UNITS="g/dL"), PATIENTS)
    assert out.record.numeric_value == Decimal(expected)
    assert out.record.unit == "g/L"
    assert out.capabilities == (Capability("lab", "10834-0", "g/L", False),)
    assert "unit_converted" in out.hits
    direct = normalize_observation(row(CODE="10834-0", VALUE=expected, UNITS="g/L"), PATIENTS)
    assert direct.record == out.record
    assert "unit_converted" not in direct.hits


@pytest.mark.parametrize("value", ["1e-19", "99999999999999999999", "NaN", "Infinity"])
def test_conversion_rejects_unrepresentable_input_or_output(value):
    out = normalize_observation(row(CODE="10834-0", VALUE=value, UNITS="g/dL"), PATIENTS)
    assert out.record is None
    assert out.reason == "invalid_numeric"
    assert out.capabilities == (Capability("lab", "10834-0", "g/L", True),)


@pytest.mark.parametrize(
    ("code", "wrong", "canonical"),
    [
        ("33914-3", "mL/min", "mL/min/{1.73_m2}"),
        ("6768-6", "[iU]/L", "U/L"),
        ("1742-6", "[iU]/L", "U/L"),
        ("1920-8", "[iU]/L", "U/L"),
        ("1742-6", "u/L", "U/L"),
        ("4548-4", "mmol/mol", "%"),
    ],
)
def test_incompatible_units_quarantine_linked_target(code, wrong, canonical):
    out = normalize_observation(row(CODE=code, UNITS=wrong), PATIENTS)
    assert (out.record, out.reason) == (None, "unsupported_unit")
    assert out.capabilities == (Capability("lab", code, canonical, True),)
    supported = normalize_observation(row(CODE=code, UNITS=canonical), PATIENTS)
    assert supported.record.unit == canonical
    assert supported.capabilities == (Capability("lab", code, canonical, False),)


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        ({"VALUE": ""}, "missing_value"),
        ({"VALUE": "  "}, "missing_value"),
        ({"VALUE": "NaN"}, "invalid_numeric"),
        ({"VALUE": "Infinity"}, "invalid_numeric"),
        ({"VALUE": "5.70000000000000000001"}, "invalid_numeric"),
        ({"VALUE": "123456789012345678901"}, "invalid_numeric"),
        ({"VALUE": "5.7x"}, "invalid_numeric"),
        ({"UNITS": ""}, "unsupported_unit"),
        ({"TYPE": "text"}, "unsupported_type"),
        ({"TYPE": "integer"}, "unsupported_type"),
        ({"DATE": "2024-02-30"}, "invalid_date"),
        ({"DATE": "2024-01-02T00:01:00+14:99"}, "invalid_date"),
        ({"DATE": "1999-12-31"}, "before_birth"),
    ],
)
def test_rejected_known_patient_evidence_blocks_hba1c_globally(fields, reason):
    out = normalize_observation(row(**fields), PATIENTS)
    assert (out.record, out.reason) == (None, reason)
    assert out.capabilities == (Capability("lab", "4548-4", "%", True),)


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        ({"PATIENT": " opaque-001", "DATE": "bad"}, "invalid_id"),
        ({"PATIENT": "nonexistent", "DATE": "bad"}, "orphan_patient"),
        ({"CODE": " 4548-4"}, "invalid_code"),
        ({"CODE": "'; OR 1=1"}, "invalid_code"),
    ],
)
def test_structurally_unlinked_evidence_cannot_create_a_target(fields, reason):
    out = normalize_observation(row(**fields), PATIENTS)
    assert (out.record, out.reason, out.capabilities) == (None, reason, ())


def test_unknown_code_not_normalized_by_single_observed_unit():
    out = normalize_observation(row(CODE="99999-9", UNITS="%"), PATIENTS)
    assert out.reason == "unsupported_unit"
    assert out.capabilities == (Capability("lab", "99999-9", "", True),)


@pytest.mark.parametrize(
    ("code", "unit", "stored"),
    [("10480-2", "", None), ("20454-5", "{nominal}", "{nominal}"), ("69453-9", "null", "null")],
)
def test_categorical_observation_not_blanket_rejected_or_made_comparable(code, unit, stored):
    out = normalize_observation(row(CODE=code, TYPE="text", VALUE="not detected", UNITS=unit), PATIENTS)
    assert out.record == Observation("test-key", code, date(2024, 1, 2), "text", None, "<redacted>", stored)
    assert "text_value_redacted" in out.hits
    assert out.capabilities == ()
    assert normalize_observation(row(CODE=code, TYPE="numeric", UNITS=unit), PATIENTS).reason == "unsupported_type"


def test_same_day_distinct_observations_are_not_deduped_here():
    first = normalize_observation(row(ordinal=1, VALUE="5.7"), PATIENTS)
    second = normalize_observation(row(ordinal=2, VALUE="5.7001"), PATIENTS)
    repeat = normalize_observation(row(ordinal=3, VALUE="5.7"), PATIENTS)
    assert first.record.day == second.record.day
    assert first.record != second.record
    # Intake decides whole-raw-row identity, before invoking this stateless handler.
    assert repeat == first


def test_contract_schema_accepts_exact_observations_via_native_appender():
    rows = [
        row(VALUE="5.7"),
        row(VALUE="5.7001"),
        row(CODE="10834-0", UNITS="g/dL", VALUE="9999999999999999999.999999999999999999"),
        row(CODE="10480-2", TYPE="text", VALUE="not detected", UNITS=""),
    ]
    records = [normalize_observation(source, PATIENTS).record for source in rows]
    assert all(record is not None for record in records)
    with duckdb.connect() as db:
        db.execute(files("trace_clinical").joinpath("schema.sql").read_text())
        db.execute("insert into patients values (?, ?)", PATIENTS["opaque-001"])
        appender = db.appender("observations")
        appender.append_rows(records)
        appender.flush()
        assert db.execute("select count(*) from observations").fetchone() == (4,)
        assert db.execute("select count(*) from observations where code='4548-4' and numeric_value > 5.7").fetchone() == (1,)
        converted = db.execute("select numeric_value from observations where code='10834-0'").fetchone()[0]
        assert converted == Decimal("99999999999999999999.99999999999999999")
        assert db.execute("select text_value, unit from observations where kind='text'").fetchone() == ("<redacted>", None)
        with pytest.raises(duckdb.ConstraintException):
            db.execute("insert into observations values (?, ?, ?, ?, ?, ?, ?)",
                       ("test-key", "10480-2", date(2024, 1, 2), "text", None,
                        "SYNTHETIC_PRIVATE_VALUE_CANARY", None))
        with pytest.raises(duckdb.ConstraintException):
            db.execute("insert into observations values (?, ?, ?, ?, ?, ?, ?)",
                       ("test-key", "10480-2", date(2024, 1, 2), "text", None, None, None))


@pytest.mark.parametrize("value", ["not detected", "SYNTHETIC_PRIVATE_VALUE_CANARY",
                                    " synthetic private name  "])
def test_text_content_redacted_without_changing_event_metadata(value):
    out = normalize_observation(row(CODE="10480-2", TYPE="text", VALUE=value, UNITS=""), PATIENTS)
    assert out.record == Observation("test-key", "10480-2", date(2024, 1, 2), "text", None, "<redacted>", None)
    assert out.capabilities == ()
    assert out.hits.count("text_value_redacted") == 1
    assert value not in repr(out.record)


@pytest.mark.parametrize(("value", "reason"), [("", "missing_value"), ("   ", "missing_value"),
                                                ("name\tidentifier", "unsupported_type")])
def test_invalid_text_is_still_rejected(value, reason):
    out = normalize_observation(row(CODE="10480-2", TYPE="text", VALUE=value, UNITS=""), PATIENTS)
    assert (out.record, out.reason, out.capabilities) == (None, reason, ())
    assert "text_value_redacted" not in out.hits
