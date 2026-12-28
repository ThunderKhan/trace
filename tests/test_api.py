import duckdb
import pytest
from fastapi.testclient import TestClient

from trace_clinical.api import create_app
from trace_clinical.contracts import PRESET, PRESET_ID, RULES_VERSION, SCOPE, SNAPSHOT_FILE
from trace_clinical.snapshot import SOURCE_VERIFICATION_SCOPE
from tests.test_query import seed


def make_snapshot(directory, *, n=10, approved="1", version="1", verification="passed",
                  snapshot_binding="snapshot-test", preset_binding=PRESET_ID, blocked=False,
                  source_verification_scope=SOURCE_VERIFICATION_SCOPE):
    with duckdb.connect(str(directory / SNAPSHOT_FILE), config={"threads":1}) as db:
        seed(db, n)
        db.executemany("INSERT INTO metadata VALUES (?,?)", [
            ("schema_version",version), ("rules_version",RULES_VERSION),
            ("key_fingerprint","a"*64), ("source_fingerprint","b"*64),
            ("snapshot_id","snapshot-test"), ("approved",approved),
            ("verification",verification), ("verification_preset",preset_binding),
            ("verification_snapshot",snapshot_binding),
        ])
        if source_verification_scope is not None:
            db.execute("INSERT INTO metadata VALUES (?,?)",
                       ("source_verification_scope", source_verification_scope))
        if blocked:
            db.execute("UPDATE capabilities SET blocked=true WHERE kind='ingredient' AND target='metformin'")


def client(directory):
    return TestClient(create_app(directory), base_url="http://127.0.0.1")


def test_real_api_ready_and_no_store(tmp_path):
    make_snapshot(tmp_path)
    with client(tmp_path) as c:
        for route, body in [("/health",{"status":"ready"}), ("/quality",{"scope":SCOPE,
                "verification":"passed","preset":PRESET_ID})]:
            r = c.get(route)
            assert r.status_code == 200 and r.json() == body
            assert r.headers["cache-control"] == "no-store"
        r = c.post("/query",json=PRESET)
        assert r.status_code == 200 and r.json() == {"status":"released","count":10}
        assert r.headers["cache-control"] == "no-store"
        assert c.get("/docs").status_code == 404
        assert c.get("/openapi.json").status_code == 404
        assert c.get("/redoc").status_code == 404
        assert c.get("/health",headers={"Host":"evil.test"}).status_code == 400


@pytest.mark.parametrize("n,blocked", [(0,False),(1,False),(9,False),(10,True)])
def test_http_privacy_union(tmp_path,n,blocked):
    make_snapshot(tmp_path,n=n,blocked=blocked)
    with client(tmp_path) as c:
        result = c.post("/query",json=PRESET)
        assert result.status_code == 200 and result.json() == {"status":"withheld"}
        for spec in [
            {"ingredient":"nonexistent"},
            {"lab":{"code":"4548-4","unit":"g/L","operator":">","threshold":"5.7"}},
            {"ingredient":"unrelated"},
        ]:
            other = c.post("/query",json=spec)
            assert other.status_code == result.status_code and other.content == result.content
        assert c.get("/quality").json()["verification"] == "withheld"


def test_generic_input_redaction_and_bounded_body(tmp_path, caplog):
    make_snapshot(tmp_path)
    canary = "PRIVATE_QUERY_CANARY"
    with client(tmp_path) as c:
        invalid = [
            {"patient":canary}, {}, {"ingredient":"metformin","minAgeAtFirstUse":True},
            {"lab":{**PRESET["lab"], "timing":"any","operator":"; SELECT "+canary}},
            {"lab":{**PRESET["lab"], "threshold":"1e-19"}, "ingredient":"metformin"},
            {"lab":{**PRESET["lab"], "threshold":5.7}, "ingredient":"metformin"},
            {"diagnosisCode":canary+"\x00"}, {"ingredient":"METFORMIN"},
        ]
        for spec in invalid:
            r = c.post("/query",json=spec)
            assert r.status_code == 422 and r.json() == {"status":"invalid"}
            assert canary not in r.text
        for raw in (b"{", b'{"ingredient":"metformin"}'+b" "*9000):
            r = c.post("/query",content=raw,headers={"content-type":"application/json"})
            assert r.status_code == 422 and r.json() == {"status":"invalid"}
        assert c.post("/query",content='{"ingredient":"metformin"}',headers={"content-type":"text/plain"}).status_code == 422
    assert canary not in caplog.text


