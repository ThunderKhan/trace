"""Independent private evaluator of queries on an accepted immutable snapshot.

Shares only the normalized schema and typed request contract. It does not
reuse the SQL cohort compiler, production comparisons, or raw-source Verify.
"""
from collections import defaultdict
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from operator import eq, ge, gt, le, lt
from types import MappingProxyType

import duckdb

from .contracts import QuerySpec


_BATCH = 8192
_COMPARE = {"<": lt, "<=": le, "=": eq, ">=": ge, ">": gt}


def _rows(db: duckdb.DuckDBPyConnection, sql: str, parameters: list | None = None) -> Iterator[tuple]:
    result = db.execute(sql, parameters or [])
    while batch := result.fetchmany(_BATCH):
        yield from batch


def _old_enough(birth: date, event: date, years: int) -> bool:
    year = birth.year + years
    if year > 9999:
        return False
    try:
        anniversary = birth.replace(year=year)
    except ValueError:  # February 29 reaches the next birthday on March 1.
        anniversary = date(year, 3, 1)
    return event >= anniversary


@dataclass(frozen=True, slots=True)
class AcceptedSnapshotOracle:
    """One immutable, in-memory index bound to the exact open database handle."""

    _db: duckdb.DuckDBPyConnection = field(repr=False)
    _birthdays: Mapping[str, date] = field(repr=False)
    _diagnoses: Mapping[str, frozenset[str]] = field(repr=False)
    _first: Mapping[str, Mapping[str, date]] = field(repr=False)
    _capabilities: Mapping[tuple[str, str], tuple[str, bool]] = field(repr=False)

    @classmethod
    def from_db(cls, db: duckdb.DuckDBPyConnection) -> "AcceptedSnapshotOracle":
        birthdays = {}
        for key, birthday in _rows(db, "SELECT patient_key, birth_date FROM patients"):
            if key in birthdays or type(birthday) is not date:
                raise ValueError("invalid accepted patient")
            birthdays[key] = birthday
        # Reuse canonical patient-key strings throughout the private index.
        keys = {key: key for key in birthdays}
        diagnoses: dict[str, set[str]] = defaultdict(set)
        for key, code in _rows(db, "SELECT patient_key, code FROM conditions"):
            if key not in keys:
                raise ValueError("invalid accepted diagnosis link")
            diagnoses[code].add(keys[key])

        exposures = {}
        for exposure, key, start in _rows(db, "SELECT exposure_id, patient_key, start_date FROM medications"):
            if key not in keys or type(start) is not date or start < birthdays[key]:
                raise ValueError("invalid accepted exposure")
            exposures[exposure] = keys[key], start

        first: dict[str, dict[str, date]] = defaultdict(dict)
        for exposure, ingredient in _rows(db, "SELECT exposure_id, ingredient FROM medication_ingredients"):
            if exposure not in exposures:
                raise ValueError("invalid accepted ingredient link")
            key, start = exposures[exposure]
            prior = first[ingredient].get(key)
            if prior is None or start < prior:
                first[ingredient][key] = start
        capabilities = {
            (kind, target): (unit, blocked)
            for kind, target, unit, blocked in _rows(db, "SELECT kind, target, unit, blocked FROM capabilities")
        }
        return cls(
            db, MappingProxyType(birthdays),
            MappingProxyType({code: frozenset(members) for code, members in diagnoses.items()}),
            MappingProxyType({name: MappingProxyType(days) for name, days in first.items()}),
            MappingProxyType(capabilities),
        )

    def bound_to(self, db: duckdb.DuckDBPyConnection) -> bool:
        return self._db is db

    def _supported(self, spec: QuerySpec) -> bool:
        if spec.diagnosisCode is not None and self._capabilities.get(
            ("diagnosis", spec.diagnosisCode)
        ) != ("", False):
            return False
        if spec.ingredient is not None and self._capabilities.get(
            ("ingredient", spec.ingredient)
        ) != ("", False):
            return False
        if spec.lab is not None and self._capabilities.get(
            ("lab", spec.lab.code)
        ) != (spec.lab.unit, False):
            return False
        return True

    def membership(self, spec: QuerySpec) -> frozenset[str] | None:
        """Compute unthresholded distinct private members, None if unsupported."""
        if not self._supported(spec):
            return None

        candidates = set(self._birthdays)
        if spec.diagnosisCode is not None:
            candidates.intersection_update(self._diagnoses.get(spec.diagnosisCode, ()))

        starts: Mapping[str, date] = {}
        if spec.ingredient is not None:
            starts = self._first.get(spec.ingredient, {})
            if spec.minAgeAtFirstUse is None:
                candidates.intersection_update(starts)
            else:
                candidates.intersection_update(
                    key for key, first_day in starts.items()
                    if _old_enough(self._birthdays[key], first_day, spec.minAgeAtFirstUse)
                )

        if spec.lab is None:
            return frozenset(candidates)

        lab = spec.lab
        threshold = Decimal(lab.threshold)
        compare = _COMPARE[lab.operator]
        matched: set[str] = set()
        # Code-only retrieval bounds transfer; every predicate below is checked
        # independently on the same observation, not by the SQL cohort compiler.
        rows = _rows(
            self._db,
            "SELECT patient_key, code, day, kind, numeric_value, unit FROM observations "
            "WHERE code = ? AND kind = 'numeric'",
            [lab.code],
        )
        for key, code, day, kind, value, unit in rows:
            if code != lab.code or kind != "numeric" or unit != lab.unit:
                continue
            if (key not in self._birthdays or type(day) is not date or day < self._birthdays[key]
                    or not isinstance(value, Decimal) or not value.is_finite()):
                raise ValueError("invalid accepted observation")
            if key not in candidates or not compare(value, threshold):
                continue
            if lab.timing == "before" and not day < starts[key]:
                continue
            if lab.timing == "after" and not day > starts[key]:
                continue
            matched.add(key)
        return frozenset(matched)
