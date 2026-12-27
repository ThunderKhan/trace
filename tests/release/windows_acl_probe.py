"""Temporary hosted Windows diagnostics on invented fixtures only.

Never print raw subprocess diagnostics, paths, SIDs, or fixture records.
"""
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

from tests.support.fixture_contract import build_fixture
from trace_clinical import snapshot, state
from trace_clinical.compose import ingest

# Report booleans about known artifacts only, never ACL principal names or paths.
ACL_FLAGS = r"""
$ErrorActionPreference = 'Stop'
$root = $env:TRACE_ACL_ROOT
$sidType = [System.Security.Principal.SecurityIdentifier]
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$current = $identity.User.Value
$defaultOwner = $identity.Owner.Value
$system = 'S-1-5-18'
$adminGroup = 'S-1-5-32-544'
$full = [System.Security.AccessControl.FileSystemRights]::FullControl
$allow = [System.Security.AccessControl.AccessControlType]::Allow
$targets = @(@{label='directory'; path=$root},
    @{label='db'; path=(Join-Path $root 'snapshot.duckdb')},
    @{label='wal'; path=(Join-Path $root 'snapshot.duckdb.wal')},
    @{label='key'; path=(Join-Path $root 'linkage.key')},
    @{label='lock'; path=(Join-Path $root 'state.lock')})
foreach ($target in $targets) {
    if (-not (Test-Path -LiteralPath $target.path)) { continue }
    try {
        $acl = Get-Acl -LiteralPath $target.path
        $owner = $acl.GetOwner($sidType).Value
        $rules = @($acl.GetAccessRules($true, $true, $sidType) | Where-Object AccessControlType -eq $allow)
        $foreign = @($rules | Where-Object { $_.IdentityReference.Value -notin @($current,$system) }).Count
        $ownerFull = @($rules | Where-Object {
            $_.IdentityReference.Value -eq $current -and ($_.FileSystemRights -band $full) -eq $full
        }).Count -gt 0
        [pscustomobject]@{label=$target.label; readable=$true; ownerMatches=($owner -eq $current);
            ownerAdminGroup=($owner -eq $adminGroup); ownerIsDefault=($owner -eq $defaultOwner);
            defaultOwnerIsUser=($defaultOwner -eq $current); protected=$acl.AreAccessRulesProtected;
            foreignGrant=($foreign -gt 0); ownerFull=$ownerFull} | ConvertTo-Json -Compress
    } catch {
        [pscustomobject]@{label=$target.label;readable=$false} | ConvertTo-Json -Compress
    }
}
"""


def category(stderr):
    value = stderr.lower()
    categories = {
        "owner": ("throw 'owner'", "\nowner\n"),
        "inheritance": ("throw 'inheritance'",),
        "foreign-grant": ("unexpected access grant",),
        "owner-access": ("owner access",),
        "privilege": ("privilegenotheld", "securityprivilege"),
        "access-denied": ("unauthorizedaccess", "access is denied"),
        "module": ("couldnotautoloadmatchingmodule",),
    }
    return next((label for label, needles in categories.items() if any(n in value for n in needles)), "other")


def run_probe():
    assert os.name == "nt"
    real_run = state.subprocess.run
    real_protect = snapshot.protect_candidate_directory
    protect_calls = 0

    def observe_run(args, **kwargs):
        if args[-1] != state._WINDOWS_ACL:
            return real_run(args, **kwargs)
        options = dict(kwargs, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        result = real_run(args, **options)
        env = kwargs["env"]
        root_type = "candidate" if Path(env["TRACE_ACL_ROOT"]).name.startswith(".candidate-") else "state"
        print(f"ACL scope={root_type} new={env['TRACE_ACL_NEW']} exit={result.returncode}", flush=True)
        if result.returncode:
            print("ACL failure category:", category(result.stderr or ""), flush=True)
            probe = real_run([*args[:-1], ACL_FLAGS], **options)
            if probe.returncode:
                print("Independent ACL flag read failed", flush=True)
            else:
                for line in probe.stdout.splitlines():
                    try:
                        flags = json.loads(line)
                    except ValueError:
                        continue
                    allowed = {"label", "readable", "ownerMatches", "ownerAdminGroup", "ownerIsDefault",
                               "defaultOwnerIsUser", "protected", "foreignGrant", "ownerFull"}
                    if (isinstance(flags, dict) and set(flags) <= allowed
                            and flags.get("label") in {"directory", "db", "wal", "key", "lock"}
                            and all(type(v) is bool for k, v in flags.items() if k != "label")):
                        print("ACL flags:", flags, flush=True)
        return result

    def observe_candidate(directory, *, created):
        nonlocal protect_calls
        protect_calls += 1
        print(f"Candidate protection stage={protect_calls} new={int(created)}", flush=True)
        try:
            real_protect(directory, created=created)
        except Exception as exc:
            print("Candidate failure class:", type(exc).__name__, flush=True)
            for label, path in (("directory", directory), ("db", directory/"snapshot.duckdb"),
                                ("wal", directory/"snapshot.duckdb.wal")):
                if path.exists():
                    info = path.lstat()
                    print("FS flags:", {"label":label, "regular":stat.S_ISREG(info.st_mode),
                          "directory":stat.S_ISDIR(info.st_mode), "oneLink":info.st_nlink==1,
                          "reparse":bool(getattr(info,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)}, flush=True)
            raise

    state.subprocess.run = observe_run
    snapshot.protect_candidate_directory = observe_candidate
    try:
        with tempfile.TemporaryDirectory(prefix="trace-windows-synthetic-probe-") as tmp:
            root=Path(tmp)
            build_fixture(root/"input")
            ingest(root/"input",root/"state")
        print("Synthetic candidate guard probe passed.")
        return 0
    except Exception as exc:
        print("Synthetic candidate guard probe failed:", type(exc).__name__)
        context = exc.__context__
        while context is not None:
            print("Underlying failure class:", type(context).__name__,
                  "winerror:", getattr(context, "winerror", None))
            context = context.__context__
        return 1
    finally:
        state.subprocess.run = real_run
        snapshot.protect_candidate_directory = real_protect


if __name__ == "__main__":
    raise SystemExit(run_probe())
