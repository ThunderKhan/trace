"""Private accepted-record cohort logic. No public response is built here."""
from decimal import Decimal

import duckdb

from .contracts import QuerySpec
from .validation import exact_decimal

_Comparison = {"<": "<", "<=": "<=", "=": "=", ">=": ">=", ">": ">"}
_Timing = {"any": "", "before": " AND o.day < f.first_day", "after": " AND o.day > f.first_day"}


def supports_query(db: duckdb.DuckDBPyConnection, spec: QuerySpec) -> bool:
    targets = []
    if spec.diagnosisCode is not None:
        targets.append(("diagnosis", spec.diagnosisCode, ""))
    if spec.ingredient is not None:
        targets.append(("ingredient", spec.ingredient, ""))
    if spec.lab is not None:
        targets.append(("lab", spec.lab.code, spec.lab.unit))
    for kind, target, unit in targets:
        capability = db.execute(
            "SELECT unit, blocked FROM capabilities WHERE kind = ? AND target = ?",
            [kind, target],
        ).fetchone()
        if capability != (unit, False):
            return False
    return True


def _compile_membership(spec: QuerySpec) -> tuple[str, list[str | int | Decimal]]:
    params: list[str | int | Decimal] = []
    conditions = []
    sql = ""
    if spec.ingredient is not None:
        sql += (
            "WITH first_use AS (SELECT m.patient_key, MIN(m.start_date) AS first_day "
            "FROM medications m JOIN medication_ingredients i USING (exposure_id) "
            "WHERE i.ingredient = ? GROUP BY m.patient_key) "
        )
        params.append(spec.ingredient)
    sql += "SELECT p.patient_key FROM patients p"
    if spec.ingredient is not None:
        sql += " JOIN first_use f USING (patient_key)"
    if spec.minAgeAtFirstUse is not None:
        conditions.append(
            "year(f.first_day) - year(p.birth_date) - "
            "CASE WHEN (month(f.first_day), day(f.first_day)) < "
            "(month(p.birth_date), day(p.birth_date)) THEN 1 ELSE 0 END >= ?"
        )
        params.append(spec.minAgeAtFirstUse)
    if spec.diagnosisCode is not None:
        conditions.append(
            "EXISTS (SELECT 1 FROM conditions c WHERE c.patient_key = p.patient_key AND c.code = ?)"
        )
        params.append(spec.diagnosisCode)
    if spec.lab is not None:
        lab = spec.lab
        conditions.append(
            "EXISTS (SELECT 1 FROM observations o WHERE o.patient_key = p.patient_key "
            "AND o.code = ? AND o.unit = ? AND o.kind = 'numeric' "
            "AND o.numeric_value " + _Comparison[lab.operator] + " CAST(? AS DECIMAL(38,18))"
            + _Timing[lab.timing] + ")"
        )
        params.extend((lab.code, lab.unit, exact_decimal(lab.threshold)))
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    return sql, params


def qualifying_membership(db: duckdb.DuckDBPyConnection, spec: QuerySpec) -> frozenset[str]:
    """Internal only; does not apply disclosure threshold or capability withholding."""
    sql, params = _compile_membership(spec)
    return frozenset(row[0] for row in db.execute(sql, params).fetchall())


def qualifying_count(db: duckdb.DuckDBPyConnection, spec: QuerySpec) -> int:
    sql, params = _compile_membership(spec)
    return db.execute(f"SELECT count(*) FROM ({sql}) AS cohort", params).fetchone()[0]
