"""Source-derived observation normalization. Raw row deduplication belongs to intake."""
from collections.abc import Mapping
from decimal import Decimal
import re

from .contracts import Capability, Observation, Outcome, Patient, Reason, Rule, SourceRow
from .validation import exact_decimal, opaque_id, written_day

_CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.:-]{0,39}")

# Pinned code/unit pairs from the supplied synthetic CSV profile, not an external ontology.
# Units are case-sensitive. Numeric labels document source representation, not a clinical
# interpretation. The only cross-unit conversion supported here is globulin g/dL -> g/L.
_NUMERIC_BY_UNIT = {
    "%": "10230-1 19926-5 20570-8 2502-3 2708-6 30385-9 4544-3 4548-4 59576-9 66519-0 66524-0 66529-9 66534-9 77606-2 788-0",
    "g/L": "10834-0",
    "mg/g": "14959-1",
    "U/L": "1742-6 1920-8 6768-6",
    "g/dL": "1751-7 2885-2 718-7 786-4",
    "mg/dL": "17861-6 18262-6 19123-9 1975-2 20505-4 2085-9 2093-3 2160-0 2339-0 2345-7 2571-8 3094-0 38483-4 42719-5 49765-1 5792-7 5797-6 5804-0 6299-2",
    "mmol/L": "2028-9 20565-8 2069-3 2075-0 2823-3 2947-0 2951-2 33037-3 6298-4",
    "fL": "21000-5 30428-7 32207-3 32623-1 787-2",
    "ug/L": "2276-4",
    "ug/dL": "2498-4 2500-7",
    "10*6/uL": "26453-1 789-8",
    "K/uL": "26464-8 26515-7",
    "ng/mL": "2857-1 57905-2",
    "kg": "29463-7 74006-8",
    "m[IU]/L": "3016-3",
    "ng/dl": "3024-7",
    "cm": "33728-7 8302-2 9843-4",
    "mm": "33756-8",
    "pg/mL": "33762-6 89579-7",
    "mL/min/{1.73_m2}": "33914-3",
    "{T-score}": "38265-5",
    "kg/m2": "39156-5",
    "{count}": "46240-8",
    "pH": "5803-2",
    "{nominal}": "5811-5 75443-2 84215-3",
    "kU/L": "6075-6 6082-2 6085-5 6095-4 6106-9 6158-0 6189-5 6206-7 6246-3 6248-9 6273-7 6276-0 6833-8 6844-5 7258-7",
    "10*3/uL": "6690-2 777-3",
    "units": "71970-8 71972-4",
    "{score}": "72106-8 72514-3 QOLS",
    "pg": "785-6",
    "Cel": "8310-5",
    "mm[Hg]": "8462-4 8480-6",
    "{#}": "85343-2 85344-0 85352-3",
    "/min": "8867-4 9279-1",
    "a": "DALY QALY",
}
_TEXT_BY_UNIT = {
    "": "10480-2 21905-5 21906-3 21907-1 21908-9 21924-6 29303009 417181009 44667-4 59557-9 72166-2 75325-1 80271-0 85319-2 85337-4 85339-0 88020-3 88021-1 88040-1",
    "{nominal}": "20454-5 2514-8 25428-4 28245-9 32167-9 32465-7 46288-7 55277-8 5767-9 5770-3 5778-6 5794-3 5799-2 5802-4 63513-6 71802-3 76690-7",
    "null": "69453-9",
    "ratio": "85318-4",
}
_NUMERIC_UNITS = {
    code: unit for unit, codes in _NUMERIC_BY_UNIT.items() for code in codes.split()
}
_TEXT_UNITS = {
    code: unit for unit, codes in _TEXT_BY_UNIT.items() for code in codes.split()
}


def _blocked(code: str, reason: Reason, kind: str) -> Outcome:
    if code in _NUMERIC_UNITS:
        capabilities = (Capability("lab", code, _NUMERIC_UNITS[code], True),)
    elif _CODE.fullmatch(code) and kind == "numeric" and code not in _TEXT_UNITS:
        capabilities = (Capability("lab", code, "", True),)
    else:
        capabilities = ()
    return Outcome(reason=reason, capabilities=capabilities)


def _globulin_g_per_litre(value: Decimal) -> Decimal:
    sign, digits, exponent = value.as_tuple()
    # Decimal multiplication may round under the active context; changing the exponent cannot.
    return exact_decimal(str(Decimal((sign, digits, exponent + 1))))


def normalize_observation(row: SourceRow, patients: Mapping[str, Patient]) -> Outcome:
    fields = row.fields
    raw_patient = fields["PATIENT"]
    try:
        opaque_id(raw_patient)
    except ValueError:
        return Outcome(reason="invalid_id")
    patient = patients.get(raw_patient)
    if patient is None:
        return Outcome(reason="orphan_patient")

    code = fields["CODE"]
    kind = fields["TYPE"].lower()
    try:
        day = written_day(fields["DATE"])
    except ValueError:
        return _blocked(code, "invalid_date", kind)
    if day < patient.birth_date:
        return _blocked(code, "before_birth", kind)
    if not _CODE.fullmatch(code):
        return Outcome(reason="invalid_code")

    value = fields["VALUE"]
    if not value.strip():
        return _blocked(code, "missing_value", kind)
    if kind not in ("numeric", "text"):
        return _blocked(code, "unsupported_type", kind)
    if (kind == "text" and code in _NUMERIC_UNITS) or (
        kind == "numeric" and code in _TEXT_UNITS
    ):
        return _blocked(code, "unsupported_type", kind)

    hits: list[Rule] = []
    if fields["DATE"] != day.isoformat():
        hits.append("date_normalized")
    if fields["TYPE"] != kind:
        hits.append("case_normalized")
    unit = fields["UNITS"].strip()
    if unit != fields["UNITS"]:
        hits.append("unit_normalized")

    if kind == "numeric":
        try:
            numeric = exact_decimal(value)
        except ValueError:
            return _blocked(code, "invalid_numeric", kind)
        canonical = _NUMERIC_UNITS.get(code)
        if canonical is None:
            return _blocked(code, "unsupported_unit", kind)
        if code == "10834-0" and unit == "g/dL":
            try:
                numeric = _globulin_g_per_litre(numeric)
            except ValueError:
                return _blocked(code, "invalid_numeric", kind)
            hits.append("unit_converted")
        elif unit != canonical:
            return _blocked(code, "unsupported_unit", kind)
        return Outcome(
            record=Observation(patient.patient_key, code, day, "numeric", numeric, None, canonical),
            capabilities=(Capability("lab", code, canonical, False),),
            hits=tuple(hits),
        )

    canonical = _TEXT_UNITS.get(code)
    if canonical is None or unit != canonical:
        return Outcome(reason="unsupported_unit")
    # Categorical values may contain incidental identifiers. Preserve event structure,
    # but do not retain source text or advertise a comparable lab capability.
    value = value.strip()
    if not value.isprintable():
        return Outcome(reason="unsupported_type")
    if value != fields["VALUE"]:
        hits.append("value_normalized")
    hits.append("text_value_redacted")
    return Outcome(
        record=Observation(patient.patient_key, code, day, "text", None, "<redacted>", canonical or None),
        hits=tuple(hits),
    )
