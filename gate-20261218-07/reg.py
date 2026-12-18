"""回归：progress CLS ×10 冷加载、文档总高 vs 9273399、禁用 JS、390 四条失败路径。"""
import json
import statistics
import sys

from playwright.sync_api import sync_playwright

from lib import BASE, BASE_OLD, save, track

HEIGHT_PAGES = ["sample/L0-01.html", "vol4/L3-08.html", "vol8/L7-07.html"]
NOJS_PAGES = ["sample/L0-01.html", "search.html", "symbols.html", "progress.html",
              "notes/manage.html", "index.html"]

CLS_INIT = r"""
window.__cls = null;
window.__clsSupported = !!(window.PerformanceObserver && PerformanceObserver.supportedEntryTypes
  && PerformanceObserver.supportedEntryTypes.indexOf('layout-shift') >= 0);
if (window.__clsSupported) {
  window.__cls = 0;
  try {
    new PerformanceObserver(function (l) {
      for (var e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value;
    }).observe({type: 'layout-shift', buffered: true});
  } catch (e) { window.__clsSupported = false; }
}
"""


def cls(browser, bn):
    out = {}
    for width, height, base_med, base_worst in ((1280, 800, 0.0095, 0.0678), (390, 844, 0.0115, 0.0213)):
        vals, supported = [], True
        for _ in range(10):
            ctx = browser.new_context(viewport={"width": width, "height": height})
            pg = ctx.new_page()
            pg.add_init_script(CLS_INIT)
            pg.goto(BASE + "progress.html", wait_until="load")
            pg.wait_for_timeout(2400)
            v = pg.evaluate("()=>({v:window.__cls,s:window.__clsSupported})")
            ctx.close()
            supported = supported and bool(v["s"])
            if v["v"] is not None:
                vals.append(round(v["v"], 4))
        med = round(statistics.median(vals), 4) if vals else None
        worst = max(vals) if vals else None
        out[str(width)] = {"supported": supported, "runs": vals, "median": med, "worst": worst,
                           "thresholds": [base_med, base_worst],
                           "pass": (supported and med is not None and med <= base_med and worst <= base_worst)}
        print(f"CLS {bn} {width}: supported={supported} median={med} worst={worst} "
              f"base={base_med}/{base_worst} pass={out[str(width)]['pass']}", flush=True)
    return out


def heights(browser, bn):
    out = []
    for width, height in ((1280, 800), (390, 844)):
        for rel in HEIGHT_PAGES:
            row = {"browser": bn, "width": width, "page": rel}
            for label, base in (("new", BASE), ("old", BASE_OLD)):
                ctx = browser.new_context(viewport={"width": width, "height": height})
                pg = ctx.new_page()
                pg.goto(base + rel, wait_until="load")
                pg.wait_for_timeout(900)
                row[label] = pg.evaluate(
                    "()=>({doc:document.documentElement.scrollHeight,body:document.body.scrollHeight,"
                    "bar:document.querySelector('.topbar')?+document.querySelector('.topbar').getBoundingClientRect().height.toFixed(2):null})")
                ctx.close()
            row["delta"] = row["new"]["doc"] - row["old"]["doc"]
            row["pass"] = row["delta"] == 0
            out.append(row)
            print(f'HEIGHT {bn} {width} {rel}: new={row["new"]["doc"]} old={row["old"]["doc"]} '
                  f'delta={row["delta"]} bar={row["old"]["bar"]}->{row["new"]["bar"]}', flush=True)
    return out


def nojs(browser, bn):
    out = []
    for width, height in ((390, 844), (1280, 800)):
        ctx = browser.new_context(viewport={"width": width, "height": height}, java_script_enabled=False)
        pg = ctx.new_page()
        for rel in NOJS_PAGES:
            pg.goto(BASE + rel, wait_until="load")
            pg.wait_for_timeout(150)
            r = pg.evaluate(
                """()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth,
                text:(document.body.innerText||'').replace(/\\s+/g,' ').trim().length,
                h1:document.querySelectorAll('h1').length,
                h2:document.querySelectorAll('h2').length,
                meta:document.getElementById('meta')?document.getElementById('meta').textContent:null,
                noscript:document.querySelectorAll('noscript').length,
                gloss:!!document.querySelector('.gloss-panel'),
                sections:!!document.querySelector('.top-sections'),
                progressLinks:document.querySelectorAll('a[href$="progress.html"]').length})"""
            )
            r.update({"browser": bn, "width": width, "page": rel})
            if rel == "sample/L0-01.html":
                r["ok"] = r["h1"] == 1 and r["h2"] >= 5 and r["text"] > 2000
            elif rel == "search.html":
                r["ok"] = "178" in (r["meta"] or "") and "1280" in (r["meta"] or "") and r["text"] > 80
            else:
                r["ok"] = r["text"] > 120 and r["h1"] == 1
            r["overflow"] = max(0, r["sw"] - r["cw"])
            out.append(r)
            print(f'NOJS {bn} {width} {rel}: text={r["text"]} ovf={r["overflow"]} h1={r["h1"]} '
                  f'meta={bool(r["meta"])} progress={r["progressLinks"]} ok={r["ok"]}', flush=True)
        ctx.close()
    return out


