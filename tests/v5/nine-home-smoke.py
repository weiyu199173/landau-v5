"""Play the new nine-act homepage, not just the section anchors."""
import argparse
import os
import re
import runpy
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

s = runpy.run_path(str(Path(__file__).with_name("integration-smoke.py")), run_name="nine")
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--width", type=int, action="append")
parser.add_argument("--shots", type=Path)
args=parser.parse_args()
if args.shots: args.shots.mkdir(parents=True,exist_ok=True)
exe=os.getenv("LANDAU_CHROMIUM")
kwargs={"executable_path":exe,"args":["--no-sandbox","--disable-gpu"]} if exe else {}
chapters=["film","lessons","volume-2","volume-3","volume-4","volume-5","waves","volume-7","books"]
scenes=["black-hole","moon","comet","rings","binary","neutron-star","pillars","lens","galaxy"]
heights={320:568,390:844,768:1024,1024:768,1440:900}


def zero_error(page, what):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), what


def chapter(page, name):
    e=page.locator("#"+name)
    expect(e.locator("h2")).to_be_visible()
    return e


with s["host"]() as url, sync_playwright() as p:
    browser=p.chromium.launch(**kwargs)
    for width in args.width or list(heights):
        height=heights.get(width,900)
        ctx=browser.new_context(viewport={"width":width,"height":height},has_touch=width<=390,reduced_motion="reduce")
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url)
        assert page.locator("#home>[data-frame]").evaluate_all("(e)=>e.map(x=>x.id)")==chapters
        assert page.locator(".journey-layer").evaluate_all("(e)=>e.map(x=>x.dataset.journeyScene)")==scenes
        expect(page.locator('#film h1')).to_have_text(re.compile("数理炼气篇"))
        assert page.locator("#film :is(input,video,canvas:not(#sky))").count()==0
        if args.shots:
            page.evaluate("Promise.all([...document.querySelectorAll('.journey-layer img')].map(img=>img.decode()))")
            page.wait_for_function("LandauHomeJourney.getState()?.ready.every(Boolean)")
            page.screenshot(path=str(args.shots/f"{width}-01.png"))
        anchors=[]
        for n,eid in enumerate(chapters[1:],2):
            ch=chapter(page,eid)
            expect(ch.get_by_text("读对应课节")).to_have_count(1)
            expect(ch.get_by_text("进入本卷")).to_have_count(1)
            rect=ch.locator(".nineBench").bounding_box()
            assert rect and rect["x"]>=0 and rect["x"]+rect["width"]<=width+1, (eid,rect)
            if width>=1280:
                assert rect["width"] < width*.61, (eid,rect)
                anchors.append((rect["x"]+rect["width"]/2)/width)
            if args.shots:
                page.evaluate("(id)=>document.getElementById(id).scrollIntoView()",eid)
                page.wait_for_function("(name)=>window.LandauHomeJourney?.getState()?.scene === name",arg=scenes[n-1])
                page.evaluate("new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))")
                page.screenshot(path=str(args.shots/f"{width}-{n:02}.png"))
        if width>=1280:
            assert any(x<.39 for x in anchors) and any(x>.61 for x in anchors),anchors
            assert len(set(round(x*10) for x in anchors))>=3,anchors
        zero_error(page,width)
        page.locator('[data-p="180"]').click()
        expect(page.locator("#amp")).to_have_text("0.00 A")
        page.locator("#halfWave").click()
        expect(page.locator("#amp")).to_have_text("0.50 A")
        a=page.locator('[data-nine-lab="2"]')
        a.get_by_role("slider").press("Home")
        for _ in range(30):a.get_by_role("slider").press("ArrowRight")
        expect(a.locator(".nineLabRead")).to_contain_text("割线斜率无定义")
        a.get_by_role("button",name="小于 2").click()
        expect(a.locator('[role="status"]')).to_contain_text("小于 2")
        a=page.locator('[data-nine-lab="3"]')
        before=a.locator(".nineLabRead").inner_text()
        a.get_by_role("slider").press("End")
        assert before!=a.locator(".nineLabRead").inner_text()
        a.get_by_role("button",name="两段一样").click()
        expect(a.locator('[role="status"]')).to_contain_text("角动量守恒")
        a=page.locator('[data-nine-lab="4"]')
        a.get_by_role("slider").press("End")
        expect(a.locator(".nineLabRead")).to_contain_text("20 项奇次谐波")
        a=page.locator('[data-nine-lab="5"]')
        a.get_by_role("button",name="向右 0.6c").click()
        expect(a.locator("[data-rel-order]")).to_have_text("右侧先发生")
        expect(a.locator("[data-rel-right]")).to_have_text("−2.25 s")
        a=page.locator("#homeObservatory")
        a.locator("input[data-hobs-distance]").press("End")
        expect(a.locator("[data-hobs-arrival]")).to_have_text("3.00 s")
        a.locator("input[data-hobs-time]").press("End")
        expect(a.locator("[data-hobs-b-status]")).to_contain_text("已收光")
        page.locator("#homeFilmDisclosure summary").click()
        vid=page.locator("#homeFilmDisclosure video")
        expect(vid).to_be_visible()
        assert vid.locator("track").get_attribute("srclang")=="zh"
        if width in (390,1440):
            vid.evaluate("(v)=>{v.muted=true;return v.play()}")
            page.wait_for_function("document.querySelector('#homeFilmDisclosure video').videoWidth===1280")
            vid.evaluate("(v)=>v.pause()")
        page.locator("#homeFilmDisclosure summary").click()
        a=page.locator('[data-nine-lab="7"]')
        a.get_by_role("slider",name="球面半径").press("End")
        expect(a.locator(".nineLabRead")).to_contain_text("8.38 km")
        a.get_by_role("button",name="斜看球面").click()
        expect(a.locator(".nineLabRead")).to_contain_text("8.38 km")
        a=page.locator('[data-nine-lab="8"]')
        a.get_by_role("button",name="× 偏振").click()
        expect(a.locator(".nineLabRead")).to_contain_text("不变（0）")
        a.get_by_role("button",name="看半周期").click()
        page.locator("#nineIndex>summary").click()
        expect(page.locator("#volumes > a")).to_have_count(8)
        zero_error(page,"archive open")
        # The direct classroom link in Vol V returns to the same act, not the cover.
        page.locator("#volume-5").get_by_text("读对应课节").click()
        expect(page.locator("#courseBack")).to_have_attribute("href","#volume-5")
        page.locator("#courseBack").click()
        expect(page).to_have_url(re.compile("#volume-5$"))
        assert not errors,errors
        print(f"PASS {width}×{height}: 9 skies, 8 real instruments, video/captions, archive & back-link",flush=True)
        ctx.close()
    browser.close()
