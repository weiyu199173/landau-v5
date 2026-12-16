#!/usr/bin/env python3
"""Exercise an authored numeric, multiple-choice and ordering task in Pages paths."""
import os
import runpy
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

smoke = runpy.run_path(str(Path(__file__).with_name("integration-smoke.py")), run_name="v5smoke")
launcher = os.getenv("LANDAU_CHROMIUM")
kwargs = {"executable_path": launcher, "args": ["--no-sandbox", "--disable-gpu"]} if launcher else {}

with smoke["host"]() as url, sync_playwright() as p:
    browser = p.chromium.launch(**kwargs)
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url + "#L0-08")
    shortcut = page.locator(".v5-sectionLink")
    expect(shortcut).to_have_text("逐节互动练习 · 6 道")
    shortcut.click()
    expect(page.locator("#v5-authored-L0-08")).to_be_focused()

    def item(n):
        entry = page.locator(f'[data-authored-anchor="s-L0-08-{n}"]')
        entry.locator("summary").first.click()
        return entry

    numeric = item("01")
    expect(numeric.locator('details')).not_to_be_visible()
    numeric.locator("input").fill("2.0")
    numeric.get_by_role("button", name="核对作答").click()
    expect(numeric.locator('p[role=status]')).to_contain_text("还没算对")
    numeric.locator("input").fill("２．４")
    numeric.get_by_role("button", name="核对作答").click()
    expect(numeric.locator('p[role=status]')).to_contain_text("答对了")
    expect(numeric.locator('details')).to_be_visible()

    mult = item("05")
    for i in (0, 2):
        mult.locator('[type=checkbox]').nth(i).check()
    mult.get_by_role("button", name="核对作答").click()
    expect(mult.locator('p[role=status]')).to_contain_text("答对了")

    order = item("04")
    for i,v in enumerate((1,3,2,0)):
        order.locator('select').nth(i).select_option(str(v))
    order.get_by_role("button", name="核对作答").click()
    expect(order.locator('p[role=status]')).to_contain_text("答对了")
    expect(page.locator(".v5-sectionChecks > p[role=status]")).to_contain_text("3/6")
    assert not errors, "\n".join(errors)
    print("PASS 390×844 · section practice, valid/invalid numeric, multi and order, accessible feedback")
    browser.close()
