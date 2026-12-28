"""Deterministic TRACE T020 scale experiment, Linux.

Generated only; no organizer CSV or patient row is read. Run with the exact
installed TRACE Python: python trace_scale_stress.py --root PRIVATE_NEW_DIR
--patients 10000. Every 100-patient batch contains all hand-labelled cohorts,
controlled rejected/duplicate rows, and distinct repeated clinical events.
The output is a safe generated-only aggregate result.json, never member IDs.
"""
import argparse
from contextlib import ExitStack, contextmanager
import csv
from datetime import date, timedelta
import hashlib
import hmac
import json
import os
from pathlib import Path
import resource
import shutil
import socket
import statistics
import subprocess
import sys
import time
from urllib.request import Request, urlopen

from trace_clinical.contracts import HEADERS, PRESET, SNAPSHOT_FILE, QuerySpec
from trace_clinical.compose import private_key
from trace_clinical.query import qualifying_membership, supports_query
from trace_clinical.snapshot import SOURCE_VERIFICATION_SCOPE, state_lock
from trace_clinical.snapshot_verify import AcceptedSnapshotOracle
from trace_clinical.verify import reference_protocol_memberships
import duckdb

PROTOCOLS = {
    "official": PRESET,
    "diagnosis": {"diagnosisCode": "44054006"},
    "medication": {"ingredient": "metformin"},
    "lab": {"lab": {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "any"}},
}
GROUPS = {
    "official": {0, 1},
    "diagnosis": {0, 1, 2, 3, 4, 5, 6},
    "medication": {0, 1, 2, 3, 4, 5, 7},
    "lab": {0, 1, 2, 4, 5, 6, 7, 8},
}
METFORMIN = "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"
# These are synthetic product IDs paired with explicit ingredient labels from
# existing tests, NOT external vocabulary mappings or treatment recommendations.
FILL_MED = (("555", "aspirin 81 MG Oral Tablet"),
            ("556", "NDA020503 200 ACTUAT Albuterol 0.09 MG/ACTUAT Metered Dose Inhaler"),
            ("557", "Carbamazepine[Tegretol]"))
SOURCE_FIELDS = {
    "conditions": tuple("START STOP PATIENT ENCOUNTER CODE DESCRIPTION".split()),
    "medications": tuple("START STOP PATIENT PAYER ENCOUNTER CODE DESCRIPTION BASE_COST PAYER_COVERAGE DISPENSES TOTALCOST REASONCODE REASONDESCRIPTION".split()),
    "observations": tuple("DATE PATIENT ENCOUNTER CODE DESCRIPTION VALUE UNITS TYPE".split()),
}


def pid(i):
    return f"scale-{i:05d}"


def expectation(n):
    k = n // 100
    return {"patients": (n, n, 0, 0),
            "conditions": (10*n, 10*n-2*k, k, k),
            "medications": (100*n, 100*n-2*k, k, k),
            "observations": (389*n, 389*n-4*k, 3*k, k)}


def expected_reasons(n):
    k = n // 100
    return {"patients": {}, "conditions": {"orphan_patient": k},
            "medications": {"unknown_ingredient": k},
            "observations": {"invalid_date": k, "orphan_patient": k, "unsupported_unit": k}}


