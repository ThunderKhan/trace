"""Independent, private reference evaluation of TRACE's four fixed protocols.

Reads the four source files separately from the normalizer and SQL engine.
Its only public-facing result is the official verification status, never member IDs.
"""
import csv
import hashlib
import hmac
import json
import re
from collections.abc import Collection, Iterator
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from importlib.resources import files
from pathlib import Path
from typing import Literal

# Deliberate separate spelling of the documented source contract, not imports
# of the ingestion implementation or its parsing/normalization helpers.
_HEADERS = {
    "patients": "Id BIRTHDATE DEATHDATE SSN DRIVERS PASSPORT PREFIX FIRST LAST SUFFIX MAIDEN MARITAL RACE ETHNICITY GENDER BIRTHPLACE ADDRESS CITY STATE COUNTY ZIP LAT LON HEALTHCARE_EXPENSES HEALTHCARE_COVERAGE",
    "conditions": "START STOP PATIENT ENCOUNTER CODE DESCRIPTION",
    "medications": "START STOP PATIENT PAYER ENCOUNTER CODE DESCRIPTION BASE_COST PAYER_COVERAGE DISPENSES TOTALCOST REASONCODE REASONDESCRIPTION",
    "observations": "DATE PATIENT ENCOUNTER CODE DESCRIPTION VALUE UNITS TYPE",
}
_CODE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9.:-]{0,39}")
_DAY = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})(?:T"
    r"([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.[0-9]{1,9})?"
    r"(?:Z|[+-]([0-9]{2}):([0-9]{2}))?)?"
)
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")
# The only shared normalization input is the source-reviewed vocabulary
# declaration: names and permitted forms, never parser behavior.
_VOCABULARY = json.loads(files("trace_clinical").joinpath("medication_vocabulary.json").read_text(encoding="utf-8"))
_ALIASES = _VOCABULARY["aliases"]
_NAME_TEXT = "|".join(re.escape(name) for name in sorted(_ALIASES, key=len, reverse=True))
_MENTIONS = re.compile(rf"(?<![^\W\d_])(?:{_NAME_TEXT})(?![^\W\d_])")
_FORMS = "|".join(re.escape(form) for form in sorted(_VOCABULARY["forms"], key=len, reverse=True) if form)
_PACKAGE = r"(?:abuse-deterrent )?(?:nda[0-9]+ )?(?:[0-9]+(?:\.[0-9]+)? *(?:ml|hr|actuat) )?"
_DOSE = r"[0-9]+(?:\.[0-9]+)? *(?:mg|mcg|g|unt|units?|ml)(?: */ *(?:ml|hr|actuat))?"
_COMPONENT = rf"(?:{_NAME_TEXT})(?: +{_DOSE})?"
_EXPLICIT_LABEL = re.compile(rf"{_PACKAGE}{_COMPONENT}(?: */ *{_COMPONENT})*(?: +(?:{_FORMS}))?")
_TRAILING_ANNOTATION = re.compile(r" *\[[a-z0-9 .'-]{1,80}\]$")
_DIABETES = "44054006"
_HBA1C = "4548-4"

Verification = Literal["passed", "failed", "withheld"]


class ReferenceError(RuntimeError):
    """A sanitized failure to evaluate the source contract."""


@dataclass(frozen=True, slots=True)
class ReferenceResult:
    members: frozenset[str] | None = field(repr=False)


def _rows(directory: Path, source: str, target_code: str | None = None) -> Iterator[dict[str, str]]:
    try:
        with (directory / f"{source}.csv").open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            columns = next(reader, None)
            expected = _HEADERS[source].split()
            if columns is None or len(columns) != len(expected) or set(columns) != set(expected):
                raise ReferenceError("invalid source header")
            code_index = columns.index("CODE") if target_code is not None else None
            for fields in reader:
                if len(fields) != len(columns):
                    continue
                if code_index is not None and fields[code_index] != target_code:
                    continue
                if any(value.strip() for value in fields):
                    yield dict(zip(columns, fields, strict=True))
    except (OSError, UnicodeError, csv.Error):
        raise ReferenceError("source could not be read") from None