def failures_390(browser, bn):
    out = []
    # 1 搜索空态
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.goto(BASE + "search.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    pg.fill("#q", "zzzz不存在zzzz")
    pg.wait_for_timeout(500)
    r = pg.evaluate(
        """()=>{const e=document.querySelector('.sr-empty'),b=e?e.getBoundingClientRect():null;
        return {text:e?e.textContent:'',h:b?+b.height.toFixed(1):0,
        sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};}""")
    r.update({"path": "search-empty", "ok": bool(r["text"]) and r["h"] > 0 and r["sw"] <= r["cw"]})
    out.append(r)
    ctx.close()

    # 2 符号空态
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.goto(BASE + "symbols.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    pg.fill("#sym-search", "zzzz不存在zzzz")
    pg.wait_for_timeout(300)
    r = pg.evaluate(
        """()=>{const e=document.querySelector('.sym-empty'),b=e?e.getBoundingClientRect():null;
        return {text:e?e.textContent:'',h:b?+b.height.toFixed(1):0,
        sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};}""")
    r.update({"path": "symbols-empty", "ok": bool(r["text"]) and r["h"] > 0 and r["sw"] <= r["cw"]})
    out.append(r)
    ctx.close()

    # 3 搜索索引失败
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    flag = {"block": True}

    def h(route):
        if flag["block"]:
            route.abort()
        else:
            route.continue_()
    ctx.route("**/data/search-index.js", h)
    pg = ctx.new_page()
    pg.goto(BASE + "search.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(400)
    pg.fill("#q", "光速")
    pg.wait_for_timeout(700)
    r = pg.evaluate(
        """()=>{const b=document.querySelector('.sr-retry'),bb=b?b.getBoundingClientRect():null;
        const e=document.querySelector('.sr-empty');
        return {text:e?e.textContent:'',btn:b?b.textContent:null,
        box:bb?{w:+bb.width.toFixed(1),h:+bb.height.toFixed(1)}:null,
        sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};}""")
    r["ok"] = bool(r["text"]) and r["box"] and r["box"]["w"] >= 24 and r["box"]["h"] >= 24 and r["sw"] <= r["cw"]
    r["path"] = "search-index-error"
    out.append(r)
    ctx.close()

    # 4 progress manifest 失败
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.route("**/notes/data/manifest.js", lambda route: route.abort())
    pg = ctx.new_page()
    pg.goto(BASE + "progress.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(900)
    r = pg.evaluate(
        """()=>{const b=document.querySelector('.prog-retry'),bb=b?b.getBoundingClientRect():null;
        const e=document.querySelector('#prog .prog-empty');
        return {text:e?e.textContent:'',btn:b?b.textContent:null,
        box:bb?{w:+bb.width.toFixed(1),h:+bb.height.toFixed(1)}:null,focus:document.activeElement===b,
        sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};}""")
    r["ok"] = bool(r["text"]) and r["box"] and r["box"]["w"] >= 24 and r["box"]["h"] >= 24 and r["sw"] <= r["cw"]
    r["path"] = "progress-manifest-error"
    out.append(r)
    ctx.close()
    for x in out:
        x["browser"] = bn
        print(f'FAILPATH {bn} 390 {x["path"]}: ok={x["ok"]} '
              f'text={str(x["text"])[:40]!r} box={x.get("box")} ovf={x["sw"] - x["cw"]}', flush=True)
    return out


def main():
    out = {"cls": {}, "heights": {}, "nojs": {}, "failpaths": {}}
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            browser = getattr(p, bn).launch()
            out["cls"][bn] = cls(browser, bn)
            out["heights"][bn] = heights(browser, bn)
            out["nojs"][bn] = nojs(browser, bn)
            out["failpaths"][bn] = failures_390(browser, bn)
            browser.close()
    save("reg.json", out)
    print("saved reg.json")


if __name__ == "__main__":
    sys.exit(main())
