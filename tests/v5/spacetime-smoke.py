#!/usr/bin/env python3
"""Play real Landau classroom routes and compare measured data across views."""
import os
import runpy
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

smoke = runpy.run_path(str(Path(__file__).with_name("integration-smoke.py")), run_name="v5smoke")
launcher = os.getenv("LANDAU_CHROMIUM")
kwargs = {"executable_path": launcher, "args": ["--no-sandbox", "--disable-gpu"]} if launcher else {}


def use(page, base, key):
    page.goto(base + "#" + key)
    locator = page.locator(f'[data-spacetime-course="{key}"]')
    expect(locator).to_be_visible()
    expect(locator.get_by_role("heading", name="实时读数")).to_be_visible()
    return locator


def measured(view, name):
    return view.locator(".stpRead > .stpMetrics > div").filter(has_text=name).locator("dd")


def seek(view, value):
    read = view.get_by_label("跳到时刻", exact=False)
    read.fill(str(value))
    read.press("Tab")


def set_range(item, value):
    item.evaluate('''(el,v) => {
        el.value=String(v);
        el.dispatchEvent(new Event("input",{bubbles:true}));
        el.dispatchEvent(new Event("change",{bubbles:true}));
    }''',value)


with smoke["host"]() as base, sync_playwright() as p:
    browser=p.chromium.launch(**kwargs)
    wide=browser.new_page(viewport={"width":1280,"height":800})
    problems=[]
    wide.on("pageerror", lambda err: problems.append(str(err)))
    lab=use(wide,base,"L5-01")
    expect(lab.get_by_label("显示方式")).to_have_value("perspective")
    expect(measured(lab,"乙首次收光时刻")).to_have_text("2 s")
    set_range(lab.locator('input[id$="-p-distance"]'),2.5)
    expect(measured(lab,"乙首次收光时刻")).to_have_text("2.5 s")
    look_before=lab.locator(".stpRead > .stpMetrics").inner_text()
    set_range(lab.get_by_role("slider",name="水平旋转",exact=False),-70)
    assert lab.locator(".stpRead > .stpMetrics").inner_text()==look_before
    seek(lab,2.5)
    expect(lab.locator(".stpEvents")).to_contain_text("乙")
    lab.get_by_role("button",name="定格当前读数用于对照").click()
    expect(lab.locator(".stpRef")).to_contain_text("2.5 s")
    lab.get_by_text("用同一规律解决新问题").click()
    lab.get_by_label("你的读数（s）").fill("2.5")
    lab.get_by_role("button",name="核对",exact=True).click()
    expect(lab.locator(".stTransfer [role=status]")).to_contain_text("答对了")
    lab.locator(".stFilm summary").click()
    video=lab.locator("video")
    # A user action begins media fetch; require actual decode, not the existence of a <video>.
    video.evaluate("(v) => { v.muted=true; return v.play() }")
    wide.wait_for_function('''() => {const v=document.querySelector(".stFilm video");return !!v&&v.currentTime>0.05&&v.videoWidth===1280&&Math.abs(v.duration-15)<0.1}''')
    video.evaluate('(v) => v.pause()')
    if os.getenv("LANDAU_SCREENSHOTS"):
        lab.locator(".stpBoard").screenshot(path="/tmp/landau-spacetime-light-desktop.png")
    lab=use(wide,base,"L4-15")
    expect(wide.locator(".stFilm")).to_have_count(0)
    seek(lab,55.59401587)
    expect(measured(lab,"固定盒内电量")).to_have_text("10 C")
    expect(measured(lab,"实验室同一 t：整团电量")).to_have_text("20 C")
    if os.getenv("LANDAU_SCREENSHOTS"):
        lab.locator(".stpBoard").screenshot(path="/tmp/landau-spacetime-charge-desktop.png")
    lab=use(wide,base,"L6-05")
    expect(measured(lab,"大圆短弧 AB")).to_contain_text("1.5708")
    expect(measured(lab,"直穿球体的弦 AB")).to_contain_text("1.4142")
    if os.getenv("LANDAU_SCREENSHOTS"):
        lab.locator(".stpBoard").screenshot(path="/tmp/landau-spacetime-globe-desktop.png")
    wide.goto(base+"#L1-03")
    expect(wide.locator(".stClassroom")).to_have_count(0)
    expect(wide.locator("#slider")).to_be_visible()
    assert not problems,problems
    for width in (320,390):
        page=browser.new_page(viewport={"width":width,"height":844},reduced_motion="reduce")
        page.add_init_script("""if(new URL(location.href).searchParams.has('no-canvas')){HTMLCanvasElement.prototype.getContext = () => null;}""")
        for key in ("L5-01","L4-15","L6-05"):
            lab=use(page,base,key)
            expect(lab.get_by_label("显示方式")).to_have_value("front")
            expect(lab.get_by_role("button",name="播放",exact=True)).to_be_disabled()
            lab.get_by_label("显示方式").select_option("data")
            expect(lab.locator(".stpRead > .stpMetrics")).to_be_visible()
            lab.get_by_role("button",name="前进一步").click()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if key=="L5-01":
                expect(measured(lab,"甲首次收光时刻")).to_have_text("1 s")
                page.evaluate('''() => document.documentElement.dataset.mode='light' ''')
                expect(lab).to_be_visible()
        page.goto(base+"?no-canvas=1#L5-01")
        fallback=page.locator('[data-spacetime-course="L5-01"]')
        expect(fallback.get_by_label("显示方式")).to_have_value("front")
        expect(measured(fallback,"乙首次收光时刻")).to_have_text("2 s")
        page.close()
    print("PASS spatiotemporal lessons: light with decoded film, charge and geometry; camera invariance, lookup and no-canvas fallback")
    browser.close()
