#!/usr/bin/env python3
"""Opt-in browser regression for the V5 shared homepage sky.

Use a running Pages-prefix candidate URL:
    python tests/v5/home-journey-seams.py http://127.0.0.1:8000/landau-v5/
The ordinary homepage smoke runner remains the functional acceptance test. This
runner checks both directional transition curves; screenshots still need human review.
"""
from __future__ import annotations

import argparse
import contextlib
import runpy
import math
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


SCENES = ("black-hole","moon","comet","rings","binary","neutron-star","pillars","lens","galaxy")
SIZES = {320: 568, 390: 844, 768: 1024, 1024: 768, 1440: 900}
WINDOWS = tuple((i+.12, i+.87) for i in range(8))
TOLERANCE = .025

SWEEP = """async ({stride, reversed, samples}) => {
 const ys = samples || Array.from({length: Math.ceil((document.documentElement.scrollHeight-innerHeight)/stride)+1},
                                (_,i) => Math.min(i*stride,document.documentElement.scrollHeight-innerHeight));
 if(reversed) ys.reverse();
 const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const out=[];
 for(const target of ys){
   window.scrollTo({top:target,behavior:'instant'});
   await frame();
   await frame();
   const state=window.LandauHomeJourney.getState();
   const weights=state.weights.slice();
   out.push({target,y:scrollY,p:state.phase,w:weights.slice(),scene:state.scene,chapter:state.chapter,mode:state.mode});
 }
 return out;
}"""


def require(yes, message):
    if not yes:
        raise AssertionError(message)


def columns_ok(snapshot):
    require(math.isfinite(snapshot["p"]), f"Invalid journey progress: {snapshot}")
    require(len(snapshot["w"]) == len(SCENES) and all(math.isfinite(w) and 0 <= w <= 1 for w in snapshot["w"]),
            f"Invalid weights: {snapshot}")
    require(abs(sum(snapshot["w"]) - 1) < TOLERANCE, f"Effective layer contributions do not total 1: {snapshot}")
    require(snapshot["scene"] in SCENES, f"Unknown scene: {snapshot}")


def continuous(page, width, height, shots):
    stride = max(9, round(height * .08))
    down = page.evaluate(SWEEP, {"stride": stride, "reversed": False})
    for row in down:
        require(row["mode"] == "continuous", f"Unexpected continuous state: {row}")
        columns_ok(row)
        require(abs(row["target"] - row["y"]) <= 2, f"Scroll was snapped or intercepted: {row}")
    require(all(a["p"] <= b["p"] + TOLERANCE for a, b in zip(down, down[1:])),
            "Phase reversed during strictly downward scroll")
    for ix, name in enumerate(SCENES):
        nearest=min(down,key=lambda item:abs(item["p"]-ix))
        require(nearest["scene"]==name and nearest["w"][ix]>.64,
                f"Stable scene {name} is not the strongest at phase {ix}: {nearest}")

    y_check = set()
    for i, (start, end) in enumerate(WINDOWS):
        blend = [s for s in down if start <= s["p"] <= end]
        require(len(blend) >= 6, f"Seam {i + 1} lacks 6 sampled scroll frames ({len(blend)})")
        require(blend[0]["w"][i] > .74 and blend[-1]["w"][i+1] > .74,
                f"Seam {i + 1} does not give each distinct scene a stable before/after frame")
        require(sum(1 for s in blend if s["w"][i] > .17 and s["w"][i+1] > .17) >= 3,
                f"Seam {i + 1} has no nontrivial overlap")
        require(all(sum(v for k,v in enumerate(s["w"]) if k not in (i,i+1)) <= .07 for s in blend if min(s["w"][i],s["w"][i+1])>.17),
                f"Seam {i + 1} leaked a non-adjacent sky")
        for a, b in zip(blend, blend[1:]):
            require(b["w"][i] <= a["w"][i] + TOLERANCE and
                    b["w"][i+1] >= a["w"][i+1] - TOLERANCE,
                    f"Seam {i + 1} changed direction: {a} -> {b}")
            require(max(abs(u-v) for u,v in zip(a["w"],b["w"])) <= .43,
                    f"Seam {i + 1} makes a single coarse-scroll jump: {a} -> {b}")
        selected = [min(blend, key=lambda r: abs(r["p"]-start)),
                    min(blend, key=lambda r: abs(r["p"]-(start+end)/2)),
                    min(blend, key=lambda r: abs(r["p"]-end))]
        y_check.update(s["target"] for s in blend)
        if shots:
            for row in reversed(selected):
                identifier=f"{width}-seam{i+1}-{row['target']}"
                page.evaluate(SWEEP, {"samples": [row["target"]], "reversed": False})
                page.screenshot(path=str(shots / f"{identifier}.png"), animations="disabled")
    back = page.evaluate(SWEEP, {"samples": sorted(y_check), "reversed": True})
    lookup = {s["target"]: s for s in down}
    for row in back:
        old = lookup[row["target"]]
        require(abs(old["p"] - row["p"]) <= TOLERANCE and
                all(abs(a-b) <= TOLERANCE for a,b in zip(old["w"],row["w"])),
                f"Resting at the same scroll position changes with direction: {old} vs {row}")
    print(f"PASS {width}×{height}: {len(down)} scroll samples and {len(back)} reverse seam checks", flush=True)