def expected_counts(n):
    return {name: len(groups) * n // 10 for name, groups in GROUPS.items()}


def stamped(day, j):
    return day.isoformat() + ("T08:15:00-05:00" if j % 5 == 0 else "")


def med_row(day, stop, patient, j, code, label):
    return (stamped(day, j), stop, patient, "", f"{patient}-m{j}", code, label,
            "12.50", "", "1", "12.50", "", "")


def obs_row(day, patient, j, code, label, value, unit, kind="numeric", stamp=None):
    return (stamp or stamped(day, j), patient, f"{patient}-o{j}", code, label, value, unit, kind)


def generate(directory, n):
    directory.mkdir(mode=0o700)
    if any(HEADERS[source] != header for source, header in SOURCE_FIELDS.items()):
        raise RuntimeError("unexpected source schema")
    with ExitStack() as stack:
        writers = {source: csv.writer(stack.enter_context((directory/f"{source}.csv").open(
            "w", encoding="utf-8", newline="", buffering=1<<20))) for source in HEADERS}
        for source, writer in writers.items():
            writer.writerow(HEADERS[source])
        for i in range(n):
            patient, group = pid(i), i % 10
            birth = date(1960 + i % 35, 1 + i // 35 % 12, 1 + i // 420 % 25)
            adult = birth.replace(year=birth.year + 18)
            fields = {"Id": patient, "BIRTHDATE": birth.isoformat(), "FIRST": "Generated",
                      "LAST": "ScaleFixture", "ADDRESS": "Invented test address"}
            writers["patients"].writerow([fields.get(field, "") for field in HEADERS["patients"]])
            prev = None
            for j in range(10):
                day = adult + timedelta(days=30 + j*120)
                code = "44054006" if j == 0 and group in GROUPS["diagnosis"] else f"00{1 + j % 3}"
                label = "Diabetes" if code == "44054006" else "Generated non-target diagnosis"
                link = "scale-orphan-condition" if i % 100 == 1 and j == 9 else patient
                row = (stamped(day, j), "", link, f"{patient}-c{j}", code, label)
                if i % 100 == 0 and j == 9:
                    row = prev
                writers["conditions"].writerow(row)
                prev = row
            prev = None
            for j in range(100):
                if j < 2 and group in GROUPS["medication"]:
                    day = adult + timedelta(days=-1 if j == 0 and group == 2 else 0 if j == 0 else 30)
                    code, label = "860975", METFORMIN
                else:
                    day = adult + timedelta(days=60 + j*28)
                    code, label = FILL_MED[(i+j) % len(FILL_MED)]
                if i % 100 == 3 and j == 99:
                    code, label = "99999991", "OpaqueBrand"
                stop = (day + timedelta(days=14)).isoformat() if j % 4 == 0 else ""
                if i % 100 == 4 and j == 98:
                    stop = (day - timedelta(days=1)).isoformat()
                row = med_row(day, stop, patient, j, code, label)
                if i % 100 == 2 and j == 99:
                    row = prev
                writers["medications"].writerow(row)
                prev = row
            prev = None
            for j in range(389):
                if j == 0:
                    day = adult + timedelta(days=0 if group == 4 else -1 if group == 5 else 1)
                    value = "5.7" if group == 3 else "5.0" if group == 9 else "5.7001" if group == 0 else "6.1"
                    row = obs_row(day, patient, j, "4548-4", "HbA1c", value, "%", stamp=day.isoformat()+"T00:01:00+14:00")
                elif j == 1:
                    day = adult + timedelta(days=2)
                    row = obs_row(day, patient, j, "4548-4", "HbA1c", "5.0", "%")
                else:
                    day = adult + timedelta(days=5 + j*7 + i%5)
                    # Non-target lab events in the same supported schema; distinct days,
                    # units and numeric values, plus categorical redaction and g/dL conversion.
                    r = j % 8
                    if r == 0:
                        value, unit = ("2.4", "g/dL") if i % 2 == 0 else ("24", "g/L")
                        spec = ("10834-0", "Globulin", value, unit, "numeric")
                    elif r == 1:
                        spec = ("33914-3", "eGFR", str(55 + i%40), "mL/min/{1.73_m2}", "numeric")
                    elif r == 2:
                        spec = ("718-7", "Hemoglobin", f"{12+i%4}.{j%10}", "g/dL", "numeric")
                    elif r == 3:
                        spec = ("2345-7", "Glucose", str(85+(i+j)%35), "mg/dL", "numeric")
                    elif r == 4:
                        spec = ("29463-7", "Weight", str(55+(i+j)%40), "kg", "numeric")
                    elif r == 5:
                        spec = ("8462-4", "Diastolic BP", str(65+(i+j)%20), "mm[Hg]", "numeric")
                    elif r == 6:
                        spec = ("8867-4", "Pulse", str(60+(i+j)%25), "/min", "numeric")
                    else:
                        spec = ("10480-2", "Generated categorical lab", "not detected", "", "text")
                    row = obs_row(day, patient, j, *spec)
                    if j == 388:
                        if i % 100 == 5:
                            row = prev
                        elif i % 100 == 6:
                            row = obs_row(day, patient, j, "10834-0", "Globulin", "24", "g/L", stamp="2018-02-30")
                        elif i % 100 == 7:
                            row = obs_row(day, "scale-orphan-observation", j, "4548-4", "HbA1c", "6.1", "%")
                            # Unique encounter even when the orphan ID and date coincide.
                            row = row[:2] + (f"{patient}-orphan-o{j}",) + row[3:]
                        elif i % 100 == 8:
                            row = obs_row(day, patient, j, "33914-3", "eGFR", "55", "mL/min")
                writers["observations"].writerow(row)
                prev = row
            if (i+1) % 1000 == 0:
                print(f"GENERATED {i+1}/{n} patients ({500*(i+1):,} source rows)", flush=True)


def hash_sources(directory):
    result = {}
    for path in sorted(directory.glob("*.csv")):
        with path.open("rb") as stream:
            result[path.name] = hashlib.file_digest(stream, "sha256").digest()
    return result


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def bytes_under(directory):
    total = 0
    if directory.exists():
        for path in directory.rglob("*"):
            try:
                if path.is_file(): total += path.stat().st_size
            except FileNotFoundError:
                pass  # Candidate rename/cleanup may race disk sampling.
    return total


def mem_available_kib():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])
    raise RuntimeError("memory monitoring unavailable")


