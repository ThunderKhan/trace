"""Same-origin read-only API over one approved, immutable snapshot."""
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

import duckdb
from fastapi import FastAPI, Request
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import ClientDisconnect
from starlette.responses import JSONResponse

from .contracts import ErrorEnvelope, Health, PRESET_ID, Quality, QuerySpec, Released, RULES_VERSION, SCHEMA_VERSION, SNAPSHOT_FILE, WireModel
from .quality import snapshot_quality
from .release import release_query
from .receipt import ReceiptContext, VerifiedReleased, build_receipt
from .snapshot import SOURCE_VERIFICATION_SCOPE
from .snapshot_verify import AcceptedSnapshotOracle

_MAX_QUERY_BYTES = 4096


@dataclass(frozen=True, slots=True)
class _Snapshot:
    db: duckdb.DuckDBPyConnection
    quality: Quality
    oracle: AcceptedSnapshotOracle
    receipt_context: ReceiptContext | None


def _open_snapshot(state_dir: Path) -> _Snapshot:
    path = state_dir / SNAPSHOT_FILE
    if not path.is_file() or path.is_symlink():
        raise ValueError("snapshot unavailable")
    db = duckdb.connect(
        str(path), read_only=True,
        config={"enable_external_access": False, "autoload_known_extensions": False,
                "autoinstall_known_extensions": False},
    )
    try:
        metadata = dict(db.execute("SELECT name, value FROM metadata").fetchall())
        if (
            metadata.get("schema_version") != SCHEMA_VERSION
            or metadata.get("approved") != "1"
            or metadata.get("rules_version") != RULES_VERSION
            or metadata.get("source_verification_scope") != SOURCE_VERIFICATION_SCOPE
            or metadata.get("verification") not in ("passed", "withheld")
            or metadata.get("verification_preset") != PRESET_ID
            or metadata.get("verification_snapshot") != metadata.get("snapshot_id")
            or not all(metadata.get(k) for k in
                       ("key_fingerprint", "source_fingerprint", "snapshot_id"))
        ):
            raise ValueError("snapshot unavailable")
        # Resolve the expected columns even if there are no rows or no prior verification.
        for statement in (
            "SELECT patient_key, birth_date FROM patients LIMIT 0",
            "SELECT patient_key, code FROM conditions LIMIT 0",
            "SELECT patient_key, exposure_id, start_date FROM medications LIMIT 0",
            "SELECT exposure_id, ingredient FROM medication_ingredients LIMIT 0",
            "SELECT patient_key, code, day, kind, numeric_value, unit FROM observations LIMIT 0",
            "SELECT kind, target, unit, blocked FROM capabilities LIMIT 0",
        ):
            db.execute(statement).fetchall()
        oracle = AcceptedSnapshotOracle.from_db(db)
        try:
            receipt_context = ReceiptContext.from_metadata(metadata)
        except ValueError:
            receipt_context = None
        return _Snapshot(db, snapshot_quality(db, metadata, oracle=oracle), oracle, receipt_context)
    except Exception:
        db.close()
        raise


def _response(model: WireModel, code: int = 200) -> JSONResponse:
    return JSONResponse(model.model_dump(mode="json", exclude_none=True), status_code=code)


def _invalid() -> JSONResponse:
    return _response(ErrorEnvelope(status="invalid"), 422)


def _unavailable() -> JSONResponse:
    return _response(ErrorEnvelope(status="unavailable"), 503)


async def _read_query(request: Request) -> QuerySpec:
    if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
        raise ValueError("invalid input")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > _MAX_QUERY_BYTES:
            raise ValueError("invalid input")
        data.extend(chunk)
    return QuerySpec.model_validate_json(bytes(data))


def create_app(state_dir: Path) -> FastAPI:
    """T008 holds the state lock for this application's entire server lifetime."""
    snapshot: _Snapshot | None = None
    lock = Lock()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        nonlocal snapshot
        try:
            snapshot = _open_snapshot(Path(state_dir))
        except Exception:
            # Driver errors may include private file paths or record values.
            snapshot = None
        try:
            yield
        finally:
            if snapshot is not None:
                with lock:
                    snapshot.db.close()
                    snapshot = None

    app = FastAPI(lifespan=lifespan, debug=False, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def no_store(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    async def health():
        return _response(Health(status="ready")) if snapshot is not None else _unavailable()

    @app.get("/quality")
    async def quality():
        return _response(snapshot.quality) if snapshot is not None else _unavailable()

    async def evaluate(request: Request, *, with_receipt: bool):
        try:
            spec = await _read_query(request)
        except (ValidationError, ValueError, ClientDisconnect):
            return _invalid()

        def execute_query() -> JSONResponse:
            with lock:
                if snapshot is None:
                    return _unavailable()
                context = snapshot.receipt_context if with_receipt else None
                if with_receipt and context is None:
                    return _unavailable()
                try:
                    result = release_query(snapshot.db, spec, oracle=snapshot.oracle)
                    if context is not None and isinstance(result, Released):
                        result = VerifiedReleased(
                            count=result.count, receipt=build_receipt(spec, result.count, context),
                        )
                    return _response(result)
                except Exception:
                    return _unavailable()

        return await run_in_threadpool(execute_query)

    @app.post("/query")
    async def query(request: Request):
        return await evaluate(request, with_receipt=False)

    @app.post("/query/verified")
    async def verified_query(request: Request):
        return await evaluate(request, with_receipt=True)

    return app
