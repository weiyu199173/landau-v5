"""对比度基线（关闭过渡后测最终配色）：8 页 × 双宽 × 双引擎 × 夜/日。"""
import json
import sys

from playwright.sync_api import sync_playwright

from lib import BASE, PAGES, CONTRAST_JS, save

KILL = "*,*::before,*::after{transition:none!important;animation:none!important}"


def main():
    out = []
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            b = getattr(p, bn).launch()
            for width, height in ((1280, 800), (390, 844)):
                for page_path in PAGES:
                    ctx = b.new_context(viewport={"width": width, "height": height})
                    pg = ctx.new_page()
                    pg.goto(BASE + page_path, wait_until="load")
                    pg.add_style_tag(content=KILL)
                    pg.wait_for_timeout(700)
                    dark = pg.evaluate(CONTRAST_JS)
                    pg.evaluate("""()=>{ if(window.LabTheme) window.LabTheme.setMode('light');
                      else { const b=document.querySelector('.theme-toggle'); if(b) b.click(); } }""")
                    pg.wait_for_timeout(700)
                    pg.add_style_tag(content=KILL)
                    light = pg.evaluate(CONTRAST_JS)
                    mode = pg.evaluate("()=>document.documentElement.getAttribute('data-mode')")
                    bg = pg.evaluate("()=>getComputedStyle(document.documentElement).backgroundColor")
                    reachable = mode == "light" and bg not in ("rgb(5, 8, 14)", "rgba(0, 0, 0, 0)")
                    rec = {"browser": bn, "width": width, "page": page_path, "mode_light": mode,
                           "bg_light": bg, "light_reachable": reachable, "dark": dark, "light": light}
                    out.append(rec)
                    print(f'{bn:8} {width:4} {page_path:20} mode={mode} '
                          f'night v={dark["violations"]} min={dark["min"]["ratio"]} un={dark["unmeasured"]} | '
                          f'light v={light["violations"]} min={light["min"]["ratio"]} un={light["unmeasured"]}',
                          flush=True)
                    ctx.close()
            b.close()
    save("contrast.json", out)


if __name__ == "__main__":
    sys.exit(main())
