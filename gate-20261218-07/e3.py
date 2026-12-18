"""E3 小节入口：1508 h2 静态核对 + 6 页双宽落点/键盘/readbar。"""
import json
import re
import sys

from playwright.sync_api import sync_playwright

from lib import BASE, LESSONS, REPO, save

RUNTIME_PAGES = [
    "sample/L0-01.html",
    "vol2/L1-03.html",
    "vol4/L3-08.html",
    "vol5/L4-15.html",
    "vol7/L6-13.html",
    "vol8/L7-07.html",
]

PROBE = r"""
() => {
  const art = document.querySelector('article.lesson');
  const h2 = [...(art ? art.querySelectorAll('h2[id]') : [])];
  const items = [...document.querySelectorAll('.top-sections-panel a')];
  const bar = document.querySelector('.readbar i');
  const br = bar ? bar.getBoundingClientRect() : null;
  const pr = bar ? bar.parentElement.getBoundingClientRect() : null;
  return {
    h2: h2.length,
    ids: h2.map(h => h.id),
    items: items.map(a => ({href: a.getAttribute('href'), sec: a.getAttribute('data-ld-section')})),
    sh: document.documentElement.scrollHeight,
    sec: !!document.querySelector('.top-sections'),
    readbar: br && pr && pr.width ? {h: +br.height.toFixed(2), ratio: +(br.width / pr.width).toFixed(4)} : null,
  };
}
"""


def static_check():
    total = missing = dup = 0
    per_page = {}
    for rel in LESSONS:
        text = (REPO / rel).read_text(encoding="utf-8")
        heads = re.findall(r"<h2\b([^>]*)>", text)
        total += len(heads)
        miss = sum(1 for h in heads if not re.search(r"\bid=", h))
        ids = re.findall(r'<h2\b[^>]*\bid="([^"]+)"', text)
        d = len(ids) - len(set(ids))
        missing += miss
        dup += d
        per_page[rel] = {"h2": len(heads), "missing_id": miss, "dup_id": d}
    return {"h2_total": total, "missing_id": missing, "dup_id": dup, "pages": len(LESSONS),
            "bad_pages": {k: v for k, v in per_page.items() if v["missing_id"] or v["dup_id"]}}


def main():
    out = {"static": static_check(), "runs": [], "failures": []}
    print("static", json.dumps(out["static"], ensure_ascii=False)[:400], flush=True)
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            browser = getattr(p, bn).launch()
            for width, height in ((1280, 800), (390, 844)):
                for page_path in RUNTIME_PAGES:
                    ctx = browser.new_context(viewport={"width": width, "height": height})
                    pg = ctx.new_page()
                    pg.goto(BASE + page_path, wait_until="load")
                    pg.add_style_tag(content="html{scroll-behavior:auto !important}")
                    pg.wait_for_timeout(500)
                    base = pg.evaluate(PROBE)
                    rec = {"browser": bn, "width": width, "page": page_path, "base": base, "fail": [], "landings": []}
                    if not base["sec"]:
                        rec["fail"].append("无 .top-sections")
                    same = (base["h2"] == len(base["items"])
                            and all(it["href"] == "#" + i and it["sec"] == i
                                    for it, i in zip(base["items"], base["ids"])))
                    rec["items_ok"] = same
                    if not same:
                        rec["fail"].append(f"条目 {len(base['items'])} ≠ h2 {base['h2']} 或 href 不对齐")

                    # Enter 打开 + scrollHeight
                    pg.evaluate("()=>{const s=document.querySelector('.top-sections summary');s.focus();}")
                    pg.keyboard.press("Enter")
                    pg.wait_for_timeout(150)
                    opened = pg.evaluate(
                        "()=>({open:document.querySelector('.top-sections').open,sh:document.documentElement.scrollHeight})")
                    rec["enter_open"] = opened
                    if not opened["open"] or opened["sh"] != base["sh"]:
                        rec["fail"].append(f"Enter 打开={opened['open']} sh {base['sh']}→{opened['sh']}")

                    # 落点：第 2 / 中 / 倒数第 2 项
                    n = len(base["items"])
                    for k in sorted({1, max(1, n // 2), max(1, n - 2)}):
                        pg.evaluate("()=>{const b=document.querySelector('.top-sections'); b.open=true;}")
                        pg.wait_for_timeout(60)
                        pg.evaluate("(k)=>document.querySelectorAll('.top-sections-panel a')[k].click()", k)
                        pg.wait_for_timeout(250)
                        land = pg.evaluate(
                            """(k)=>{const a=document.querySelectorAll('.top-sections-panel a')[k];
                            const t=document.getElementById(a.getAttribute('data-ld-section'));
                            const r=t.getBoundingClientRect();
                            return {k,top:+r.top.toFixed(2),open:document.querySelector('.top-sections').open,
                                    sh:document.documentElement.scrollHeight};}""", k)
                        rec["landings"].append(land)
                        if not (56 <= land["top"] <= 88) or land["open"] or land["sh"] != base["sh"]:
                            rec["fail"].append(f"第 {k+1} 项落点 {land['top']} open={land['open']} sh={land['sh']}")

                    # Esc 关闭回焦
                    pg.evaluate("()=>window.scrollTo(0,0)")
                    pg.wait_for_timeout(80)
                    pg.evaluate("()=>document.querySelector('.top-sections summary').focus()")
                    pg.keyboard.press("Enter")
                    pg.wait_for_timeout(100)
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(150)
                    esc = pg.evaluate(
                        """()=>({open:document.querySelector('.top-sections').open,
                        focus:document.activeElement===document.querySelector('.top-sections summary')})""")
                    rec["esc"] = esc
                    if esc["open"] or not esc["focus"]:
                        rec["fail"].append(f"Esc 关闭={not esc['open']} 回焦={esc['focus']}")

                    # readbar 50%
                    pg.evaluate("()=>window.scrollTo({top:(document.documentElement.scrollHeight-innerHeight)/2,behavior:'instant'})")
                    pg.wait_for_timeout(200)
                    bar = pg.evaluate(PROBE)["readbar"]
                    rec["readbar"] = bar
                    if not bar or bar["h"] < 2 or not (0.48 <= bar["ratio"] <= 0.52):
                        rec["fail"].append(f"readbar {bar}")
                    out["runs"].append(rec)
                    print(f'{bn:8} {width:4} {page_path:20} h2={base["h2"]:2} items={len(base["items"]):2} '
                          f'land={[l["top"] for l in rec["landings"]]} esc={rec["esc"]} '
                          f'bar={bar} {"FAIL:" + "|".join(rec["fail"]) if rec["fail"] else "ok"}', flush=True)
                    if rec["fail"]:
                        out["failures"].append(rec)
                    ctx.close()
            browser.close()
    save("e3.json", out)
    print("failures", len(out["failures"]))


if __name__ == "__main__":
    sys.exit(main())
