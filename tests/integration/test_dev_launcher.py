"""Optional `npm run dev` convenience must serve only the approved private state."""
import hashlib
import json
import os
from pathlib import Path

import duckdb
from fastapi.testclient import TestClient
import pytest

from tests.support.fixture_contract import build_fixture
from trace_clinical import cli
from trace_clinical.contracts import PRESET, SNAPSHOT_FILE
from trace_clinical.snapshot import SnapshotError, state_lock


@pytest.fixture
def default_state(tmp_path, monkeypatch):
    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        return tmp_path / "TRACE-private"
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path / ".local" / "share" / "trace-private"


def test_npm_alias_has_no_javascript_dependencies():
    package = json.loads((Path(__file__).resolve().parents[2] / "package.json").read_text("utf-8"))
    assert package["private"] is True
    assert package["scripts"]["dev"] == "uv run --locked trace dev"
    assert not package.get("dependencies") and not package.get("devDependencies")


def test_missing_default_state_fails_closed_without_disclosing_path(default_state, monkeypatch, capsys):
    monkeypatch.setattr(cli.uvicorn, "run", lambda *a, **kw: pytest.fail("missing state served"))
    assert cli.main(["dev"]) == 1
    assert not default_state.exists()
    output = capsys.readouterr()
    assert "README" in output.err
    assert str(default_state) not in output.err
    assert "http://" not in output.out


def test_relative_default_state_is_refused(monkeypatch, capsys):
    monkeypatch.setenv("LOCALAPPDATA" if os.name == "nt" else "HOME", "relative-private-path")
    monkeypatch.setattr(cli.uvicorn, "run", lambda *a, **kw: pytest.fail("relative state served"))
    assert cli.main(["dev"]) == 1
    assert "relative-private-path" not in capsys.readouterr().err


@pytest.mark.skipif(os.name != "nt", reason="LOCALAPPDATA is Windows-specific")
def test_missing_windows_localappdata_fails_closed(monkeypatch, capsys):
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(cli.uvicorn, "run", lambda *a, **kw: pytest.fail("missing default location served"))
    assert cli.main(["dev"]) == 1
    assert "README" in capsys.readouterr().err


def test_dev_serves_existing_generated_snapshot_and_refuses_stale_marker(tmp_path, default_state,
                                                                       monkeypatch, capsys):
    source = tmp_path / "generated-input"
    labels = build_fixture(source, qualifying=11)
    assert cli.main(["ingest", "--data-dir", str(source), "--state-dir", str(default_state)]) == 0
    capsys.readouterr()
    snapshot = default_state / SNAPSHOT_FILE
    before = hashlib.sha256(snapshot.read_bytes()).digest()
    calls = []

    def server(app, **options):
        calls.append(options)
        with pytest.raises(SnapshotError, match="state is busy"), state_lock(default_state):
            pass
        with TestClient(app, base_url="http://127.0.0.1") as client:
            assert client.get("/health").json() == {"status": "ready"}
            assert client.post("/query", json=PRESET).json() == labels.response

    monkeypatch.setattr(cli.uvicorn, "run", server)
    assert cli.main(["dev"]) == 0
    assert calls[-1]["host"] == "127.0.0.1" and calls[-1]["port"] == 3000
    assert "http://127.0.0.1:3000/" in capsys.readouterr().out
    assert cli.main(["dev", "--port", "3001"]) == 0
    assert calls[-1]["host"] == "127.0.0.1" and calls[-1]["port"] == 3001
    assert "http://127.0.0.1:3001/" in capsys.readouterr().out
    assert hashlib.sha256(snapshot.read_bytes()).digest() == before
    # A stale T020 marker must not be accepted by the convenience path either.
    with duckdb.connect(str(snapshot)) as db:
        db.execute("DELETE FROM metadata WHERE name='source_verification_scope'")
    assert cli.main(["dev"]) == 1
    assert len(calls) == 2
    failed = capsys.readouterr()
    assert "http://" not in failed.out and "README" in failed.err
    assert str(default_state) not in failed.err
