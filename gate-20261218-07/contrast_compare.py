"""对比度基线对照：当前分支 vs 9273399（1280，夜间/浅色，chromium）。"""
import json
import sys

from playwright.sync_api import sync_playwright

from lib import BASE, BASE_OLD, PAGES, CONTRAST_JS, save


def measure(pg, base, page_path, mode):
    pg.goto(base + page_path, wait_until="load")
    pg.wait_for_timeout(500)
    pg.evaluate("m=>window.LabTheme&&window.LabTheme.setMode(m)", mode)
    pg.wait_for_timeout(250)
    return pg.evaluate(CONTRAST_JS)


def main():
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for pg_path in PAGES:
            ctx = b.new_context(viewport={"width": 1280, "height": 800})
            pg = ctx.new_page()
            row = {"page": pg_path}
            for mode in ("night", "light"):
                row[mode] = {"new": measure(pg, BASE, pg_path, mode),
                             "old": measure(pg, BASE_OLD, pg_path, mode)}
                n, o = row[mode]["new"], row[mode]["old"]
                print(f'{pg_path:20} {mode:5} new v={n["violations"]} min={n["min"]["ratio"]} | '
                      f'old v={o["violations"]} min={o["min"]["ratio"]}', flush=True)
            out.append(row)
            ctx.close()
        b.close()
    save("contrast-compare.json", out)


if __name__ == "__main__":
    sys.exit(main())
