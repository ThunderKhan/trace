"""Default owner restoration and native owner-private artifact regressions."""
import os
from pathlib import Path
import subprocess
from threading import Thread

import pytest

from tests.support.fixture_contract import build_fixture
from trace_clinical import state
from trace_clinical.compose import ingest


class Token:
    def __init__(self, owner):
        self.current = owner
        self.changes = []
        self.opened = 0
        self.closed = 0

    def __enter__(self):
        self.opened += 1
        return self

    def __exit__(self, *_):
        self.closed += 1

    def user(self):
        return "user"

    def owner(self):
        return self.current

    def same(self, left, right):
        return left == right

    def set_owner(self, owner):
        self.changes.append(owner)
        self.current = owner


def install_token(monkeypatch, owner):
    token = Token(owner)
    monkeypatch.setattr(state, "_WindowsOwnerToken", lambda: token)
    return token


def test_default_user_owner_is_unchanged(monkeypatch):
    token = install_token(monkeypatch, "user")
    with state._windows_owner_context():
        assert token.owner() == "user"
    assert token.changes == []
    assert token.opened == token.closed == 1


@pytest.mark.parametrize("raise_inside", [False, True])
def test_elevated_default_owner_is_restored_after_nested_scope(monkeypatch, raise_inside):
    token = install_token(monkeypatch, "group")

    def run():
        with state._windows_owner_context():
            assert token.owner() == "user"
            with state._windows_owner_context():
                assert token.owner() == "user"
            assert token.owner() == "user"
            if raise_inside:
                raise RuntimeError("synthetic failure")

    if raise_inside:
        with pytest.raises(RuntimeError, match="synthetic failure"):
            run()
    else:
        run()
    assert token.changes == ["user", "group"]
    assert token.current == "group"
    assert token.opened == token.closed == 2


def test_concurrent_other_thread_cannot_change_owner_context(monkeypatch):
    token = install_token(monkeypatch, "group")
    outcomes = []

    def competing_thread():
        try:
            with state._windows_owner_context():
                outcomes.append("entered")
        except state.StateError:
            outcomes.append("refused")

    with state._windows_owner_context():
        thread = Thread(target=competing_thread)
        thread.start()
        thread.join(timeout=5)
        assert not thread.is_alive()
        assert outcomes == ["refused"]
        assert token.owner() == "user"
    assert token.current == "group"
    assert token.opened == token.closed == 1


@pytest.mark.parametrize("failure", ["correction", "restoration"])
def test_default_owner_verification_fails_closed(monkeypatch, failure):
    token = install_token(monkeypatch, "group")
    real_set = token.set_owner

    def set_owner(owner):
        if (failure, owner) not in {("correction", "user"), ("restoration", "group")}:
            real_set(owner)

    monkeypatch.setattr(token, "set_owner", set_owner)
    with pytest.raises(state.StateError, match=f"owner {failure} failed"):
        with state._windows_owner_context():
            assert failure == "restoration"
    assert token.opened == token.closed == 1
    # A subsequent context can acquire the guard after a failed verification.
    monkeypatch.setattr(token, "set_owner", real_set)
    with state._windows_owner_context():
        assert token.owner() == "user"


@pytest.mark.skipif(os.name != "nt", reason="native Windows default owner and ACLs")
def test_native_new_state_owner_and_existing_acl(tmp_path):
    existing = tmp_path / "existing"
    existing.write_bytes(b"generated test")
    env = {k: v for k, v in os.environ.items() if k.lower() != "psmodulepath"}
    env["TRACE_EXISTING_FILE"] = str(existing)
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"

    def existing_acl():
        result = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command",
             "(Get-Acl -LiteralPath $env:TRACE_EXISTING_FILE).Sddl"],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            check=False, timeout=30,
        )
        assert result.returncode == 0 and bool(result.stdout)
        return result.stdout

    before_acl = existing_acl()
    data, private = tmp_path / "input", tmp_path / "private"
    build_fixture(data)
    with state._WindowsOwnerToken() as token:
        original = token.owner()
        # The native elevated hosted runner exercises a distinct original owner.
        ingest(data, private)
        assert token.same(token.owner(), original)
        # Production validation proves the directory, DB, key and lock now have
        # exactly the required owner-private grants; no read policy was relaxed.
        state.prepare_state_directory(private, create=False, data_dir=data)
        with pytest.raises(RuntimeError, match="synthetic failure"):
            with state.private_file_owner():
                assert token.same(token.owner(), token.user())
                raise RuntimeError("synthetic failure")
        assert token.same(token.owner(), original)
    assert bool(existing_acl() == before_acl)
    assert existing.read_bytes() == b"generated test"
