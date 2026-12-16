"""Prove varied ambient shots without sacrificing keyboard controls or a still mode."""
import argparse
import os
import runpy
from contextlib import nullcontext
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

HOST = runpy.run_path(str(Path(__file__).with_name("integration-smoke.py")), run_name="recut")["host"]
CHAPTERS = ("film", "lessons", "volume-2", "volume-3", "volume-4", "volume-5", "waves", "volume-7", "books")
SCENES = ("black-hole", "moon", "comet", "rings", "binary", "neutron-star", "pillars", "lens", "galaxy")
ACTIVITY = "#home .journey-layer[data-celestial-dominant=true]"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("url", nargs="?")
parser.add_argument("--shots", type=Path)
args = parser.parse_args()
if args.shots:
    args.shots.mkdir(parents=True, exist_ok=True)
exe = os.getenv("LANDAU_CHROMIUM")
launch = {"executable_path": exe, "args": ["--no-sandbox", "--disable-gpu"]} if exe else {}


def seek(page, name, scene):
    page.evaluate("(id)=>document.getElementById(id).scrollIntoView({behavior:'instant'})", name)
    expect(page.locator("#home")).to_have_attribute("data-celestial-active", scene)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), name
    return page.locator(ACTIVITY)


with (nullcontext(args.url) if args.url else HOST()) as url, sync_playwright() as p:
    browser = p.chromium.launch(**launch)
    for width,height in [(390,844),(1440,900)]:
        context = browser.new_context(viewport={"width":width,"height":height},has_touch=width<700)
        page = context.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url,wait_until="load")
        page.wait_for_function("LandauHomeJourney.getState().ready.every(Boolean)")
        page.evaluate("Promise.all([...document.querySelectorAll('.journey-layer img')].map(img=>img.decode()))")
        home=page.locator("#home")
        expect(home).to_have_attribute("data-celestial-motion","continuous")
        cues=set()
        for i,(name,scene) in enumerate(zip(CHAPTERS,SCENES)):
            active=seek(page,name,scene)
            expect(active).to_have_attribute("data-journey-scene",scene)
            cue=active.get_attribute("data-celestial-cue")
            assert cue, f"Missing visual cue for {scene}"
            assert active.evaluate("(l)=>l.getAnimations({subtree:true}).some(a=>a.playState==='running')"),scene
            cues.add(cue)
            if args.shots:
                page.evaluate("new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))")
                page.screenshot(path=str(args.shots/f"{width}-{i:02}.png"))
        assert len(cues)>=6,cues
        for name,scene in reversed(list(zip(CHAPTERS,SCENES))):
            seek(page,name,scene)
        seek(page,"volume-3","rings")
        dock=page.locator("#filmMotionDock")
        expect(dock).to_be_visible()
        dock.press("Enter")
        expect(dock).to_have_attribute("aria-pressed","true")
        expect(home).to_have_attribute("data-celestial-motion","static")
        expect(home).to_have_attribute("data-journey-mode","reduced")
        expect(page.locator(ACTIVITY+" .celestial-effect")).to_have_css("display","none")
        scene=page.locator("#volume-3")
        scene.get_by_role("button",name="两段一样").click()
        expect(scene.locator('[role="status"]')).to_contain_text("角动量守恒")
        page.reload(wait_until="load")
        seek(page,"volume-3","rings")
        expect(home).to_have_attribute("data-celestial-motion","static")
        dock.press("Enter")
        expect(home).to_have_attribute("data-celestial-motion","continuous")
        page.emulate_media(reduced_motion="reduce")
        expect(home).to_have_attribute("data-celestial-motion","static")
        expect(dock).to_be_hidden()
        seek(page,"volume-5","neutron-star")
        page.locator("#volume-5").get_by_role("button",name="向右 0.6c").click()
        expect(page.locator("[data-rel-order]")).to_have_text("右侧先发生")
        assert not errors,errors
        print(f"PASS {width}×{height}: {len(cues)} distinct celestial cues; round trip, keyboard pause, persistence, OS fallback",flush=True)
        context.close()
    browser.close()
