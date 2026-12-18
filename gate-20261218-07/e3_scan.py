"""E3 全量：178 页运行时段落条目数 = h2 数、href 对齐。"""
import asyncio
import json
import sys

from playwright.async_api import async_playwright

from lib import BASE, LESSONS, save

JS = r"""
() => {
  const h2 = [...document.querySelectorAll('article.lesson h2[id]')];
  const items = [...document.querySelectorAll('.top-sections-panel a')];
  return {h2: h2.length, n: items.length,
          okHref: items.every((a, i) => a.getAttribute('href') === '#' + h2[i].id &&
                                        a.getAttribute('data-ld-section') === h2[i].id),
          sec: !!document.querySelector('.top-sections')};
}
"""


async def worker(browser, q, res):
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
    pg = await ctx.new_page()
    while True:
        try:
            rel = q.get_nowait()
        except asyncio.QueueEmpty:
            break
        try:
            await pg.goto(BASE + rel, wait_until="domcontentloaded")
            await pg.wait_for_timeout(180)
            r = await pg.evaluate(JS)
        except Exception as e:
            r = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
        r["page"] = rel
        res[rel] = r
    await ctx.close()


async def main():
    q = asyncio.Queue()
    for p in LESSONS:
        q.put_nowait(p)
    res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await asyncio.gather(*[worker(b, q, res) for _ in range(5)])
        await b.close()
    bad = [r for r in res.values() if r.get("error") or not r.get("sec")
           or r.get("h2") != r.get("n") or not r.get("okHref")]
    total = sum(r.get("h2", 0) for r in res.values())
    print("pages", len(res), "h2", total, "bad", len(bad))
    for r in bad[:10]:
        print(r)
    save("e3-scan.json", {"pages": len(res), "h2": total, "bad": bad,
                          "detail": {k: v for k, v in res.items() if v not in (None,)}})


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
