import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8899/"
with sync_playwright() as p:
    for bname in ("chromium", "firefox"):
        b = getattr(p, bname).launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 800})
        pg = ctx.new_page()
        errs, reqs, fails = [], [], []
        pg.on("console", lambda m: errs.append((m.type, m.text[:200])) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(("pageerror", str(e)[:200])))
        pg.on("request", lambda r: reqs.append(r.url))
        pg.on("requestfailed", lambda r: fails.append((r.url, r.failure)))
        pg.goto(BASE + "sample/L0-01.html", wait_until="load")
        pg.wait_for_timeout(800)
        data = pg.evaluate("""()=>{
          const q=s=>document.querySelector(s);
          const nav=q('.topnav');
          return {title:document.title, h1:document.querySelectorAll('h1').length,
            sw:document.documentElement.scrollWidth, cw:document.documentElement.clientWidth,
            barH:q('.topbar')?.getBoundingClientRect().height,
            navItems:[...nav.querySelectorAll('[data-ld-lesson]')].map(a=>[a.tagName,a.textContent,a.getAttribute('href'),a.getAttribute('aria-current')]),
            sections:!!q('.top-sections'), secItems:document.querySelectorAll('.top-sections-panel a').length,
            h2:document.querySelectorAll('article.lesson h2[id]').length,
            progressLinks:[...document.querySelectorAll('a[href$="progress.html"]')].map(a=>a.textContent.trim()),
            terms:document.querySelectorAll('.term').length,
            readbar:q('.readbar i')?getComputedStyle(q('.readbar i')).height:null,
            ext:[...document.querySelectorAll('[src],[href]')].map(e=>e.src||e.href).filter(u=>u&&!u.startsWith(location.origin)&&!u.startsWith('data:')&&!u.startsWith('javascript:')).length};
        }""")
        ext = [u for u in reqs if not u.startswith(BASE) and not u.startswith("data:")]
        print(bname, json.dumps(data, ensure_ascii=False))
        print(" errors", errs)
        print(" failed", fails[:5], "n", len(fails))
        print(" external", ext)
        ctx.close(); b.close()
