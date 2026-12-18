"""独立抽验 A：32 组合通用项、E1 48 次、E5 两态/0 命中、占位对比度与 AX、浅色 readbar。"""
import io
import json
import statistics
import sys

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8899/"
PAGES = ["index.html", "sample/L0-01.html", "vol4/L3-08.html", "vol8/L7-07.html",
         "search.html", "symbols.html", "progress.html", "vol4/index.html"]
OUT = {}


def lum(rgb):
    v = np.asarray(rgb, float) / 255
    v = np.where(v <= 0.03928, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def cr(fg, bg):
    a, b = lum(fg), lum(bg)
    return (max(a, b) + .05) / (min(a, b) + .05)


def generic():
    res = []
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            br = getattr(p, bn).launch()
            for w, h in ((1280, 800), (390, 844)):
                for path in PAGES:
                    ctx = br.new_context(viewport={"width": w, "height": h})
                    pg = ctx.new_page()
                    errs, reqs, fails = [], [], []
                    pg.on("console", lambda m: errs.append(m.text[:120]) if m.type == "error" else None)
                    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)[:120]))
                    pg.on("request", lambda r: reqs.append(r.url))
                    pg.on("requestfailed", lambda r: fails.append(r.url))
                    pg.goto(BASE + path, wait_until="load")
                    pg.wait_for_timeout(600)
                    ext = [u for u in reqs if not u.startswith(BASE) and not u.startswith("data:")]
                    ov = pg.evaluate("()=>document.documentElement.scrollWidth-document.documentElement.clientWidth")
                    head = pg.evaluate("""()=>{const hs=[...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h=>+h.tagName[1]);
                      let j=0;for(let i=1;i<hs.length;i++)if(hs[i]-hs[i-1]>1)j++;
                      return {h1:document.querySelectorAll('h1').length,j,alt:[...document.images].filter(i=>!i.hasAttribute('alt')).length};}""")
                    pg.evaluate("()=>{document.body.setAttribute('tabindex','-1');document.body.focus();document.body.removeAttribute('tabindex');}")
                    focus = []
                    for _ in range(40):
                        pg.keyboard.press("Tab")
                        pg.wait_for_timeout(6)
                        f = pg.evaluate("""()=>{const a=document.activeElement;if(!a||a===document.body)return null;
                          const r=a.getBoundingClientRect();return {tag:a.tagName,w:r.width,h:r.height};}""")
                        if not f:
                            continue
                        key = (f["tag"], f["w"], f["h"])
                        if focus and key == focus[-1]:
                            break
                        focus.append(key)
                        if len(focus) > 15:
                            break
                    pg.emulate_media(media="print")
                    pg.wait_for_timeout(150)
                    pr = pg.evaluate("""()=>({ov:document.documentElement.scrollWidth-document.documentElement.clientWidth,
                      text:document.body.innerText.trim().length,bar:(()=>{const b=document.querySelector('.topbar');return b?getComputedStyle(b).display:null})()})""")
                    pg.emulate_media(media="screen")
                    rec = {"browser": bn, "w": w, "page": path, "err": errs, "ext": ext, "failed": fails,
                           "ov": ov, **head, "focusN": len(focus), "focusZero": sum(1 for x in focus if x[1] < 1 or x[2] < 1),
                           "print": pr}
                    res.append(rec)
                    print(f"G {bn:8} {w:4} {path:20} err={len(errs)} ext={len(ext)} ov={ov} h1={head['h1']} "
                          f"jump={head['j']} alt={head['alt']} focus={len(focus)}/0:{rec['focusZero']} print={pr['ov']}", flush=True)
                    ctx.close()
            br.close()
    OUT["generic"] = res


