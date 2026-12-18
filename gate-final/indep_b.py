"""独立抽验 B：E2 178 页 href/占位、E3 1330 口径、E4 182 入口与重试、CLS、文档高。"""
import asyncio
import json
import re
import statistics
import sys
from pathlib import Path

from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8899/"
OLD = "http://127.0.0.1:8898/"
ROOT = Path("/workspace/landau-v5-zuypxm1c/gate-final/landau-beta")
LESSONS = sorted(str(p.relative_to(ROOT)) for p in list((ROOT / "sample").glob("L*.html"))
                 + [x for v in range(2, 9) for x in (ROOT / f"vol{v}").glob("L*.html")])
OUT = {}

E2JS = r"""
() => {
  const code=(location.pathname.match(/(L\d+-\d+)\.html/)||[])[1];
  const nav=document.querySelector('.topbar .topnav');
  const cur=nav&&nav.querySelector('[data-ld-lesson="current"]');
  const src=document.querySelector('.lesson-nav'); let sp=null,sn=null;
  if(src){for(const a of src.querySelectorAll('a[href]')){const c=a.className||'';
    if(/(?:^|\s)next(?:\s|$)/.test(c)){if(!sn)sn=a}else if(!sp)sp=a}}
  const check=(role,s)=>{const t=nav&&nav.querySelector('[data-ld-lesson="'+role+'"]');
    const isOff=!!t&&t.tagName==='SPAN'&&!t.getAttribute('href');
    const text=t?t.innerText.replace(/\s+/g,' ').trim():'';
    if(!s) return isOff&&text.indexOf(role==='prev'?'上一课':'下一课')===0;
    return !!t&&t.tagName==='A'&&t.getAttribute('href')===s.getAttribute('href');};
  return {code,cur:nav?nav.querySelectorAll('a[aria-current="page"]').length:-1,
    text:cur?cur.innerText.trim():null,href:cur?cur.getAttribute('href'):null,
    prev:check('prev',sp),next:check('next',sn),
    prevOff:!!nav&&!!nav.querySelector('[data-ld-lesson="prev"]')&&nav.querySelector('[data-ld-lesson="prev"]').tagName==='SPAN',
    nextOff:!!nav&&!!nav.querySelector('[data-ld-lesson="next"]')&&nav.querySelector('[data-ld-lesson="next"]').tagName==='SPAN',
    srcPrev:!!sp,srcNext:!!sn};}
"""


async def worker(browser, q, fn, res):
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
    pg = await ctx.new_page()
    while True:
        try:
            rel = q.get_nowait()
        except asyncio.QueueEmpty:
            break
        try:
            await pg.goto(BASE + rel, wait_until="domcontentloaded", timeout=20000)
            await pg.wait_for_timeout(180)
            r = await pg.evaluate(fn)
        except Exception as e:
            r = {"error": f"{type(e).__name__}:{str(e)[:100]}"}
        r["page"] = rel
        res[rel] = r
    await ctx.close()


async def scan(browser, paths, fn, workers=5):
    q = asyncio.Queue()
    for p in paths:
        q.put_nowait(p)
    res = {}
    await asyncio.gather(*[worker(browser, q, fn, res) for _ in range(workers)])
    return res


def e3_static():
    total = gloss = missing = 0
    for rel in LESSONS:
        t = (ROOT / rel).read_text(encoding="utf-8")
        heads = re.findall(r"<h2\b[^>]*>", t)
        total += len(heads)
        missing += sum(1 for h in heads if not re.search(r"\bid=", h))
        gloss += len(re.findall(r'<h2\b[^>]*\bid="glossary-title-[^"]*"', t))
    return {"h2": total, "gloss": gloss, "non_gloss": total - gloss, "missing_id": missing}


E3JS = r"""
() => {const hs=[...document.querySelectorAll('article.lesson h2[id]')].filter(h=>!h.closest('.glossary-block'));
 const items=[...document.querySelectorAll('.top-sections-panel a')];
 return {h2:hs.length,n:items.length,ok:items.length===hs.length&&items.every((a,i)=>a.getAttribute('href')==='#'+hs[i].id)};}
"""


