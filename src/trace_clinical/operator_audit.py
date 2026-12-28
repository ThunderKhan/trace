"""Owner-only normalization accounting; never exposed by the research API."""
from pathlib import Path
from typing import TypedDict, get_args

import duckdb

from .compose import private_key
from .contracts import HEADERS, SNAPSHOT_FILE, Reason, Rule
from .snapshot import SnapshotError, state_lock
from .state import prepare_state_directory


_REASONS = frozenset(get_args(Reason)) - {"exact_duplicate"}
_RULES = frozenset(get_args(Rule))
_NOTICE = ("Exact source row counts, not patient cohort counts. Keep this operator report private. "
           "Absent reasons and rule hits are zero; normalization hits may overlap.")


class SourceSummary(TypedDict):
    total: int
    accepted: int
    rejected: int
    duplicate: int
    rejection_reasons: dict[str, int]
    duplicate_reasons: dict[str, int]
    normalization_rule_hits: dict[str, int]


class OperatorReport(TypedDict):
    scope: str
    notice: str
    sources: dict[str, SourceSummary]


def _invalid() -> SnapshotError:
    return SnapshotError("invalid or inconsistent operator audit records")


def _summarize(db: duckdb.DuckDBPyConnection) -> dict[str, SourceSummary]:
    sources: dict[str, SourceSummary] = {}
    for source, total, accepted, rejected, duplicate in db.execute(
        "SELECT source,total,accepted,rejected,duplicate FROM accounting"
    ).fetchall():
        if (source not in HEADERS or source in sources
                or any(type(n) is not int or n < 0 for n in (total, accepted, rejected, duplicate))
                or total != accepted + rejected + duplicate):
            raise _invalid()
        sources[source] = {
            "total": total, "accepted": accepted, "rejected": rejected, "duplicate": duplicate,
            "rejection_reasons": {}, "duplicate_reasons": {}, "normalization_rule_hits": {},
        }
    if set(sources) != set(HEADERS):
        raise _invalid()

    for source, disposition, reason, count in db.execute(
        "SELECT source,disposition,reason,count(*) FROM audit "
        "GROUP BY source,disposition,reason ORDER BY source,disposition,reason"
    ).fetchall():
        if source not in sources:
            raise _invalid()
        if disposition == "rejected" and reason in _REASONS:
            sources[source]["rejection_reasons"][reason] = count
        elif disposition == "duplicate" and reason == "exact_duplicate":
            sources[source]["duplicate_reasons"][reason] = count
        else:
            raise _invalid()

    for source, rule, count in db.execute(
        "SELECT source,rule,count FROM rule_hits ORDER BY source,rule"
    ).fetchall():
        if source not in sources or rule not in _RULES:
            raise _invalid()
        summary = sources[source]
        hits = summary["normalization_rule_hits"]
        if type(count) is not int or not 0 < count <= summary["total"] or rule in hits:
            raise _invalid()
        hits[rule] = count

    if db.execute(
        "SELECT count(*) FROM audit a LEFT JOIN accounting c USING (source) "
        "WHERE a.ordinal IS NULL OR a.ordinal < 1 OR a.ordinal > c.total OR c.source IS NULL"
    ).fetchone() != (0,):
        raise _invalid()

    for source in HEADERS:
        summary = sources[source]
        # The table name comes only from the fixed schema, never the database or CLI.
        if (db.execute(f"SELECT count(*) FROM {source}").fetchone() != (summary["accepted"],)
                or sum(summary["rejection_reasons"].values()) != summary["rejected"]
                or sum(summary["duplicate_reasons"].values()) != summary["duplicate"]):
            raise _invalid()
    return {source: sources[source] for source in HEADERS}


def operator_report(state_dir: Path) -> OperatorReport:
    """Read a verified, owner-private snapshot under its existing process lock."""
    state = prepare_state_directory(state_dir, create=False)
    with state_lock(state):
        private_key(state, required=True)
        try:
            with duckdb.connect(
                str(state / SNAPSHOT_FILE), read_only=True,
                config={"enable_external_access": False, "autoload_known_extensions": False,
                        "autoinstall_known_extensions": False},
            ) as db:
                sources = _summarize(db)
        except duckdb.Error:
            raise SnapshotError("operator audit unavailable or invalid") from None
    return {"scope": "operator-private", "notice": _NOTICE, "sources": sources}
