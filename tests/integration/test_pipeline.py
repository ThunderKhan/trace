import csv
import hashlib
import hmac
import os
from pathlib import Path
import subprocess
import sys

import duckdb
from fastapi.testclient import TestClient
import pytest

from tests.support.fixture_contract import build_fixture
from trace_clinical.cli import main, research_app
from trace_clinical.contracts import KEY_FILE, PRESET, PRESET_ID, QuerySpec, SCOPE, SNAPSHOT_FILE
from trace_clinical.query import qualifying_membership
from trace_clinical.snapshot import SnapshotError, state_lock


def fixture(tmp_path, n=10, conflict=False):
    data = tmp_path / "input"
    state = tmp_path / "private"
    labels = build_fixture(data, qualifying=n, target_conflict=conflict)
    return data, state, labels


def run_ingest(data, state):
    return main(["ingest", "--data-dir", str(data), "--state-dir", str(state)])


def source_hashes(data):
    return {path.name: hashlib.sha256(path.read_bytes()).digest() for path in data.glob("*.csv")}


def digest(state):
    return hashlib.sha256((state / SNAPSHOT_FILE).read_bytes()).digest()


def client(state):
    return TestClient(research_app(state), base_url="http://127.0.0.1")


@pytest.mark.parametrize("n,conflict", [(0, False), (1, False), (9, False), (10, False),
                                        (11, False), (10, True)])
def test_cli_api_fixture_and_private_reconciliation(tmp_path, capsys, n, conflict):
    data, state, labels = fixture(tmp_path, n, conflict)
    before = source_hashes(data)
    assert run_ingest(data, state) == 0
    assert source_hashes(data) == before
    output = capsys.readouterr()
    assert output.out.strip() == "TRACE: snapshot published."
    assert output.err == ""
    with client(state) as c:
        responses = [c.get("/"), c.get("/static/app.js"), c.get("/static/styles.css")]
        assert all(r.status_code == 200 for r in responses)
        assert c.get("/health").json() == {"status": "ready"}
        response = c.post("/query", json=PRESET)
        assert response.status_code == 200 and response.json() == labels.response
        assert response.headers["Cache-Control"] == "no-store"
        status = "withheld" if labels.response["status"] == "withheld" else "passed"
        quality = c.get("/quality")
        assert quality.json() == {"scope": SCOPE, "preset": PRESET_ID, "verification": status}
        for spec in ({"ingredient": "unknown"}, {"lab": {**PRESET["lab"], "timing": "any", "unit": "g/L"}}):
            other = c.post("/query", json=spec)
            assert other.status_code == 200 and other.json() == {"status": "withheld"}
        invalid = c.post("/query", json={"patient": "TEST_ONLY_PRIVATE_CANARY"})
        assert invalid.status_code == 422 and invalid.json() == {"status": "invalid"}
        for r in responses + [response, quality, invalid]:
            assert "TEST_ONLY_PRIVATE_CANARY" not in r.text
            assert "fixture-01" not in r.text
        assert c.get("/static/linkage.key").status_code == 404
        assert c.get("/static/snapshot.duckdb").status_code == 404

    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True) as db:
        metadata = dict(db.execute("SELECT name,value FROM metadata").fetchall())
        assert metadata["approved"] == "1"
        assert metadata["verification_snapshot"] == metadata["snapshot_id"]
        assert metadata["verification_preset"] == PRESET_ID
        assert metadata["verification"] == status
        counts = {r[0]: r[1:] for r in db.execute("SELECT * FROM accounting").fetchall()}
        assert counts == labels.accounting
        for source, (total, accepted, rejected, duplicates) in counts.items():
            assert total == accepted + rejected + duplicates
            assert db.execute(f"SELECT count(*) FROM {source}").fetchone() == (accepted,)
            assert db.execute("SELECT count(*) FROM audit WHERE source=?", [source]).fetchone() == (
                rejected + duplicates,
            )
        assert set(r[0] for r in db.execute("DESCRIBE audit").fetchall()) == {
            "source", "ordinal", "disposition", "reason",
        }
        if not conflict:
            key = (state / KEY_FILE).read_bytes()
            expected = frozenset(hmac.new(key, b"trace:v1:patient\x00" + source_id.encode(),
                                          hashlib.sha256).hexdigest() for source_id in labels.qualifying_ids)
            assert qualifying_membership(db, QuerySpec.model_validate(PRESET)) == expected
    private_bytes = (state / SNAPSHOT_FILE).read_bytes()
    assert b"TEST_ONLY_PRIVATE_CANARY" not in private_bytes
    assert b"EXCLUDED_ADDRESS_CANARY" not in private_bytes
    assert b"fixture-01" not in private_bytes


