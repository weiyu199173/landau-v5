"""E4 进度入口覆盖（运行时 ≥182 页）与 progress 失败重试。"""
import asyncio
import glob
import json
import re
import sys

from playwright.async_api import async_playwright

from lib import BASE, LESSONS, REPO, save

UNIVERSE = LESSONS + ["index.html", "search.html", "symbols.html", "progress.html", "notes/manage.html"]

LINK = r"""
() => {
  const bar = document.querySelector('.topbar');
  const as = bar ? [...bar.querySelectorAll('a[href$="progress.html"]')] : [];
  const a = as[0], r = a ? a.getBoundingClientRect() : null;
  const tools = bar ? bar.querySelector('.top-tools') : null;
  const panel = bar ? [...bar.querySelectorAll('.top-tools-panel a[href$="progress.html"]')] : [];
  return {n: as.length, name: a ? (a.getAttribute('aria-label') || a.textContent).trim() : null,
          box: r ? {w: +r.width.toFixed(1), h: +r.height.toFixed(1)} : null,
          tools: !!tools, toolsOpen: tools ? tools.open : null,
          panelN: panel.length,
          barSW: bar ? bar.scrollWidth : null, barCW: bar ? bar.clientWidth : null,
          docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth};
}
"""


async def worker(browser, queue, viewport, results):
    ctx = await browser.new_context(viewport=viewport)
    pg = await ctx.new_page()
    while True:
        try:
            rel = queue.get_nowait()
        except asyncio.QueueEmpty:
            break
        try:
            await pg.goto(BASE + rel, wait_until="domcontentloaded", timeout=20000)
            await pg.wait_for_timeout(500)
            if viewport["width"] < 760:
                if await pg.locator(".top-tools > summary").count():
                    await pg.locator(".top-tools > summary").first.click()
                    await pg.wait_for_timeout(150)
            r = await pg.evaluate(LINK)
            if viewport["width"] < 760 and r["panelN"]:
                r["n"] = r["panelN"]
                a = await pg.evaluate(
                    """()=>{const a=document.querySelector('.top-tools-panel a[href$="progress.html"]');
                    const r=a?a.getBoundingClientRect():null;
                    return {name:a?(a.getAttribute('aria-label')||a.textContent).trim():null,
                            box:r?{w:+r.width.toFixed(1),h:+r.height.toFixed(1)}:null};}"""
                )
                r.update(a)
        except Exception as e:
            r = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
        r["page"] = rel
        results[rel] = r
    await ctx.close()


async def scan(browser, viewport):
    q = asyncio.Queue()
    for p in UNIVERSE:
        q.put_nowait(p)
    results = {}
    await asyncio.gather(*[worker(browser, q, viewport, results) for _ in range(6)])
    return results


def static_cov():
    from pathlib import Path
    rows = {}
    for p in glob.glob(str(REPO / "**" / "*.html"), recursive=True):
        rel = str(Path(p).relative_to(REPO))
        t = open(p, encoding="utf-8", errors="ignore").read()
        if re.search(r'href="[^"]*progress\.html"', t):
            rows[rel] = len(re.findall(r'href="[^"]*progress\.html"', t))
    return {"pages": len(rows), "detail": rows}


async def retry(browser, width, height):
    out = {}
    ctx = await browser.new_context(viewport={"width": width, "height": height})
    flag = {"block": True}

    async def handler(route):
        if flag["block"]:
            await route.abort()
        else:
            await route.continue_()

    await ctx.route("**/notes/data/manifest.js", handler)
    pg = await ctx.new_page()
    await pg.goto(BASE + "progress.html", wait_until="domcontentloaded")
    await pg.wait_for_timeout(900)
    out["blocked"] = await pg.evaluate(
        """()=>{const b=document.querySelector('#prog .prog-retry'),r=b?b.getBoundingClientRect():null;
        return {n:document.querySelectorAll('#prog .prog-retry').length,focus:document.activeElement===b,
        box:r?{w:+r.width.toFixed(1),h:+r.height.toFixed(1)}:null,
        msg:(document.querySelector('#prog .prog-empty')||{}).textContent||'',
        sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};}"""
    )
    flag["block"] = False
    await pg.click("#prog .prog-retry")
    try:
        await pg.wait_for_function("()=>document.querySelectorAll('#prog .prow').length===178", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    out["recovered"] = await pg.evaluate(
        """()=>({rows:document.querySelectorAll('#prog .prow').length,
        retry:document.querySelectorAll('.prog-retry').length,
        focus:document.activeElement?document.activeElement.tagName:null,
        sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth,
        busy:document.getElementById('prog').getAttribute('aria-busy')})"""
    )
    await ctx.close()
    return out


async def main():
    out = {"static": static_cov(), "runtime": {}, "aggregate": {}, "retry": {}}
    print("static", out["static"]["pages"], flush=True)
    async with async_playwright() as p:
        for bn in ("chromium", "firefox"):
            browser = await getattr(p, bn).launch()
            r1280 = await scan(browser, {"width": 1280, "height": 800})
            r390 = await scan(browser, {"width": 390, "height": 844})
            out["runtime"][bn] = {"1280": r1280, "390": r390}
            bad, covered = [], 0
            for rel in UNIVERSE:
                r = r1280.get(rel, {})
                ok = (r.get("n") == 1 and r.get("name") and "进度" in r["name"] and r.get("box")
                      and r["box"]["w"] >= 24 and r["box"]["h"] >= 24)
                covered += bool(ok)
                if not ok:
                    bad.append(r)
            bad390 = []
            for rel in UNIVERSE:
                r = r390.get(rel, {})
                ok = (r.get("n") == 1 and r.get("name") and "进度" in r["name"] and r.get("box")
                      and r["box"]["w"] >= 24 and r["box"]["h"] >= 24
                      and r.get("barSW", 0) <= r.get("barCW", 0)
                      and r.get("docSW", 0) <= r.get("docCW", 0))
                if not ok:
                    bad390.append(r)
            out["aggregate"][bn] = {"universe": len(UNIVERSE), "covered_1280": covered,
                                    "bad_1280": bad, "bad_390": bad390}
            out["retry"][bn] = {}
            for width, height in ((1280, 800), (390, 844)):
                out["retry"][bn][str(width)] = await retry(browser, width, height)
                rr = out["retry"][bn][str(width)]
                print(bn, width, "blocked", rr["blocked"], "recovered", rr["recovered"], flush=True)
            print(bn, "covered", covered, "/", len(UNIVERSE), "bad1280", len(bad), "bad390", len(bad390), flush=True)
            browser.close()
    save("e4.json", out)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