async def e4(browser):
    paths = LESSONS + ["search.html", "symbols.html", "progress.html", "notes/manage.html"]
    res = await scan(browser, paths, r"""() => {const bar=document.querySelector('.topbar');
      const as=bar?[...bar.querySelectorAll('a[href$="progress.html"]')]:[];
      const a=as[0],r=a?a.getBoundingClientRect():null;
      return {n:as.length,name:a?(a.getAttribute('aria-label')||a.innerText).trim():null,
      box:r?{w:+r.width.toFixed(1),h:+r.height.toFixed(1)}:null};}""")
    bad = [r for r in res.values() if r.get("n") != 1 or "进度" not in (r.get("name") or "")
           or not r.get("box") or r["box"]["w"] < 24 or r["box"]["h"] < 24]
    # index #me
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
    pg = await ctx.new_page()
    await pg.goto(BASE + "index.html#me", wait_until="domcontentloaded")
    await pg.wait_for_timeout(1200)
    home = await pg.evaluate("""()=>{const as=[...document.querySelectorAll('#me a[href$="progress.html"]')];
      const a=as[0],r=a?a.getBoundingClientRect():null;
      return {n:as.length,name:a?(a.getAttribute('aria-label')||a.innerText).trim():null,
      box:r?{w:+r.width.toFixed(1),h:+r.height.toFixed(1)}:null};}""")
    await ctx.close()
    # retry
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
    block = {"on": True}

    async def route(r):
        if block["on"]:
            await r.abort()
        else:
            await r.continue_()
    await ctx.route("**/notes/data/manifest.js", route)
    pg = await ctx.new_page()
    await pg.goto(BASE + "progress.html", wait_until="domcontentloaded")
    await pg.wait_for_timeout(900)
    blocked = await pg.evaluate("""()=>{const b=document.querySelector('.prog-retry'),r=b?b.getBoundingClientRect():null;
      return {n:document.querySelectorAll('.prog-retry').length,focus:document.activeElement===b,
      box:r?{w:+r.width.toFixed(1),h:+r.height.toFixed(1)}:null,
      role:b?b.getAttribute('role'):null,text:b?b.textContent:null};}""")
    block["on"] = False
    await pg.click(".prog-retry")
    try:
        await pg.wait_for_function("()=>document.querySelectorAll('#prog .prow').length===178", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    rec = await pg.evaluate("""()=>({rows:document.querySelectorAll('#prog .prow').length,
      retry:document.querySelectorAll('.prog-retry').length,focus:document.activeElement.tagName,
      status:(document.querySelector('[role=status]')||{}).textContent||null})""")
    await ctx.close()
    return {"pages": len(paths), "covered": len(paths) - len(bad), "bad": bad, "home": home,
            "blocked": blocked, "recovered": rec}


async def cls_heights(browser):
    script = """window.__c=null;window.__s=!!(window.PerformanceObserver&&PerformanceObserver.supportedEntryTypes&&PerformanceObserver.supportedEntryTypes.indexOf('layout-shift')>=0);if(window.__s){window.__c=0;new PerformanceObserver(function(l){for(const e of l.getEntries())if(!e.hadRecentInput)window.__c+=e.value}).observe({type:'layout-shift',buffered:true});}"""
    cls = {}
    for w, h in ((1280, 800), (390, 844)):
        vals = []
        for _ in range(10):
            ctx = await browser.new_context(viewport={"width": w, "height": h})
            pg = await ctx.new_page()
            await pg.add_init_script(script)
            await pg.goto(BASE + "progress.html", wait_until="load")
            await pg.wait_for_timeout(2300)
            v = await pg.evaluate("()=>({c:window.__c,s:window.__s})")
            await ctx.close()
            if v["c"] is not None:
                vals.append(round(v["c"], 4))
        cls[str(w)] = {"med": round(statistics.median(vals), 4) if vals else None,
                       "worst": max(vals) if vals else None, "supported": bool(vals)}
        print(f"CLS {w} med={cls[str(w)]['med']} worst={cls[str(w)]['worst']}", flush=True)
    heights = []
    for w, h in ((1280, 800), (390, 844)):
        for rel in ("sample/L0-01.html", "vol4/L3-08.html", "vol8/L7-07.html"):
            row = {"w": w, "page": rel}
            for k, base in (("new", BASE), ("old", OLD)):
                ctx = await browser.new_context(viewport={"width": w, "height": h})
                pg = await ctx.new_page()
                await pg.goto(base + rel, wait_until="load")
                await pg.wait_for_timeout(800)
                row[k] = await pg.evaluate("()=>document.documentElement.scrollHeight")
                await ctx.close()
            row["delta"] = row["new"] - row["old"]
            heights.append(row)
            print("H", w, rel, row["new"], row["old"], row["delta"], flush=True)
    return {"cls": cls, "heights": heights}


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        OUT["e2"] = await scan(b, LESSONS, E2JS)
        OUT["e3"] = await scan(b, ["sample/L0-01.html", "vol2/L1-03.html", "vol4/L3-08.html",
                                   "vol5/L4-15.html", "vol7/L6-13.html", "vol8/L7-07.html"], E3JS)
        OUT["e3static"] = e3_static()
        OUT["e4"] = await e4(b)
        OUT["reg"] = await cls_heights(b)
        await b.close()
    bad2 = [r for r in OUT["e2"].values() if r.get("error") or r.get("cur") != 1
            or r.get("text") != r.get("code") or r.get("href") != r.get("code", "") + ".html"
            or not r.get("prev") or not r.get("next")]
    offp = sum(1 for r in OUT["e2"].values() if r.get("prevOff"))
    offn = sum(1 for r in OUT["e2"].values() if r.get("nextOff"))
    print("E2 pages", len(OUT["e2"]), "bad", len(bad2), "prevOff", offp, "nextOff", offn, flush=True)
    e3 = OUT["e3"]
    print("E3 static", OUT["e3static"], "runtime bad",
          [k for k, v in e3.items() if v.get("h2") != v.get("n") or not v.get("ok")], flush=True)
    print("E4", json.dumps(OUT["e4"], ensure_ascii=False)[:500], flush=True)
    json.dump(OUT, open("indep_b.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
