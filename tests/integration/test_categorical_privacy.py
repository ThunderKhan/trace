"""Generated-data proof that categorical source text never enters the approved store."""
import csv

import duckdb
from fastapi.testclient import TestClient

from tests.support.fixture_contract import build_fixture
from trace_clinical.cli import main, research_app
from trace_clinical.contracts import HEADERS, PRESET, SNAPSHOT_FILE


def test_categorical_identifiers_are_redacted_and_accounted(tmp_path, capsys):
    data, state = tmp_path / "input", tmp_path / "private"
    labels = build_fixture(data)
    canary = "SYNTHETIC_TEXT_IDENTIFIER_CANARY"
    event = {"PATIENT": "fixture-01", "DATE": "2018-01-03T12:00:00Z", "CODE": "10480-2",
             "TYPE": "text", "UNITS": ""}
    text_rows = [{**event, "VALUE": value} for value in (canary, "not detected", canary)]
    path = data / "observations.csv"
    with path.open("a", newline="", encoding="utf-8") as stream:
        csv.DictWriter(stream, fieldnames=HEADERS["observations"]).writerows(text_rows)
    original = path.read_bytes()

    assert main(["ingest", "--data-dir", str(data), "--state-dir", str(state)]) == 0
    console = capsys.readouterr()
    assert canary not in console.out + console.err
    assert path.read_bytes() == original
    snapshot = state / SNAPSHOT_FILE
    with duckdb.connect(str(snapshot), read_only=True) as db:
        # Two distinct source values on the same day remain separate accepted events.
        assert db.execute(
            "SELECT code, text_value, unit FROM observations WHERE kind='text'"
        ).fetchall() == [("10480-2", "<redacted>", None)] * 2
        assert db.execute(
            "SELECT count FROM rule_hits WHERE source='observations' AND rule='text_value_redacted'"
        ).fetchone() == (2,)
        assert db.execute(
            "SELECT total, accepted, rejected, duplicate FROM accounting WHERE source='observations'"
        ).fetchone() == tuple(n + delta for n, delta in zip(labels.accounting["observations"], (3, 2, 0, 1)))
        assert db.execute("SELECT count(*) FROM capabilities WHERE target='10480-2'").fetchone() == (0,)
        assert canary not in repr(db.execute("SELECT * FROM audit").fetchall())
    assert canary.encode() not in snapshot.read_bytes()
    with TestClient(research_app(state), base_url="http://127.0.0.1") as client:
        query = client.post("/query", json=PRESET)
        verified = client.post("/query/verified", json=PRESET)
        assert query.status_code == verified.status_code == 200
        assert query.json() == labels.response
        assert verified.json()["count"] == labels.response["count"]
        unsupported = client.post("/query", json={"lab": {"code": "10480-2", "unit": "%",
                                                           "operator": ">", "threshold": "0"}})
        assert unsupported.json() == {"status": "withheld"}
        for response in (query, verified, unsupported, client.get("/quality"), client.get("/health")):
            assert canary not in response.text