def _calendar(value: str) -> date | None:
    parts = _DAY.fullmatch(value)
    if parts is None:
        return None
    year, month, day, hour, minute, second, offset_hour, offset_minute = parts.groups()
    if hour is not None and (int(hour) > 23 or int(minute) > 59 or int(second) > 59):
        return None
    if offset_hour is not None and (int(offset_hour) > 23 or int(offset_minute) > 59):
        return None
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def _exact_number(value: str) -> Decimal | None:
    if len(value) > 128 or not _NUMBER.fullmatch(value):
        return None
    try:
        number = Decimal(value)
        if not number.is_finite() or (number and number.adjusted() >= 20):
            return None
        # Independently check round-trip representability rather than using
        # production's digit/exponent normalization.
        with localcontext() as context:
            context.prec = 160
            rounded = number.quantize(Decimal("1e-18"))
            return rounded if rounded == number else None
    except InvalidOperation:
        return None


def _id_valid(source_id: str) -> bool:
    return bool(source_id) and source_id.strip() == source_id and source_id.isprintable()


def _patient_births(directory: Path) -> dict[str, date]:
    unique: dict[str, dict[str, str]] = {}
    conflicts: set[str] = set()
    for row in _rows(directory, "patients"):
        identifier = row["Id"]
        if not _id_valid(identifier):
            continue
        previous = unique.get(identifier)
        if previous is not None and previous != row:
            conflicts.add(identifier)
        else:
            unique[identifier] = row
    return {
        identifier: birthday
        for identifier, row in unique.items()
        if identifier not in conflicts and (birthday := _calendar(row["BIRTHDATE"])) is not None
    }


def _diagnoses(directory: Path, birthdays: dict[str, date]) -> tuple[set[str], bool]:
    diagnosed: set[str] = set()
    blocked = False
    for row in _rows(directory, "conditions", _DIABETES):
        identifier = row["PATIENT"]
        if identifier not in birthdays:
            continue
        start = _calendar(row["START"])
        stop = _calendar(row["STOP"]) if row["STOP"] else None
        if start is None or start < birthdays[identifier] or (
            row["STOP"] and (stop is None or stop < start)
        ):
            blocked = True
        else:
            diagnosed.add(identifier)
    return diagnosed, blocked


@dataclass(frozen=True, slots=True)
class _LabelEvidence:
    explicit: frozenset[str] | None
    linked: frozenset[str]


def _mentions(label: str) -> frozenset[str]:
    return frozenset(_ALIASES[word.group()] for word in _MENTIONS.finditer(label))


def _describe_medication(description: str) -> _LabelEvidence:
    label = " ".join(description.lower().split())
    linked = _mentions(label)
    if not label.isascii() or len(label) > 512 or not description.isprintable():
        return _LabelEvidence(None, linked)
    core = _TRAILING_ANNOTATION.sub("", label)
    if label == "pulmozyme (dornase alfa)":
        return _LabelEvidence(frozenset({"dornase alfa"}), linked)
    # A complete independent grammar match is required, not just a known token.
    # Brand annotations never add a generic claim, even when linked words occur.
    if _EXPLICIT_LABEL.fullmatch(core):
        named = _mentions(core)
        if named and named == linked:
            return _LabelEvidence(named, linked)
    return _LabelEvidence(None, linked)


def _first_exposures(directory: Path, birthdays: dict[str, date]) -> tuple[dict[str, date], bool]:
    labels_by_code: dict[str, set[_LabelEvidence]] = {}
    evidence_by_label: dict[str, _LabelEvidence] = {}
    for row in _rows(directory, "medications"):
        if row["PATIENT"] not in birthdays:
            continue
        description, code = row["DESCRIPTION"], row["CODE"]
        if description not in evidence_by_label:
            evidence_by_label[description] = _describe_medication(description)
        if _CODE.fullmatch(code):
            labels_by_code.setdefault(code, set()).add(evidence_by_label[description])

    linked_metformin: set[str] = set()
    conflicting: set[str] = set()
    for code, evidence in labels_by_code.items():
        if any("metformin" in label.linked for label in evidence):
            linked_metformin.add(code)
        complete_sets = {label.explicit for label in evidence if label.explicit is not None}
        if len(complete_sets) > 1 or (
            code == "833036" and any("captopril" in label.linked for label in evidence)
        ):
            conflicting.add(code)

    first: dict[str, date] = {}
    blocked = False
    for row in _rows(directory, "medications"):
        identifier, code = row["PATIENT"], row["CODE"]
        if identifier not in birthdays:
            continue
        evidence = evidence_by_label.get(row["DESCRIPTION"])
        if evidence is None:
            raise ReferenceError("source changed during reference scan")
        linked = "metformin" in evidence.linked or code in linked_metformin
        if not linked:
            continue
        start = _calendar(row["START"])
        if (_CODE.fullmatch(code) is None or start is None or start < birthdays[identifier]
                or code in conflicting or evidence.explicit is None):
            blocked = True
            continue
        if "metformin" not in evidence.explicit:
            continue
        # A malformed optional STOP must not erase the first start.
        previous = first.get(identifier)
        if previous is None or start < previous:
            first[identifier] = start
    return first, blocked


