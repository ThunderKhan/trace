"""Integration boundary for an owner-private state directory."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import stat
import subprocess
from threading import RLock

from .contracts import KEY_FILE, LOCK_FILE, SNAPSHOT_FILE


class StateError(RuntimeError):
    pass


# Windows elevated processes can default new file ownership to Administrators
# even under an owner+SYSTEM-only inherited DACL. Do not relax the ACL check.
_owner_context_lock = RLock()


class _TokenOwner(ctypes.Structure):
    _fields_ = [("sid", ctypes.c_void_p)]


class _WindowsOwnerToken:
    """Only inspect/change the current process token's default file owner."""

    def __enter__(self):
        try:
            self.advapi = ctypes.WinDLL("advapi32.dll", use_last_error=True)
            self.kernel = ctypes.WinDLL("kernel32.dll", use_last_error=True)
            self.kernel.GetCurrentProcess.argtypes = []
            self.kernel.GetCurrentProcess.restype = wintypes.HANDLE
            self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            self.kernel.CloseHandle.restype = wintypes.BOOL
            self.advapi.OpenProcessToken.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE),
            ]
            self.advapi.OpenProcessToken.restype = wintypes.BOOL
            self.advapi.GetTokenInformation.argtypes = [
                wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                ctypes.POINTER(wintypes.DWORD),
            ]
            self.advapi.GetTokenInformation.restype = wintypes.BOOL
            self.advapi.SetTokenInformation.argtypes = [
                wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
            ]
            self.advapi.SetTokenInformation.restype = wintypes.BOOL
            self.advapi.EqualSid.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            self.advapi.EqualSid.restype = wintypes.BOOL
            self.handle = wintypes.HANDLE()
            # TOKEN_QUERY | TOKEN_ADJUST_DEFAULT, without privilege adjustment.
            if not self.advapi.OpenProcessToken(
                self.kernel.GetCurrentProcess(), 0x0008 | 0x0080, ctypes.byref(self.handle)
            ):
                raise StateError("cannot open Windows default-owner token")
        except (OSError, AttributeError):
            raise StateError("cannot open Windows default-owner token") from None
        return self

    def __exit__(self, *_):
        if not self.kernel.CloseHandle(self.handle):
            raise StateError("cannot close Windows default-owner token")

    def _read(self, kind: int):
        length = wintypes.DWORD()
        self.advapi.GetTokenInformation(self.handle, kind, None, 0, ctypes.byref(length))
        if ctypes.get_last_error() != 122 or not length.value:  # ERROR_INSUFFICIENT_BUFFER
            raise StateError("cannot read Windows default-owner token")
        info = ctypes.create_string_buffer(length.value)
        if not self.advapi.GetTokenInformation(
            self.handle, kind, info, length, ctypes.byref(length)
        ):
            raise StateError("cannot read Windows default-owner token")
        return info

    def user(self):
        return self._read(1)   # TokenUser

    def owner(self):
        return self._read(4)   # TokenOwner

    @staticmethod
    def _sid(info):
        # TOKEN_USER and TOKEN_OWNER both begin with a SID pointer. Keep the
        # owning token-information buffer alive throughout each API call.
        return _TokenOwner.from_buffer(info).sid

    def same(self, left, right):
        return bool(self.advapi.EqualSid(self._sid(left), self._sid(right)))

    def set_owner(self, info):
        owner = _TokenOwner(self._sid(info))
        if not self.advapi.SetTokenInformation(
            self.handle, 4, ctypes.byref(owner), ctypes.sizeof(owner)
        ):
            raise StateError("cannot set Windows default-owner token")


@contextmanager
def _windows_owner_context():
    if not _owner_context_lock.acquire(blocking=False):
        raise StateError("Windows state owner context is busy")
    try:
        with _WindowsOwnerToken() as token:
            user, original = token.user(), token.owner()
            if token.same(user, original):
                yield
                return
            try:
                token.set_owner(user)
                if not token.same(token.owner(), user):
                    raise StateError("Windows file owner correction failed")
                yield
            finally:
                token.set_owner(original)
                if not token.same(token.owner(), original):
                    raise StateError("Windows file owner restoration failed")
    finally:
        _owner_context_lock.release()


@contextmanager
def private_file_owner():
    """Ensure newly created Windows state files belong to the actual user."""
    if os.name == "nt":
        with _windows_owner_context():
            yield
    else:
        yield


