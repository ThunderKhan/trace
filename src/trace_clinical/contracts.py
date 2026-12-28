"""Version 1 shared contracts. No patient values should appear in messages or logs."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, NamedTuple, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .validation import exact_decimal

SCHEMA_VERSION = "1"
RulesVersion = Literal["trace-v2"]
RULES_VERSION: RulesVersion = "trace-v2"
DOMAIN = b"trace:v1:patient\x00"
KEY_CHECK_DOMAIN = b"trace:v1:key-check\x00"
SNAPSHOT_FILE, KEY_FILE, LOCK_FILE = "snapshot.duckdb", "linkage.key", "state.lock"
PRESET_ID = "metformin-hba1c-v1"
SCOPE = ("Count from accepted, normalized records. Excluded or unresolved source records "
         "are not included. This result does not establish completeness of the original patient histories.")
PRESET = {"diagnosisCode": "44054006", "ingredient": "metformin", "minAgeAtFirstUse": 18,
          "lab": {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "after"}}
Source = Literal["patients", "conditions", "medications", "observations"]
HEADERS: dict[Source, tuple[str, ...]] = {
    "patients": tuple("Id BIRTHDATE DEATHDATE SSN DRIVERS PASSPORT PREFIX FIRST LAST SUFFIX MAIDEN MARITAL RACE ETHNICITY GENDER BIRTHPLACE ADDRESS CITY STATE COUNTY ZIP LAT LON HEALTHCARE_EXPENSES HEALTHCARE_COVERAGE".split()),
    "conditions": tuple("START STOP PATIENT ENCOUNTER CODE DESCRIPTION".split()),
    "medications": tuple("START STOP PATIENT PAYER ENCOUNTER CODE DESCRIPTION BASE_COST PAYER_COVERAGE DISPENSES TOTALCOST REASONCODE REASONDESCRIPTION".split()),
    "observations": tuple("DATE PATIENT ENCOUNTER CODE DESCRIPTION VALUE UNITS TYPE".split()),
}
Disposition = Literal["accepted", "rejected", "duplicate"]
Reason = Literal["exact_duplicate", "blank_row", "bad_width", "invalid_id", "conflicting_patient",
                 "orphan_patient", "invalid_date", "before_birth", "invalid_code", "missing_value",
                 "invalid_numeric", "unsupported_type", "unsupported_unit", "unknown_ingredient",
                 "drug_conflict", "partial_ingredient", "invalid_interval"]
Rule = Literal["stop_cleared", "unit_converted", "ingredient_normalized", "case_normalized",
               "date_normalized", "unit_normalized", "missing_optional", "value_normalized",
               "text_value_redacted"]
EvidenceTier = Literal["explicit", "partial", "opaque", "conflict"]
Target = Literal["diagnosis", "ingredient", "lab"]
Verification = Literal["passed", "failed", "not_run", "withheld"]


@dataclass(frozen=True, slots=True)
class SourceRow:
    source: Source
    ordinal: int
    fields: Mapping[str, str] = field(repr=False)


class Patient(NamedTuple):
    patient_key: str
    birth_date: date


class Condition(NamedTuple):
    patient_key: str
    code: str
    start_date: date
    stop_date: date | None


class Medication(NamedTuple):
    exposure_id: int
    patient_key: str
    product_code: str
    start_date: date
    stop_date: date | None


class Ingredient(NamedTuple):
    exposure_id: int
    ingredient: str


class Observation(NamedTuple):
    patient_key: str
    code: str
    day: date
    kind: Literal["numeric", "text"]
    numeric_value: Decimal | None
    text_value: str | None
    unit: str | None


class Capability(NamedTuple):
    kind: Target
    target: str
    unit: str
    blocked: bool


class Audit(NamedTuple):
    source: Source
    ordinal: int
    disposition: Literal["rejected", "duplicate"]
    reason: Reason


class Accounting(NamedTuple):
    source: Source
    total: int
    accepted: int
    rejected: int
    duplicate: int


@dataclass(frozen=True, slots=True)
class Outcome:
    record: Patient | Condition | Medication | Observation | None = field(default=None, repr=False)
    reason: Reason | None = None
    ingredients: tuple[Ingredient, ...] = ()
    capabilities: tuple[Capability, ...] = ()
    hits: tuple[Rule, ...] = ()

    def __post_init__(self) -> None:
        if (self.record is None) == (self.reason is None):
            raise ValueError("supply either an accepted record or a rejection reason")
        if self.ingredients and not isinstance(self.record, Medication):
            raise ValueError("ingredient without accepted medication")
        if self.ingredients and any(i.exposure_id != self.record.exposure_id for i in self.ingredients):
            raise ValueError("ingredient exposure mismatch")


class WireModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


Code = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9.:-]{0,39}$")]
IngredientName = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9 (),.'/-]{0,95}$")]
Unit = Annotated[str, Field(min_length=1, max_length=64)]


class LabSpec(WireModel):
    code: Code
    unit: Unit
    operator: Literal["<", "<=", "=", ">=", ">"]
    threshold: str = Field(min_length=1, max_length=128)
    timing: Literal["any", "before", "after"] = "any"

    @field_validator("threshold")
    @classmethod
    def representable(cls, value: str) -> str:
        exact_decimal(value)
        return value

    @field_validator("unit")
    @classmethod
    def valid_unit(cls, value: str) -> str:
        if not value.isprintable() or value != value.strip():
            raise ValueError("invalid unit")
        return value


class QuerySpec(WireModel):
    diagnosisCode: Code | None = None
    ingredient: IngredientName | None = None
    minAgeAtFirstUse: Annotated[int, Field(ge=0, le=150)] | None = None
    lab: LabSpec | None = None

    @model_validator(mode="after")
    def compatible(self) -> Self:
        if not (self.diagnosisCode or self.ingredient or self.lab):
            raise ValueError("at least one filter required")
        if (self.minAgeAtFirstUse is not None or self.lab and self.lab.timing != "any") and not self.ingredient:
            raise ValueError("relative criteria require ingredient")
        if self.ingredient and self.ingredient.strip() != self.ingredient:
            raise ValueError("invalid ingredient")
        return self


class Released(WireModel):
    status: Literal["released"] = "released"
    count: Annotated[int, Field(ge=10)]


class Withheld(WireModel):
    status: Literal["withheld"] = "withheld"


class ErrorEnvelope(WireModel):
    status: Literal["invalid", "unavailable"]


class Health(WireModel):
    status: Literal["ready", "unavailable"]


class Quality(WireModel):
    scope: Literal[SCOPE] = SCOPE
    verification: Verification
    preset: Literal[PRESET_ID] = PRESET_ID
