"""Source-derived medication identity, exposure and capability decisions."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import lru_cache
from importlib.resources import files

from .contracts import Capability, EvidenceTier, Ingredient, Medication, Outcome, Patient, Reason, Rule, SourceRow
from .validation import opaque_id, written_day


# Shared data facts only; Verify uses its own implementation of the grammar.
_VOCABULARY = json.loads(files("trace_clinical").joinpath("medication_vocabulary.json").read_text(encoding="utf-8"))
_ALIASES: dict[str, str] = _VOCABULARY["aliases"]
_FORMS = frozenset(_VOCABULARY["forms"])

_NAMES = "|".join(re.escape(alias) for alias in sorted(_ALIASES, key=lambda s: (-len(s), s)))
_NAME = re.compile(rf"(?:{_NAMES})(?=$|[ /])")
_LINKED_NAME = re.compile(rf"(?<![^\W\d_])(?:{_NAMES})(?![^\W\d_])")
_CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.:-]{0,39}")
_PREFIX = re.compile(r"(?:abuse-deterrent )?(?:nda[0-9]+ )?(?:[0-9]+(?:\.[0-9]+)? *(?:ml|hr|actuat) )?")
_STRENGTH = re.compile(r"[0-9]+(?:\.[0-9]+)? *(?:mg|mcg|g|unt|units?|ml)(?: */ *(?:ml|hr|actuat))?(?=$|[ /])")
_BRAND = re.compile(r" *\[[a-z0-9 .'-]{1,80}\]$")


@dataclass(frozen=True, slots=True)
class MedicationEvidence:
    tier: EvidenceTier
    ingredients: tuple[str, ...]


def _linked_names(label: str) -> set[str]:
    return {_ALIASES[match.group()] for match in _LINKED_NAME.finditer(label)}


def _explicit_names(label: str) -> set[str] | None:
    if label == "pulmozyme (dornase alfa)":
        return {"dornase alfa"}
    text = _BRAND.sub("", label)
    text = text[_PREFIX.match(text).end():]
    names = set()
    while True:
        match = _NAME.match(text)
        if match is None:
            return None
        names.add(_ALIASES[match.group()])
        text = text[match.end():].lstrip()
        strength = _STRENGTH.match(text)
        if strength is not None:
            text = text[strength.end():].lstrip()
        if text in _FORMS:
            return names
        if not text.startswith("/"):
            return None
        text = text[1:].lstrip()


@lru_cache(maxsize=512)
def _classify_label(label: str) -> MedicationEvidence:
    linked = _linked_names(label)
    names = _explicit_names(label)
    if names is not None and names == linked:
        return MedicationEvidence("explicit", tuple(sorted(names)))
    if linked:
        return MedicationEvidence("partial", tuple(sorted(linked)))
    return MedicationEvidence("opaque", ())


def classify_description(description: str) -> MedicationEvidence:
    label = " ".join(description.lower().split())
    if not label.isascii() or len(label) > 512 or not description.isprintable():
        linked = _linked_names(label)
        return MedicationEvidence("partial" if linked else "opaque", tuple(sorted(linked)))
    return _classify_label(label)


@dataclass(slots=True)
class _ProductEvidence:
    explicit: set[tuple[str, ...]] = field(default_factory=set)
    linked: set[str] = field(default_factory=set)
    documented_conflict: bool = False

    @property
    def conflict(self) -> bool:
        return self.documented_conflict or len(self.explicit) > 1


def _known_conflict(code: str, evidence: MedicationEvidence) -> bool:
    # Approved ADR: this specific source description contradicts the product code.
    # Reject, never assign an alternative ingredient from an external vocabulary.
    return code == "833036" and "captopril" in evidence.ingredients


class MedicationProfile:
    """Accumulate source evidence per product code before normalizing any exposures."""

    def __init__(self) -> None:
        self._products: dict[str, _ProductEvidence] = {}

    def observe(self, row: SourceRow) -> None:
        code = row.fields.get("CODE", "")
        if not _CODE.fullmatch(code):
            return
        evidence = classify_description(row.fields.get("DESCRIPTION", ""))
        product = self._products.setdefault(code, _ProductEvidence())
        product.linked.update(evidence.ingredients)
        if evidence.tier == "explicit":
            product.explicit.add(evidence.ingredients)
        product.documented_conflict |= _known_conflict(code, evidence)

    def resolve(self, code: str, evidence: MedicationEvidence) -> MedicationEvidence:
        product = self._products.get(code)
        if product is None:
            if _known_conflict(code, evidence):
                return MedicationEvidence("conflict", evidence.ingredients)
            return evidence
        if product.conflict or _known_conflict(code, evidence):
            return MedicationEvidence("conflict", tuple(sorted(product.linked.union(evidence.ingredients))))
        if evidence.tier != "explicit":
            return MedicationEvidence(evidence.tier, tuple(sorted(product.linked.union(evidence.ingredients))))
        return evidence

    def linked_names(self, code: str, evidence: MedicationEvidence) -> tuple[str, ...]:
        product = self._products.get(code)
        names = set(evidence.ingredients)
        if product is not None:
            names.update(product.linked)
        return tuple(sorted(names))


def _capabilities(names: tuple[str, ...], blocked: bool) -> tuple[Capability, ...]:
    return tuple(Capability("ingredient", name, "", blocked) for name in names)


def process_medication(row: SourceRow, patients: Mapping[str, Patient], profile: MedicationProfile) -> Outcome:
    fields = row.fields
    try:
        source_id = opaque_id(fields.get("PATIENT", ""))
    except ValueError:
        return Outcome(reason="invalid_id")
    patient = patients.get(source_id)
    if patient is None:
        return Outcome(reason="orphan_patient")

    code, description = fields.get("CODE", ""), fields.get("DESCRIPTION", "")
    evidence = classify_description(description)
    linked = profile.linked_names(code, evidence)

    def reject(reason: Reason) -> Outcome:
        return Outcome(reason=reason, capabilities=_capabilities(linked, True))

    start_raw = fields.get("START", "")
    try:
        start = written_day(start_raw)
    except ValueError:
        return reject("invalid_date")
    if start < patient.birth_date:
        return reject("before_birth")
    if not _CODE.fullmatch(code):
        return reject("invalid_code")

    resolved = profile.resolve(code, evidence)
    if resolved.tier == "conflict":
        return reject("drug_conflict")
    if resolved.tier == "partial":
        return reject("partial_ingredient")
    if resolved.tier == "opaque":
        return reject("unknown_ingredient")

    stop_raw = fields.get("STOP", "")
    stop = None
    hits: set[Rule] = set()
    if stop_raw.strip():
        try:
            stop = written_day(stop_raw)
        except ValueError:
            hits.add("stop_cleared")
        if stop is not None and stop < start:
            hits.add("stop_cleared")
            stop = None
    else:
        hits.add("missing_optional")
    if start_raw != start.isoformat() or stop is not None and stop_raw != stop.isoformat():
        hits.add("date_normalized")
    if description != description.lower():
        hits.add("case_normalized")
    if resolved.ingredients != (description,):
        hits.add("ingredient_normalized")

    return Outcome(
        record=Medication(row.ordinal, patient.patient_key, code, start, stop),
        ingredients=tuple(Ingredient(row.ordinal, name) for name in resolved.ingredients),
        capabilities=_capabilities(resolved.ingredients, False),
        hits=tuple(sorted(hits)),
    )
