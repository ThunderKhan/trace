"""The sole public count-release boundary. No unverified count is released."""
import duckdb

from .contracts import QuerySpec, Released, Withheld
from .query import qualifying_membership, supports_query
from .snapshot_verify import AcceptedSnapshotOracle


def verified_count(db: duckdb.DuckDBPyConnection, spec: QuerySpec, *,
                   oracle: AcceptedSnapshotOracle | None = None) -> int | None:
    """Release only a supported, independently agreed aggregate of at least ten.

    Two-argument local callers receive the same verification via a temporary
    index. The running server supplies its one pinned, immutable index.
    """
    try:
        if not supports_query(db, spec):
            return None
        if oracle is None:
            oracle = AcceptedSnapshotOracle.from_db(db)
        if not oracle.bound_to(db):
            return None
        expected = oracle.membership(spec)
        if expected is None:
            return None
        actual = qualifying_membership(db, spec)
        if actual != expected or len(actual) < 10:
            return None
        return len(actual)
    except Exception:
        # Do not expose data-derived verification failures or driver details.
        return None


def release_query(db: duckdb.DuckDBPyConnection, spec: QuerySpec, *,
                  oracle: AcceptedSnapshotOracle | None = None) -> Released | Withheld:
    count = verified_count(db, spec, oracle=oracle)
    return Withheld() if count is None else Released(count=count)
