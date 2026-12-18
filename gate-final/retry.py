import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8899/"
E2JS = open("indep_b.py").read().split('E2JS = r"""')[1].split('"""')[0]
E4JS = """() => {const bar=document.querySelector('.topbar');
 const as=bar?[...bar.querySelectorAll('a[href$="progress.html"]')]:[];
 const a=as[0],r=a?a.getBoundingClientRect():null;
 return {n:as.length,name:a?(a.getAttribute('aria-label')||a.innerText).trim():null,
 box:r?{w:+r.width.toFixed(1),h:+r.height.toFixed(1)}:null};}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.set_default_timeout(30000)
    e2 = {}
    for rel in ["vol4/L3-19.html", "vol4/L3-20.html", "vol4/L3-21.html", "vol4/L3-22.html", "vol4/L3-23.html"]:
        pg.goto(BASE + rel, wait_until="commit")
        pg.wait_for_selector(".topnav [data-ld-lesson='current']", timeout=8000)
        pg.wait_for_timeout(80)
        e2[rel] = pg.evaluate(E2JS)
        print("E2", rel, e2[rel], flush=True)
    e4 = {}
    for rel in ["vol8/L7-04.html", "vol8/L7-07.html", "vol8/L7-08.html", "vol8/L7-09.html",
                "vol8/L7-10.html", "search.html", "symbols.html", "progress.html", "notes/manage.html"]:
        pg.goto(BASE + rel, wait_until="commit")
        pg.wait_for_timeout(700)
        e4[rel] = pg.evaluate(E4JS)
        print("E4", rel, e4[rel], flush=True)
    json.dump({"e2": e2, "e4": e4}, open("retry.json", "w"), ensure_ascii=False, indent=1)
    b.close()
