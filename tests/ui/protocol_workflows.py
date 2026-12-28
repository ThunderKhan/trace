"""Independent protocol/recent-definition test against a generated native server.

Run from the checkout with Playwright and Chromium available:
TRACE_PYTHON=<locked Python> TRACE_CHROMIUM_PATH=<Chromium> python tests/ui/protocol_workflows.py
Never accesses organizer files, and uses no mocked clinical responses.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

REPO = Path(__file__).resolve().parents[2]
PYTHON = os.environ.get("TRACE_PYTHON", sys.executable)
ENV = dict(os.environ, PYTHONPATH=str(REPO / "src"), PYTHONDONTWRITEBYTECODE="1")
LAB = {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "any"}
DEFINITIONS = {
    "official": ({"diagnosisCode": "44054006", "ingredient": "metformin", "minAgeAtFirstUse": 18,
                  "lab": {**LAB, "timing": "after"}}, 11),
    "diagnosis": ({"diagnosisCode": "44054006"}, 15),
    "medication": ({"ingredient": "metformin"}, 15),
    "lab": ({"lab": LAB}, 14),
}
WITHHELD = {"status": "withheld"}


def prepare(root):
    data, state = root / "input", root / "state"
    subprocess.run([PYTHON, "-c", "from pathlib import Path; from tests.support.fixture_contract import "
                    "build_fixture; import sys; build_fixture(Path(sys.argv[1]), qualifying=11)", str(data)],
                   cwd=REPO, env=ENV, check=True, timeout=30, capture_output=True)
    subprocess.run([PYTHON, "-m", "trace_clinical", "ingest", "--data-dir", str(data),
                    "--state-dir", str(state)], cwd=REPO, env=ENV, check=True, timeout=60, capture_output=True)
    return state


def verify_page(browser, origin, viewport):
    context = browser.new_context(viewport=viewport, accept_downloads=True)
    page = context.new_page()
    posts, errors, external = [], [], []

    def request(req):
        if req.method == "POST" and req.url == origin + "/query/verified":
            posts.append(req.post_data_json)
        if not req.url.startswith((origin + "/", "blob:" + origin + "/")):
            external.append(req.url)

    page.on("request", request)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(origin)
    field = lambda name: page.locator("#" + name)
    expect(field("run-query")).to_be_enabled(timeout=20000)

    def no_auto_run(previous):
        page.wait_for_timeout(120)
        assert len(posts) == previous
        expect(field("result-panel")).to_be_hidden()
        expect(field("download-receipt")).to_be_disabled()
        expect(field("receipt-json")).to_be_empty()

    def library():
        page.locator('nav a[href="#library"]').click()
        expect(field("library")).to_be_visible()
        return field("recent-questions").locator("[data-history-entry]")

    def choose(protocol):
        before = len(posts)
        library()
        page.locator(f'[data-protocol="{protocol}"]').click()
        expect(field("builder")).to_be_visible()
        no_auto_run(before)

    def assert_fields(spec):
        active = set(spec)
        for name, criterion, inputs in (
            ("diagnosis", "diagnosisCode", ("diagnosis-code",)),
            ("medication", "ingredient", ("ingredient", "min-age")),
            ("lab", "lab", ("lab-code", "lab-operator", "lab-threshold", "lab-unit")),
        ):
            checkbox = field("include-" + name)
            if criterion in active:
                expect(checkbox).to_be_checked()
                for item in inputs:
                    expect(field(item)).to_be_enabled()
            else:
                expect(checkbox).not_to_be_checked()
                for item in inputs:
                    expect(field(item)).to_be_disabled()
        if "diagnosisCode" in spec:
            expect(field("diagnosis-code")).to_have_value(spec["diagnosisCode"])
        if "ingredient" in spec:
            expect(field("ingredient")).to_have_value(spec["ingredient"])
            expect(field("min-age")).to_have_value(str(spec.get("minAgeAtFirstUse", "")))
        if "lab" in spec:
            for control, key in (("lab-code", "code"), ("lab-operator", "operator"),
                                 ("lab-threshold", "threshold"), ("lab-unit", "unit"),
                                 ("lab-timing", "timing")):
                expect(field(control)).to_have_value(spec["lab"][key])
        if "ingredient" not in spec:
            expect(field("lab-timing")).to_be_disabled()
            expect(field("lab-timing")).to_have_value("any")

    def run(spec, count, *, canonical=None):
        previous = len(posts)
        with page.expect_response(lambda res: res.request.method == "POST" and
                                  res.url == origin + "/query/verified", timeout=25000) as pending:
            field("builder-run").click()
        response = pending.value
        assert response.ok and len(posts) == previous + 1 and posts[-1] == spec
        returned = response.json()
        state = "released" if count is not None else "withheld"
        expect(field("query-result")).to_have_attribute("data-state", state)
        expect(field("scope")).to_be_visible()
        if count is None:
            assert returned == WITHHELD
            expect(field("query-result")).to_have_text("Withheld. No count is available.")
            expect(field("download-receipt")).to_be_disabled()
            expect(field("view-receipt")).to_be_hidden()
        else:
            assert returned["status"] == "released" and returned["count"] == count
            expect(field("query-result")).to_have_text(f"{count} distinct patients.")
            expect(field("query-verification")).to_contain_text("exactly the same patients")
            receipt = returned["receipt"]
            assert receipt["count"] == count and receipt["query"] == (canonical or spec)
            assert receipt["rulesVersion"] == "trace-v2"
            with page.expect_download() as download:
                field("download-receipt").click()
            assert json.loads(Path(download.value.path()).read_text(encoding="utf-8")) == receipt
        if count is not None and spec == DEFINITIONS["official"][0]:
            expect(field("inline-source-proof")).to_be_visible()
        else:
            expect(field("inline-source-proof")).to_be_hidden()

    # Labels independent of TRACE: all 15 generated people have diabetes and
    # metformin, 14 have an above-threshold lab on any day, 11 meet every rule.
    expect(library()).to_have_count(0)
    for index, (protocol, (spec, count)) in enumerate(DEFINITIONS.items(), start=1):
        choose(protocol)
        assert_fields(spec)
        run(spec, count)
        recents = library()
        expect(recents).to_have_count(index)
        before = len(posts)
        recents.first.click()
        expect(field("builder")).to_be_visible()
        assert_fields(spec)
        no_auto_run(before)

    # Equivalent exact decimal definitions deduplicate and reopen canonically.
    choose("lab")
    field("lab-threshold").fill("+5.7000e0")
    equivalent = {"lab": {**LAB, "threshold": "+5.7000e0"}}
    run(equivalent, 14, canonical={"lab": LAB})
    recents = library()
    expect(recents).to_have_count(4)
    before = len(posts)
    recents.first.click()
    expect(field("builder")).to_be_visible()
    assert_fields({"lab": LAB})
    no_auto_run(before)

    # Valid withheld definitions can be reopened, but never store results or causes.
    field("lab-threshold").fill("99")
    uncommon = {"lab": {**LAB, "threshold": "99"}}
    run(uncommon, None)
    expect(library()).to_have_count(5)
    before = len(posts)
    text = " ".join(library().all_inner_texts()).lower()
    assert not any(word in text for word in ("withheld", "released", "distinct patients.", "receipt", "elapsed"))
    library().first.click()
    expect(field("builder")).to_be_visible()
    assert_fields(uncommon)
    no_auto_run(before)
    field("lab-threshold").fill("5.7")
    field("lab-operator").select_option(">=")
    sixth = {"lab": {**LAB, "operator": ">="}}
    run(sixth, 15)
    expect(library()).to_have_count(5)

    # Invalid drafts cannot create a request or a definition history entry.
    choose("lab")
    field("lab-threshold").fill("NaN")
    before = len(posts)
    field("builder-run").click()
    expect(field("form-error")).to_contain_text("Enter an exact decimal")
    assert len(posts) == before
    expect(library()).to_have_count(5)
    previous_recent_text = library().all_inner_texts()

    # Intercept a real response and switch protocols before delivery. The stale
    # answer must not repopulate the result/receipt or add a recent definition.
    choose("official")
    held = []

    def delay(route):
        held.append((route, route.fetch()))

    page.route("**/query/verified", delay)
    field("builder-run").click()
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(25)
    assert held and held[0][1].json()["count"] == 11
    choose("diagnosis")
    try:
        held[0][0].fulfill(response=held[0][1])
    except Exception:
        # The new draft may have aborted the network request itself.
        pass
    page.unroute("**/query/verified", delay)
    page.locator('nav a[href="#research"]').click()
    page.wait_for_timeout(120)
    expect(field("result-panel")).to_be_hidden()
    expect(field("download-receipt")).to_be_disabled()
    expect(library()).to_have_count(5)
    assert library().all_inner_texts() == previous_recent_text
    assert page.evaluate("localStorage.length + sessionStorage.length") == 0
    assert "TEST_ONLY_PRIVATE_CANARY" not in page.content() and "fixture-01" not in page.content()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.reload()
    expect(library()).to_have_count(0)
    assert not errors and not external, (errors, external)
    context.close()


def main():
    with tempfile.TemporaryDirectory(prefix="trace-protocol-test-") as temporary:
        state = prepare(Path(temporary))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        server = subprocess.Popen([PYTHON, "-m", "trace_clinical", "serve", "--state-dir", str(state),
                                   "--port", str(port)], cwd=REPO, env=ENV, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                if server.poll() is not None:
                    raise RuntimeError("native server stopped")
                try:
                    with urlopen(origin + "/health", timeout=1) as response:
                        if json.load(response) == {"status": "ready"}:
                            break
                except (URLError, TimeoutError):
                    pass
                time.sleep(0.20)
            else:
                raise RuntimeError("native server not ready")
            with sync_playwright() as playwright:
                chrome = os.environ.get("TRACE_CHROMIUM_PATH")
                browser = playwright.chromium.launch(headless=True, **({"executable_path": chrome} if chrome else {}))
                for width, height in ((1440, 900), (390, 844)):
                    verify_page(browser, origin, {"width": width, "height": height})
                    print(f"Native generated protocol and recent-definition workflows {width}x{height}: PASS")
                browser.close()
        finally:
            if server.poll() is None:
                server.terminate()
                server.wait(timeout=20)


if __name__ == "__main__":
    main()
