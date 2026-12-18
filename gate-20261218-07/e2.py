"""E2 顶栏：178 页 aria-current / prev-next 对齐 / 390 无横溢与命中区。
另测 390 顶栏高与基线 9273399 的差值（顶栏高不变）。
"""
import asyncio
import json
import sys

from playwright.async_api import async_playwright

from lib import BASE, BASE_OLD, LESSONS, save

PROBE = r"""
() => {
  const code = (location.pathname.match(/(L\d+-\d+)\.html/) || [])[1];
  const bar = document.querySelector('.topbar');
  const nav = bar && bar.querySelector('.topnav');
  const cur = nav && nav.querySelector('[data-ld-lesson="current"]');
  const src = document.querySelector('.lesson-nav');
  let sp = null, sn = null;
  if (src) {
    for (const a of src.querySelectorAll('a[href]')) {
      const cls = a.className || '';
      if (/(?:^|\s)next(?:\s|$)/.test(cls)) { if (!sn) sn = a; }
      else if (!sp) sp = a;
    }
  }
  const same = (role, s) => {
    const t = nav && nav.querySelector('[data-ld-lesson="' + role + '"]');
    if (!s) return !!t && t.tagName === 'SPAN' && !t.getAttribute('href');
    return !!t && t.tagName === 'A' && t.getAttribute('href') === s.getAttribute('href');
  };
  const box = cur ? cur.getBoundingClientRect() : null;
  return {
    code,
    curCount: nav ? nav.querySelectorAll('a[aria-current="page"]').length : -1,
    text: cur ? cur.textContent.trim() : null,
    curHref: cur ? cur.getAttribute('href') : null,
    prev: same('prev', sp), next: same('next', sn),
    prevExists: !!sp, nextExists: !!sn,
    barH: bar ? +bar.getBoundingClientRect().height.toFixed(2) : null,
    barSW: bar ? bar.scrollWidth : null, barCW: bar ? bar.clientWidth : null,
    docSW: document.documentElement.scrollWidth,
    docCW: document.documentElement.clientWidth,
    box: box ? {w: +box.width.toFixed(1), h: +box.height.toFixed(1)} : null,
  };
}
"""


async def worker(browser, queue, viewport, base, results, order):
    ctx = await browser.new_context(viewport=viewport)
    pg = await ctx.new_page()
    pg.set_default_timeout(15000)
    while True:
        try:
            rel = queue.get_nowait()
        except asyncio.QueueEmpty:
            break
        try:
            await pg.goto(base + rel, wait_until="domcontentloaded")
            try:
                await pg.wait_for_selector(".topnav [data-ld-lesson='current']", timeout=2500)
            except Exception:
                pass
            await pg.wait_for_timeout(40)
            r = await pg.evaluate(PROBE)
        except Exception as e:
            r = {"error": f"{type(e).__name__}: {str(e)[:160]}"}
        r["page"] = rel
        results[rel] = r
        order.append(rel)
    await ctx.close()


async def retry_errors(browser, results, viewport, base):
    bad = [p for p, r in results.items() if r.get("error")]
    if not bad:
        return
    ctx = await browser.new_context(viewport=viewport)
    pg = await ctx.new_page()
    pg.set_default_timeout(25000)
    for rel in bad:
        for attempt in range(2):
            try:
                await pg.goto(base + rel, wait_until="commit")
                await pg.wait_for_selector(".topnav [data-ld-lesson='current']", timeout=5000)
                await pg.wait_for_timeout(60)
                r = await pg.evaluate(PROBE)
                r["page"] = rel
                r["retried"] = attempt + 1
                results[rel] = r
                break
            except Exception as e:
                await pg.wait_for_timeout(300)
                results[rel] = {"page": rel, "error": f"{type(e).__name__}: {str(e)[:160]}", "retried": attempt + 1}
    await ctx.close()


async def scan(browser, pages, viewport, base):
    q = asyncio.Queue()
    for p in pages:
        q.put_nowait(p)
    results, order = {}, []
    await asyncio.gather(*[worker(browser, q, viewport, base, results, order) for _ in range(4)])
    await retry_errors(browser, results, viewport, base)
    return results


async def main():
    out = {"new": {}, "base390": {}, "aggregate": {}}
    async with async_playwright() as p:
        for bn in ("chromium", "firefox"):
            browser = await getattr(p, bn).launch()
            r1280 = await scan(browser, LESSONS, {"width": 1280, "height": 800}, BASE)
            print(bn, "1280 errors", len([r for r in r1280.values() if r.get("error")]), flush=True)
            r390 = await scan(browser, LESSONS, {"width": 390, "height": 844}, BASE)
            print(bn, "390 errors", len([r for r in r390.values() if r.get("error")]), flush=True)
            b390 = await scan(browser, LESSONS, {"width": 390, "height": 844}, BASE_OLD)
            print(bn, "base390 errors", len([r for r in b390.values() if r.get("error")]), flush=True)
            out["new"][bn] = {"1280": r1280, "390": r390}
            out["base390"][bn] = b390

            bad_cur, bad_align, bad390, bad_h, errs = [], [], [], [], []
            for rel in LESSONS:
                a, b, c = r1280.get(rel, {}), r390.get(rel, {}), b390.get(rel, {})
                if a.get("error") or b.get("error"):
                    errs.append({"page": rel, "a": a.get("error"), "b": b.get("error")})
                    continue
                if a.get("curCount") != 1 or a.get("text") != a.get("code") or a.get("curHref") != a.get("code", "") + ".html":
                    bad_cur.append({"page": rel, **{k: a.get(k) for k in ("code", "curCount", "text", "curHref")}})
                if not a.get("prev") or not a.get("next"):
                    bad_align.append({"page": rel, "prev": a.get("prev"), "next": a.get("next"),
                                      "prevExists": a.get("prevExists"), "nextExists": a.get("nextExists")})
                if (b.get("docSW", 0) > b.get("docCW", 0) or b.get("barSW", 0) > b.get("barCW", 0)
                        or not b.get("box") or b["box"]["w"] < 24 or b["box"]["h"] < 44):
                    bad390.append({"page": rel, **{k: b.get(k) for k in ("docSW", "docCW", "barSW", "barCW", "box")}})
                if c.get("barH") is not None and b.get("barH") is not None and abs(c["barH"] - b["barH"]) > 0.5:
                    bad_h.append({"page": rel, "new": b["barH"], "base": c["barH"]})
            out["aggregate"][bn] = {
                "pages": len(LESSONS), "evaluated": len(LESSONS) - len(errs),
                "error_pages": errs,
                "bad_aria_text": bad_cur,
                "bad_prevnext": bad_align,
                "bad_390": bad390,
                "topbar_height_changed": bad_h,
                "prevnext_aligned": len(LESSONS) - len(errs) - len(bad_align),
                "heights_390": sorted({b.get("barH") for b in r390.values() if b.get("barH")}),
                "heights_390_base": sorted({b.get("barH") for b in b390.values() if b.get("barH")}),
            }
            print(bn, json.dumps({k: (len(v) if isinstance(v, list) else v)
                                  for k, v in out["aggregate"][bn].items()}, ensure_ascii=False), flush=True)
            await browser.close()
    save("e2.json", out)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