def _adults_at_first_use(first: dict[str, date], diagnosed: set[str],
                        birthdays: dict[str, date]) -> set[str]:
    eligible = set()
    for identifier in diagnosed & first.keys():
        birthday, start = birthdays[identifier], first[identifier]
        # Direct 18th anniversary, independently of the production age helper.
        try:
            eighteenth = birthday.replace(year=birthday.year + 18)
        except ValueError:
            if birthday.year + 18 > 9999:
                continue
            eighteenth = date(birthday.year + 18, 3, 1)
        if start >= eighteenth:
            eligible.add(identifier)
    return eligible


def _labs(directory: Path, birthdays: dict[str, date], first: dict[str, date],
          eligible: set[str]) -> tuple[set[str], set[str], bool, bool]:
    official_members: set[str] = set()
    any_day_members: set[str] = set()
    supported = blocked = False
    threshold = Decimal("5.7")
    for row in _rows(directory, "observations", _HBA1C):
        identifier = row["PATIENT"]
        if identifier not in birthdays:
            continue
        sampled = _calendar(row["DATE"])
        value = _exact_number(row["VALUE"])
        if (sampled is None or sampled < birthdays[identifier] or value is None
                or row["UNITS"].strip() != "%" or row["TYPE"].lower() != "numeric"):
            blocked = True
            continue
        supported = True
        if value > threshold:
            any_day_members.add(identifier)
            if identifier in eligible and sampled > first[identifier]:
                official_members.add(identifier)
    return official_members, any_day_members, supported, blocked


def _pseudonymize(members: Collection[str], key: bytes) -> frozenset[str]:
    pseudonyms = frozenset(
        hmac.new(key, b"trace:v1:patient\x00" + identifier.encode("utf-8"), hashlib.sha256).hexdigest()
        for identifier in members
    )
    if len(pseudonyms) != len(members):
        raise ReferenceError("verification key collision")
    return pseudonyms


def reference_protocol_memberships(data_dir: Path, key: bytes) -> dict[str, frozenset[str] | None]:
    """Return private exact sets for the four fixed, source-derived protocols.

    None denotes an unsupported/blocked target; a supported empty set is a
    distinct result. These memberships are never public or serialized. The
    three standalone proofs have no clinical filters from the official cohort.
    This is not an exhaustive clinical or vocabulary completeness claim.
    """
    if len(key) != 32:
        raise ReferenceError("invalid verification key")
    directory = Path(data_dir)
    birthdays = _patient_births(directory)
    diagnosed, diagnosis_block = _diagnoses(directory, birthdays)
    first, medication_block = _first_exposures(directory, birthdays)
    eligible = _adults_at_first_use(first, diagnosed, birthdays)
    official, any_day, lab_supported, lab_block = _labs(directory, birthdays, first, eligible)

    diagnosis_supported = bool(diagnosed) and not diagnosis_block
    medication_supported = bool(first) and not medication_block
    lab_supported = lab_supported and not lab_block
    official_supported = diagnosis_supported and medication_supported and lab_supported
    return {
        "official": _pseudonymize(official, key) if official_supported else None,
        "diagnosis": _pseudonymize(diagnosed, key) if diagnosis_supported else None,
        "medication": _pseudonymize(first.keys(), key) if medication_supported else None,
        "lab": _pseudonymize(any_day, key) if lab_supported else None,
    }


def reference_preset(data_dir: Path, key: bytes) -> ReferenceResult:
    """Return the official private set through the existing verifier interface."""
    return ReferenceResult(reference_protocol_memberships(data_dir, key)["official"])


def compare_membership(reference: ReferenceResult,
                       candidate_members: Collection[str] | None) -> Verification:
    """Compare unthresholded private SQL members, not public query results."""
    actual = None if candidate_members is None else frozenset(candidate_members)
    if actual != reference.members:
        return "failed"
    if actual is None or len(actual) < 10:
        return "withheld"
    return "passed"


def verify_preset(data_dir: Path, key: bytes,
                  candidate_members: Collection[str] | None) -> Verification:
    """Return only the safe status to persist with the candidate snapshot."""
    try:
        reference = reference_preset(data_dir, key)
    except ReferenceError:
        return "failed"
    return compare_membership(reference, candidate_members)
