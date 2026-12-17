"""Run the actual entry pages at the GitHub Pages project prefix."""
import functools
import http.server
import os
from pathlib import Path
import re
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "/landau-v5/"


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path.startswith(PREFIX):
            return super().translate_path("/" + path[len(PREFIX):])
        return str(ROOT / ".not-a-published-route")

    def log_message(self, format, *args):
        pass


with http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0), functools.partial(Handler, directory=str(ROOT))
) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}{PREFIX}"
    engines = sys.argv[1:] or ["chromium", "webkit"]
    for engine in engines:
        chromium = os.getenv('LANDAU_CHROMIUM') if engine == 'chromium' else None
        options = {'executable_path': chromium, 'args': ['--no-sandbox','--disable-gpu']} if chromium else {}
        browser = getattr(pw, engine).launch(**options)
        try:
            validation = browser.new_page()
            validation.goto(base + "tests/reading.html", wait_until="load")
            validation.wait_for_function(
                r"/ (PASS|FAIL)($| )/.test(document.querySelector('#result').textContent)",
                timeout=120000,
            )
            report = validation.locator("#result").inner_text()
            assert report.endswith(" PASS") and " FAIL " not in report, report
            print(f"{engine}: {report}")
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto(base + "index.html#L0-01")
            page.locator("#paper").wait_for(state="visible")
            page.locator("#fullText").click()
            page.wait_for_url("**/sample/L0-01.html#s-L0-01-01")
            page.goto(base + "vol5/index.html")
            row = page.locator(".v5-toc-pair").nth(14)
            assert row.locator(".toc-item").get_attribute("href") == "L4-15.html"
            link = row.locator(".v5-toc-class")
            assert re.search(r"index[.]html\?courses=[a-f0-9]{12}#L4-15/ch3$", link.get_attribute("href") or "")
            link.click()
            page.wait_for_url(re.compile(r"/index[.]html\?courses=[a-f0-9]{12}#L4-15/ch3$"))
            page.locator("#slider").wait_for(state="visible")
            print(f"{engine}: direct lesson, native navigation and versioned fifth-volume route")
        finally:
            browser.close()