def _links(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _check_path(path: Path, *, directory: bool) -> None:
    info = path.lstat()
    if _links(info) or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise StateError("state path must be a physical directory or regular file")
    if not directory and info.st_nlink != 1:
        raise StateError("state file must not have additional links")
    if os.name == "posix" and (
        info.st_uid != os.getuid() or (directory and info.st_mode & 0o077)
    ):
        raise StateError("state directory and files must be owner-private")


# A newly created empty Windows directory gets a protected owner + SYSTEM DACL.
# Existing paths are inspected, not modified; only known state files are inspected.
_WINDOWS_ACL = r"""
$ErrorActionPreference = 'Stop'
$root = $env:TRACE_ACL_ROOT
$sidType = [System.Security.Principal.SecurityIdentifier]
$owner = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$system = [System.Security.Principal.SecurityIdentifier]::new('S-1-5-18')
$inheritance = [System.Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [System.Security.AccessControl.InheritanceFlags]::ObjectInherit
$allow = [System.Security.AccessControl.AccessControlType]::Allow
$full = [System.Security.AccessControl.FileSystemRights]::FullControl
if ($env:TRACE_ACL_NEW -eq '1') {
    $security = [System.Security.AccessControl.DirectorySecurity]::new()
    $security.SetOwner($owner)
    $security.SetAccessRuleProtection($true, $false)
    foreach ($sid in @($owner, $system)) {
        $rule = [System.Security.AccessControl.FileSystemAccessRule]::new(
            $sid, $full, $inheritance,
            [System.Security.AccessControl.PropagationFlags]::None, $allow)
        $security.AddAccessRule($rule)
    }
    # Apply modified owner/DACL only; Set-Acl can request audit/SACL privileges.
    [System.IO.Directory]::SetAccessControl($root, $security)
}
function Assert-Private([string]$path, [bool]$directory) {
    $acl = Get-Acl -LiteralPath $path
    if ($acl.GetOwner($sidType).Value -ne $owner.Value) { throw 'owner' }
    if ($directory -and -not $acl.AreAccessRulesProtected) { throw 'inheritance' }
    $ownerRule = $false
    foreach ($rule in $acl.GetAccessRules($true, $true, $sidType)) {
        if ($rule.AccessControlType -ne $allow) { continue }
        if ($rule.IdentityReference.Value -notin @($owner.Value, $system.Value)) {
            throw 'unexpected access grant'
        }
        if ($rule.IdentityReference.Value -eq $owner.Value -and
            ($rule.FileSystemRights -band $full) -eq $full -and
            (-not $directory -or ($rule.InheritanceFlags -band $inheritance) -eq $inheritance)) {
            $ownerRule = $true
        }
    }
    if (-not $ownerRule) { throw 'owner access' }
}
Assert-Private $root $true
foreach ($name in @('snapshot.duckdb', 'snapshot.duckdb.wal', 'linkage.key', 'state.lock')) {
    $path = Join-Path $root $name
    if (Test-Path -LiteralPath $path) { Assert-Private $path $false }
}
"""


def _windows_acl(state: Path, created: bool) -> None:
    # PowerShell 7 can export a module path whose Security module is incompatible
    # with the built-in Windows PowerShell. Let that native executable resolve its own modules.
    env = {name: value for name, value in os.environ.items() if name.lower() != "psmodulepath"}
    env.update(TRACE_ACL_ROOT=str(state), TRACE_ACL_NEW=str(int(created)))
    executable = Path(os.environ.get("SystemRoot", "")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    if not executable.is_absolute():
        raise StateError("native Windows ACL checker unavailable")
    try:
        result = subprocess.run(
            [str(executable), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", _WINDOWS_ACL],
            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=30, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise StateError("cannot verify private Windows state ACL") from None
    if result.returncode != 0:
        raise StateError("Windows state ACL is not owner-private")


def _check_state_files(directory: Path) -> None:
    for name in (SNAPSHOT_FILE, SNAPSHOT_FILE + ".wal", KEY_FILE, LOCK_FILE):
        item = directory / name
        if os.path.lexists(item):
            _check_path(item, directory=False)


def protect_candidate_directory(directory: Path, *, created: bool) -> None:
    """Protect a new empty writer staging directory before opening DuckDB."""
    try:
        _check_path(directory, directory=True)
        if created and any(directory.iterdir()):
            raise StateError("candidate directory must be empty before protection")
        if not created:
            _check_path(directory / SNAPSHOT_FILE, directory=False)
        _check_state_files(directory)
        if os.name == "nt":
            _windows_acl(directory, created)
    except OSError:
        raise StateError("candidate state protection failed") from None


def prepare_state_directory(path: Path, *, create: bool, data_dir: Path | None = None) -> Path:
    """Require disjoint input/state paths and private, non-Git state storage."""
    try:
        path = path.absolute()
        if os.path.lexists(path):
            _check_path(path, directory=True)
        state = path.resolve()
        if any((parent / ".git").exists() for parent in (state, *state.parents)):
            raise StateError("state directory must be outside Git")
        if data_dir is not None:
            data = data_dir.resolve()
            if state == data or state in data.parents or data in state.parents:
                raise StateError("data and state directories must be disjoint")
        created = False
        if create and not state.exists():
            try:
                state.mkdir(mode=0o700, parents=True, exist_ok=False)
                created = True
            except FileExistsError:
                pass
        _check_path(state, directory=True)
        _check_state_files(state)
        if os.name == "nt":
            _windows_acl(state, created)
        return state
    except (OSError, RuntimeError) as exc:
        if isinstance(exc, StateError):
            raise
        raise StateError("private state directory unavailable") from None
