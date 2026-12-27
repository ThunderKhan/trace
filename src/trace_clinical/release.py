"""The sole public count-release boundary."""
import duckdb

from .contracts import QuerySpec, Released, Withheld
from .query import qualifying_count, supports_query


def release_query(db: duckdb.DuckDBPyConnection, spec: QuerySpec) -> Released | Withheld:
    if not supports_query(db, spec):
        return Withheld()
    count = qualifying_count(db, spec)
    return Released(count=count) if count >= 10 else Withheld()
