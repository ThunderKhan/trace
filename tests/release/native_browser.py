"""Inspect the real installed app and downloaded receipt using optional Chromium/Playwright.

Run with the installed native TRACE executable and an already approved private snapshot.
The browser artifacts are temporary; only aggregate evidence is printed.
"""
import argparse
import json
import os
from pathlib import Path
import socket
import statistics
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from playwright.sync_api import expect, sync_playwright


PRESET = {"diagnosisCode": "44054006", "ingredient": "metformin", "minAgeAtFirstUse": 18,
          "lab": {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "after"}}
METHOD = {"status": "passed", "method": "accepted-snapshot-query-equivalence-v1"}
WITHHELD = {"status": "withheld"}


def request(origin, endpoint, query=None):
    options = {} if query is None else {"data": json.dumps(query).encode(),
                                        "headers": {"Content-Type": "application/json"}}
    with urlopen(Request(origin + endpoint, **options), timeout=20) as response:
        assert response.headers["Cache-Control"] == "no-store"
        return json.load(response)


def receipt_matches(body, query):
    assert set(body) == {"status", "count", "receipt"} and body["status"] == "released"
    receipt = body["receipt"]
    assert set(receipt) == {
        "receiptVersion", "snapshotRef", "rulesVersion", "query", "count", "scope", "verification",
    }
    assert receipt["query"] == query and receipt["count"] == body["count"] >= 10
    assert receipt["verification"] == METHOD and receipt["receiptVersion"] == "1"
    assert receipt["rulesVersion"] == "trace-v2"
    return receipt


