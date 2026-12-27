"""Independent, private reference evaluation of TRACE's official preset.

Reads the four source files separately from the normalizer and SQL engine.
Its only public-facing result is a verification status, never member IDs.
"""
import csv
import hashlib
import hmac
import re
from collections.abc import Collection, Iterator
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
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
_TARGET = re.compile(r"\bmetformin\b")
# Narrow target-specific proof. Each companion is independently reviewed as a
# generic name explicitly present in the supplied descriptions, not inferred
# from a product-code vocabulary or a brand name.
_COMPANIONS = (
    "acetaminophen", "aspirin", "lisinopril", "ibuprofen", "amlodipine",
    "hydrochlorothiazide", "hydrocodone bitartrate", "hydrocodone",
    "clavulanate", "amoxicillin",
)
_NAMES = ("metformin hydrochloride", "metformin", *_COMPANIONS)
_COMPONENT = re.compile(
    r"(" + "|".join(re.escape(name) for name in _NAMES) + r")"
    r"(?: [0-9]+(?:\.[0-9]+)? (?:mg|mcg|g)(?:/(?:ml|hr))?)?"
    r"(?: (?:extended release |delayed release |film coated |chewable )?(?:oral )?"
    r"(?:tablet|capsule|solution|suspension))?"
)
_DIABETES = "44054006"
_HBA1C = "4548-4"

Verification = Literal["passed", "failed", "withheld"]
TargetSignature = frozenset[str] | None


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


def _metformin_signature(description: str) -> TargetSignature:
    label = " ".join(description.casefold().split())
    if not _TARGET.search(label):
        return None  # No explicit target; opaque names do not establish any ingredient.
    label = re.sub(r" \[.*?\]$", "", label)
    label = re.sub(r"^[0-9]+(?:\.[0-9]+)? (?:hr|ml|actuat) ", "", label)
    # Slashes within a dose denominator are not ingredient separators.
    components = re.split(r"\s*\+\s*|\s*/(?!\s*(?:ml|hr|actuat)\b)\s*", label)
    names = set()
    for component in components:
        match = _COMPONENT.fullmatch(component.strip())
        if match is None:
            return frozenset()  # Target-linked, but the full ingredient claim is not proven.
        name = match.group(1)
        names.add(name.removesuffix(" hydrochloride").removesuffix(" bitartrate"))
    return frozenset(names) if "metformin" in names else frozenset()


def _first_exposures(directory: Path, birthdays: dict[str, date]) -> tuple[dict[str, date], bool]:
    # Profile all product labels separately from patient eligibility. A reused
    # code cannot switch ingredient identities depending on which row is seen.
    labels: dict[str, set[TargetSignature]] = {}
    signatures: dict[str, TargetSignature] = {}
    for row in _rows(directory, "medications"):
        name = row["DESCRIPTION"]
        if name not in signatures:
            signatures[name] = _metformin_signature(name)
        if _CODE.fullmatch(row["CODE"]):
            labels.setdefault(row["CODE"], set()).add(signatures[name])

    first: dict[str, date] = {}
    blocked = False
    for row in _rows(directory, "medications"):
        identifier, code = row["PATIENT"], row["CODE"]
        if identifier not in birthdays:
            continue
        signature = signatures[row["DESCRIPTION"]]
        possible = labels.get(code, set())
        linked = signature is not None or any(label is not None for label in possible)
        if not linked:
            continue
        start = _calendar(row["START"])
        supports_target = (
            _CODE.fullmatch(code) is not None and bool(signature)
            and len(possible) == 1
            and start is not None and start >= birthdays[identifier]
        )
        if not supports_target:
            blocked = True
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
          eligible: set[str]) -> tuple[set[str], bool, bool]:
    members: set[str] = set()
    supported = blocked = False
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
        if identifier in eligible and sampled > first[identifier] and value > Decimal("5.7"):
            members.add(identifier)
    return members, supported, blocked


def reference_preset(data_dir: Path, key: bytes) -> ReferenceResult:
    """Return a private membership set, None if any preset target is unsupported.

    Only for local integration and independent tests. Do not serialize.
    This is not an exhaustive clinical or vocabulary completeness claim.
    """
    if len(key) != 32:
        raise ReferenceError("invalid verification key")
    directory = Path(data_dir)
    birthdays = _patient_births(directory)
    diagnosed, diagnosis_block = _diagnoses(directory, birthdays)
    first, medication_block = _first_exposures(directory, birthdays)
    eligible = _adults_at_first_use(first, diagnosed, birthdays)
    members, lab_supported, lab_block = _labs(directory, birthdays, first, eligible)
    if diagnosis_block or medication_block or lab_block or not (diagnosed and first and lab_supported):
        return ReferenceResult(None)
    pseudonyms = frozenset(
        hmac.new(key, b"trace:v1:patient\x00" + identifier.encode("utf-8"), hashlib.sha256).hexdigest()
        for identifier in members
    )
    if len(pseudonyms) != len(members):
        raise ReferenceError("verification key collision")
    return ReferenceResult(pseudonyms)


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
