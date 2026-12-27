import re
import socket
import tempfile

from trace_clinical import demo


CHECKS = (
    "Baseline hand-labeled cohort",
    "Invalid calendar date",
    "Orphan patient reference",
    "Unsupported laboratory unit",
    "Target-linked early medication",
    "Wrong comparator",
    "Same-count membership swap",
    "Correct preset after mutations",
)


def test_generated_demo_real_checks_cleanup_and_safe_output(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    def forbidden_network(*args, **kwargs):
        raise AssertionError("unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden_network)
    assert demo.main([]) == 0
    out, err = capsys.readouterr()
    assert not err
    for label in CHECKS:
        assert f"PASS | {label} |" in out
    assert "invalid_date" in out
    assert "orphan_patient" in out
    assert "unsupported_unit" in out
    assert "partial_ingredient" in out
    assert "withheld" in out
    assert "Verify failed as expected" in out
    assert "FAIL |" not in out
    assert "TRACE-DEMO-PRIVATE-CANARY" not in out
    assert "generated-qualifier" not in out
    assert "generated-control" not in out
    assert str(tmp_path) not in out
    assert re.search(r"[0-9a-f]{64}", out) is None
    assert not list(tmp_path.iterdir())


def test_demo_failure_redacted_and_temporary_data_removed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    seen = []

    def failing_ingest(data_dir, state_dir):
        assert data_dir.is_dir()
        assert all((data_dir / f"{name}.csv").is_file()
                   for name in ("patients", "conditions", "medications", "observations"))
        seen.append(data_dir)
        raise RuntimeError(f"TRACE-DEMO-PRIVATE-CANARY {data_dir} {state_dir}")

    monkeypatch.setattr(demo, "ingest", failing_ingest)
    assert demo.main([]) != 0
    out, err = capsys.readouterr()
    assert seen and not seen[0].exists()
    assert not list(tmp_path.iterdir())
    assert "FAIL" in err
    assert "TRACE-DEMO-PRIVATE-CANARY" not in out + err
    assert str(tmp_path) not in out + err
    assert "Traceback" not in out + err


def test_demo_mismatched_audit_fails_not_a_canned_pass(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(demo, "_audit_matches", lambda *_: False)
    assert demo.main([]) != 0
    out, err = capsys.readouterr()
    assert "FAIL | Invalid calendar date |" in out
    assert "FAIL | Orphan patient reference |" in out
    assert "FAIL | Unsupported laboratory unit |" in out
    assert "FAIL | Target-linked early medication |" in out
    assert "unexpected result" in out
    assert not list(tmp_path.iterdir())
    assert str(tmp_path) not in out + err


def test_demo_accepts_no_source_or_state_path(tmp_path, capsys):
    supplied = tmp_path / "do-not-read"
    supplied.mkdir()
    sentinel = supplied / "patients.csv"
    sentinel.write_text("PRIVATE_CANARY", encoding="utf-8")
    assert demo.main(["--data-dir", str(supplied)]) != 0
    out, err = capsys.readouterr()
    assert str(supplied) not in out + err
    assert sentinel.read_text(encoding="utf-8") == "PRIVATE_CANARY"
    assert list(supplied.iterdir()) == [sentinel]


def test_demo_temp_inside_git_falls_back_without_touching_existing_files(tmp_path, monkeypatch, capsys):
    from pathlib import Path

    git_temp = tmp_path / "git-temp"
    git_temp.mkdir()
    (git_temp / ".git").mkdir()
    sentinel = git_temp / "supplied.csv"
    sentinel.write_text("PRIVATE_CANARY", encoding="utf-8")
    home = tmp_path / "private-home"
    home.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(git_temp))
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    created = []

    def failing_ingest(data_dir, state_dir):
        assert home in data_dir.parents
        created.append(data_dir)
        raise RuntimeError("TRACE-DEMO-PRIVATE-CANARY")

    monkeypatch.setattr(demo, "ingest", failing_ingest)
    assert demo.main([]) != 0
    out, err = capsys.readouterr()
    assert created and not created[0].exists()
    assert not list(home.iterdir())
    assert {file.name for file in git_temp.iterdir()} == {".git", sentinel.name}
    assert sentinel.read_text(encoding="utf-8") == "PRIVATE_CANARY"
    assert "TRACE-DEMO-PRIVATE-CANARY" not in out + err
