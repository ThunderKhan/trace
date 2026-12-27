"""Classify diagnosis events against accepted patient identities."""
from collections.abc import Mapping
import re

from .contracts import Capability, Condition, Outcome, Patient, Reason, Rule, SourceRow
from .validation import opaque_id, written_day

_CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.:-]{0,39}")


def normalize_condition(row: SourceRow, known_patients: Mapping[str, Patient]) -> Outcome:
    fields = row.fields
    try:
        source_id = opaque_id(fields["PATIENT"])
    except ValueError:
        return Outcome(reason="invalid_id")
    patient = known_patients.get(source_id)
    if patient is None:
        return Outcome(reason="orphan_patient")

    code = fields["CODE"]
    valid_code = _CODE.fullmatch(code) is not None

    def reject(reason: Reason) -> Outcome:
        capabilities = (Capability("diagnosis", code, "", True),) if valid_code else ()
        return Outcome(reason=reason, capabilities=capabilities)

    raw_start, raw_stop = fields["START"], fields["STOP"]
    try:
        start = written_day(raw_start)
        stop = written_day(raw_stop) if raw_stop else None
    except ValueError:
        return reject("invalid_date")
    if start < patient.birth_date:
        return reject("before_birth")
    if not valid_code:
        return Outcome(reason="invalid_code")
    if stop is not None and stop < start:
        return reject("invalid_interval")

    hits: list[Rule] = []
    if raw_start != start.isoformat() or (stop is not None and raw_stop != stop.isoformat()):
        hits.append("date_normalized")
    if stop is None:
        hits.append("missing_optional")
    return Outcome(record=Condition(patient.patient_key, code, start, stop),
                   capabilities=(Capability("diagnosis", code, "", False),),
                   hits=tuple(hits))