def process_rss_kib(pid_value):
    try:
        for line in Path(f"/proc/{pid_value}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except FileNotFoundError:
        pass
    return 0


def run_ingest(trace, directory, state, env, root, timeout):
    started = time.perf_counter()
    peak_working = max_rss = low_memory_checks = 0
    cmd = [str(trace), "ingest", "--data-dir", str(directory), "--state-dir", str(state)]
    with (root/"ingest.log").open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            last_report = started
            while proc.poll() is None:
                elapsed = time.perf_counter() - started
                current_rss = process_rss_kib(proc.pid)
                max_rss = max(max_rss, current_rss)
                working = bytes_under(state) + bytes_under(Path(env["TMPDIR"]))
                peak_working = max(peak_working, working)
                available = mem_available_kib()
                low_memory_checks = low_memory_checks+1 if available < 1024*1024 else 0
                if elapsed > timeout or low_memory_checks >= 3 or min(shutil.disk_usage(root).free, shutil.disk_usage(state.parent).free) < 2*1024**3:
                    raise RuntimeError("stress run stopped at resource/time safety limit")
                if time.perf_counter() - last_report >= 30:
                    print(f"INGEST {elapsed:.0f}s | sampled RSS {current_rss/1024:.0f} MiB | available RAM {available/1024:.0f} MiB", flush=True)
                    last_report = time.perf_counter()
                time.sleep(1.0)
            if proc.returncode != 0:
                raise RuntimeError(f"native ingest failed (exit {proc.returncode}); see private safe CLI log")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill(); proc.wait()
    elapsed = time.perf_counter() - started
    # Linux ru_maxrss is KiB; native trace is the first child of this process.
    peak_rss = max(max_rss, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    return elapsed, peak_rss, max(peak_working, bytes_under(state))


def check_audit(trace, state, env, n):
    completed = subprocess.run([str(trace), "audit", "--state-dir", str(state)], env=env,
                               capture_output=True, text=True, timeout=180)
    if completed.returncode:
        raise RuntimeError("native operator audit failed")
    report = json.loads(completed.stdout)
    expected = expectation(n)
    for source, (total, accepted, rejected, duplicate) in expected.items():
        actual = report["sources"][source]
        assert tuple(actual[k] for k in ("total","accepted","rejected","duplicate")) == (total,accepted,rejected,duplicate), "generated accounting mismatch"
        assert actual["rejection_reasons"] == expected_reasons(n)[source], "generated rejection reason mismatch"
        assert actual["duplicate_reasons"] == ({"exact_duplicate": duplicate} if duplicate else {}), "generated duplicate reason mismatch"
    assert report["sources"]["medications"]["normalization_rule_hits"]["stop_cleared"] == n//100, "medication correction mismatch"
    assert report["sources"]["observations"]["normalization_rule_hits"]["unit_converted"] > 0, "no generated unit conversions"
    assert report["sources"]["observations"]["normalization_rule_hits"]["text_value_redacted"] > 0, "no categorical redaction"
    return {source: actual["normalization_rule_hits"] for source, actual in report["sources"].items()}


def check_members(directory, state, n):
    started = time.perf_counter()
    with state_lock(state):
        key = private_key(state, required=True)
        expected = {name: frozenset(hmac.new(key, b"trace:v1:patient\x00" + pid(i).encode(), hashlib.sha256).hexdigest()
                                    for i in range(n) if i%10 in group) for name, group in GROUPS.items()}
        assert all(len(members) == expected_counts(n)[name] for name, members in expected.items())
        with duckdb.connect(str(state/SNAPSHOT_FILE), read_only=True, config={"enable_external_access":False}) as db:
            metadata = dict(db.execute("SELECT name,value FROM metadata").fetchall())
            assert metadata["source_verification_scope"] == SOURCE_VERIFICATION_SCOPE and metadata["approved"] == "1"
            assert metadata["verification"] == "passed" and metadata["verification_snapshot"] == metadata["snapshot_id"]
            oracle = AcceptedSnapshotOracle.from_db(db)
            for name, spec_raw in PROTOCOLS.items():
                spec = QuerySpec.model_validate(spec_raw)
                assert supports_query(db, spec) and qualifying_membership(db, spec) == expected[name], "generated SQL membership differs from hand labels"
                assert oracle.membership(spec) == expected[name], "generated accepted-oracle membership differs from hand labels"
            # Generated categorical values must be fixed redactions in the private store.
            assert db.execute("SELECT count(*) FROM observations WHERE kind='text' AND text_value != '<redacted>'").fetchone() == (0,)
        raw = reference_protocol_memberships(directory, key)
        assert raw == expected, "generated independent raw-source membership differs from hand labels"
    return time.perf_counter() - started


def api(origin, route, body=None):
    request = Request(origin+route, data=None if body is None else json.dumps(body).encode(),
                      headers={} if body is None else {"Content-Type":"application/json"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def check_api(trace, state, env, root, n):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    timings = {}
    started = time.perf_counter()
    with (root/"serve.log").open("w",encoding="utf-8") as log:
        server = subprocess.Popen([str(trace),"serve","--state-dir",str(state),"--port",str(port)],
                                  env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            while time.perf_counter()-started<180:
                if server.poll() is not None:
                    raise RuntimeError("native generated server stopped before ready")
                try:
                    if api(origin,"/health") == {"status":"ready"}: break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError("native generated server did not become ready")
            startup = time.perf_counter()-started
            assert api(origin,"/quality")["verification"] == "passed"
            for name, spec in PROTOCOLS.items():
                samples = []
                for _ in range(3):
                    before = time.perf_counter()
                    answer = api(origin,"/query/verified",spec)
                    samples.append((time.perf_counter()-before)*1000)
                    assert answer["status"] == "released" and answer["count"] == expected_counts(n)[name]
                    receipt = answer["receipt"]
                    assert receipt["count"] == answer["count"] and receipt["verification"]["status"] == "passed"
                    assert receipt["query"] == spec and receipt["rulesVersion"] == "trace-v2"
                timings[name] = {"median_ms": round(statistics.median(samples),2), "max_ms": round(max(samples),2), "samples":3}
            assert api(origin,"/query/verified",{"diagnosisCode":"9999999999"}) == {"status":"withheld"}
            assert api(origin,"/query/verified",{"lab":{"code":"4548-4","unit":"%","operator":">","threshold":"99","timing":"any"}}) == {"status":"withheld"}
        finally:
            if server.poll() is None:
                server.terminate()
                try: server.wait(timeout=10)
                except subprocess.TimeoutExpired: server.kill(); server.wait()
    return startup,timings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True,help="A new private directory outside Git")
    parser.add_argument("--state-root", type=Path, help="Separate new non-Git private state/temp directory; defaults to --root")
    parser.add_argument("--patients",type=int,default=10000)
    parser.add_argument("--timeout-seconds",type=int,default=2400)
    parser.add_argument("--generate-only",action="store_true")
    args = parser.parse_args()
    if args.patients < 100 or args.patients % 100:
        parser.error("patient count must be a positive multiple of 100")
    n=args.patients
    os.umask(0o077)
    root=args.root.resolve()
    root.mkdir(mode=0o700,parents=False,exist_ok=False)
    state_root = args.state_root.resolve() if args.state_root else root
    if state_root != root:
        state_root.mkdir(mode=0o700,parents=False,exist_ok=False)
    if any((parent / ".git").exists() for parent in (state_root,*state_root.parents)):
        raise RuntimeError("state root must be outside Git; use --state-root")
    directory,state=root/"input",state_root/"state"
    temporary=state_root/"tmp"
    temporary.mkdir(mode=0o700)
    trace=Path(sys.executable).parent/"trace"
    env=dict(os.environ,TMPDIR=str(temporary),TMP=str(temporary),TEMP=str(temporary),PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONPATH",None)
    before=time.perf_counter()
    generate(directory,n)
    generation=time.perf_counter()-before
    sizes={p.name:p.stat().st_size for p in directory.glob("*.csv")}
    totals=expectation(n)
    print(f"GENERATION PASS | {500*n:,} expected source rows | {sum(sizes.values())/1024**2:.1f} MiB | {generation:.2f}s",flush=True)
    if args.generate_only: return
    fingerprints=hash_sources(directory)
    elapsed,peak_rss,peak_working=run_ingest(trace,directory,state,env,root,args.timeout_seconds)
    assert hash_sources(directory)==fingerprints,"generated source changed during ingest"
    print(f"INGEST PASS | {elapsed:.2f}s | peak RSS {peak_rss/1024:.1f} MiB",flush=True)
    before_snapshot=hash_file(state/SNAPSHOT_FILE)
    rule_hits=check_audit(trace,state,env,n)
    print("AUDIT PASS | all expected generated row totals, rejected and duplicate reasons; normalization/redaction checked",flush=True)
    checked=check_members(directory,state,n)
    print(f"MEMBERSHIP PASS | all four hand-labelled sets exactly agree with SQL, accepted Python and independent raw source | {checked:.2f}s",flush=True)
    startup,timings=check_api(trace,state,env,root,n)
    assert hash_file(state/SNAPSHOT_FILE)==before_snapshot and hash_sources(directory)==fingerprints,"generated state/source changed during research"
    result={"workload":"generated-only deterministic clinical fixture patterns; not representative production data",
            "patients":n,"source_rows":500*n,"source_bytes":sizes,"generation_s":round(generation,2),
            "accounting":{source:dict(zip(("total","accepted","rejected","duplicate"),values)) for source,values in totals.items()},
            "independent_expected_counts":expected_counts(n),"rejection_reasons":expected_reasons(n),
            "normalization_rule_hits":rule_hits,"native_ingest_s":round(elapsed,2),"ingest_rows_per_s":round(500*n/elapsed,2),
            "peak_ingest_rss_kib":peak_rss,"peak_working_bytes_observed":peak_working,
            "snapshot_bytes":(state/SNAPSHOT_FILE).stat().st_size,"private_state_bytes":bytes_under(state),
            "exact_membership_agreement":"pass (four hand labels vs SQL vs accepted Python vs independent raw source)",
            "independent_post_ingest_check_s":round(checked,2),"native_server_startup_s":round(startup,2),
            "verified_query_latency":timings,"privacy_boundary_checks":"unsupported and zero-result query withheld without count or receipt",
            "source_and_snapshot_unchanged":True}
    (root/"result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2),flush=True)


if __name__ == "__main__":
    main()
