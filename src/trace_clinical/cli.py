"""Local native commands; raw private diagnostics never enter the console."""
import argparse
from importlib.resources import files
import json
import os
from pathlib import Path
import sys

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from .api import create_app
from .compose import ingest, ingested_snapshot, private_key
from .intake import IntakeError
from .operator_audit import operator_report
from .snapshot import SnapshotError, state_lock
from .state import StateError, prepare_state_directory


def research_app(state: Path):
    app = create_app(state)
    static = Path(str(files("trace_clinical").joinpath("static")))

    @app.get("/")
    async def index():
        return FileResponse(static / "index.html")

    app.mount("/static", StaticFiles(directory=static), name="static")
    return app


def _serve_locked(state: Path, port: int, *, announce: bool = False) -> None:
    private_key(state, required=True)
    if announce:
        print(f"TRACE: open http://127.0.0.1:{port}/", flush=True)
    uvicorn.run(
        research_app(state), host="127.0.0.1", port=port, workers=1,
        access_log=False, log_level="critical", server_header=False,
    )


def serve(state_dir: Path, port: int, *, announce: bool = False) -> None:
    state = prepare_state_directory(state_dir, create=False)
    with state_lock(state):
        _serve_locked(state, port, announce=announce)


def _default_state_directory() -> Path:
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", ""))
        state = root / "TRACE-private"
    else:
        try:
            root = Path.home()
        except RuntimeError:
            raise StateError("default private state location unavailable") from None
        state = root / ".local" / "share" / "trace-private"
    if not root.is_absolute():
        raise StateError("default private state location unavailable")
    return state


def dev(port: int) -> None:
    try:
        serve(_default_state_directory(), port, announce=True)
    except (StateError, SnapshotError) as exc:
        raise StateError(f"{exc}; see README first-time setup or explicit serve") from None


def start(data_dir: Path, state_dir: Path, port: int) -> None:
    print("TRACE: building a fresh verified snapshot; this may take a few minutes.", flush=True)
    # Keep the same state lock from fresh publication through server shutdown.
    # A concurrent ingest must never substitute a different input in the gap.
    with ingested_snapshot(data_dir, state_dir) as state:
        print(f"TRACE: snapshot published. Open http://127.0.0.1:{port}/", flush=True)
        _serve_locked(state, port)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise StateError("invalid command or options; use --help")


def _port(value: str) -> int:
    port = int(value)
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("invalid port")
    return port


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(prog="trace", description="Local, private cohort research")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("ingest", help="Build and atomically approve a verified snapshot")
    build.add_argument("--data-dir", type=Path, required=True)
    build.add_argument("--state-dir", type=Path, required=True)
    audit = commands.add_parser("audit", help="Print owner-private source row accounting and rule impacts")
    audit.add_argument("--state-dir", type=Path, required=True)
    server = commands.add_parser("serve", help="Serve the approved snapshot on loopback")
    server.add_argument("--state-dir", type=Path, required=True)
    server.add_argument("--port", type=_port, default=8000)
    development = commands.add_parser("dev", help="Serve the already approved default private snapshot")
    development.add_argument("--port", type=_port, default=3000)
    launch = commands.add_parser("start", help="Build a fresh verified snapshot and serve it locally")
    launch.add_argument("--data-dir", type=Path, required=True)
    launch.add_argument("--state-dir", type=Path, required=True)
    launch.add_argument("--port", type=_port, default=8000)
    try:
        args = parser.parse_args(argv)
        if args.command == "ingest":
            ingest(args.data_dir, args.state_dir)
            print("TRACE: snapshot published.")
        elif args.command == "audit":
            print(json.dumps(operator_report(args.state_dir), indent=2))
        elif args.command == "start":
            start(args.data_dir, args.state_dir, args.port)
        elif args.command == "dev":
            dev(args.port)
        else:
            serve(args.state_dir, args.port)
        return 0
    except (StateError, IntakeError, SnapshotError) as exc:
        print(f"TRACE: {exc}.", file=sys.stderr)
    except KeyboardInterrupt:
        print("TRACE: interrupted.", file=sys.stderr)
    except Exception:
        print("TRACE: command failed. No private diagnostics are displayed.", file=sys.stderr)
    return 1
