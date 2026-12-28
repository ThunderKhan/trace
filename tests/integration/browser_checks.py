"""Exercise the actual native server and static frontend (optional Playwright + Chromium).

Run from the repository root with an already approved state directory:
TRACE_PYTHON=<locked Python executable> python tests/integration/browser_checks.py --state-dir <private-dir>
"""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

from playwright.sync_api import expect, sync_playwright


PRESET = {"diagnosisCode": "44054006", "ingredient": "metformin", "minAgeAtFirstUse": 18,
          "lab": {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "after"}}


def request(origin, path, query=None):
    args = {} if query is None else {"data": json.dumps(query).encode(),
                                     "headers": {"Content-Type": "application/json"}}
    with urlopen(Request(origin + path, **args), timeout=10) as response:
        return json.load(response)


def expected_text(body):
    if body.get("status") == "released":
        assert isinstance(body["count"], int) and body["count"] >= 10
        return f"{body['count']} distinct patients."
    assert body == {"status": "withheld"}
    return "Withheld. No count is available."


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-dir", type=Path, required=True)
    args = parser.parse_args()
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    repo = Path(__file__).resolve().parents[2]
    env = dict(os.environ, PYTHONPATH=str(repo / "src"), PYTHONDONTWRITEBYTECODE="1")
    server = subprocess.Popen(
        [os.environ.get("TRACE_PYTHON", sys.executable), "-m", "trace_clinical", "serve",
         "--state-dir", str(args.state_dir), "--port", str(port)],
        cwd=repo, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(120):
            if server.poll() is not None:
                raise RuntimeError("native server stopped unexpectedly")
            try:
                if request(origin, "/health") == {"status": "ready"}:
                    break
            except (URLError, TimeoutError):
                pass
            time.sleep(0.25)
        else:
            raise RuntimeError("native server not ready")
        preset = request(origin, "/query", PRESET)
        alternate = request(origin, "/query", {"diagnosisCode": "44054006"})
        quality = request(origin, "/quality")
        assert quality["verification"] in ("passed", "withheld")
        with sync_playwright() as playwright:
            executable = os.environ.get("TRACE_CHROMIUM_PATH")
            kwargs = {"executable_path": executable} if executable else {}
            browser = playwright.chromium.launch(headless=True, **kwargs)
            page = browser.new_page(viewport={"width": 1200, "height": 800})
            errors, external = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda req: external.append(req.url) if not req.url.startswith(origin + "/") else None)
            page.goto(origin)
            run = page.get_by_role("button", name="Run query", exact=True)
            def edit():
                page.get_by_role("link", name="Research", exact=True).click()
                page.get_by_role("link", name="Edit criteria").click()
                expect(page.locator("#builder-heading")).to_be_focused()
            result = page.locator("#query-result")
            expect(run).to_be_enabled()
            expect(page.locator("#scope")).to_have_text(quality["scope"])
            page.get_by_role("link",name="Verification",exact=True).click()
            expect(page.locator("#verify-status")).to_contain_text(quality["verification"], ignore_case=True)
            page.get_by_role("link",name="Research",exact=True).click()
            run.click()
            expect(result).to_have_text(expected_text(preset))
            edit()
            page.locator("#ingredient").fill("unknown ingredient")
            expect(page.locator("#result-panel")).not_to_be_visible()
            run.click()
            expect(result).to_have_text("Withheld. No count is available.")
            edit()
            page.get_by_role("button", name="Reset to official preset").click()
            page.locator("#include-medication").uncheck()
            page.locator("#include-lab").uncheck()
            run.click()
            expect(result).to_have_text(expected_text(alternate))
            edit()
            page.get_by_role("button", name="Reset to official preset").click()
            page.locator("#lab-threshold").fill("NaN")
            run.click()
            expect(page.locator("#form-error")).not_to_be_empty()
            assert page.evaluate("localStorage.length") == 0
            assert page.evaluate("sessionStorage.length") == 0
            assert "TEST_ONLY_PRIVATE_CANARY" not in page.content()
            assert "fixture-01" not in page.content()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            server.terminate()
            server.wait(timeout=15)
            page.get_by_role("link",name="Verification",exact=True).click()
            page.get_by_role("button", name="Refresh dataset status").click()
            expect(page.locator("#readiness")).to_contain_text("unavailable", ignore_case=True)
            expect(page.locator("#run-query")).to_be_disabled()
            expect(page.locator("#result-panel")).not_to_be_visible()
            assert not errors and not external
            browser.close()
        print("Actual native server + Chromium: preset, alternate, withheld, stale, invalid, offline, mobile and privacy checks passed.")
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=15)


if __name__ == "__main__":
    main()