def displayed(body):
    if body["status"] == "released":
        return f"{body['count']} distinct patients."
    assert body == WITHHELD
    return "Withheld. No count is available."


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace-executable", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    args = parser.parse_args()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    env = {name: value for name, value in os.environ.items() if name.upper() != "PYTHONPATH"}
    server = subprocess.Popen(
        [str(args.trace_executable.resolve()), "serve", "--state-dir", str(args.state_dir.resolve()),
         "--port", str(port)], cwd=args.state_dir.resolve().parent, env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(160):
            if server.poll() is not None:
                raise RuntimeError("native server stopped")
            try:
                if request(origin, "/health") == {"status": "ready"}:
                    break
            except (URLError, TimeoutError):
                pass
            time.sleep(0.25)
        else:
            raise RuntimeError("native server not ready")
        quality = request(origin, "/quality")
        assert quality["verification"] == "passed"
        preset = request(origin, "/query/verified", PRESET)
        expected_receipt = receipt_matches(preset, PRESET)
        assert request(origin, "/query", PRESET) == {"status": "released", "count": preset["count"]}
        equivalent = {**PRESET, "lab": {**PRESET["lab"], "threshold": "5.700"}}
        assert request(origin, "/query/verified", equivalent) == preset
        diagnosis = {"diagnosisCode": "44054006"}
        alternate = request(origin, "/query/verified", diagnosis)
        receipt_matches(alternate, diagnosis)
        assert request(origin, "/query", diagnosis) == {"status": "released", "count": alternate["count"]}
        for endpoint in ("/query", "/query/verified"):
            assert request(origin, endpoint, {"ingredient": "unrecognized"}) == WITHHELD
            assert request(origin, endpoint, {**PRESET, "lab": {**PRESET["lab"], "threshold": "999999"}}) == WITHHELD
        try:
            request(origin, "/query/verified", {"patient": "TEST_ONLY_PRIVATE_CANARY"})
        except HTTPError as e:
            assert e.code == 422 and json.load(e) == {"status": "invalid"}
        else:
            raise AssertionError("invalid query unexpectedly accepted")

        # Measure actual released/withheld API queries with no patient membership emitted.
        lab = {**PRESET["lab"], "timing": "any"}
        queries = [
            PRESET, diagnosis, {"ingredient": "metformin"}, {"lab": lab},
            {"diagnosisCode": "44054006", "lab": lab},
            {"ingredient": "metformin", "lab": {**lab, "timing": "before"}},
            {"ingredient": "metformin", "lab": {**lab, "timing": "after"}},
        ]
        durations = []
        for query in queries:
            start = time.monotonic()
            body = request(origin, "/query/verified", query)
            durations.append((time.monotonic() - start) * 1000)
            if body == WITHHELD:
                assert request(origin, "/query", query) == WITHHELD
            else:
                receipt_matches(body, query)
                assert request(origin, "/query", query) == {"status": "released", "count": body["count"]}

        with sync_playwright() as playwright:
            chrome = os.environ.get("TRACE_CHROMIUM_PATH")
            browser = playwright.chromium.launch(headless=True, **({"executable_path": chrome} if chrome else {}))
            page = browser.new_page(viewport={"width": 1200, "height": 800}, accept_downloads=True)
            errors, external = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda req: external.append(req.url)
                    if not req.url.startswith((origin + "/", "blob:" + origin + "/")) else None)
            page.goto(origin)
            run = page.get_by_role("button", name="Run query", exact=True)
            def edit():
                page.get_by_role("link", name="Research", exact=True).click()
                page.get_by_role("link", name="Edit criteria").click()
                expect(page.locator("#builder-heading")).to_be_focused()
            download_button = page.locator("#download-receipt")
            result = page.locator("#query-result")
            expect(run).to_be_enabled(timeout=20000)
            page.get_by_role("link",name="Docs",exact=True).click()
            expect(page.locator("#verify-status")).to_contain_text("Passed", timeout=20000)
            page.get_by_role("link",name="Research",exact=True).click()
            expect(download_button).to_be_disabled()

            def run_and_download(expected):
                with page.expect_response(lambda r: r.url == origin + "/query/verified" and r.request.method == "POST",
                                          timeout=25000) as response:
                    run.click()
                assert response.value.status == 200 and response.value.json() == expected
                expect(result).to_have_text(displayed(expected), timeout=25000)
                expect(page.locator("#query-verification")).to_contain_text("exactly the same patients")
                expect(download_button).to_be_enabled()
                view = page.get_by_role("button", name="View research receipt")
                view.click()
                expect(page.get_by_role("dialog", name="Research receipt")).to_be_visible()
                shown_receipt = page.locator("#receipt-json").text_content()
                assert json.loads(shown_receipt) == expected["receipt"]
                page.keyboard.press("Escape")
                expect(page.locator("#receipt-json")).to_be_empty()
                expect(view).to_be_focused()
                download_button.focus()
                with page.expect_download() as pending:
                    page.keyboard.press("Enter")
                downloaded = pending.value
                assert downloaded.suggested_filename == "trace-research-receipt.json"
                assert Path(downloaded.path()).read_text(encoding="utf-8") == shown_receipt
                expect(download_button).to_be_focused()

            run_and_download(preset)
            assert preset["receipt"] == expected_receipt
            edit()
            page.locator("#ingredient").fill("unrecognized")
            expect(page.locator("#result-panel")).not_to_be_visible()
            expect(download_button).to_be_disabled()
            run.click()
            expect(result).to_have_text(displayed(WITHHELD), timeout=25000)
            expect(page.locator("#withheld-policy")).to_be_visible()
            expect(page.locator("#view-receipt")).not_to_be_visible()
            expect(page.locator("#receipt-json")).to_be_empty()
            expect(download_button).to_be_disabled()
            edit()
            page.get_by_role("button", name="Reset to official preset").click()
            page.locator("#include-medication").uncheck()
            page.locator("#include-lab").uncheck()
            run_and_download(alternate)
            edit()
            page.get_by_role("button", name="Reset to official preset").click()
            expect(download_button).to_be_disabled()
            page.locator("#lab-threshold").fill("NaN")
            run.click()
            expect(page.locator("#form-error")).not_to_be_empty()
            assert page.evaluate("localStorage.length") == 0
            assert page.evaluate("sessionStorage.length") == 0
            assert "TEST_ONLY_PRIVATE_CANARY" not in page.content()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            server.terminate()
            server.wait(timeout=20)
            page.get_by_role("link",name="Docs",exact=True).click()
            page.get_by_role("button", name="Refresh dataset status").click()
            expect(page.locator("#readiness")).to_contain_text("unavailable", ignore_case=True)
            expect(page.locator("#run-query")).to_be_disabled()
            expect(download_button).to_be_disabled()
            assert not errors and not external
            browser.close()
        print("Installed native API and Chromium receipt/download, alternate, suppression, stale, offline and privacy: PASS.")
        print("Public preset count:", preset["count"], "| source Verify:", quality["verification"])
        print("Seven receipt-bearing query shapes: median_ms", round(statistics.median(durations), 2),
              "| max_ms", round(max(durations), 2))
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=20)


if __name__ == "__main__":
    main()