def e1():
    pages = ["sample/L0-01.html", "vol2/L1-03.html", "vol4/L3-08.html",
             "vol6/L5-12.html", "vol7/L6-13.html", "vol8/L7-07.html"]
    snap = """(i)=>{const a=document.querySelector('article.lesson'),m=document.querySelector('main.wrap'),
      t=document.querySelectorAll('.term')[i],p=document.querySelector('.gloss-panel');
      const r=t.getBoundingClientRect(),pr=p?p.getBoundingClientRect():null;
      return {w:a.getBoundingClientRect().width,sh:a.scrollHeight,y:r.top,b:r.bottom,
      pad:getComputedStyle(m).paddingLeft,pt:pr?pr.top:null,open:document.documentElement.classList.contains('gloss-open'),
      focus:document.activeElement===t};}"""
    rows, fails = [], 0
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            br = getattr(p, bn).launch()
            for w, h in ((1280, 800), (390, 844)):
                for path in pages:
                    ctx = br.new_context(viewport={"width": w, "height": h})
                    pg = ctx.new_page()
                    pg.goto(BASE + path, wait_until="load")
                    pg.add_style_tag(content="html{scroll-behavior:auto!important}")
                    pg.wait_for_timeout(450)
                    total = pg.evaluate("document.querySelectorAll('.term').length")
                    for i in sorted({1, int(total * .6)}):
                        pg.evaluate("(i)=>document.querySelectorAll('.term')[i].scrollIntoView({block:'center',behavior:'instant'})", i)
                        pg.wait_for_timeout(150)
                        before = pg.evaluate(snap, i)
                        pg.evaluate("(i)=>document.querySelectorAll('.term')[i].click()", i)
                        pg.wait_for_timeout(450)
                        during = pg.evaluate(snap, i)
                        pg.keyboard.press("Escape")
                        pg.wait_for_timeout(450)
                        after = pg.evaluate(snap, i)
                        f = []
                        if abs(during["w"] - before["w"]) > .5:
                            f.append("Δw")
                        if abs(during["sh"] - before["sh"]) > .5:
                            f.append("Δsh")
                        if w == 1280:
                            if abs(during["y"] - before["y"]) > .5:
                                f.append("Δy")
                            if abs(after["y"] - before["y"]) > .5 or not after["focus"]:
                                f.append("esc/focus")
                        else:
                            if during["pad"] != before["pad"]:
                                f.append("pad")
                            if during["pt"] is None or during["b"] is None or during["pt"] - during["b"] < 8:
                                f.append("gap")
                            if abs(after["y"] - before["y"]) > .5 or not after["focus"]:
                                f.append("esc/focus")
                        if not during["open"]:
                            f.append("not-open")
                        fails += bool(f)
                        rows.append({"browser": bn, "w": w, "page": path, "i": i,
                                     "dw": round(during["w"] - before["w"], 3),
                                     "dsh": during["sh"] - before["sh"],
                                     "dy": round(during["y"] - before["y"], 2),
                                     "dya": round(after["y"] - before["y"], 2),
                                     "gap": None if w == 1280 else round(during["pt"] - during["b"], 2),
                                     "padEq": during["pad"] == before["pad"], "focus": after["focus"], "fail": f})
                        print(f"E1 {bn:8} {w:4} {path:20} #{i:3} {'FAIL ' + ','.join(f) if f else 'ok'}", flush=True)
                    ctx.close()
            br.close()
    OUT["e1"] = {"rows": rows, "clicks": len(rows), "failed": fails,
                 "max_dw": max(abs(r["dw"]) for r in rows),
                 "max_dsh": max(abs(r["dsh"]) for r in rows),
                 "max_dy": max(abs(r["dy"]) for r in rows),
                 "max_dya": max(abs(r["dya"]) for r in rows),
                 "min_gap": min((r["gap"] for r in rows if r["gap"] is not None), default=None)}


def e5():
    rows = []
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            br = getattr(p, bn).launch()
            for w, h in ((1280, 800), (390, 844)):
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                reqs = []
                pg.on("request", lambda r: reqs.append(r.url))
                pg.goto(BASE + "search.html", wait_until="domcontentloaded")
                pg.wait_for_timeout(700)
                initial = pg.evaluate("()=>({meta:document.getElementById('meta').textContent,focus:document.activeElement.id,idx:!!window.SEARCH_INDEX})")
                pre = [u for u in reqs if "search-index" in u]
                pg.fill("#q", "光")
                pg.wait_for_timeout(1000)
                pg.fill("#q", "")
                pg.wait_for_timeout(250)
                idle = pg.evaluate("()=>document.getElementById('meta').textContent")
                pg.fill("#q", "zzzz不存在zzzz")
                pg.wait_for_timeout(500)
                zero = pg.evaluate("""()=>({meta:document.getElementById('meta').textContent,
                  out:document.getElementById('out').getAttribute('aria-live'),
                  text:(document.querySelector('.sr-empty')||{}).textContent||''})""")
                pg.fill("#q", "光速")
                pg.keyboard.press("Enter")
                pg.wait_for_timeout(600)
                enter = pg.evaluate("()=>({n:document.querySelectorAll('.sr-item').length,meta:document.getElementById('meta').textContent})")
                ok = (initial["focus"] == "q" and not pre and idle == initial["meta"]
                      and zero["meta"] == "" and zero["out"] == "polite" and enter["n"] > 0 and "个小节" in enter["meta"])
                rows.append({"browser": bn, "w": w, "initial": initial, "pre": len(pre), "same": idle == initial["meta"],
                             "zeroMeta": zero["meta"], "outLive": zero["out"], "enter": enter, "ok": ok})
                print(f"E5 {bn:8} {w:4} pre={len(pre)} same={idle == initial['meta']} zeroMeta={zero['meta']!r} "
                      f"live={zero['out']} enter={enter['n']} ok={ok}", flush=True)
                ctx.close()
            br.close()
    OUT["e5"] = rows


