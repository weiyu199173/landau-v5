"""First volume end-to-end: native parameter -> read, subsection link, transfer feedback."""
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
    data.update(json.loads((root/f"v5/classrooms/vol1-{name}.json").read_text()))
host = runpy.run_path(str(testdir/"integration-smoke.py"), run_name="volume-one")["host"]
parser=argparse.ArgumentParser()
parser.add_argument("url", nargs="?")
a=parser.parse_args()
exe=os.getenv("LANDAU_CHROMIUM")
launch={"executable_path":exe,"args":["--no-sandbox","--disable-gpu"]} if exe else {}

with (nullcontext(a.url) if a.url else host()) as url, sync_playwright() as p:
    browser=p.chromium.launch(**launch)
    for width,height,ids in [(1280,800,sorted(data)),(390,844,["L0-03","L0-09","L0-10","L0-15","L0-18","L0-22","L0-29","L0-30"]),(320,568,["L0-01","L0-15","L0-24"])]:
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
                expect(row.locator('a')).to_have_attribute("href","sample/"+key+".html#"+d["sections"][i]["anchor"])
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
        page.evaluate("()=>location.hash='L0-15/wave-v1-180-50'")
        bridge=page.locator(".waveBridge")
        expect(bridge.locator("#waveClassReadout")).to_contain_text("0.50 A")
        bridge.get_by_role("button",name="等幅反相").click()
        expect(bridge.locator("#waveClassReadout")).to_contain_text("0.00 A")
        bridge.get_by_role("button",name="恢复从首页带来的设置").click()
        expect(bridge.locator("#waveClassReadout")).to_contain_text("0.50 A")
        page.evaluate("()=>location.hash='L0-10'")
        extra=page.locator(".v5ExtraLab")
        expect(extra).to_be_visible()
        extra.get_by_role("button",name="4 m",exact=True).click()
        expect(extra.locator('output')).to_contain_text("16 倍")
        before=extra.locator('output').inner_text()
        extra.get_by_role("button",name="旋转视角").click()
        expect(extra.locator('output')).to_have_text(before)
        page.evaluate("()=>location.hash='L0-18'")
        extra.get_by_role("button",name="抛物线",exact=True).click()
        extra.get_by_role("button",name="换一个取样点").click()
        expect(extra.locator("output")).to_contain_text("2 与 2")
        page.evaluate("()=>location.hash='L0-29'")
        seq=page.locator("[data-wave-sequencer]")
        seq.get_by_role("button",name="两端固定驻波").click()
        expect(seq.locator("[data-wave-measurements]")).to_contain_text("波节：0、0.3、0.6")
        seq.get_by_role("button",name="向右行波").click()
        seq.get_by_role("button",name="下一帧 +T/8").click()
        expect(seq.locator("[data-wave-measurements]")).to_contain_text("x=0.3 m")
        ctx.close()
        assert not errors,errors
        print(f'PASS {width}×{height}: {len(ids)} classrooms, {samples} subsection placements, inputs/feedback, wave state and added models',flush=True)
    browser.close()
