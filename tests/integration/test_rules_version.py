"""Old-rule state cannot be served or audited; a rebuild preserves legitimate linkage."""
import duckdb
from fastapi.testclient import TestClient
from typing import get_args

from tests.support.fixture_contract import build_fixture
from trace_clinical.cli import main, research_app
from trace_clinical.contracts import KEY_FILE, PRESET, RULES_VERSION, RulesVersion, SNAPSHOT_FILE


def test_stale_snapshot_refused_until_reingested(tmp_path, monkeypatch, capsys):
    data, state = tmp_path / "input", tmp_path / "state"
    labels = build_fixture(data)
    ingest = ["ingest", "--data-dir", str(data), "--state-dir", str(state)]
    assert RULES_VERSION == "trace-v2" and get_args(RulesVersion) == (RULES_VERSION,)
    assert main(ingest) == 0
    linkage_key = (state / KEY_FILE).read_bytes()
    with duckdb.connect(str(state / SNAPSHOT_FILE)) as db:
        db.execute("UPDATE metadata SET value='trace-v1' WHERE name='rules_version'")
    capsys.readouterr()
    calls = []
    monkeypatch.setattr("trace_clinical.cli.uvicorn.run", lambda *args, **kwargs: calls.append(kwargs))
    assert main(["serve", "--state-dir", str(state)]) == 1
    assert main(["audit", "--state-dir", str(state)]) == 1
    assert calls == []
    assert not capsys.readouterr().out
    with TestClient(research_app(state), base_url="http://127.0.0.1") as client:
        responses = [client.get("/health"), client.get("/quality"),
                     client.post("/query", json=PRESET), client.post("/query/verified", json=PRESET)]
        assert all(r.status_code == 503 and r.json() == {"status": "unavailable"} for r in responses)
    assert main(ingest) == 0
    assert (state / KEY_FILE).read_bytes() == linkage_key
    with TestClient(research_app(state), base_url="http://127.0.0.1") as client:
        assert client.post("/query", json=PRESET).json() == labels.response
        result = client.post("/query/verified", json=PRESET)
        assert result.status_code == 200 and result.json()["receipt"]["rulesVersion"] == RULES_VERSION
    assert main(["audit", "--state-dir", str(state)]) == 0