def test_reorder_duplicate_preserves_membership_and_key(tmp_path):
    data, state, labels = fixture(tmp_path)
    assert run_ingest(data, state) == 0
    key_before = (state / KEY_FILE).read_bytes()
    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True) as db:
        before = qualifying_membership(db, QuerySpec.model_validate(PRESET))
        old_id = db.execute("SELECT value FROM metadata WHERE name='snapshot_id'").fetchone()[0]
    for path in data.glob("*.csv"):
        with path.open(newline="", encoding="utf-8") as f:
            header, *rows = list(csv.reader(f))
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(reversed(rows))
            if path.name == "observations.csv":
                writer.writerow(rows[0])
    source_before = source_hashes(data)
    assert run_ingest(data, state) == 0
    assert source_hashes(data) == source_before
    assert (state / KEY_FILE).read_bytes() == key_before
    with duckdb.connect(str(state / SNAPSHOT_FILE), read_only=True) as db:
        assert qualifying_membership(db, QuerySpec.model_validate(PRESET)) == before
        new_id = db.execute("SELECT value FROM metadata WHERE name='snapshot_id'").fetchone()[0]
        assert new_id != old_id
        assert db.execute("SELECT duplicate FROM accounting WHERE source='observations'").fetchone() == (2,)
    with client(state) as c:
        assert c.post("/query", json=PRESET).json() == labels.response
        assert c.get("/quality").json()["verification"] == "passed"


def test_reconciliation_and_verification_fail_before_replace(tmp_path, capsys, monkeypatch):
    data, state, _ = fixture(tmp_path)
    assert run_ingest(data, state) == 0
    original = digest(state)
    from trace_clinical import compose

    actual_membership = compose.qualifying_membership

    def mutated(db, spec):
        members = actual_membership(db, spec)
        return frozenset(sorted(members)[1:] + ["wrong-member-for-test"])

    with monkeypatch.context() as patch:
        patch.setattr(compose, "qualifying_membership", mutated)
        assert run_ingest(data, state) == 1
    assert digest(state) == original
    assert "wrong-member-for-test" not in capsys.readouterr().err

    header = data / "patients.csv"
    header.write_text("incorrect\nTEST_ONLY_PRIVATE_CANARY\n", encoding="utf-8")
    assert run_ingest(data, state) == 1
    assert digest(state) == original
    assert "TEST_ONLY_PRIVATE_CANARY" not in capsys.readouterr().err


