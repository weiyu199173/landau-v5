#!/usr/bin/env python3
"""Exercise the visible V5 scene surface on the Pages project subpath."""
import os
import re
import runpy
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

smoke = runpy.run_path(str(Path(__file__).with_name("integration-smoke.py")), run_name="v5smoke")
launcher = os.getenv("LANDAU_CHROMIUM")
kwargs = {"executable_path": launcher, "args": ["--no-sandbox", "--disable-gpu"]} if launcher else {}
volumes = ["sample", *(f"vol{i}" for i in range(2, 9))]
utilities = ("search.html", "symbols.html", "progress.html", "notes/manage.html", "foundation.html", "spec.html")


def open_page(page, url, path):
    response = page.goto(url + path, wait_until="load")
    assert (response is None and path.startswith("#")) or (response and response.status == 200), path


def no_page_overflow(page, path):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), path


with smoke["host"]() as url, sync_playwright() as p:
    browser = p.chromium.launch(**kwargs)
    for width, height in ((1440, 900), (390, 844), (320, 568)):
        page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        for path in utilities:
            open_page(page, url, path)
            expect(page.locator(".observatory-banner")).to_be_visible()
            no_page_overflow(page, path)
            if path == "search.html":
                page.locator("#q").fill("光速")
                first = page.locator("a.sr-item[data-v5-card=orbit]").first
                expect(first).to_be_visible()
                first.click()
                assert re.search(r"/L[0-7]-\d{2}\.html", page.url)
            if path == "progress.html":
                expect(page.locator(".prog-vol[data-v5-card=quiet]")).to_have_count(8)
        for path in ("sample/L0-08.html", "vol2/L1-14.html", "vol4/L3-07.html", "vol6/L5-02.html", "vol8/L7-10.html"):
            open_page(page, url, path)
            shown = page.locator(".lesson-head").evaluate("(box) => getComputedStyle(box, '::before').backgroundImage")
            expected_prefix = url + "v4/scenes/"
            assert expected_prefix in shown, (path, shown)
            art = re.search(r'url\("([^"]+)"\)', shown).group(1)
            assert page.request.get(art).ok, art
            no_page_overflow(page, path)
        open_page(page, url, "symbols.html")
        page.locator(".theme-toggle").click()
        expect(page.locator("html")).to_have_attribute("data-mode", "light")
        expect(page.locator(".observatory-banner")).to_be_hidden()
        assert not errors, errors
        page.close()
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    for volume in volumes:
        open_page(page, url, volume + "/index.html")
        expect(page.locator(".premiere")).to_be_visible()
        expect(page.locator(".toc-item[data-v5-card]").first).to_be_attached()
        no_page_overflow(page, volume)
    open_page(page, url, "#L0-08")
    expect(page.locator("#paper .lab[data-v5-card]").first).to_be_attached()
    no_page_overflow(page, "#L0-08")
    open_page(page, url, "#me")
    expect(page.locator("#me [data-v5-card]").first).to_be_attached()
    no_page_overflow(page, "#me")
    fallback = browser.new_page(java_script_enabled=False, viewport={"width": 390, "height": 844})
    open_page(fallback, url, "vol5/index.html")
    expect(fallback.locator("main.cover h1")).to_be_visible()
    assert fallback.locator(".toc-item").first.get_attribute("href").endswith(".html")
    no_page_overflow(fallback, "vol5 no JS")
    print("PASS scene system · three widths, six utilities, eight volumes, five reader types, classroom, learning, JS-off cover")
    browser.close()