def reduced(page, width, height):
    rows = page.evaluate(SWEEP, {"stride": max(48, round(height * .35)), "reversed": False})
    require({row["scene"] for row in rows} == set(SCENES), "Reduced motion lost one of the distinct stills")
    for row in rows:
        columns_ok(row)
        require(row["mode"] == "reduced" and sorted(row["w"]) == [0]*8+[1],
                f"Reduced-motion scene displays an animation blend: {row}")
    print(f"PASS {width}×{height}: nine scenes still identifiable with reduced-motion selection", flush=True)


def go(browser, args, width, motion):
    ht=SIZES[width]
    context=browser.new_context(
        viewport={"width":width,"height":ht}, reduced_motion=motion,
        is_mobile=width <= 390, has_touch=width <= 390,
    )
    try:
        page=context.new_page()
        errors=[]
        page.on("pageerror", lambda error: errors.append(str(error)))
        response=page.goto(args.url, wait_until="domcontentloaded")
        require(response and response.ok, f"Homepage is unreachable: {args.url}")
        home=page.locator("#home")
        expect(home.locator(":scope > [data-frame]")).to_have_count(9)
        sky=home.locator(":scope > .journey-sky")
        expect(sky).to_be_visible()
        expect(sky.locator(".journey-layer[data-journey-scene]")).to_have_count(len(SCENES))
        for scene in SCENES:
            expect(sky.locator(f'.journey-layer[data-journey-scene="{scene}"]')).to_have_count(1)
        # Warm each shot by moving through the native sections; do not undo lazy delivery for the test.
        for frame in home.locator(":scope > [data-frame]").all():
            frame.evaluate("(el)=>el.scrollIntoView({behavior:'instant'})")
            page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        page.wait_for_function(
            """() => {
              const state=window.LandauHomeJourney?.getState();
              return state?.ready?.length === 9 && state.ready.every(Boolean)
            }""", timeout=20000,
        )
        require(page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"),
                f"Homepage overflows horizontally at {width}px")
        if motion == "reduce":
            reduced(page,width,ht)
        else:
            continuous(page,width,ht,args.screenshots)
        require(not errors, "Unhandled page errors: " + "; ".join(errors))
    finally:
        context.close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="e.g. http://127.0.0.1:8000/landau-v5/")
    parser.add_argument("--width", type=int, action="append", choices=list(SIZES))
    parser.add_argument("--chromium", default=os.environ.get("CHROMIUM_EXECUTABLE"))
    parser.add_argument("--screenshots", type=Path)
    args=parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    launch={"args":["--no-sandbox"]}
    if args.chromium:
        launch["executable_path"]=args.chromium
    host = runpy.run_path(str(Path(__file__).with_name("integration-smoke.py")), run_name="journey")["host"]
    target = contextlib.nullcontext(args.url) if args.url else host()
    with target as url, sync_playwright() as p:
        args.url = url
        browser=p.chromium.launch(**launch)
        try:
            for width in args.width or [390,1440]:
                go(browser,args,width,"no-preference")
                go(browser,args,width,"reduce")
        finally:
            browser.close()
