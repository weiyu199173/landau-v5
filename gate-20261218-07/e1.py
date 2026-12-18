"""E1 词条卡：6 页 × 双宽 × 2 次点击 = 24 次/引擎。"""
import json
import sys

from playwright.sync_api import sync_playwright

from lib import BASE, save, track

PAGES = [
    "sample/L0-01.html",
    "vol2/L1-03.html",
    "vol4/L3-08.html",
    "vol6/L5-12.html",
    "vol7/L6-13.html",
    "vol8/L7-07.html",
]

SNAP = r"""
(i) => {
  const a = document.querySelector('article.lesson');
  const m = document.querySelector('main.wrap');
  const t = document.querySelectorAll('.term')[i];
  const p = document.querySelector('.gloss-panel');
  const r = t ? t.getBoundingClientRect() : null;
  const pr = p ? p.getBoundingClientRect() : null;
  return {
    w: a ? +a.getBoundingClientRect().width.toFixed(2) : null,
    sh: a ? a.scrollHeight : null,
    docSh: document.documentElement.scrollHeight,
    y: r ? +r.top.toFixed(2) : null,
    b: r ? +r.bottom.toFixed(2) : null,
    pad: m ? getComputedStyle(m).paddingLeft : null,
    panelTop: pr ? +pr.top.toFixed(2) : null,
    panelH: pr ? +pr.height.toFixed(1) : null,
    open: document.documentElement.classList.contains('gloss-open'),
    panelVisible: p ? getComputedStyle(p).transform : null,
    scrollY: +window.scrollY.toFixed(1),
  };
}
"""


def run_click(pg, idx, width):
    pg.evaluate("(i)=>document.querySelectorAll('.term')[i].scrollIntoView({block:'center',behavior:'instant'})", idx)
    pg.wait_for_timeout(180)
    before = pg.evaluate(SNAP, idx)
    pg.evaluate("(i)=>document.querySelectorAll('.term')[i].click()", idx)
    pg.wait_for_timeout(500)
    during = pg.evaluate(SNAP, idx)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    after = pg.evaluate(SNAP, idx)
    f = []
    if width == 1280:
        if abs(during["w"] - before["w"]) > 0.5:
            f.append(f"article 宽 {before['w']}→{during['w']}")
        if during["sh"] != before["sh"]:
            f.append(f"article scrollHeight {before['sh']}→{during['sh']}")
        if abs(during["y"] - before["y"]) > 4:
            f.append(f"词 y {before['y']}→{during['y']}")
        if abs(after["y"] - before["y"]) > 4:
            f.append(f"Esc 后 y {before['y']}→{after['y']}")
    else:
        if during["pad"] != before["pad"]:
            f.append(f"wrap padding-left {before['pad']}→{during['pad']}")
        if during["panelTop"] is None or during["b"] is None or during["panelTop"] - during["b"] < 8:
            f.append(f"弹层间距 {during['panelTop']}−{during['b']}")
        if abs(during["w"] - before["w"]) > 0.5:
            f.append(f"article 宽 {before['w']}→{during['w']}")
        if during["sh"] != before["sh"]:
            f.append(f"article scrollHeight {before['sh']}→{during['sh']}")
        if abs(after["y"] - before["y"]) > 4:
            f.append(f"Esc 后 y {before['y']}→{after['y']}")
    if not during["open"]:
        f.append("未进入 gloss-open")
    return {"page": None, "idx": idx, "before": before, "during": during, "after": after, "fail": f}


def main():
    out = {"runs": [], "summary": {}}
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            browser = getattr(p, bn).launch()
            for width, height in ((1280, 800), (390, 844)):
                for page_path in PAGES:
                    ctx = browser.new_context(viewport={"width": width, "height": height})
                    pg = ctx.new_page()
                    errs, reqs, failed = [], [], []
                    track(pg, errs, reqs, failed)
                    pg.goto(BASE + page_path, wait_until="load")
                    pg.add_style_tag(content="html{scroll-behavior:auto !important}")
                    pg.wait_for_timeout(500)
                    total = pg.evaluate("document.querySelectorAll('.term').length")
                    for idx in sorted({1, int(total * 0.6)}):
                        r = run_click(pg, idx, width)
                        r.update({"browser": bn, "width": width, "page": page_path, "total": total})
                        out["runs"].append(r)
                        print(f'{bn:8} {width:4} {page_path:20} term#{idx:3} '
                              f'{"FAIL " + "; ".join(r["fail"]) if r["fail"] else "ok"}', flush=True)
                    ctx.close()
            browser.close()
    runs = out["runs"]
    fails = [r for r in runs if r["fail"]]
    out["summary"] = {"clicks": len(runs), "failed": len(fails),
                      "by_browser": {bn: {"clicks": len([r for r in runs if r["browser"] == bn]),
                                          "failed": len([r for r in runs if r["browser"] == bn and r["fail"]])}
                                     for bn in ("chromium", "firefox")},
                      "detail": [{k: r[k] for k in ("browser", "width", "page", "idx", "fail")} for r in fails]}
    save("e1.json", out)
    print(json.dumps(out["summary"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