@pytest.mark.parametrize("options", [{"approved":"0"},{"version":"2"}])
def test_unapproved_or_incompatible_snapshot_not_served(tmp_path,options):
    make_snapshot(tmp_path,**options)
    with client(tmp_path) as c:
        for response in (c.get("/health"), c.get("/quality"), c.post("/query",json=PRESET)):
            assert response.status_code == 503 and response.json() == {"status":"unavailable"}


def test_missing_snapshot_not_created(tmp_path):
    with client(tmp_path) as c:
        assert c.get("/health").status_code == 503
        assert c.post("/query",json=PRESET).json() == {"status":"unavailable"}
    assert not (tmp_path/SNAPSHOT_FILE).exists()


@pytest.mark.parametrize("options", [
    {"snapshot_binding": "old-snapshot"}, {"preset_binding": "other-preset"},
    {"verification": "not_run"}, {"verification": "failed"},
    {"source_verification_scope": None},
    {"source_verification_scope": "TEST_ONLY_PRIVATE_CANARY"},
])
def test_stale_verification_not_served(tmp_path, options):
    make_snapshot(tmp_path, **options)
    with client(tmp_path) as c:
        for response in (c.get("/health"), c.get("/quality"), c.post("/query", json=PRESET),
                         c.post("/query/verified", json=PRESET)):
            assert response.status_code == 503
            assert response.content == b'{"status":"unavailable"}'


def test_snapshot_read_only_external_disabled(tmp_path):
    from trace_clinical.api import _open_snapshot

    make_snapshot(tmp_path)
    snapshot = _open_snapshot(tmp_path)
    try:
        assert snapshot.db.execute(
            "SELECT current_setting('enable_external_access'), "
            "current_setting('autoload_known_extensions'), current_setting('autoinstall_known_extensions')"
        ).fetchone() == (False, False, False)
        with pytest.raises(duckdb.Error):
            snapshot.db.execute("CREATE TABLE should_not_exist (n INTEGER)")
        with pytest.raises(duckdb.Error):
            snapshot.db.execute("SELECT * FROM read_csv_auto(?)",[str(tmp_path/"not-present.csv")])
    finally:
        snapshot.db.close()


def test_service_exception_redacted(tmp_path, monkeypatch, caplog):
    make_snapshot(tmp_path)
    # Patch only the request boundary, not the startup verification.
    with client(tmp_path) as c:
        def driver_failure(*args, **kwargs):
            raise duckdb.Error("PRIVATE_DRIVER_CANARY")
        monkeypatch.setattr("trace_clinical.api.release_query",driver_failure)
        response = c.post("/query",json=PRESET)
        assert response.status_code == 503 and response.json() == {"status":"unavailable"}
        assert "PRIVATE_DRIVER_CANARY" not in response.text
    assert "PRIVATE_DRIVER_CANARY" not in caplog.text


def test_research_shapes_through_http(tmp_path):
    make_snapshot(tmp_path)
    lab = {**PRESET["lab"],"timing":"any"}
    with client(tmp_path) as c:
        for spec,count in [
            ({"diagnosisCode":"44054006"},16), ({"ingredient":"metformin"},16),
            ({"lab":lab},16), ({"diagnosisCode":"44054006","lab":lab},15),
            ({"ingredient":"metformin","lab":{**lab,"timing":"before"}},11),
        ]:
            r = c.post("/query", json=spec)
            assert r.status_code == 200 and r.json() == {"status":"released","count":count}
