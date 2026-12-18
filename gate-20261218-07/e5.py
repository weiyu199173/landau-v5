"""E5 搜索：#meta 两态同句、空态前缀、初始焦点、Enter。"""
import json
import sys

from playwright.sync_api import sync_playwright

from lib import BASE, save, track


def main():
    out = {"runs": [], "failures": []}
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            browser = getattr(p, bn).launch()
            for width, height in ((1280, 800), (390, 844)):
                ctx = browser.new_context(viewport={"width": width, "height": height})
                pg = ctx.new_page()
                reqs = []
                pg.on("request", lambda r: reqs.append(r.url))
                pg.goto(BASE + "search.html", wait_until="domcontentloaded")
                pg.wait_for_timeout(800)
                rec = {"browser": bn, "width": width, "fail": []}
                initial = pg.evaluate(
                    """()=>({meta:document.getElementById('meta').textContent,
                    focus:document.activeElement.id,
                    idx:!!window.SEARCH_INDEX,
                    aria:document.getElementById('meta').getAttribute('aria-live')})"""
                )
                idx_reqs = [u for u in reqs if "search-index" in u]
                rec["initial"] = initial
                rec["initial_index_requests"] = len(idx_reqs)
                if initial["focus"] != "q":
                    rec["fail"].append("初始焦点不在 #q")
                if initial["idx"] or idx_reqs:
                    rec["fail"].append("首屏提前拉取索引")
                if initial["aria"] != "polite":
                    rec["fail"].append("aria-live 丢失")

                # 触发加载 → 清空 → 两态同句
                pg.fill("#q", "光")
                pg.wait_for_timeout(1200)
                pg.fill("#q", "")
                pg.wait_for_timeout(300)
                idle = pg.evaluate("()=>({meta:document.getElementById('meta').textContent,idx:!!window.SEARCH_INDEX})")
                rec["idle"] = idle
                rec["same_sentence"] = idle["meta"] == initial["meta"]
                rec["has_178"] = "178" in initial["meta"]
                rec["has_1280"] = "1280" in initial["meta"]
                if not rec["same_sentence"]:
                    rec["fail"].append("两态 #meta 不同句")
                if not (rec["has_178"] and rec["has_1280"]):
                    rec["fail"].append("#meta 缺 178 或 1280")

                # 空态（搜索 & 符号）
                pg.fill("#q", "zzzz不存在zzzz")
                pg.wait_for_timeout(500)
                s_empty = pg.evaluate("()=>document.querySelector('#out .sr-empty').textContent")
                pg.goto(BASE + "symbols.html", wait_until="domcontentloaded")
                pg.wait_for_timeout(700)
                pg.fill("#sym-search", "zzzz不存在zzzz")
                pg.wait_for_timeout(300)
                y_empty = pg.evaluate("()=>document.querySelector('.sym-empty').textContent")
                prefix = 0
                for a, b in zip(s_empty, y_empty):
                    if a != b:
                        break
                    prefix += 1
                rec["empty"] = {"search": s_empty, "symbols": y_empty, "prefix": prefix,
                                "search_has": [k for k in ("换", "清空") if k in s_empty],
                                "symbols_has": [k for k in ("换", "清空") if k in y_empty]}
                if prefix < 6 or any(k not in s_empty for k in ("换", "清空")) or any(k not in y_empty for k in ("换", "清空")):
                    rec["fail"].append(f"空态前缀 {prefix} 或缺关键词")

                # Enter 检索
                pg.goto(BASE + "search.html", wait_until="domcontentloaded")
                pg.wait_for_timeout(500)
                pg.fill("#q", "光速")
                pg.keyboard.press("Enter")
                pg.wait_for_timeout(600)
                enter = pg.evaluate(
                    """()=>({n:document.querySelectorAll('.sr-item').length,
                    meta:document.getElementById('meta').textContent,
                    first:(document.querySelector('.sr-item')||{}).getAttribute?
                          document.querySelector('.sr-item').getAttribute('href'):null})"""
                )
                rec["enter"] = enter
                if enter["n"] < 1:
                    rec["fail"].append("Enter 无结果")

                # 错误态 + 重试焦点
                ctx2 = browser.new_context(viewport={"width": width, "height": height})
                flag = {"block": True}

                def handler(route):
                    if flag["block"]:
                        route.abort()
                    else:
                        route.continue_()

                ctx2.route("**/data/search-index.js", handler)
                pg2 = ctx2.new_page()
                pg2.goto(BASE + "search.html", wait_until="domcontentloaded")
                pg2.wait_for_timeout(400)
                pg2.fill("#q", "光速")
                pg2.wait_for_timeout(700)
                err = pg2.evaluate(
                    """()=>{const b=document.querySelector('.sr-retry'),r=b?b.getBoundingClientRect():null;
                    return {n:document.querySelectorAll('.sr-retry').length,text:b?b.textContent:null,
                    box:r?{w:+r.width.toFixed(1),h:+r.height.toFixed(1)}:null,
                    msg:(document.querySelector('.sr-empty')||{}).textContent||'',
                    sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};}"""
                )
                rec["error_state"] = err
                if err["n"] != 1 or not err["box"] or err["box"]["w"] < 24 or err["box"]["h"] < 24:
                    rec["fail"].append("错误态无重试按钮或命中区不足")
                flag["block"] = False
                pg2.click(".sr-retry")
                pg2.wait_for_timeout(900)
                rec2 = pg2.evaluate(
                    """()=>({n:document.querySelectorAll('.sr-item').length,
                    focus:document.activeElement.id,
                    retry:document.querySelectorAll('.sr-retry').length,
                    meta:document.getElementById('meta').textContent})"""
                )
                rec["retry"] = rec2
                if rec2["n"] < 1 or rec2["focus"] != "q" or rec2["retry"] != 0:
                    rec["fail"].append(f"重试后 {rec2}")
                ctx2.close()
                out["runs"].append(rec)
                if rec["fail"]:
                    out["failures"].append(rec)
                print(f'{bn:8} {width:4} same={rec["same_sentence"]} 178/1280={rec["has_178"]}/{rec["has_1280"]} '
                      f'prefix={prefix} enter={enter["n"]} retry={rec2["n"]} '
                      f'{"FAIL:" + "|".join(rec["fail"]) if rec["fail"] else "ok"}', flush=True)
                ctx.close()
            browser.close()
    save("e5.json", out)
    print("failures", len(out["failures"]))


if __name__ == "__main__":
    sys.exit(main())
