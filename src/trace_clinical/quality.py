"""Project only bounded, nonidentifying snapshot status into the public API."""
from typing import Mapping

import duckdb

from .contracts import PRESET, PRESET_ID, Quality, QuerySpec, Withheld
from .release import release_query
from .snapshot_verify import AcceptedSnapshotOracle


def snapshot_quality(db: duckdb.DuckDBPyConnection, metadata: Mapping[str, str], *,
                     oracle: AcceptedSnapshotOracle | None = None) -> Quality:
    verification = metadata.get("verification")
    if (
        verification not in ("passed", "failed", "withheld")
        or metadata.get("verification_preset") != PRESET_ID
        or metadata.get("verification_snapshot") != metadata.get("snapshot_id")
    ):
        return Quality(verification="not_run")
    if isinstance(release_query(db, QuerySpec.model_validate(PRESET), oracle=oracle), Withheld):
        return Quality(verification="withheld")
    return Quality(verification=verification)