def test_key_and_locked_publication_failures_preserve_snapshot(tmp_path, monkeypatch):
    data, state, _ = fixture(tmp_path)
    assert run_ingest(data, state) == 0
    before = digest(state)
    key = state / KEY_FILE
    saved = key.read_bytes()
    key.unlink()
    assert run_ingest(data, state) == 1 and digest(state) == before
    key.write_bytes(b"x" * 32)
    if os.name == "posix":
        key.chmod(0o600)
    assert run_ingest(data, state) == 1 and digest(state) == before
    key.write_bytes(saved)

    with state_lock(state):
        result = subprocess.run(
            [sys.executable, "-m", "trace_clinical", "ingest", "--data-dir", str(data), "--state-dir", str(state)],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode != 0
        assert str(data) not in result.stderr
        assert "snapshot published" not in result.stdout
    assert digest(state) == before

    def locked_replace(*_):
        raise PermissionError("private file is locked")

    with monkeypatch.context() as patch:
        patch.setattr("trace_clinical.snapshot.os.replace", locked_replace)
        assert run_ingest(data, state) == 1
    assert digest(state) == before


def test_reject_git_or_overlapping_state_before_creation(tmp_path):
    data, _, _ = fixture(tmp_path)
    assert run_ingest(data, data / "state") == 1
    assert not (data / "state").exists()
    repository = tmp_path / "repo"
    repository.mkdir()
    (repository / ".git").mkdir()
    assert run_ingest(data, repository / "state") == 1
    assert not (repository / "state").exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX directory permission check")
def test_public_or_symlink_state_refused(tmp_path):
    data, state, _ = fixture(tmp_path)
    state.mkdir(mode=0o755)
    state.chmod(0o755)
    assert run_ingest(data, state) == 1
    assert not (state / SNAPSHOT_FILE).exists()
    state.chmod(0o700)
    link = tmp_path / "link"
    link.symlink_to(state, target_is_directory=True)
    assert run_ingest(data, link) == 1
    assert not (state / SNAPSHOT_FILE).exists()


def test_serve_fails_closed_when_snapshot_verification_or_key_is_invalid(tmp_path, monkeypatch):
    data, state, _ = fixture(tmp_path)
    assert run_ingest(data, state) == 0
    calls = []
    monkeypatch.setattr("trace_clinical.cli.uvicorn.run", lambda *args, **kwargs: calls.append(kwargs))
    assert main(["serve", "--state-dir", str(state)]) == 0
    assert len(calls) == 1 and calls[0]["host"] == "127.0.0.1" and not calls[0]["access_log"]
    with duckdb.connect(str(state / SNAPSHOT_FILE)) as db:
        db.execute("UPDATE metadata SET value='different-snapshot' WHERE name='verification_snapshot'")
    assert main(["serve", "--state-dir", str(state)]) == 1
    assert len(calls) == 1
    assert run_ingest(data, state) == 0
    (state / KEY_FILE).unlink()
    assert main(["serve", "--state-dir", str(state)]) == 1
    assert len(calls) == 1


def test_single_start_rebuilds_current_input_and_holds_lock_during_serve(tmp_path, monkeypatch, capsys):
    first, state, _ = fixture(tmp_path, 10)
    assert run_ingest(first, state) == 0
    with client(state) as c:
        prior = c.post("/query/verified", json=PRESET).json()
    second = tmp_path / "second input"
    labels = build_fixture(second, qualifying=11)
    before = source_hashes(second)
    calls = []

    def run(app, **options):
        calls.append(options)
        with pytest.raises(SnapshotError, match="state is busy"):
            with state_lock(state):
                pass
        with TestClient(app, base_url="http://127.0.0.1") as c:
            assert c.get("/").status_code == 200
            assert c.get("/health").json() == {"status": "ready"}
            body = c.post("/query/verified", json=PRESET).json()
            assert {k: body[k] for k in ("status", "count")} == labels.response
            assert body["receipt"]["snapshotRef"] != prior["receipt"]["snapshotRef"]

    monkeypatch.setattr("trace_clinical.cli.uvicorn.run", run)
    assert main(["start", "--data-dir", str(second), "--state-dir", str(state), "--port", "8123"]) == 0
    assert source_hashes(second) == before
    assert calls == [{"host":"127.0.0.1", "port":8123, "workers":1, "access_log":False,
                      "log_level":"critical", "server_header":False}]
    assert "Open http://127.0.0.1:8123/" in capsys.readouterr().out
    with state_lock(state):  # clean shutdown releases the same lock
        pass


def test_start_fatal_input_or_busy_state_never_serves_previous_snapshot(tmp_path, monkeypatch, capsys):
    data, state, _ = fixture(tmp_path, 10)
    assert run_ingest(data, state) == 0
    before = digest(state)
    calls = []
    monkeypatch.setattr("trace_clinical.cli.uvicorn.run", lambda *args, **kw: calls.append(kw))
    with state_lock(state):
        assert main(["start", "--data-dir", str(data), "--state-dir", str(state)]) == 1
    (data / "observations.csv").unlink()
    assert main(["start", "--data-dir", str(data), "--state-dir", str(state)]) == 1
    assert digest(state) == before
    assert calls == []
    output = capsys.readouterr()
    assert "Open http://" not in output.out
    assert "TEST_ONLY_PRIVATE_CANARY" not in output.err


def test_windows_acl_uses_native_executable_and_clean_module_path(tmp_path, monkeypatch):
    from trace_clinical.state import _windows_acl

    windows = tmp_path / "Windows"
    monkeypatch.setenv("SystemRoot", str(windows))
    monkeypatch.setenv("PSModulePath", "INCOMPATIBLE_SHELL_MODULE_CANARY")
    calls = []

    def execute(args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr("trace_clinical.state.subprocess.run", execute)
    _windows_acl(tmp_path, True)
    args, options = calls[0]
    assert args[0] == str(windows / "System32/WindowsPowerShell/v1.0/powershell.exe")
    assert all(name.lower() != "psmodulepath" for name in options["env"])
    assert options["env"]["TRACE_ACL_ROOT"] == str(tmp_path)
    assert options["env"]["TRACE_ACL_NEW"] == "1"
    assert "[System.IO.Directory]::SetAccessControl($root, $security)" in args[-1]


def test_candidate_protection_precedes_database_writes_and_publication(tmp_path, monkeypatch):
    from trace_clinical import snapshot
    from trace_clinical.state import StateError

    data, state, _ = fixture(tmp_path)
    original_protection = snapshot.protect_candidate_directory
    calls = []

    def protect(directory, *, created):
        calls.append(created)
        if created:
            assert not list(directory.iterdir())
        else:
            assert (directory / SNAPSHOT_FILE).is_file()
        original_protection(directory, created=created)

    monkeypatch.setattr(snapshot, "protect_candidate_directory", protect)
    assert run_ingest(data, state) == 0
    assert calls == [True, False, False, False]
    before = digest(state)
    calls.clear()

    def fail_prepublication(directory, *, created):
        protect(directory, created=created)
        if len(calls) == 4:
            raise StateError("candidate file ACL failed inspection")

    monkeypatch.setattr(snapshot, "protect_candidate_directory", fail_prepublication)
    assert run_ingest(data, state) == 1
    assert calls == [True, False, False, False]
    assert digest(state) == before
