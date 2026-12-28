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
                             "/static/public-sans.ttf": ("public-sans.ttf", "font/ttf"),
                             "/static/trace-mark.svg": ("trace-mark.svg", "image/svg+xml"),
                             "/static/public-sans-OFL.txt": ("public-sans-OFL.txt", "text/plain"),
                             "/static/tabler-MIT.txt": ("tabler-MIT.txt", "text/plain")}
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

    def ready(self, customize=False):
        self.page.goto(self.origin)
        expect(self.page.locator("#run-query")).to_be_enabled()
        expect(self.page.locator("#result-panel")).not_to_be_visible()
        if customize:
            self.open_customization()

    def open_research(self):
        self.page.get_by_role("link", name="Research", exact=True).click()
        expect(self.page.locator("#research")).to_be_visible()

    def open_customization(self):
        if not self.page.locator("#research").is_visible():
            self.open_research()
        self.page.get_by_role("link", name="Edit criteria").click()
        expect(self.page.locator("#builder")).to_be_visible()
        expect(self.page.locator("#builder-heading")).to_be_focused()

    def open_library(self):
        self.page.get_by_role("link", name="Library", exact=True).click()
        expect(self.page.locator("#library")).to_be_visible()

    def open_data(self):
        self.page.get_by_role("link", name="Data", exact=True).click()
        expect(self.page.locator("#data")).to_be_visible()

    def open_verification(self):
        self.page.get_by_role("link", name="Docs", exact=True).click()
        expect(self.page.locator("#verification")).to_be_visible()

    def run_query(self):
        self.page.get_by_role("button", name="Run query", exact=True).click()

    def result(self):
        return self.page.locator("#query-result")

    def released(self, count=12):
        expect(self.result()).to_have_text(f"{count} distinct patients.")
        expect(self.result()).to_be_visible()
        expect(self.page.locator("#scope")).to_have_text(SCOPE)
        expect(self.page.locator("#scope")).to_be_visible()
        expect(self.receipt_button()).to_be_enabled()
        expect(self.page.locator("#query-verification")).to_contain_text("exactly the same patients")

    def absent(self):
        expect(self.page.locator("#result-panel")).not_to_be_visible()
        expect(self.receipt_button()).to_be_disabled()
        expect(self.page.locator("#query-verification")).to_be_empty()
        self.assertEqual(self.page.locator(".result-count").count(), 0)

    def withheld(self):
        expect(self.result()).to_have_text("Withheld. No count is available.")
        expect(self.page.locator("#scope")).to_have_text(SCOPE)
        expect(self.page.locator("#scope")).to_be_visible()
        expect(self.receipt_button()).to_be_disabled()
        expect(self.page.locator("#query-verification")).to_be_empty()
        expect(self.page.locator("#view-receipt")).not_to_be_visible()
        expect(self.page.locator("#receipt-json")).to_be_empty()
        expect(self.page.locator("#withheld-policy")).to_have_text("TRACE only releases supported, independently verified counts of 10 or more. Other results receive the same withheld response.")
        self.assertEqual(self.page.locator(".result-count").count(), 0)
        self.assertNotIn("PRIVATE_CANARY", self.page.content())

    def receipt_button(self):
        return self.page.locator("#download-receipt")

    def download_receipt(self):
        self.receipt_button().focus()
        with self.page.expect_download() as pending:
            self.page.keyboard.press("Enter")
        download = pending.value
        self.assertEqual(download.suggested_filename, "trace-research-receipt.json")
        expect(self.receipt_button()).to_be_focused()
        return json.loads(Path(download.path()).read_text("utf-8"))

    def test_preset_released_custom_reset_and_verify(self):
        self.ready()
        self.assertEqual(self.fixture.requests, [])
        self.open_verification()
        expect(self.page.locator("#verify-status")).to_have_text("Raw-source check: Passed.")
        expect(self.page.locator("#verification")).to_contain_text("exact patient membership in the accepted snapshot")
        expect(self.page.locator("#verification")).to_contain_text("Selected criteria combine with AND")
        self.open_research()
        self.run_query()
        self.released()
        self.assertEqual(self.fixture.requests, [PRESET])
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("6.25")
        self.absent()
        self.fixture.query_response = {"status": "released", "count": 21}
        self.run_query()
        self.released(21)
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "6.25")
        self.open_customization()
        self.page.get_by_role("button", name="Reset to official preset").click()
        expect(self.page.get_by_label("Lab threshold")).to_have_value("5.7")
        self.absent()
        self.assertEqual(len(self.fixture.requests), 2)

    def test_disable_ingredient_removes_related_criteria_and_empty_query_invalid(self):
        self.ready(customize=True)
        self.page.locator("#include-medication").uncheck()
        expect(self.page.locator("#min-age")).to_be_disabled()
        expect(self.page.locator("#lab-timing")).to_be_disabled()
        expect(self.page.locator("#lab-timing")).to_have_value("any")
        self.run_query()
        self.released()
        self.assertEqual(self.fixture.requests[-1], {"diagnosisCode": "44054006", "lab": {
            "code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "any"}})
        self.open_customization()
        self.page.locator("#include-diagnosis").uncheck()
        self.page.locator("#include-lab").uncheck()
        self.run_query()
        expect(self.page.locator("#form-error")).to_contain_text("at least one")
        expect(self.page.locator("#include-diagnosis")).to_be_focused()
        self.assertEqual(len(self.fixture.requests), 1)

    def test_invalid_decimal_prevents_request_and_focuses_field(self):
        self.ready(customize=True)
        for value in ("NaN", "1e-19", "100000000000000000000", " 5.7"):
            self.page.get_by_label("Lab threshold").fill(value)
            self.run_query()
            expect(self.page.get_by_label("Lab threshold")).to_be_focused()
            expect(self.page.get_by_label("Lab threshold")).to_have_attribute("aria-invalid", "true")
            self.assertEqual(self.fixture.requests, [])
        self.page.get_by_label("Lab threshold").fill("5.7000000000000000000")
        self.run_query()
        self.released()
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "5.7000000000000000000")

    def test_withheld_never_displays_hidden_count_or_reason(self):
        self.ready()
        for response in ({"status": "withheld"}, {"status": "withheld", "count": 3, "reason": "PRIVATE_CANARY"}):
            self.fixture.query_response = response
            self.run_query()
            self.withheld()
        self.fixture.query_response = {"status": "released", "count": 3}
        self.run_query()
        expect(self.result()).to_contain_text("unavailable")
        expect(self.receipt_button()).to_be_disabled()
        self.assertEqual(self.page.locator(".result-count").count(), 0)

    def test_pending_query_shows_real_stage_and_elapsed_in_result_region(self):
        self.ready()
        self.fixture.delay_first = True
        self.run_query()
        expect(self.page.locator(".thinking-loader")).to_be_visible()
        expect(self.page.locator(".tl-shine")).to_have_text("Running SQL and independent Python checks…")
        expect(self.page.locator(".request-elapsed")).to_have_attribute("aria-hidden","true")
        self.assertTrue(self.fixture.first_started.wait(timeout=3))
        initial = self.page.locator("#result-panel").bounding_box()
        self.assertGreaterEqual(initial['height'],350)
        first = self.page.locator(".request-elapsed").text_content()
        self.page.wait_for_timeout(350)
        self.assertNotEqual(self.page.locator(".request-elapsed").text_content(),first)
        expect(self.page.locator("#query-announcement")).to_have_text("Running SQL and independent Python checks…")
        self.assertEqual(self.page.locator(".result-count, .digit-reels").count(),0)
        expect(self.receipt_button()).to_be_disabled()
        self.fixture.release_first.set()
        self.released(99)
        expect(self.page.locator(".request-elapsed")).to_have_count(0)
        final = self.page.locator("#result-panel").bounding_box()
        self.assertAlmostEqual(initial['x'],final['x'],delta=1)
        self.assertAlmostEqual(initial['y'],final['y'],delta=1)
        self.assertAlmostEqual(initial['height'],final['height'],delta=12)

    def test_stale_response_cannot_overwrite_later_query(self):
        self.ready()
        self.fixture.delay_first = True
        self.run_query()
        expect(self.result()).to_contain_text("Running")
        expect(self.page.locator(".tl-spin rect")).to_have_count(8)
        self.assertEqual(self.page.locator(".tl-spin").evaluate("el => getComputedStyle(el).animationDuration"), "0.8s")
        self.assertEqual(self.page.locator(".tl-shine").evaluate("el => getComputedStyle(el).animationName"), "tl-shine, tl-in")
        self.assertTrue(self.fixture.first_started.wait(timeout=3))
        expect(self.page.locator("#run-query")).to_be_disabled()
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("6.2")
        self.absent()
        self.run_query()
        self.released()
        self.fixture.release_first.set()
        self.page.wait_for_timeout(350)
        self.released()
        receipt = self.download_receipt()
        self.assertEqual(receipt["count"], 12)
        self.assertEqual(receipt["query"]["lab"]["threshold"], "6.2")
        self.assertEqual(len(self.fixture.requests), 2)

    def test_missing_dataset_refresh_and_api_errors(self):
        self.fixture.ready = False
        self.page.goto(self.origin)
        expect(self.page.locator("#readiness")).to_contain_text("Dataset not ready")
        expect(self.page.locator("#run-query")).to_be_disabled()
        self.fixture.ready = True
        self.fixture.quality_status = "failed"
        self.page.get_by_role("button", name="Retry").click()
        expect(self.page.locator("#run-query")).to_be_enabled()
        expect(self.page.locator("#connection-notice")).not_to_be_visible()
        self.open_verification()
        expect(self.page.locator("#verify-status")).to_contain_text("Failed")
        self.open_research()
        for status in (422, 503, 500):
            self.fixture.query_status = status
            self.fixture.query_response = {"status": "invalid", "detail": "PRIVATE_CANARY"}
            self.run_query()
            expect(self.result()).to_contain_text("invalid" if status == 422 else "unavailable")
            expect(self.receipt_button()).to_be_disabled()
            self.assertNotIn("PRIVATE_CANARY", self.page.locator("body").inner_text())

    def test_receipt_download_is_exact_captured_response_and_edit_invalidates(self):
        self.ready(customize=True)
        expect(self.receipt_button()).to_be_disabled()
        self.page.get_by_label("Lab threshold").fill("+5.7000e0")
        self.run_query()
        self.released()
        expected = deepcopy(self.fixture.last_receipt)
        self.assertEqual(expected["query"]["lab"]["threshold"], "5.7")
        self.assertEqual(self.download_receipt(), expected)
        expect(self.page.locator("#action-toast")).to_have_text("Receipt download requested.")
        self.fixture.query_status = 503
        self.run_query()
        expect(self.result()).to_contain_text("unavailable")
        expect(self.receipt_button()).to_be_disabled()
        expect(self.page.locator("#query-verification")).to_be_empty()
        self.fixture.query_status = 200
        self.run_query()
        self.released()
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("7")
        self.absent()
        self.page.get_by_role("button", name="Reset to official preset").click()
        self.absent()
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)

    def test_receipt_view_is_exact_accessible_and_invalidated(self):
        self.ready()
        view = self.page.get_by_role("button", name="View research receipt")
        dialog = self.page.get_by_role("dialog", name="Research receipt")
        pre = self.page.locator("#receipt-json")
        expect(view).not_to_be_visible()
        expect(pre).to_be_empty()
        self.run_query()
        self.released()
        view.focus()
        self.page.keyboard.press("Enter")
        expect(dialog).to_be_visible()
        expect(self.page.get_by_role("button",name="Close receipt")).to_be_focused()
        receipt = pre.text_content()
        self.assertEqual(json.loads(receipt),self.fixture.last_receipt)
        rail_before = self.page.locator(".workspace-shell").get_attribute("data-sidebar-collapsed")
        self.page.keyboard.press("Control+Shift+S")
        expect(dialog).to_be_visible()
        self.assertEqual(self.page.locator(".workspace-shell").get_attribute("data-sidebar-collapsed"),rail_before)
        self.page.context.grant_permissions(["clipboard-read","clipboard-write"],origin=self.origin)
        self.page.get_by_role("button",name="Copy JSON").click()
        expect(self.page.locator("#receipt-feedback")).to_have_text("Receipt copied.")
        self.assertEqual(self.page.evaluate("navigator.clipboard.readText()"),receipt)
        self.page.keyboard.press("Escape")
        expect(dialog).not_to_be_visible()
        expect(pre).to_be_empty()
        expect(view).to_be_focused()
        with self.page.expect_download() as pending:
            self.receipt_button().click()
        self.assertEqual(Path(pending.value.path()).read_text("utf-8"),receipt)
        self.page.set_viewport_size({"width":390,"height":844})
        view.click()
        expect(dialog).to_be_visible()
        self.assertTrue(self.page.evaluate("""() => {
          const d=document.querySelector('#receipt-dialog'), p=document.querySelector('#receipt-json');
          return d.getBoundingClientRect().width <= innerWidth && p.scrollWidth <= p.clientWidth;
        }"""))
        self.page.get_by_role("button",name="Close receipt").click()
        expect(view).to_be_focused()
        self.open_verification()
        self.open_research()
        view.click()
        self.page.go_back()
        expect(self.page.locator("#verification")).to_be_visible()
        expect(dialog).not_to_be_visible()
        expect(pre).to_be_empty()
        self.open_research()
        view.click()
        self.page.locator("#lab-threshold").evaluate("el=>{el.value='6.25';el.dispatchEvent(new Event('input',{bubbles:true}));}")
        expect(dialog).not_to_be_visible()
        expect(pre).to_be_empty()
        expect(view).not_to_be_visible()
        self.fixture.query_response = {"status":"withheld","count":3,"reason":"PRIVATE_CANARY"}
        self.run_query()
        self.withheld()
        expect(view).not_to_be_visible()
        expect(pre).to_be_empty()
        expect(self.page.locator("#withheld-policy")).to_have_text("TRACE only releases supported, independently verified counts of 10 or more. Other results receive the same withheld response.")
        self.assertNotIn("PRIVATE_CANARY",self.page.content())

    def test_active_navigation_picker_glides_and_respects_reduced_motion(self):
        self.page.set_viewport_size({"width":1440,"height":900})
        self.ready()
        motion = self.page.evaluate("""async () => {
          const nav=document.querySelector('#navigation');
          const pos=()=>new DOMMatrixReadOnly(getComputedStyle(nav,'::before').transform).m42;
          const values=[pos()];
          nav.querySelector('a[href="#verification"]').click();
          for(let i=0;i<14;i++){await new Promise(r=>requestAnimationFrame(r));values.push(pos());}
          return {values,duration:getComputedStyle(nav,'::before').transitionDuration};
        }""")
        self.assertEqual(motion['duration'],'0.2s')
        self.assertTrue(any(0.5 < y < 131.5 for y in motion['values']),motion['values'])
        expect(self.page.get_by_role("link",name="Docs",exact=True)).to_have_attribute("aria-current","page")
        self.page.wait_for_timeout(240)
        self.assertAlmostEqual(self.page.locator('#navigation').evaluate("el=>new DOMMatrixReadOnly(getComputedStyle(el,'::before').transform).m42"),132,delta=.5)
        self.page.set_viewport_size({"width":390,"height":844})
        self.page.emulate_media(reduced_motion="reduce")
        self.open_research()
        expect(self.page.get_by_role("link",name="Research",exact=True)).to_have_attribute("aria-current","page")
        self.assertEqual(self.page.locator('#navigation').evaluate("el=>getComputedStyle(el,'::before').transitionDuration"),'0s')
        self.open_verification()
        position=self.page.locator('#navigation').evaluate("el=>{const r=el.getBoundingClientRect();return [new DOMMatrixReadOnly(getComputedStyle(el,'::before').transform).m41,r.width*3/4]}")
        self.assertAlmostEqual(*position,delta=.5)
        self.page.emulate_media(forced_colors="active")
        self.assertEqual(self.page.locator('#navigation').evaluate("el=>getComputedStyle(el,'::before').display"),'none')

    def test_malformed_or_mismatched_receipt_is_fail_closed(self):
        self.ready()
        valid = verified_response(PRESET, 12)
        examples = []
        for key, value in (("count", 13), ("scope", "wrong"), ("snapshotRef", "not-a-uuid"),
                           ("rulesVersion", "trace-v1"), ("verification", {"status":"passed","method":"wrong"}),
                           ("query", {"diagnosisCode":"99999"})):
            invalid = deepcopy(valid)
            invalid["receipt"][key] = value
            examples.append(invalid)
        invalid = deepcopy(valid)
        invalid["receipt"]["privatePatient"] = "PRIVATE_CANARY"
        examples.extend([invalid, {"status": "released", "count": 12}])
        self.fixture.raw_response = True
        for response in examples:
            self.fixture.query_response = response
            self.run_query()
            expect(self.result()).to_contain_text("unavailable")
            expect(self.receipt_button()).to_be_disabled()
            expect(self.page.locator("#query-verification")).to_be_empty()
            self.assertNotIn("PRIVATE_CANARY", self.page.content())

    def test_offline_and_withheld_clear_receipt(self):
        self.ready()
        self.run_query()
        self.released()
        self.page.context.set_offline(True)
        self.absent()
        expect(self.page.locator("#run-query")).to_be_disabled()
        self.page.context.set_offline(False)
        self.page.get_by_role("button", name="Retry").click()
        expect(self.page.locator("#run-query")).to_be_enabled()
        self.fixture.query_response = {"status": "withheld"}
        self.run_query()
        self.withheld()

    def test_refresh_keyboard_preserves_focus_and_ignores_repeat_activation(self):
        self.ready()
        self.open_verification()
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
        self.page.locator("#skip-link").focus()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#cohort-summary")).to_be_focused()
        self.page.keyboard.press("Tab")
        expect(self.page.locator("#run-query")).to_be_focused()
        self.page.keyboard.press("Enter")
        self.released()
        expect(self.page.locator("#run-query")).to_be_focused()
        self.page.get_by_role("link",name="Edit criteria").focus()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#builder-heading")).to_be_focused()
        for name in ("SNOMED diagnosis code", "Medication ingredient", "Minimum age",
                     "LOINC lab code", "Lab comparison", "Lab threshold", "Lab unit", "Lab timing"):
            expect(self.page.get_by_label(name)).to_have_count(1)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        for selector in ("button", "input:not([type=checkbox])", "select", ".check", "nav a"):
            self.assertTrue(self.page.locator(selector).evaluate_all(
                "els => els.filter(e => e.getClientRects().length).every(e => e.getBoundingClientRect().height >= 44)"))
        self.assertEqual(self.fixture.requests, [PRESET])

    def test_sidebar_shared_icon_spine_and_label_edge(self):
        self.page.set_viewport_size({"width":1440,"height":900})
        self.ready()
        self.page.get_by_role("button",name="Expand sidebar").click()
        expect(self.page.locator(".wordmark")).to_be_visible()
        self.page.wait_for_timeout(240)
        boxes = self.page.evaluate("""() => {
            const rect = el => {const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,b:r.bottom};};
            const icons = [document.querySelector('.wordmark img'), ...document.querySelectorAll('nav a svg')].map(rect);
            const labels = [document.querySelector('.brand-label'), ...document.querySelectorAll('nav a span')].map(rect);
            const rows=[...document.querySelectorAll('nav a')].map(rect);
            return {icons,labels,rows};
        }""")
        spine=boxes['icons'][0]['x']+boxes['icons'][0]['w']/2
        edge=boxes['labels'][0]['x']
        for icon in boxes['icons']:
            self.assertAlmostEqual(icon['x']+icon['w']/2,spine,delta=.5)
        for label in boxes['labels']:
            self.assertAlmostEqual(label['x'],edge,delta=.5)
        for before,after in zip(boxes['rows'],boxes['rows'][1:]):
            self.assertAlmostEqual(before['b'],after['y'],delta=.5)
        self.assertTrue(all(row['h']>=44 for row in boxes['rows']))
        self.page.get_by_role('link',name='Docs',exact=True).click()
        expect(self.page.locator('#verification')).to_be_visible()
        self.assertAlmostEqual(self.page.locator('.site-header').bounding_box()['height'],
                               self.page.locator('.workspace-shell').bounding_box()['height'],delta=.5)
        self.page.set_viewport_size({"width":390,"height":844})
        expect(self.page.get_by_role('link',name='Research',exact=True)).to_be_visible()
        expect(self.page.get_by_role('link',name='Docs',exact=True)).to_be_visible()
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))

    def test_sidebar_collapse_keeps_spine_navigation_and_query_state(self):
        self.page.set_viewport_size({"width":1440,"height":900})
        self.ready()
        self.run_query()
        self.released()
        expand = self.page.get_by_role("button", name="Expand sidebar")
        expect(expand).to_have_attribute("aria-expanded", "false")
        expect(expand).to_have_attribute("aria-keyshortcuts", "Control+Shift+S")
        expect(expand).to_have_attribute("title", "Expand sidebar (Ctrl+Shift+S)")
        self.page.mouse.move(1400,900)
        mark = self.page.locator(".collapsed-mark")
        glyph = self.page.locator(".sidebar-toggle-icon")
        self.assertEqual(mark.evaluate("el=>getComputedStyle(el).opacity"),"1")
        self.assertEqual(glyph.evaluate("el=>getComputedStyle(el).opacity"),"0")
        original_bounds = expand.bounding_box()
        expand.hover()
        self.assertEqual(mark.evaluate("el=>getComputedStyle(el).opacity"),"0")
        self.assertEqual(glyph.evaluate("el=>getComputedStyle(el).opacity"),"1")
        self.assertEqual(expand.bounding_box(),original_bounds)
        self.page.mouse.move(1400,900)
        self.page.keyboard.press("Control+Shift+S")
        expect(self.page.get_by_role("button", name="Collapse sidebar")).to_have_attribute("aria-expanded","true")
        self.page.wait_for_timeout(240)
        self.page.locator(".wordmark").focus()
        self.page.keyboard.press("Control+Shift+S")
        expect(self.page.get_by_role("button",name="Expand sidebar")).to_be_focused()
        self.page.keyboard.press("Control+Shift+S")
        expect(self.page.get_by_role("button",name="Collapse sidebar")).to_be_focused()
        self.page.wait_for_timeout(240)
        self.released()
        toggle = self.page.get_by_role("button", name="Collapse sidebar")
        expect(toggle).to_have_attribute("aria-controls", "workspace-sidebar")
        expect(toggle).to_have_attribute("aria-expanded", "true")
        self.assertEqual(len(self.fixture.requests), 1)
        geometry = """() => {
            const rect = el => { const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}; };
            return {rail:rect(document.querySelector('#workspace-sidebar')),toggle:rect(document.querySelector('#sidebar-toggle')),
              icons:[...document.querySelectorAll('nav a svg')].map(rect),rows:[...document.querySelectorAll('nav a')].map(rect)};
        }"""
        opened = self.page.evaluate(geometry)
        self.assertAlmostEqual(opened['toggle']['x']+opened['toggle']['w']/2,
                               opened['rail']['x']+opened['rail']['w']-(opened['icons'][0]['x']+opened['icons'][0]['w']/2-opened['rail']['x']),delta=.5)
        toggle.focus()
        self.page.keyboard.press("Space")
        expect(self.page.get_by_role("button", name="Expand sidebar")).to_have_attribute("aria-expanded", "false")
        expect(self.page.locator("nav a span").first).not_to_be_visible()
        expect(self.page.locator(".wordmark")).not_to_be_visible()
        self.assertEqual(mark.evaluate("el=>getComputedStyle(el).opacity"),"0")
        self.assertEqual(glyph.evaluate("el=>getComputedStyle(el).opacity"),"1")
        expect(self.page.get_by_role("button",name="Expand sidebar")).to_be_focused()
        self.page.wait_for_timeout(240)
        closed = self.page.evaluate(geometry)
        self.assertAlmostEqual(closed['rail']['w'],64,delta=.5)
        for before,after in zip(opened['icons'],closed['icons']):
            self.assertAlmostEqual(before['x'],after['x'],delta=.5)
            self.assertAlmostEqual(before['y'],after['y'],delta=.5)
        self.assertAlmostEqual(closed['toggle']['x']+closed['toggle']['w']/2,
                               closed['icons'][0]['x']+closed['icons'][0]['w']/2,delta=.5)
        for row in closed['rows']:
            self.assertAlmostEqual(row['w'],44,delta=.5)
            self.assertAlmostEqual(row['h'],44,delta=.5)
        expect(self.page.get_by_role("link",name="Research",exact=True)).to_have_attribute("title","Research")
        self.page.keyboard.press("Tab")
        expect(self.page.get_by_role("link",name="Research",exact=True)).to_be_focused()
        self.assertEqual(self.page.locator("nav a:first-child").evaluate("el=>getComputedStyle(el).outlineStyle"),"solid")
        self.page.get_by_role("link",name="Docs",exact=True).click()
        expect(self.page.locator("#verification")).to_be_visible()
        expect(self.page.get_by_role("link",name="Docs",exact=True)).to_have_attribute("aria-current","page")
        self.open_research()
        self.released()
        expect(self.page.locator("#download-receipt")).to_be_enabled()
        self.assertEqual(len(self.fixture.requests),1)
        self.open_customization()
        self.page.get_by_role("button",name="Expand sidebar").click()
        expect(self.page.get_by_role("button",name="Collapse sidebar")).to_have_attribute("aria-expanded","true")
        expect(self.page.locator("#builder")).to_be_visible()
        expect(self.page.locator("#lab-threshold")).to_have_value("5.7")
        self.page.locator("#lab-threshold").fill("6.25")
        self.page.get_by_role("button",name="Collapse sidebar").click()
        expect(self.page.locator("#lab-threshold")).to_have_value("6.25")
        expect(self.page.get_by_role("button",name="Expand sidebar")).to_have_attribute("aria-expanded","false")
        self.page.set_viewport_size({"width":390,"height":844})
        expect(self.page.locator("#sidebar-toggle")).not_to_be_visible()
        expect(self.page.locator("nav a span").first).to_be_visible()
        expect(self.page.locator(".wordmark")).to_have_attribute("tabindex","0")
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        expect(self.page.locator("#lab-threshold")).to_have_value("6.25")
        self.page.keyboard.press("Control+Shift+S")
        expect(self.page.locator("#sidebar-toggle")).not_to_be_visible()
        self.page.set_viewport_size({"width":1440,"height":900})
        self.page.emulate_media(reduced_motion="reduce")
        expand = self.page.get_by_role("button",name="Expand sidebar")
        expect(expand).to_be_visible()
        self.assertEqual(self.page.locator(".workspace-shell").evaluate("el=>getComputedStyle(el).transitionDuration"),"0s")
        expand.click()
        expect(self.page.locator("nav a span").first).to_be_visible()
        expect(self.page.get_by_role("button",name="Collapse sidebar")).to_have_attribute("aria-expanded","true")
        self.assertEqual(len(self.fixture.requests),1)

    def test_touch_desktop_rail_exposes_expand_without_hover(self):
        touch = self.browser.new_page(viewport={"width":1440,"height":900},has_touch=True)
        try:
            touch.goto(self.origin)
            expect(touch.get_by_role("button",name="Expand sidebar")).to_be_visible()
            self.assertTrue(touch.evaluate('matchMedia("(hover: none)").matches'))
            self.assertEqual(touch.locator(".sidebar-toggle-icon").evaluate("el=>getComputedStyle(el).opacity"),"1")
            self.assertEqual(touch.locator(".collapsed-mark").evaluate("el=>getComputedStyle(el).opacity"),"0")
            touch.get_by_role("button",name="Expand sidebar").tap()
            expect(touch.get_by_role("button",name="Collapse sidebar")).to_have_attribute("aria-expanded","true")
            expect(touch.get_by_role("link",name="Research",exact=True)).to_be_visible()
            self.assertEqual(self.fixture.requests,[])
        finally:
            touch.close()

    def test_dashboard_live_summary_and_official_proof_are_scoped(self):
        self.page.set_viewport_size({"width":1440,"height":900})
        self.ready()
        expect(self.page.locator(".site-header")).to_be_visible()
        expect(self.page.get_by_role("link",name="Research",exact=True)).to_have_attribute("aria-current","page")
        expect(self.page.locator("#criteria-summary")).to_be_visible()
        expect(self.page.locator("#summary-diagnosis-value")).to_have_text("Diabetes")
        expect(self.page.locator("#summary-diagnosis-detail")).to_contain_text("44054006")
        expect(self.page.locator("#summary-medication-detail")).to_contain_text("18")
        expect(self.page.locator("#summary-lab-value")).to_have_text("HbA1c > 5.7%")
        expect(self.page.locator("#summary-lab-detail")).to_contain_text("4548-4")
        expect(self.page.locator("#result-empty")).to_be_visible()
        expect(self.page.locator("#inline-source-proof")).not_to_be_visible()
        expect(self.page.locator("#inline-query-time")).not_to_be_visible()
        expect(self.page.locator(".evaluation-path, .evaluation-steps")).to_have_count(0)
        self.run_query()
        self.released()
        expect(self.page.locator("#result-empty")).not_to_be_visible()
        expect(self.page.locator("#inline-source-proof")).to_have_text("Official question · Last checked raw-source status: Passed.")
        expect(self.page.locator("#inline-source-proof")).to_be_visible()
        expect(self.page.locator("#inline-query-time")).to_contain_text("end-to-end")
        self.open_customization()
        self.page.locator("#include-medication").uncheck()
        self.page.locator("#include-lab").uncheck()
        self.open_research()
        expect(self.page.locator("#summary-diagnosis")).to_be_visible()
        expect(self.page.locator("#summary-medication")).not_to_be_visible()
        expect(self.page.locator("#summary-lab")).not_to_be_visible()
        expect(self.page.locator("#result-empty")).to_be_visible()
        expect(self.page.locator("#inline-source-proof")).to_be_empty()
        expect(self.page.locator("#inline-query-time")).to_be_empty()
        self.run_query()
        self.released()
        self.assertEqual(self.fixture.requests[-1], {"diagnosisCode":"44054006"})
        expect(self.page.locator("#inline-source-proof")).not_to_be_visible()
        expect(self.page.locator("#query-verification")).to_be_visible()
        self.fixture.query_response = {"status":"withheld","count":3,"reason":"PRIVATE_CANARY"}
        self.run_query()
        self.withheld()
        expect(self.page.locator("#result-proof")).not_to_be_visible()
        expect(self.page.locator("#inline-source-proof")).to_be_empty()
        expect(self.page.locator("#inline-query-time")).to_be_empty()

    def test_workspace_fills_viewport_without_detached_frame(self):
        self.ready()
        geometry = """() => {
          const shell=document.querySelector('.workspace-shell'), rail=document.querySelector('.site-header'), main=document.querySelector('main');
          const r=shell.getBoundingClientRect(), s=rail.getBoundingClientRect(), m=main.getBoundingClientRect();
          return {x:r.x,y:r.y,w:r.width,h:r.height,viewport:document.documentElement.clientWidth,
            height:innerHeight,railX:s.x,railY:s.y,railW:s.width,railH:s.height,
            mainX:m.x,mainW:m.width,overflow:document.documentElement.scrollWidth>document.documentElement.clientWidth,
            radius:getComputedStyle(shell).borderTopLeftRadius,shadow:getComputedStyle(shell).boxShadow};
        }"""
        for width,height in ((1920,972),(1440,900),(390,844),(320,720)):
            self.page.set_viewport_size({"width":width,"height":height})
            self.page.emulate_media(reduced_motion="reduce")
            if width >= 1440 and self.page.get_by_role('button',name='Expand sidebar').is_visible():
                self.page.get_by_role('button',name='Expand sidebar').click()
            dimensions = self.page.evaluate(geometry)
            for key in ('x','y','railX','railY'):
                self.assertAlmostEqual(dimensions[key],0,delta=.5)
            self.assertAlmostEqual(dimensions['w'],dimensions['viewport'],delta=.5)
            self.assertGreaterEqual(dimensions['h'],dimensions['height'])
            self.assertFalse(dimensions['overflow'])
            self.assertEqual(dimensions['radius'],'0px')
            self.assertEqual(dimensions['shadow'],'none')
            if width >= 1440:
                self.assertAlmostEqual(dimensions['railH'],dimensions['h'],delta=.5)
                self.page.get_by_role('button',name='Collapse sidebar').click()
                collapsed = self.page.evaluate(geometry)
                self.assertAlmostEqual(collapsed['railW'],64,delta=.5)
                self.assertEqual(collapsed['railX'],0)
                self.assertAlmostEqual(collapsed['w'],collapsed['viewport'],delta=.5)
                self.assertLess(collapsed['mainX'],dimensions['mainX'])
                self.assertFalse(collapsed['overflow'])
                self.page.get_by_role('button',name='Expand sidebar').click()
            else:
                self.assertAlmostEqual(dimensions['railW'],dimensions['viewport'],delta=.5)
        self.page.set_viewport_size({"width":960,"height":600})
        self.page.evaluate("document.documentElement.style.fontSize='200%'")
        self.assertFalse(self.page.evaluate(geometry)['overflow'])
        self.assertEqual(self.page.evaluate(geometry)['x'],0)
        self.page.evaluate("document.documentElement.style.fontSize=''")

    def test_dashboard_navigation_and_reflow(self):
        self.ready()
        for width, height in ((320, 720), (390, 844), (768, 1024), (1024, 768),
                              (1280, 800), (1440, 900), (1920, 1080)):
            self.page.set_viewport_size({"width": width, "height": height})
            for nav in (self.open_research, self.open_customization, self.open_library, self.open_data, self.open_verification):
                nav()
                self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width)
                self.assertTrue(self.page.locator("input:not([type=checkbox]), select, button, .check, nav a").evaluate_all(
                    "els => els.filter(e => e.getClientRects().length).every(e => { const r=e.getBoundingClientRect(); "
                    "return r.left >= 0 && r.right <= innerWidth + 1 && r.height >= 44; })"))
        self.open_research()
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("6.25")
        self.open_verification()
        self.page.go_back()
        expect(self.page.locator("#builder-heading")).to_be_focused()
        expect(self.page.get_by_label("Lab threshold")).to_have_value("6.25")
        self.page.go_forward()
        expect(self.page.locator("#verification-heading")).to_be_focused()
        self.assertEqual(self.page.locator("nav a[aria-current=page]").count(), 1)
        self.assertEqual(self.fixture.requests, [])
        self.assertEqual(self.page.locator("details").count(), 0)
        expect(self.page.locator("#demo-command")).to_have_text("uv run --locked python -m trace_clinical.demo")
        expect(self.page.locator("#demo")).to_contain_text("not run by this browser")
        self.assertNotIn("Passed", self.page.locator("#demo").inner_text())

    def test_compact_builder_uses_content_width_fields_and_real_and_only(self):
        self.page.set_viewport_size({"width":1440,"height":900})
        self.ready(customize=True)
        widths = {"#diagnosis-code":(155,185), "#ingredient":(190,240), "#min-age":(95,145),
                  "#lab-code":(140,180), "#lab-operator":(140,180), "#lab-threshold":(85,115),
                  "#lab-unit":(70,105), "#lab-timing":(180,225)}
        for selector,(minimum,maximum) in widths.items():
            box = self.page.locator(selector).bounding_box()
            self.assertTrue(minimum <= box['width'] <= maximum, (selector,box))
            self.assertGreaterEqual(box['height'],44)
        box=self.page.locator('#builder-run').bounding_box()
        self.assertLessEqual(box['y']+box['height'],760)
        expect(self.page.locator('#and-medication')).to_be_visible()
        expect(self.page.locator('#and-lab')).to_be_visible()
        self.page.locator('#include-medication').uncheck()
        expect(self.page.locator('#and-medication')).not_to_be_visible()
        expect(self.page.locator('#and-lab')).to_be_visible()
        self.page.locator('#include-diagnosis').uncheck()
        expect(self.page.locator('#and-lab')).not_to_be_visible()
        self.run_query()
        self.released()
        self.assertEqual(self.fixture.requests[-1], {"lab": {"code":"4548-4","unit":"%","operator":">","threshold":"5.7","timing":"any"}})

    def test_brand_and_favicon_share_local_svg(self):
        self.ready()
        icon = self.page.locator('link[rel="icon"]')
        mark = self.page.locator('.collapsed-mark')
        expect(icon).to_have_attribute('type', 'image/svg+xml')
        expect(icon).to_have_attribute('href', '/static/trace-mark.svg')
        expect(mark).to_have_attribute('src', '/static/trace-mark.svg')
        expect(mark).to_have_attribute('alt', '')
        expect(mark).to_be_visible()
        self.assertTrue(mark.evaluate('img => img.complete && img.naturalWidth > 0'))
        self.page.get_by_role('button',name='Expand sidebar').click()
        expect(self.page.locator('.wordmark img')).to_have_attribute('src','/static/trace-mark.svg')
        expect(self.page.locator('.wordmark img')).to_be_visible()
        response = self.page.request.get(self.origin + '/static/trace-mark.svg')
        self.assertEqual(response.status, 200)
        self.assertEqual(response.headers['content-type'], 'image/svg+xml')
        self.assertIn('viewBox="0 0 24 24"', response.text())

    def test_apple_surface_fallback_and_action_only_motion(self):
        self.ready()
        shell = self.page.locator('.workspace-shell')
        supports = self.page.evaluate('CSS.supports("corner-shape", "squircle") && CSS.supports("border-radius", "calc(1px * 1.840896415)")')
        self.assertEqual(shell.evaluate('el => getComputedStyle(el).borderTopLeftRadius'), '0px')
        self.assertEqual(shell.evaluate('el => getComputedStyle(el).boxShadow'), 'none')
        self.assertAlmostEqual(self.page.locator('.research-card').first.evaluate('el => parseFloat(getComputedStyle(el).borderTopLeftRadius)'),
                               12 * 1.840896415 if supports else 12, delta=.1)
        self.assertEqual(shell.evaluate('el => getComputedStyle(el).transform'), 'none')
        run = self.page.locator('#run-query')
        initial = run.bounding_box()
        run.hover()
        self.page.wait_for_timeout(350)
        self.assertEqual(shell.evaluate('el => getComputedStyle(el).transform'), 'none')
        if self.page.evaluate('matchMedia("(hover:hover) and (pointer:fine)").matches'):
            self.assertAlmostEqual(run.bounding_box()['width'] / initial['width'], 1.01, delta=.005)
        self.page.emulate_media(reduced_motion='reduce')
        self.assertEqual(run.evaluate('el => getComputedStyle(el).transform'), 'none')

    def test_dashboard_local_typeface_and_result(self):
        self.ready()
        self.assertTrue(self.page.evaluate("""async () => {
            await document.fonts.ready; return Array.from(document.fonts).some(font =>
                font.family.includes('Public Sans') && font.status === 'loaded'); }"""))
        self.assertTrue(self.page.evaluate("""() =>
            performance.getEntriesByName(location.origin + '/static/public-sans.ttf').length > 0"""))
        self.run_query()
        self.released()
        self.assertTrue(self.page.locator("#scope").is_visible())
        metrics = self.page.locator('.result-count').evaluate("""el=>{
            const style=getComputedStyle(el), span=document.createElement('span');
            Object.assign(span.style,{fontFamily:style.fontFamily,fontWeight:style.fontWeight,fontSize:style.fontSize,
              fontVariantNumeric:style.fontVariantNumeric,display:'inline-block',position:'absolute',visibility:'hidden'});
            document.body.append(span);
            const widths=Array.from('0123456789',d=>{span.textContent=d;return span.getBoundingClientRect().width;});
            span.remove();return {family:style.fontFamily,weight:style.fontWeight,widths};} """)
        self.assertIn('Public Sans',metrics['family'])
        self.assertEqual(metrics['weight'],'700')
        self.assertTrue(all(abs(x-metrics['widths'][0])<.01 for x in metrics['widths']), metrics)

    def test_font_fallback_remains_exact_and_no_horizontal_overflow(self):
        self.page.route('**/static/public-sans.ttf',lambda route:route.abort())
        self.page.set_viewport_size({"width":390,"height":844})
        self.ready()
        self.run_query()
        self.released()
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        expect(self.page.locator("#download-receipt")).to_be_enabled()

    def test_dashboard_proof_state_never_invents_count_or_source_status(self):
        self.fixture.quality_status = "failed"
        self.ready()
        self.absent()
        self.run_query()
        self.released()
        expect(self.page.locator("#query-verification")).to_contain_text("accepted snapshot")
        expect(self.page.locator("#query-verification")).to_contain_text("SQL and independent Python")
        self.open_verification()
        expect(self.page.locator("#verify-status")).to_have_text("Raw-source check: Failed.")
        expect(self.page.locator("#completed-query-trace")).to_be_visible()
        expect(self.page.locator("#query-elapsed")).to_contain_text("end-to-end")
        expect(self.page.locator("#completed-query-trace li")).to_have_count(3)
        self.open_research()
        self.download_receipt()
        expect(self.page.locator("#action-toast")).to_have_text("Receipt download requested.")
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("6.5")
        self.absent()
        expect(self.page.locator("#action-toast")).not_to_be_visible()
        self.fixture.query_response = {"status": "withheld", "count": 3, "reason": "PRIVATE_CANARY"}
        self.run_query()
        self.withheld()
        self.open_verification()
        expect(self.page.locator("#completed-query-trace")).not_to_be_visible()

    def test_dashboard_reduced_motion_enlarged_text_and_no_script(self):
        self.ready(customize=True)
        self.page.emulate_media(reduced_motion="reduce")
        self.assertTrue(self.page.locator("button, nav a").evaluate_all(
            "els => els.every(e => getComputedStyle(e).transitionDuration.split(',').every(d => parseFloat(d) === 0))"))
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.evaluate("""() => {document.documentElement.style.fontSize = '200%';
            document.body.style.lineHeight = '1.5'; document.body.style.letterSpacing = '.12em';
            document.body.style.wordSpacing = '.16em'; }""")
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.page.set_viewport_size({"width": 320, "height": 720})
        self.run_query()
        self.released()
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        no_script = self.browser.new_page(java_script_enabled=False, viewport={"width": 390, "height": 844})
        try:
            no_script.goto(self.origin)
            expect(no_script.locator("#js-notice")).to_be_visible()
            expect(no_script.locator("#run-query")).to_be_disabled()
            expect(no_script.locator("#builder-run")).to_be_disabled()
            expect(no_script.locator("#edit-criteria")).not_to_be_visible()
            self.assertEqual(no_script.locator(".result-count").count(), 0)
            self.assertEqual(len(self.fixture.requests), 1)
        finally:
            no_script.close()

    def test_question_first_and_research_validation(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.ready()
        expect(self.page.locator("#cohort-summary")).to_contain_text("strictly later calendar day")
        expect(self.page.locator("#diagnosis-code")).not_to_be_visible()
        self.assertEqual(self.fixture.requests, [])
        self.run_query()
        self.released()
        self.assertEqual(self.download_receipt(), self.fixture.last_receipt)
        self.open_customization()
        expect(self.receipt_button()).to_be_enabled()
        self.assertEqual(self.fixture.requests, [PRESET])
        self.page.get_by_label("Lab threshold").fill("6.25")
        expect(self.page.locator("#cohort-summary")).to_contain_text("6.25")
        self.absent()
        self.open_research()
        self.run_query()
        self.released()
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "6.25")
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("NaN")
        self.open_research()
        count = len(self.fixture.requests)
        self.run_query()
        expect(self.page.locator("#builder")).to_be_visible()
        expect(self.page.locator("#lab-threshold")).to_be_focused()
        expect(self.page.locator("#form-error")).not_to_be_empty()
        self.assertEqual(len(self.fixture.requests), count)
        self.page.get_by_role("button", name="Reset to official preset").click()
        expect(self.page.locator("#cohort-summary")).to_contain_text("strictly later calendar day")
        expect(self.page.get_by_label("Lab threshold")).to_have_value("5.7")
        self.absent()

    def test_question_summary_uses_markup_defaults_not_restored_live_values(self):
        def restore_before_startup(route):
            response = route.fetch()
            route.fulfill(response=response, body=
                'document.getElementById("lab-threshold").value = "6.25";\n' + response.text())
        self.page.route("**/static/app.js", restore_before_startup)
        self.ready()
        expect(self.page.locator("#cohort-summary")).to_contain_text("6.25")
        self.run_query()
        self.released()
        self.assertEqual(self.fixture.requests[-1]["lab"]["threshold"], "6.25")

    def test_released_digit_reels_use_only_verified_target_and_never_replay_stale(self):
        self.ready()
        self.page.evaluate("""() => {
            window.reelCaptures = [];
            new MutationObserver(() => {
                const reels = document.querySelector('.digit-reels');
                if (!reels) return;
                const digits = [...reels.querySelectorAll('.digit-roller')];
                window.reelCaptures.push({target: digits.map(el => el.dataset.digit).join(''),
                    exact: document.querySelector('.count-exact').textContent,
                    hidden: reels.getAttribute('aria-hidden'),
                    animation: getComputedStyle(digits[0]).animationName, duration: getComputedStyle(digits[0]).animationDuration,
                    aligned: [...reels.children].every((el, i, all) => {const r=el.getBoundingClientRect(); return r.width > 0 && Math.abs(r.top - all[0].getBoundingClientRect().top) < 1 && (i===0 || Math.abs(r.left - all[i-1].getBoundingClientRect().right) < 1);})});
            }).observe(document.getElementById('query-result'), {childList:true, subtree:true});
        }""")
        self.fixture.query_response = {"status": "released", "count": 66}
        self.run_query()
        self.released(66)
        self.assertIn("66", self.result().aria_snapshot())
        expect(self.page.locator(".digit-reels")).to_have_count(0, timeout=2000)
        captures = self.page.evaluate("window.reelCaptures")
        self.assertTrue(captures)
        self.assertTrue(all(c == {"target":"66", "exact":"66", "hidden":"true", "animation":"digit-roll", "duration":"0.22s", "aligned":True} for c in captures))
        # A fresh real receipt with a different count rolls only the new target.
        self.fixture.query_response = {"status":"released","count":198}
        self.run_query()
        self.released(198)
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("6.25")
        self.absent()
        self.assertEqual(self.page.locator(".digit-reels").count(), 0)
        self.fixture.query_response = {"status":"withheld","count":3,"reason":"PRIVATE_CANARY"}
        self.run_query()
        self.withheld()
        self.assertEqual(self.page.locator(".digit-reels").count(), 0)
        self.assertTrue(all(c['target'] in ('66','198') and c['target']==c['exact'] for c in self.page.evaluate('window.reelCaptures')))
        # Motion-sensitive and forced-color users still get the exact instant result.
        for media in ({"reduced_motion":"reduce"},{"reduced_motion":"no-preference","forced_colors":"active"}):
            self.page.emulate_media(**media)
            self.fixture.query_response = {"status":"released","count":21}
            self.run_query()
            self.released(21)
            self.assertEqual(self.page.locator(".digit-reels").count(), 0)
            self.assertIn("21", self.result().aria_snapshot())
        self.page.emulate_media(reduced_motion="no-preference", forced_colors="none")
        self.page.set_viewport_size({"width": 320, "height": 720})
        self.page.evaluate("document.documentElement.style.fontSize = '200%'")
        self.fixture.query_response = {"status":"released","count":9999999}
        self.run_query()
        self.released(9999999)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        expect(self.page.locator(".digit-reels")).to_have_count(0)

    def test_released_value_exact_text_and_forced_colors(self):
        self.ready()
        self.page.set_viewport_size({"width":320,"height":720})
        for count in (10, 66, 198, 9007199254740991):
            self.fixture.query_response = {"status": "released", "count": count}
            self.run_query()
            self.released(count)
            expect(self.page.locator(".result-count")).to_have_text(str(count))
            self.assertIn(str(count), self.result().aria_snapshot())
            self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.page.emulate_media(forced_colors="active")
        self.assertGreater(self.page.locator(".result-count").bounding_box()["width"], 1)
        self.open_customization()
        self.page.get_by_label("Lab threshold").fill("6.25")
        self.absent()
        self.fixture.query_response = {"status":"withheld","count":3,"reason":"PRIVATE_CANARY"}
        self.run_query()
        self.withheld()

    def test_actual_copy_and_local_design_credits(self):
        self.ready()
        self.open_verification()
        self.page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=self.origin)
        self.page.get_by_role("button", name="Copy bad-input test command").click()
        expect(self.page.locator("#action-toast")).to_have_text("Command copied.")
        self.assertEqual(self.page.evaluate("navigator.clipboard.readText()"), self.page.locator("#demo-command").text_content())
        self.page.get_by_role("button", name="Copy operator audit command").click()
        self.assertEqual(self.page.evaluate("navigator.clipboard.readText()"), self.page.locator("#audit-command").text_content())
        credit = self.page.get_by_role("link", name="Design credits and licenses")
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
