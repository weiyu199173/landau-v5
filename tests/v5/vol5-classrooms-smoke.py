"""Fifth volume end-to-end: native parameter -> read, subsection link, transfer feedback."""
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
    data.update(json.loads((root/f"v5/classrooms/vol5-{name}.json").read_text()))
host = runpy.run_path(str(testdir/"integration-smoke.py"), run_name="volume-five")["host"]
parser=argparse.ArgumentParser()
parser.add_argument("url", nargs="?")
a=parser.parse_args()
exe=os.getenv("LANDAU_CHROMIUM")
launch={"executable_path":exe,"args":["--no-sandbox","--disable-gpu"]} if exe else {}

with (nullcontext(a.url) if a.url else host()) as url, sync_playwright() as p:
    browser=p.chromium.launch(**launch)
    for width,height,ids in [(1280,800,sorted(data)),(390,844,["L4-01","L4-04","L4-07","L4-09","L4-12","L4-14","L4-16","L4-23"]),(320,568,["L4-09","L4-12","L4-14","L4-16"])]:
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
                expect(row.locator('a').first).to_have_attribute("href","vol5/"+key+".html#"+d["sections"][i]["anchor"])
                media=d["sections"][i].get("media")
                if media:
                    expect(row.get_by_role("link",name="打开教材交互图")).to_have_attribute("href","vol5/"+key+".html#"+media)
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



        extra=page.locator(".v5Vol5Extra")
        page.evaluate("()=>location.hash='L4-09'")
        expect(extra.locator("output")).to_contain_text("飞船 6 s")
        extra.get_by_role("slider",name="飞船速度（光速的百分比）").press("Home")
        expect(extra.locator("output")).to_contain_text("飞船 10 s")
        page.evaluate("()=>location.hash='L4-12'")
        expect(extra.locator("output")).to_contain_text("系统质量 2")
        extra.get_by_role("slider",name="两束光夹角（度）").press("Home")
        expect(extra.locator("output")).to_contain_text("系统质量 0")
        page.evaluate("()=>location.hash='L4-14'")
        expect(extra.locator("output")).to_contain_text("不变量 B²−E²=1")
        extra.get_by_role("button",name="等幅交叉初态").click()
        expect(extra.locator("output")).to_contain_text("非零零型场")
        page.evaluate("()=>location.hash='L4-16'")
        expect(extra.locator("output")).to_contain_text("发出时刻 6 s")
        extra.get_by_role("slider",name="源到探测器（光秒）").press("End")
        expect(extra.locator("output")).to_contain_text("发出时刻 4 s")
        assert not errors,errors
        ctx.close()
        print(f"PASS {width}×{height}: {len(ids)} classrooms, {samples} subsections and four interactive models",flush=True)
    browser.close()
