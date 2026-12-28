"""Real browser checks with a local, invented-response HTTP fixture, not the real API.

Run: python tests/ui/browser_checks.py (Playwright and Chromium required).
Set TRACE_CHROMIUM_PATH to use an installed compatible headless Chromium.
"""
from copy import deepcopy
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import unittest

from playwright.sync_api import expect, sync_playwright

STATIC = Path(__file__).resolve().parents[2] / "src/trace_clinical/static"
SCOPE = ("Count from accepted, normalized records. Excluded or unresolved source records "
         "are not included. This result does not establish completeness of the original patient histories.")
PRESET = {"diagnosisCode": "44054006", "ingredient": "metformin", "minAgeAtFirstUse": 18,
          "lab": {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "after"}}


def verified_response(payload, count):
    canonical = deepcopy(payload)
    if "lab" in canonical:
        number = Decimal(canonical["lab"]["threshold"])
        threshold = format(number, "f")
        if "." in threshold:
            threshold = threshold.rstrip("0").rstrip(".")
        canonical["lab"]["threshold"] = threshold if number else "0"
        canonical["lab"].setdefault("timing", "any")
    return {"status": "released", "count": count, "receipt": {
        "receiptVersion": "1", "snapshotRef": "0123456789ab4cde8f0123456789abcd",
        "rulesVersion": "trace-v2", "query": canonical, "count": count,
        "scope": SCOPE, "verification": {"status": "passed",
            "method": "accepted-snapshot-query-equivalence-v1"},
    }}


class Fixture:
    def __init__(self):
        self.ready = True
        self.quality_status = "passed"
        self.query_status = 200
        self.query_response = {"status": "released", "count": 12}
        self.requests = []
        self.last_receipt = None
        self.raw_response = False
        self.delay_first = False
        self.health_requests = 0
        self.delay_health = False
        self.health_started = threading.Event()
        self.release_health = threading.Event()
        self.first_started = threading.Event()
        self.release_first = threading.Event()

    def handler(self):
        state = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def respond(self, status, value):
                raw = json.dumps(value).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                try:
                    self.wfile.write(raw)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def do_GET(self):
                if self.path == "/health":
                    state.health_requests += 1
                    if state.delay_health:
                        state.health_started.set()
                        state.release_health.wait(timeout=5)
                    self.respond(200 if state.ready else 503, {"status": "ready" if state.ready else "unavailable"})
                elif self.path == "/quality":
                    self.respond(200, {"scope": SCOPE, "verification": state.quality_status,
                                       "preset": "metformin-hba1c-v1"})
                else:
                    paths = {"/": ("index.html", "text/html"), "/static/app.js": ("app.js", "application/javascript"),
                             "/static/styles.css": ("styles.css", "text/css"),
                             "/static/credits.html": ("credits.html", "text/html"),
                             "/static/geist.woff2": ("geist.woff2", "font/woff2"),
                             "/static/geist-OFL.txt": ("geist-OFL.txt", "text/plain")}
                    name, mime = paths.get(self.path, ("", "text/plain"))
                    if not name or not (STATIC / name).is_file():
                        self.send_error(404)
                        return
                    raw = (STATIC / name).read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", mime)
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)

            def do_POST(self):
                if self.path != "/query/verified":
                    self.send_error(404)
                    return
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                state.requests.append(payload)
                if state.delay_first and len(state.requests) == 1:
                    state.first_started.set()
                    state.release_first.wait(timeout=5)
                    self.respond(200, verified_response(payload, 99))
                    return
                outgoing = state.query_response
                if (state.query_status == 200 and outgoing.get("status") == "released"
                        and isinstance(outgoing.get("count"), int) and outgoing["count"] >= 10
                        and "receipt" not in outgoing and not state.raw_response):
                    outgoing = verified_response(payload, outgoing["count"])
                state.last_receipt = outgoing.get("receipt")
                self.respond(state.query_status, outgoing)

        return Handler


class BrowserChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        executable = os.environ.get("TRACE_CHROMIUM_PATH")
        kwargs = {"executable_path": executable} if executable else {}
        cls.browser = cls.playwright.chromium.launch(headless=True, **kwargs)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.fixture = Fixture()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.fixture.handler())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = f"http://127.0.0.1:{self.server.server_port}"
        self.page = self.browser.new_page(viewport={"width": 1200, "height": 800})
        self.errors = []
        self.external = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("console", lambda message: self.errors.append(message.text)
                     if message.type == "error" and not message.text.startswith("Failed to load resource:") else None)
        self.page.on("request", lambda request: self.external.append(request.url)
                     if not request.url.startswith(self.origin + "/") else None)

    def tearDown(self):
        self.fixture.release_first.set()
        self.fixture.release_health.set()
        self.page.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.assertEqual(self.errors, [])
        self.assertEqual(self.external, [])

    def ready(self, customize=True):
        self.page.goto(self.origin)
        expect(self.page.get_by_role("button", name="Run query")).to_be_enabled()
        expect(self.page.get_by_text(SCOPE, exact=True)).to_be_visible()
        if customize:
            self.open_customization()

    def open_customization(self):
        detail = self.page.locator("#customize-query")
        if not detail.evaluate("el => el.open"):
            detail.locator("summary").click()
        expect(self.page.get_by_label("Diagnosis code")).to_be_visible()

    def run_query(self):
        self.page.get_by_role("button", name="Run query").click()

    def result(self):
        return self.page.locator("#query-result")

    def test_preset_released_custom_reset_and_verify(self):
        self.ready()
        self.assertEqual(self.fixture.requests, [])
        expect(self.page.locator("#verify-status")).to_contain_text("Passed")
        self.run_query()
        expect(self.result()).to_contain_text("12")
        self.assertEqual(self.fixture.requests, [PRESET])
        self.page.get_by_label("Lab threshold").fill("6.25")
        expect(self.result()).not_to_contain_text("12")
        self.fixture.query_response = {"status": "released", "count": 21}
        self.run_query()
        expect(self.result()).to_contain_text("21")
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "6.25")
        expect(self.page.locator("#verify-status")).to_contain_text("Official preset")
        self.page.get_by_role("button", name="Reset to official preset").click()
        expect(self.page.get_by_label("Lab threshold")).to_have_value("5.7")
        expect(self.result()).not_to_contain_text("21")
        self.assertEqual(len(self.fixture.requests), 2)

    def test_disable_ingredient_removes_related_criteria_and_empty_query_invalid(self):
        self.ready()
        self.page.get_by_label("Include medication").uncheck()
        expect(self.page.get_by_label("Minimum age at first medication")).to_be_disabled()
        expect(self.page.get_by_label("Lab timing")).to_be_disabled()
        self.run_query()
        expect(self.result()).to_contain_text("12")
        self.assertEqual(self.fixture.requests[-1], {"diagnosisCode": "44054006", "lab": {
            "code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "any"}})
        self.page.get_by_label("Include diagnosis").uncheck()
        self.page.get_by_label("Include lab").uncheck()
        self.run_query()
        expect(self.page.locator("#form-error")).to_contain_text("at least one")
        self.assertEqual(len(self.fixture.requests), 1)

    def test_invalid_decimal_prevents_request_and_focuses_field(self):
        self.ready()
        for value in ("NaN", "1e-19", "100000000000000000000", " 5.7"):
            self.page.get_by_label("Lab threshold").fill(value)
            self.run_query()
            expect(self.page.get_by_label("Lab threshold")).to_be_focused()
            expect(self.page.get_by_label("Lab threshold")).to_have_attribute("aria-invalid", "true")
            self.assertEqual(self.fixture.requests, [])
        self.page.get_by_label("Lab threshold").fill("5.7000000000000000000")
        self.run_query()
        expect(self.result()).to_contain_text("12")
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "5.7000000000000000000")

    def test_withheld_never_displays_hidden_count_or_reason(self):
        self.ready()
        self.fixture.query_response = {"status": "withheld"}
        self.run_query()
        expect(self.result()).to_contain_text("Withheld")
        first = self.result().inner_text()
        for response in (
            {"status": "withheld", "count": 3, "reason": "PRIVATE_CANARY"},
            {"status": "released", "count": 3},
        ):
            self.page.get_by_label("Lab threshold").fill("5.8")
            self.fixture.query_response = response
            self.run_query()
            expect(self.result()).to_contain_text("Withheld" if response["status"] == "withheld" else "unavailable")
            self.assertNotIn("PRIVATE_CANARY", self.page.locator("body").inner_text())
            if response["status"] == "withheld":
                self.assertEqual(self.result().inner_text(), first)

    def test_stale_response_cannot_overwrite_later_query(self):
        self.ready()
        self.fixture.delay_first = True
        self.run_query()
        expect(self.result()).to_contain_text("Running")
        self.assertTrue(self.fixture.first_started.wait(timeout=3))
        expect(self.page.get_by_role("button", name="Run query")).to_be_disabled()
        self.page.get_by_label("Lab threshold").fill("6.2")
        expect(self.result()).not_to_contain_text("Running")
        self.run_query()
        expect(self.result()).to_contain_text("12")
        self.fixture.release_first.set()
        self.page.wait_for_timeout(350)
        expect(self.result()).not_to_contain_text("99")
        expect(self.receipt_button()).to_be_enabled()
        receipt = self.download_receipt()
        self.assertEqual(receipt["count"], 12)
        self.assertEqual(receipt["query"]["lab"]["threshold"], "6.2")
        self.assertEqual(len(self.fixture.requests), 2)

    def test_missing_dataset_refresh_and_api_errors(self):
        self.fixture.ready = False
        self.page.goto(self.origin)
        expect(self.page.locator("#readiness")).to_contain_text("Dataset not ready")
        expect(self.page.get_by_role("button", name="Run query")).to_be_disabled()
        self.fixture.ready = True
        self.fixture.quality_status = "failed"
        self.page.get_by_role("button", name="Refresh dataset status").click()
        expect(self.page.get_by_role("button", name="Run query")).to_be_enabled()
        expect(self.page.locator("#verify-status")).to_contain_text("Failed")
        for status in (422, 503, 500):
            self.fixture.query_status = status
            self.fixture.query_response = {"status": "invalid", "detail": "PRIVATE_CANARY"}
            self.run_query()
            expect(self.result()).to_contain_text("invalid" if status == 422 else "unavailable")
            self.assertNotIn("PRIVATE_CANARY", self.page.locator("body").inner_text())

    def receipt_button(self):
        return self.page.get_by_role("button", name="Download research receipt")

    def download_receipt(self):
        self.receipt_button().focus()
        with self.page.expect_download() as pending:
            self.page.keyboard.press("Enter")
        download = pending.value
        self.assertEqual(download.suggested_filename, "trace-research-receipt.json")
        return json.loads(Path(download.path()).read_text("utf-8"))

    def test_receipt_download_is_exact_captured_response_and_edit_invalidates(self):
        self.ready()
        expect(self.receipt_button()).to_be_disabled()
        self.page.get_by_label("Lab threshold").fill("+5.7000e0")
        self.run_query()
        expect(self.receipt_button()).to_be_enabled()
        expect(self.page.locator("#query-verification")).to_contain_text("Verified")
        expected = deepcopy(self.fixture.last_receipt)
        self.assertEqual(expected["query"]["lab"]["threshold"], "5.7")
        self.assertEqual(self.download_receipt(), expected)
        expect(self.receipt_button()).to_be_focused()
        self.fixture.query_status = 503
        self.run_query()
        expect(self.result()).to_contain_text("unavailable")
        expect(self.receipt_button()).to_be_disabled()
        expect(self.page.locator("#query-verification")).not_to_contain_text("Verified")
        self.fixture.query_status = 200
        self.run_query()
        expect(self.receipt_button()).to_be_enabled()
        self.page.get_by_label("Lab threshold").fill("7")
        expect(self.receipt_button()).to_be_disabled()
        expect(self.page.locator("#query-verification")).not_to_contain_text("Verified")
        self.page.get_by_role("button", name="Reset to official preset").click()
        expect(self.receipt_button()).to_be_disabled()
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)

    def test_malformed_or_mismatched_receipt_is_fail_closed(self):
        self.ready()
        valid = verified_response(PRESET, 12)
        examples = []
        for key, value in (("count", 13), ("scope", "wrong"), ("snapshotRef", "not-a-uuid"),
                           ("rulesVersion", "trace-v1"),
                           ("verification", {"status":"passed","method":"wrong"}),
                           ("query", {"diagnosisCode":"99999"})):
            invalid = deepcopy(valid)
            invalid["receipt"][key] = value
            examples.append(invalid)
        invalid = deepcopy(valid)
        invalid["receipt"]["privatePatient"] = "PRIVATE_CANARY"
        examples.append(invalid)
        examples.append({"status": "released", "count": 12})
        self.fixture.raw_response = True
        for response in examples:
            self.fixture.query_response = response
            self.run_query()
            expect(self.result()).to_contain_text("unavailable")
            expect(self.receipt_button()).to_be_disabled()
            expect(self.page.locator("#query-verification")).not_to_contain_text("Verified")
            self.assertNotIn("PRIVATE_CANARY", self.page.locator("body").inner_text())

    def test_offline_and_withheld_clear_receipt(self):
        self.ready()
        self.run_query()
        expect(self.receipt_button()).to_be_enabled()
        self.page.context.set_offline(True)
        expect(self.receipt_button()).to_be_disabled()
        expect(self.result()).not_to_contain_text("12")
        expect(self.page.get_by_role("button",name="Run query")).to_be_disabled()
        self.page.context.set_offline(False)
        self.page.get_by_role("button",name="Refresh dataset status").click()
        expect(self.page.get_by_role("button",name="Run query")).to_be_enabled()
        self.fixture.query_response={"status":"withheld"}
        self.run_query()
        expect(self.result()).to_contain_text("Withheld")
        expect(self.receipt_button()).to_be_disabled()

    def test_refresh_keyboard_preserves_focus_and_ignores_repeat_activation(self):
        self.ready()
        expect(self.page.locator("#verify-status")).to_contain_text("Passed")
        refresh = self.page.get_by_role("button", name="Refresh dataset status")
        self.fixture.delay_health = True
        refresh.focus()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#readiness")).to_contain_text("Checking")
        self.assertTrue(self.fixture.health_started.wait(timeout=3))
        expect(refresh).to_be_disabled()
        expect(refresh).to_be_focused()
        self.page.keyboard.press("Enter")
        self.fixture.release_health.set()
        expect(refresh).to_be_enabled()
        expect(refresh).to_be_focused()
        self.assertEqual(self.fixture.health_requests, 2)

    def test_narrow_keyboard_and_named_controls(self):
        self.page.set_viewport_size({"width": 320, "height": 568})
        self.ready()
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        for selector in ("button", "input:not([type=checkbox])", "select"):
            for control in self.page.locator(selector).all():
                if control.is_visible():
                    self.assertGreaterEqual(control.bounding_box()["height"], 44)
        self.page.get_by_role("button", name="Run query").focus()
        self.page.keyboard.press("Enter")
        expect(self.result()).to_contain_text("12")
        expect(self.page.get_by_role("button", name="Run query")).to_be_focused()
        self.page.keyboard.press("Shift+Tab")
        self.assertTrue(self.page.evaluate("document.activeElement.matches(':focus-visible')"))
        self.assertEqual(self.fixture.requests, [PRESET])
        for name in ("Diagnosis code", "Medication ingredient", "Minimum age at first medication",
                     "Lab code", "Lab comparison", "Lab threshold", "Lab unit", "Lab timing"):
            expect(self.page.get_by_label(name)).to_have_count(1)
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)


    def test_dashboard_navigation_and_reflow(self):
        self.ready(customize=False)
        self.assertFalse(self.page.locator("#customize-query").evaluate("el => el.open"))
        self.open_customization()
        for width, height in ((320, 720), (390, 844), (768, 1024), (1024, 768),
                              (1280, 800), (1440, 900), (1920, 1080)):
            self.page.set_viewport_size({"width": width, "height": height})
            self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                            f"horizontal overflow at {width}")
            for selector in ("button", "input:not([type=checkbox])", "select", ".check", "nav a", "summary"):
                self.assertTrue(self.page.locator(selector).evaluate_all(
                    "els => els.filter(e => e.getClientRects().length).every(e => e.getBoundingClientRect().height >= 44)"
                ), (width, selector))
            self.assertTrue(self.page.locator("input, select, button").evaluate_all(
                "els => els.every(e => { const r=e.getBoundingClientRect(); "
                "return r.left >= 0 && r.right <= innerWidth + 1; })"
            ), width)
        self.page.set_viewport_size({"width": 1280, "height": 800})
        self.page.locator("#customize-query > summary").click()
        self.page.evaluate("window.scrollTo(0, 0)")
        self.assertLessEqual(self.page.locator("#run-query").bounding_box()["y"] +
                             self.page.locator("#run-query").bounding_box()["height"], 800)
        for name, target in (("Data quality", "quality"), ("Research", "research")):
            link = self.page.get_by_role("link", name=name, exact=True)
            link.focus()
            self.page.keyboard.press("Enter")
            expect(link).to_have_attribute("aria-current", "location")
            self.assertTrue(self.page.url.endswith("#" + target))
            self.assertEqual(self.page.locator("nav a[aria-current=location]").count(), 1)
        self.page.locator("#demo > summary").click()
        expect(self.page.locator("#demo code")).to_have_text("uv run --locked python -m trace_clinical.demo")
        expect(self.page.locator("#demo")).to_contain_text("Not run or reported by this browser")
        self.assertNotIn("Passed", self.page.locator("#demo").inner_text())

    def test_dashboard_local_typeface_and_expanded_result_link(self):
        self.page.set_viewport_size({"width": 1440, "height": 900})
        self.ready()
        self.assertTrue(self.page.evaluate("""async () => {
            await document.fonts.ready;
            return Array.from(document.fonts).some(font =>
                font.family.includes('Geist') && font.status === 'loaded');
        }"""))
        self.assertTrue(self.page.evaluate("""() =>
            performance.getEntriesByName(location.origin + '/static/geist.woff2').length > 0
        """))
        label = self.page.get_by_role("link",name="Data quality",exact=True).locator("span")
        self.assertTrue(label.evaluate("""el =>
            el.getBoundingClientRect().height <= parseFloat(getComputedStyle(el).lineHeight) + 1
        """))
        self.run_query()
        expect(self.result()).to_have_text("Released: 12 distinct patients.")
        expect(self.page.locator("#view-result")).to_be_visible()
        self.page.locator("#view-result").focus()
        self.page.keyboard.press("Enter")
        self.assertTrue(self.page.url.endswith("#result-panel"))

    def test_dashboard_proof_state_never_invents_count_or_source_status(self):
        self.fixture.quality_status = "failed"
        self.ready()
        expect(self.page.locator("#verify-status")).to_have_attribute("data-state", "failed")
        self.assertEqual(self.page.locator(".result-count").count(), 0)
        expect(self.result()).to_have_attribute("data-state", "idle")
        self.run_query()
        expect(self.result()).to_have_text("Released: 12 distinct patients.")
        expect(self.page.locator(".result-count")).to_have_text("12")
        expect(self.result()).to_have_attribute("data-state", "released")
        expect(self.page.locator("#query-verification")).to_contain_text("accepted snapshot")
        expect(self.page.locator("#query-verification")).to_contain_text("SQL + independent Python")
        expect(self.page.locator("#verify-status")).to_have_text("Official preset raw-source verification: Failed.")
        self.download_receipt()
        expect(self.page.locator("#receipt-status")).to_have_text("Receipt download requested.")
        self.page.get_by_label("Lab threshold").fill("6.5")
        self.assertEqual(self.page.locator(".result-count").count(), 0)
        expect(self.page.locator("#receipt-status")).to_be_empty()
        expect(self.page.locator("#query-verification")).to_be_empty()
        self.fixture.query_response = {"status": "withheld", "count": 3, "reason": "PRIVATE_CANARY"}
        self.run_query()
        expect(self.result()).to_have_text("Withheld. No count is available.")
        expect(self.result()).to_have_attribute("data-state", "withheld")
        self.assertEqual(self.page.locator(".result-count").count(), 0)
        expect(self.receipt_button()).to_be_disabled()
        self.assertNotIn("PRIVATE_CANARY", self.page.content())
        expect(self.page.locator("#scope")).to_have_text(SCOPE)

    def test_dashboard_reduced_motion_enlarged_text_and_no_script(self):
        self.ready()
        self.page.emulate_media(reduced_motion="reduce")
        self.assertTrue(self.page.locator("button, nav a").evaluate_all(
            "els => els.every(e => getComputedStyle(e).transitionDuration.split(',').every(d => parseFloat(d) === 0))"
        ))
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.evaluate("""() => {
            document.documentElement.style.fontSize = '200%';
            document.body.style.lineHeight = '1.5';
            document.body.style.letterSpacing = '.12em';
            document.body.style.wordSpacing = '.16em';
        }""")
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.assertTrue(self.page.locator("input, select, button").evaluate_all(
            "els => els.every(e => { const r=e.getBoundingClientRect(); "
            "return r.left >= 0 && r.right <= innerWidth + 1; })"
        ))
        self.page.set_viewport_size({"width": 320, "height": 720})
        self.page.locator("#customize-query > summary").click()
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.run_query()
        expect(self.result()).to_contain_text("12")
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.assertTrue(self.page.locator(".result-panel").evaluate(
            """el => { const p=el.getBoundingClientRect(); return [...el.querySelectorAll('p,button,svg')].every(e=>{
                const r=e.getBoundingClientRect(); return r.left>=p.left-1 && r.right<=p.right+1;
            }) }"""
        ))
        no_script = self.browser.new_page(java_script_enabled=False, viewport={"width": 390, "height": 844})
        try:
            no_script.goto(self.origin)
            expect(no_script.locator("#js-notice")).to_be_visible()
            expect(no_script.locator("#readiness")).to_have_text("Dataset status not checked.")
            no_script.locator("#customize-query > summary").click()
            for name in ("Run query", "Reset to official preset", "Refresh dataset status", "Download research receipt"):
                expect(no_script.get_by_role("button", name=name)).to_be_disabled()
            self.assertEqual(no_script.locator(".result-count").count(), 0)
            self.assertEqual(len(self.fixture.requests), 1)
        finally:
            no_script.close()

    def test_question_first_customize_and_collapsed_validation(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.ready(customize=False)
        detail = self.page.locator("#customize-query")
        expect(self.page.locator("#question-kind")).to_have_text("Official research question")
        expect(self.page.locator("#cohort-summary")).to_contain_text("strictly later calendar day")
        expect(self.page.get_by_label("Diagnosis code")).not_to_be_visible()
        self.assertEqual(self.fixture.requests, [])
        self.assertLess(self.page.locator("#run-query").bounding_box()["y"], 844)
        self.run_query()
        expect(self.result()).to_have_text("Released: 12 distinct patients.")
        expect(self.page.locator("#view-result")).to_be_visible()
        self.page.locator("#view-result").focus()
        self.page.keyboard.press("Enter")
        self.assertTrue(self.page.url.endswith("#result-panel"))
        receipt = self.download_receipt()
        self.assertEqual(receipt, self.fixture.last_receipt)
        self.open_customization()
        expect(self.receipt_button()).to_be_enabled()
        self.assertEqual(self.fixture.requests, [PRESET])
        expect(self.page.locator("#query-verification")).to_contain_text("Verified")
        self.page.get_by_label("Lab threshold").fill("6.25")
        expect(self.page.locator("#question-kind")).to_have_text("Custom research question")
        expect(self.page.locator("#cohort-summary")).to_contain_text("6.25")
        expect(self.receipt_button()).to_be_disabled()
        expect(self.page.locator("#view-result")).not_to_be_visible()
        detail.locator("summary").click()
        self.assertFalse(detail.evaluate("el => el.open"))
        self.run_query()
        expect(self.result()).to_have_text("Released: 12 distinct patients.")
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "6.25")
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("NaN")
        detail.locator("summary").click()
        self.assertFalse(detail.evaluate("el => el.open"))
        count = len(self.fixture.requests)
        self.run_query()
        self.assertTrue(detail.evaluate("el => el.open"))
        expect(self.page.get_by_label("Lab threshold")).to_be_focused()
        expect(self.page.locator("#form-error")).not_to_be_empty()
        self.assertEqual(len(self.fixture.requests), count)
        self.page.get_by_role("button", name="Reset to official preset").click()
        expect(self.page.locator("#question-kind")).to_have_text("Official research question")
        expect(self.page.get_by_label("Lab threshold")).to_have_value("5.7")
        expect(self.receipt_button()).to_be_disabled()

    def test_question_summary_uses_markup_defaults_not_restored_live_values(self):
        def restore_before_startup(route):
            response = route.fetch()
            route.fulfill(response=response, body=
                'document.getElementById("lab-threshold").value = "6.25";\n' + response.text())
        self.page.route("**/static/app.js", restore_before_startup)
        self.ready(customize=False)
        expect(self.page.locator("#question-kind")).to_have_text("Custom research question")
        expect(self.page.locator("#cohort-summary")).to_contain_text("6.25")
        self.run_query()
        expect(self.result()).to_have_text("Released: 12 distinct patients.")
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "6.25")

    def test_dot_tiles_released_value_geometry_and_text_fallback(self):
        self.ready(customize=False)
        # Published Dot Tiles glyph geometry for two hand-picked exact results.
        expected_glyphs = {
            "0": [".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
            "1": ["..X..", ".XX..", "X.X..", "..X..", "..X..", "..X..", "XXXXX"],
            "6": ["..XX.", ".X...", "X....", "X.XX.", "XX..X", "X...X", ".XXX."],
        }
        self.assertEqual(self.page.locator(".dot-count-svg").count(), 0)
        for count in (10, 66):
            self.fixture.query_response = {"status": "released", "count": count}
            self.run_query()
            expect(self.result()).to_have_text(f"Released: {count} distinct patients.")
            svg = self.page.locator(".dot-count-svg")
            expect(svg).to_be_visible()
            expect(svg).to_have_attribute("aria-hidden", "true")
            expect(svg).to_have_attribute("viewBox", "0 0 11 7")
            expected = {(index * 6 + col + .5, row + .5)
                        for index, digit in enumerate(str(count))
                        for row, pixels in enumerate(expected_glyphs[digit])
                        for col, pixel in enumerate(pixels) if pixel == "X"}
            actual = {tuple(point) for point in svg.locator("circle").evaluate_all(
                "els => els.map(e => [Number(e.getAttribute('cx')), Number(e.getAttribute('cy'))])")}
            self.assertEqual(actual, expected)
            self.assertTrue(svg.locator("circle").evaluate_all(
                "els => els.every(e => Math.abs(Number(e.getAttribute('r')) - 3.08 / 7.35) < .000001)"
            ))
            expect(self.page.locator(".result-count")).to_have_text(str(count))
            self.assertIn(str(count), self.result().aria_snapshot())
        self.page.emulate_media(forced_colors="active")
        expect(self.page.locator(".dot-count-svg")).not_to_be_visible()
        self.assertGreater(self.page.locator(".result-count").bounding_box()["width"], 1)
        self.page.emulate_media(forced_colors="none")
        self.fixture.query_response = {"status": "released", "count": 198}
        self.run_query()
        expect(self.result()).to_have_text("Released: 198 distinct patients.")
        expect(self.page.locator(".dot-count-svg")).to_be_visible()
        self.fixture.query_response = {"status": "released", "count": 9007199254740991}
        self.run_query()
        expect(self.result()).to_have_text("Released: 9007199254740991 distinct patients.")
        self.assertEqual(self.page.locator(".dot-count-svg").count(), 0)
        self.assertGreater(self.page.locator(".result-count").bounding_box()["width"], 1)
        self.fixture.query_response = {"status": "released", "count": 66}
        self.run_query()
        expect(self.page.locator(".dot-count-svg")).to_be_visible()
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("6.25")
        self.assertEqual(self.page.locator(".dot-count-svg").count(), 0)
        self.assertEqual(self.page.locator(".result-count").count(), 0)
        expect(self.receipt_button()).to_be_disabled()
        self.fixture.query_response = {"status": "withheld", "count": 3, "reason": "PRIVATE_CANARY"}
        self.run_query()
        expect(self.result()).to_have_text("Withheld. No count is available.")
        self.assertEqual(self.page.locator(".dot-count-svg").count(), 0)
        self.assertNotIn("PRIVATE_CANARY", self.page.content())

    def test_local_design_credits_preserve_full_attribution(self):
        self.ready(customize=False)
        self.page.locator("#quality .evidence-detail > summary").first.click()
        credit = self.page.get_by_role("link", name="Design credits and licenses")
        expect(credit).to_be_visible()
        expect(credit).to_have_attribute("href", "/static/credits.html")
        with self.page.expect_popup() as popup:
            credit.click()
        page = popup.value
        try:
            expect(page.get_by_role("heading", name="Design component credits")).to_be_visible()
            expect(page.get_by_text("Copyright (c) 2026 Ingot UI", exact=False).first).to_be_visible()
            expect(page.get_by_text("Copyright (c) Louis Studios", exact=False)).to_be_visible()
            self.assertEqual(page.locator("pre").count(), 2)
            for notice in page.locator("pre").all():
                expect(notice).to_contain_text("Permission is hereby granted")
                expect(notice).to_contain_text('THE SOFTWARE IS PROVIDED "AS IS"')
            self.assertTrue(page.url.startswith(self.origin + "/"))
        finally:
            page.close()

if __name__ == "__main__":
    unittest.main(verbosity=2)