def targeted():
    out = {}
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            br = getattr(p, bn).launch()
            ctx = br.new_context(viewport={"width": 1280, "height": 800})
            pg = ctx.new_page()
            pg.goto(BASE + "sample/L0-01.html", wait_until="load")
            pg.wait_for_timeout(500)
            # 占位 AX 名（Firefox/Chromium）
            ax = pg.locator(".ld-lesson-off").first.aria_snapshot()
            vis = pg.locator(".ld-lesson-off").first.inner_text().replace("\n", " ").strip()
            ax_ok = all(part in ax for part in vis.split())
            # 占位像素对比度（夜/浅）
            pix = {}
            for mode in ("night", "light"):
                pg.evaluate("(m)=>document.documentElement.setAttribute('data-mode',m)", mode)
                pg.wait_for_timeout(250)
                el = pg.locator(".ld-lesson-off").first
                b = el.bounding_box()
                clip = {"x": max(0, b["x"] - 6), "y": max(0, b["y"] - 6),
                        "width": b["width"] + 12, "height": b["height"] + 12}
                im = np.asarray(Image.open(io.BytesIO(pg.screenshot(clip=clip))).convert("RGB")).reshape(-1, 3).astype(float)
                fg = pg.evaluate("()=>getComputedStyle(document.querySelector('.ld-lesson-off')).color")
                fgv = np.array([float(x) for x in fg[fg.find('(') + 1:fg.find(')')].split(',')[:3]])
                dist = np.sqrt(((im - fgv) ** 2).sum(axis=1))
                bg = np.median(im[dist > 70], axis=0) if (dist > 70).sum() > 20 else np.array([0, 0, 0])
                pix[mode] = round(float(cr(fgv, bg)), 2)
            # 浅色 readbar
            pg.evaluate("()=>document.documentElement.setAttribute('data-mode','light')")
            pg.evaluate("()=>window.scrollTo({top:(document.documentElement.scrollHeight-innerHeight)/2,behavior:'instant'})")
            pg.wait_for_timeout(200)
            bar = pg.evaluate("""()=>{const t=document.querySelector('.readbar'),i=t.querySelector('i');
              const ci=getComputedStyle(i),ct=getComputedStyle(t);
              return {h:i.getBoundingClientRect().height,th:t.getBoundingClientRect().height,
              fill:ci.backgroundColor,track:ct.backgroundColor,img:ci.backgroundImage.slice(0,80)};}""")
            fgv = [int(float(x)) for x in bar["fill"][bar["fill"].find("(") + 1:bar["fill"].find(")")].split(",")[:3]]
            track = pg.evaluate("()=>getComputedStyle(document.documentElement).backgroundColor")
            trackv = [int(float(x)) for x in track[track.find("(") + 1:track.find(")")].split(",")[:3]]
            bar_ratio = round(float(cr(fgv, trackv)), 2)
            # summary AX
            sax = pg.locator(".top-sections summary").first.aria_snapshot()
            stext = pg.locator(".top-sections summary").first.inner_text().replace("\n", " ").strip()
            summary_ok = stext in sax
            out[bn] = {"ax": ax, "visible": vis, "ax_ok": ax_ok, "pix": pix,
                       "readbar": {**bar, "ratio": bar_ratio, "text": stext, "summary_ax": sax, "summary_ok": summary_ok}}
            print(f"T {bn}: AX占位含可见串={ax_ok} 像素夜/浅={pix} readbar={bar_ratio}:1 h={bar['h']}/{bar['th']} "
                  f"summary={summary_ok} ({stext})", flush=True)
            ctx.close()
            br.close()
    OUT["targeted"] = out


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "gen"):
        generic()
    if which in ("all", "e1"):
        e1()
    if which in ("all", "e5"):
        e5()
    if which in ("all", "t"):
        targeted()
    json.dump(OUT, open("indep_a.json", "w"), ensure_ascii=False, indent=1)
    print("saved")
