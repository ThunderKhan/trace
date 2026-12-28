"""Adversarial browser proof for T019: invented-response server, no source data.

Run with the same Playwright/Chromium setup as browser_checks.py:
    python tests/ui/research_workbench_privacy.py
"""
from http.server import ThreadingHTTPServer
import json
import os
import threading
import unittest

from playwright.sync_api import expect, sync_playwright

from browser_checks import Fixture, PRESET


TEMPLATES = {
    "official": PRESET,
    "diagnosis": {"diagnosisCode": "44054006"},
    "medication": {"ingredient": "metformin"},
    "lab": {"lab": {"code": "4548-4", "unit": "%", "operator": ">",
                    "threshold": "5.7", "timing": "any"}},
}
CANARY = "PRIVATE_CANARY_T019"
RELEASED = 871234


class ResearchWorkbenchPrivacy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        chromium = os.environ.get("TRACE_CHROMIUM_PATH")
        cls.browser = cls.playwright.chromium.launch(
            headless=True, **({"executable_path": chromium} if chromium else {})
        )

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
        self.external = []
        self.errors = []
        self.page.on("request", lambda req: self.external.append(req.url)
                     if not req.url.startswith(self.origin + "/") else None)
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.goto(self.origin)
        expect(self.page.locator("#run-query")).to_be_enabled()

    def tearDown(self):
        self.fixture.release_first.set()
        self.fixture.release_health.set()
        self.page.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.assertEqual(self.external, [])
        self.assertEqual(self.errors, [])

    def open(self, page):
        self.page.locator(f'nav a[href="#{page}"]').click()
        expect(self.page.locator(f"#{page}")).to_be_visible()

    def history(self):
        return self.page.locator("#recent-questions [data-history-entry]")

    def absent(self):
        expect(self.page.locator("#result-panel")).not_to_be_visible()
        expect(self.page.locator("#view-receipt")).to_be_disabled()
        expect(self.page.locator("#download-receipt")).to_be_disabled()
        expect(self.page.locator("#receipt-dialog")).not_to_be_visible()
        expect(self.page.locator("#receipt-json")).to_be_empty()
        expect(self.page.locator("#query-elapsed")).to_be_empty()
        expect(self.page.locator("#query-verification")).to_be_empty()
        expect(self.page.locator(".result-count")).to_have_count(0)

    def no_history_output(self):
        content = self.page.locator("#recent-questions").inner_text()
        self.assertNotRegex(content, r"(?i)withheld|released|passed|elapsed|snapshotref|receiptversion")
        for fragment in (CANARY, str(RELEASED), "0123456789ab4cde8f0123456789abcd"):
            self.assertNotIn(fragment, content)
        self.assertEqual(self.page.evaluate("[localStorage.length, sessionStorage.length]"), [0, 0])

    def template(self, name):
        self.open("library")
        count = len(self.fixture.requests)
        self.page.locator(f'[data-protocol="{name}"]').click()
        expect(self.page.locator("#builder")).to_be_visible()
        self.absent()
        self.assertEqual(len(self.fixture.requests), count)

    def run_query(self, expected=None, *, status="released", count=RELEASED):
        self.fixture.query_response = {"status": status, "count": count} if status == "released" else {"status": status}
        self.page.locator("#builder-run").click()
        expect(self.page.locator("#research")).to_be_visible()
        if status == "released":
            expect(self.page.locator("#query-result")).to_have_text(f"{count} distinct patients.")
        else:
            expect(self.page.locator("#query-result")).to_have_text("Withheld. No count is available.")
            expect(self.page.locator("#view-receipt")).not_to_be_visible()
            expect(self.page.locator("#receipt-json")).to_be_empty()
            expect(self.page.locator(".result-count")).to_have_count(0)
        expect(self.page.locator("#run-query")).to_be_enabled()
        if expected is not None:
            self.assertEqual(self.fixture.requests[-1], expected)

    def test_explicit_templates_and_reopened_definition_clear_receipt(self):
        for name, payload in TEMPLATES.items():
            self.template(name)
            self.run_query(payload)
        self.page.locator("#view-receipt").click()
        expect(self.page.locator("#receipt-dialog")).to_be_visible()
        captured = json.loads(self.page.locator("#receipt-json").text_content())
        self.assertEqual(captured["query"], TEMPLATES["lab"])
        self.assertEqual(captured["count"], RELEASED)
        self.page.keyboard.press("Escape")
        self.open("library")
        expect(self.history()).to_have_count(4)
        self.no_history_output()
        requests = len(self.fixture.requests)
        self.history().first.click()
        expect(self.page.locator("#builder")).to_be_visible()
        self.absent()
        self.assertEqual(len(self.fixture.requests), requests)
        self.run_query(TEMPLATES["lab"], status="withheld")
        self.open("library")
        expect(self.history()).to_have_count(4)
        self.no_history_output()
        self.page.reload()
        expect(self.page.locator("#library")).to_be_visible()
        expect(self.history()).to_have_count(0)
        self.assertEqual(self.page.evaluate("[localStorage.length, sessionStorage.length]"), [0, 0])

    def test_valid_canonical_bounded_history_and_no_invalid_or_malformed(self):
        self.template("lab")
        self.page.get_by_label("Lab threshold").fill("5.700e0")
        self.run_query(status="withheld")
        self.template("lab")
        self.run_query()
        self.open("library")
        expect(self.history()).to_have_count(1)
        self.history().first.click()
        expect(self.page.get_by_label("Lab threshold")).to_have_value("5.7")
        for threshold in ("6.1", "6.2", "6.3", "6.4", "6.5", "6.6"):
            expect(self.page.locator("#builder")).to_be_visible()
            self.page.get_by_label("Lab threshold").fill(threshold)
            self.run_query(status="withheld")
            self.open("library")
            if threshold != "6.6":
                self.page.locator('[data-protocol="lab"]').click()
        expect(self.history()).to_have_count(5)
        self.no_history_output()
        retained = self.page.locator("#recent-questions").inner_text()
        self.assertIn("6.6", retained)
        self.assertNotIn("6.1", retained)
        self.template("diagnosis")
        requests = len(self.fixture.requests)
        self.page.get_by_role("textbox", name="SNOMED diagnosis code (any date)").fill(CANARY + "@invalid")
        self.page.locator("#builder-run").click()
        expect(self.page.locator("#builder")).to_be_visible()
        expect(self.page.locator("#form-error")).to_be_visible()
        self.assertEqual(len(self.fixture.requests), requests)
        self.open("library")
        self.assertEqual(self.page.locator("#recent-questions").inner_text(), retained)
        for status, body in ((422, {"status": "invalid", "detail": CANARY}),
                             (503, {"status": "unavailable", "detail": CANARY}),
                             (200, {"status": "withheld", "count": 7, "reason": CANARY}),
                             (200, {"status": "released", "count": RELEASED, "receipt": {"secret": CANARY}})):
            self.template("diagnosis")
            self.fixture.query_status = status
            self.fixture.query_response = body
            self.page.locator("#builder-run").click()
            expect(self.page.locator("#research")).to_be_visible()
            expect(self.page.locator("#run-query")).to_be_enabled()
            expect(self.page.locator("#receipt-json")).to_be_empty()
            expect(self.page.locator("#view-receipt")).not_to_be_visible()
            self.assertNotIn(CANARY, self.page.content())
            self.open("library")
            self.assertEqual(self.page.locator("#recent-questions").inner_text(), retained)
        self.page.locator("#clear-recent").click()
        expect(self.history()).to_have_count(0)
        self.no_history_output()

    def test_data_proof_is_health_bound_and_never_reflects_payload(self):
        self.open("data")
        proof = self.page.locator("#data-source-proof")
        expect(proof).to_be_visible()
        expect(self.page.locator("#data-sources")).to_contain_text("patients.csv")
        self.assertNotIn(str(RELEASED), self.page.locator("#data").inner_text())
        route = "**/health"
        for status, state in ((503, "unavailable"), (200, "ready")):
            self.page.route(route, lambda intercepted: intercepted.fulfill(status=status, json={
                "status": state, "private": CANARY, "count": RELEASED
            }))
            self.page.locator("#data-refresh-status").click()
            expect(proof).not_to_be_visible()
            expect(self.page.locator("#data-refresh-status")).not_to_have_attribute("aria-disabled", "true")
            self.assertNotIn(CANARY, self.page.locator("#data").inner_text())
            self.assertNotIn(str(RELEASED), self.page.locator("#data").inner_text())
            self.page.unroute(route)
        self.page.locator("#data-refresh-status").click()
        expect(proof).to_be_visible()
        self.page.context.set_offline(True)
        expect(proof).not_to_be_visible()
        self.assertNotIn(CANARY, self.page.content())
        self.page.context.set_offline(False)
        self.page.locator("#data-refresh-status").click()
        expect(proof).to_be_visible()
        self.assertEqual(self.fixture.requests, [])


if __name__ == "__main__":
    unittest.main()
