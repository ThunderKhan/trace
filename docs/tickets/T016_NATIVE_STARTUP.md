# T016 — One-command native startup

Status: DONE — exact native startup and hosted Linux/Windows tests passed; owner-approved merge via PR #22.

## Goal

From the cloned repository root, the operator runs one command which automatically resolves the locked project environment, builds the supplied compatible input and serves the freshly approved snapshot locally. No chained clone/cd step, external hosting, new dependency, or silent reuse of an older snapshot.

```powershell
uv run --locked trace start --data-dir "D:\Dataset CSV" --state-dir "$env:LOCALAPPDATA\TRACE-private"
```

Use a separate owner-private state directory outside Git and the input directory. Wait for fresh publication and the loopback URL; Ctrl+C stops serving. Optional `--port` selects the local port. Dedicated `ingest`, `audit` and `serve` commands remain unchanged for operator inspection.

## Acceptance

- Fresh explicit `start` always runs existing ingestion and approved-snapshot verification; same private state lock held from build through server shutdown, transient ingestion objects released before serving.
- Fatal input or verification failure never starts the server on the previous snapshot; existing approved state remains unchanged. Concurrent state activity fails closed. Loopback-only, no raw data or private diagnostics printed.
- Actual `uv run --locked trace start` from a clean checkout/fresh environment with generated fixtures, different compatible input on the same state, private source hashes unchanged, stale-result and concurrent lock checks; existing native serve and core tests remain green.
- Owner visual/release approval and current hosted Linux/Windows checks passed. The final approved release is merged to main; submission remains separate.
