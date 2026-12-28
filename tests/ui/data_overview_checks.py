"""Actual generated data/API/browser checks for Data overview, with a controlled disconnect.

Run: python tests/ui/data_overview_checks.py. Requires Playwright/Chromium and the
locked TRACE Python environment. TRACE_SERVER_PYTHON may name that interpreter,
TRACE_CHROMIUM_PATH an installed browser, TRACE_CANDIDATE an independent checkout.
Only generated fixtures are ingested into fresh temporary private state directories.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

REPO = Path(os.environ.get("TRACE_CANDIDATE", Path(__file__).resolve().parents[2])).resolve()
PYTHON = os.environ.get("TRACE_SERVER_PYTHON", sys.executable)
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join((str(REPO / "src"), str(REPO))), PYTHONDONTWRITEBYTECODE="1")
SOURCES = ("patients.csv", "conditions.csv", "medications.csv", "observations.csv")
READY = "Last readiness check: approved snapshot available."


def read_json(origin, route):
    with urlopen(origin + route, timeout=5) as response:
        return json.load(response)


@contextmanager
def generated_server(qualifying):
    with tempfile.TemporaryDirectory(prefix="trace-data-test-") as temporary:
        root = Path(temporary)
        data, state = root / "input", root / "state"
        subprocess.run([
            PYTHON, "-c", "from pathlib import Path; import sys; "
            "from tests.support.fixture_contract import build_fixture; "
            "build_fixture(Path(sys.argv[1]), qualifying=int(sys.argv[2]))",
            str(data), str(qualifying),
        ], cwd=REPO, env=ENV, check=True)
        subprocess.run([PYTHON, "-m", "trace_clinical", "ingest", "--data-dir", str(data),
                        "--state-dir", str(state)], cwd=REPO, env=ENV, check=True,
                       stdout=subprocess.DEVNULL)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        server = subprocess.Popen([PYTHON, "-m", "trace_clinical", "serve", "--state-dir",
                                   str(state), "--port", str(port)], cwd=REPO, env=ENV,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if server.poll() is not None:
                    raise AssertionError("generated server stopped")
                try:
                    if read_json(origin, "/health") == {"status": "ready"}:
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise AssertionError("generated server not ready")
            yield origin, root
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def check_data(browser, qualifying, expected_verification, disconnect=False):
    with generated_server(qualifying) as (origin, private_root):
        quality = read_json(origin, "/quality")
        assert quality["verification"] == expected_verification, "generated official quality mismatch"
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        try:
            page = context.new_page()
            errors, posts, foreign = [], [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda request: posts.append(request.url) if request.method == "POST"
                    else foreign.append(request.url) if not request.url.startswith(origin + "/") else None)
            page.goto(origin + "/#data")
            data = page.locator("#data")
            expect(data).to_be_visible(timeout=5000)
            expect(page.locator("#data-heading")).to_be_visible()
            status = page.locator("#data-snapshot-status")
            proof = page.locator("#data-source-proof")
            expect(status).to_have_text(READY, timeout=10000)
            expect(proof).to_be_visible()
            expect(proof).to_have_text("All four source files were reconciled during ingestion. This is not a fresh audit.")
            expect(page.locator("#data-docs-link")).to_have_attribute("href", "#verification")
            sources = page.locator("#data-sources")
            expect(sources).to_be_visible()
            for name in SOURCES:
                expect(sources).to_contain_text(name)
            # Static schema guidance is invariant across two distinct generated populations;
            # Data view must neither execute a query nor reveal private input/identifiers.
            schema = sources.inner_text()
            text = data.inner_text()
            for secret in ("TEST_ONLY_PRIVATE_CANARY", "EXCLUDED_ADDRESS_CANARY", "fixture-01",
                           str(private_root), "linkage.key", "snapshot.duckdb"):
                assert secret not in text, "private fixture content in Data"
            assert "66 distinct patients" not in text and "11 distinct patients" not in text
            assert "9 distinct patients" not in text
            assert not posts, "Data navigation executed a query"
            page.locator("#data-docs-link").click()
            expect(page.locator("#verification")).to_be_visible()
            expect(page.locator("#verify-status")).to_have_attribute("data-state", expected_verification)
            page.go_back()
            expect(data).to_be_visible()
            expect(status).to_have_text(READY)
            if disconnect:
                # A real previously-approved snapshot must not retain approval/old proof
                # after the browser observes a failed health refresh.
                page.route(origin + "/health", lambda route: route.fulfill(
                    status=503, content_type="application/json", body='{"status":"unavailable"}'))
                page.locator("#data-refresh-status").click()
                expect(proof).to_be_hidden()
                expect(proof).to_be_empty()
                expect(status).not_to_have_text(READY)
                expect(status).to_contain_text("unavailable", ignore_case=True)
                page.unroute(origin + "/health")
                # A forged ready envelope carrying extra source metadata is not the contract.
                page.route(origin + "/health", lambda route: route.fulfill(
                    status=200, content_type="application/json",
                    body='{"status":"ready","source":"TEST_ONLY_PRIVATE_CANARY"}'))
                page.locator("#data-refresh-status").click()
                expect(status).not_to_have_text(READY)
                expect(proof).to_be_hidden()
                expect(proof).to_be_empty()
                expect(status).to_contain_text("unavailable", ignore_case=True)
                expect(data).not_to_contain_text("TEST_ONLY_PRIVATE_CANARY")
                page.unroute(origin + "/health")
                page.locator("#data-refresh-status").click()
                expect(status).to_have_text(READY, timeout=10000)
                expect(proof).to_be_visible()
                # Browser's real offline signal must clear the same previously displayed proof.
                context.set_offline(True)
                page.evaluate("window.dispatchEvent(new Event('offline'))")
                expect(proof).to_be_hidden()
                expect(proof).to_be_empty()
                expect(status).not_to_have_text(READY)
                context.set_offline(False)
            assert not errors, "browser error in Data overview"
            assert not posts and not foreign, "Data overview made an unexpected request"
            return schema
        finally:
            context.close()


def main():
    with sync_playwright() as playwright:
        binary = os.environ.get("TRACE_CHROMIUM_PATH")
        browser = playwright.chromium.launch(headless=True, **({"executable_path": binary} if binary else {}))
        try:
            first = check_data(browser, 11, "passed", disconnect=True)
            print("PASS | approved alternate fixture, static Data overview, unavailable/offline recovery")
            second = check_data(browser, 9, "withheld")
            assert first == second, "Data source schema unexpectedly changes by cohort population"
            print("PASS | withheld official quality remains a ready snapshot; identical static source guidance")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
