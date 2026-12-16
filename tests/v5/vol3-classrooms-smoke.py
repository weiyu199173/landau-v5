"""Third volume end-to-end: native parameter -> read, subsection link, transfer feedback."""
import argparse
import json
import os
import runpy
from contextlib import nullcontext
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

testdir = Path(__file__).parent
root = testdir.parent.parent
data={}
for name in ("a","b","c"):
    data.update(json.loads((root/f"v5/classrooms/vol3-{name}.json").read_text()))
host = runpy.run_path(str(testdir/"integration-smoke.py"), run_name="volume-three")["host"]
parser=argparse.ArgumentParser()
parser.add_argument("url", nargs="?")
a=parser.parse_args()
exe=os.getenv("LANDAU_CHROMIUM")
launch={"executable_path":exe,"args":["--no-sandbox","--disable-gpu"]} if exe else {}

with (nullcontext(a.url) if a.url else host()) as url, sync_playwright() as p:
    browser=p.chromium.launch(**launch)
    for width,height,ids in [(1280,800,sorted(data)),(390,844,["L2-01","L2-05","L2-07","L2-08","L2-12","L2-13","L2-17","L2-19"]),(320,568,["L2-07","L2-13","L2-19"])]:
        ctx=browser.new_context(viewport={"width":width,"height":height},reduced_motion="reduce",has_touch=width<500)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url)
        samples=0
        for key in ids:
            d=data[key]
            page.evaluate("(key)=>location.hash=key",key)
            full=page.locator(f'[data-full-classroom="{key}"]')
            expect(full).to_be_visible()
            expect(full.locator(".v5ClassHook h3")).to_have_text(d['question'])
            rows=full.locator('.v5ClassChapters > details')
            expect(rows).to_have_count(len(d["sections"]))
            assert rows.evaluate_all("(elems)=>elems.map(e=>e.dataset.sourceSection)")==[s["anchor"] for s in d["sections"]]
            for i in (0,len(d["sections"])-1):
                row=rows.nth(i)
                row.locator('summary').first.click()
                expect(row.locator('a').first).to_have_attribute("href","vol3/"+key+".html#"+d["sections"][i]["anchor"])
                media=d["sections"][i].get("media")
                if media:
                    expect(row.get_by_role("link",name="打开教材交互图")).to_have_attribute("href","vol3/"+key+".html#"+media)
                row.get_by_text("核对证据").click()
                expect(row.locator('details > p')).to_be_visible()
                row.locator("summary").first.click()
            for i,m in enumerate(d["model"]["moves"][:2]):
                button=full.locator('[data-classroom-value="'+str(m["value"])+'"]')
                button.press("Enter")
                expect(full.locator('#slider')).to_have_value(str(m["value"]))
                expect(full.locator(".v5ClassBench > [role=status]")).to_have_attribute("data-expected-readout",m["expect"])
                if i:
                    expect(full.locator(".v5ClassReadings>li")).to_have_count(2)
            transfer=full.locator(".v5ClassTransfer")
            ok=d["transfer"]["correct"]
            transfer.get_by_role("button").nth((ok+1)%3).click()
            expect(transfer.locator('[role=status]')).to_have_attribute("data-correct","false")
            transfer.get_by_role("button").nth(ok).press("Enter")
            expect(transfer.locator('[role=status]')).to_have_attribute("data-correct","true")
            expect(transfer.locator('[role=status]')).to_have_attribute("data-explanation",d["transfer"]["rationale"])
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(width,key)
            samples+=len(d["sections"])

        extra=page.locator(".v5Vol3Extra")
        page.evaluate("()=>location.hash='L2-07'")
        row=page.locator('[data-source-section="s-L2-07-03"]')
        row.locator("summary").first.click()
        expect(row.get_by_role("link",name="打开教材交互图")).to_have_attribute("href","vol3/L2-07.html#fig-actionT")
        extra.get_by_role("button",name="精确取到 π").click()
        expect(extra.locator("output")).to_contain_text("第一模平坦")
        page.evaluate("()=>location.hash='L2-13'")
        expect(extra.locator("output")).to_contain_text("顺序改变")
        extra.get_by_role("slider",name="固定 x 轴转角（度）").press("Home")
        extra.get_by_role("slider",name="固定 z 轴转角（度）").press("Home")
        expect(extra.locator("output")).to_contain_text("标记在当前档位重合")
        page.evaluate("()=>location.hash='L2-19'")
        expect(extra.locator("output")).to_contain_text("J 1 · 角 90°")
        extra.get_by_role("button",name="前进八分之一周期").click()
        expect(extra.locator("output")).to_contain_text("J 1 · 角 135°")
        assert not errors,errors
        page.goto(url.rstrip("/")+"/vol3/L2-01.html#fig-pend")
        pend=page.locator("#pend-read")
        page.locator("#s-th").press("End")
        expect(pend).to_contain_text("不可达")
        page.locator("#s-th0").press("End")
        expect(pend).to_contain_text("释放时松绳")
        page.locator("#s-th0").fill("60")
        page.locator("#s-th").fill("0")
        expect(pend).to_contain_text("19.6 N")
        ctx.close()
        print(f"PASS {width}×{height}: {len(ids)} classrooms, {samples} subsections, feedback and three new interactive models",flush=True)
    browser.close()
