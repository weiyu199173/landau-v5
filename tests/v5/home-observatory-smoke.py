#!/usr/bin/env python3
"""Landau V5 homepage acceptance, using Playwright with an isolated Chromium profile.

From the checkout root, after installing Playwright + Chromium:
    python tests/v5/home-observatory-smoke.py
    python tests/v5/home-observatory-smoke.py --url https://OWNER.github.io/landau-v5/
Pass --chromium /path/to/chromium for a prepared executable; --screenshots DIR is optional.
The default server mounts the checkout under /landau-v5/, not at origin root.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
from pathlib import Path
import re
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
PREFIX = "/landau-v5/"
PORTS = [(320, 568), (390, 844), (768, 1024), (1024, 768), (1440, 900)]
FIRST_A = re.compile(r"(甲|探测(?:器|站)\s*A).{0,8}首次收光", re.I)
FIRST_B = re.compile(r"(乙|探测(?:器|站)\s*B).{0,8}首次收光", re.I)


class ProjectPages(http.server.SimpleHTTPRequestHandler):
    # Exercise the same asset location as GitHub Project Pages.
    def do_GET(self):
        return self.under_prefix(super().do_GET)

    def do_HEAD(self):
        return self.under_prefix(super().do_HEAD)

    def under_prefix(self, action):
        if not urlsplit(self.path).path.startswith(PREFIX):
            self.send_error(404, "Path is outside the project prefix")
            return None
        self.path = "/" + self.path[len(PREFIX):]
        return action()

    def log_message(self, fmt, *args):
        pass


def require(yes, message):
    if not yes:
        raise AssertionError(message)


def numeric(text):
    match = re.search(r"[-−]?\d+(?:\.\d+)?", text.replace("−", "-"))
    require(match is not None, f"No numeric readout: {text!r}")
    return float(match.group())


def close(value, expected, context, tolerance=1e-6):
    require(abs(value - expected) <= tolerance, f"{context}: wanted {expected}, got {value}")


def range_to(locator, number):
    # Pointer moves are not pixel-reproducible; execute a native range update with
    # both events, then exercise keyboard on real controls separately.
    expect(locator).to_be_enabled()
    locator.evaluate(
        """(element, number) => {
             const native = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
             native.call(element, String(number));
             for (const name of ['input', 'change']) element.dispatchEvent(new Event(name, {bubbles:true}));
           }""",
        number,
    )
    close(float(locator.input_value()), number, "range value")


def read(scope, attr, expected):
    readout = scope.locator(f"[data-hobs-{attr}]")
    expect(readout).to_be_visible()
    close(numeric(readout.inner_text()), expected, attr)


def maybe_shot(page, directory, width, group):
    if directory:
        page.screenshot(path=str(directory / f"landau-home-{width}-{group}.png"), animations="disabled")


def no_side_scroll(page, description):
    width = page.evaluate("document.documentElement.clientWidth")
    actual = page.evaluate("document.documentElement.scrollWidth")
    require(actual <= width + 1, f"{description}: horizontal overflow ({actual}px / {width}px)")


def goto_hero_to_bench(page, width, height, shots):
    hero = page.locator("#film")
    quick = hero.locator("[data-hobs-quick]")
    expect(quick).to_be_visible()
    expect(quick).to_be_enabled()
    expect(quick).to_have_accessible_name(re.compile(r"距|位置"))
    box = quick.bounding_box()
    require(box and box["y"] >= 0 and box["y"] + box["height"] <= height + 1,
            f"First-fold primary control is offscreen at {width}×{height}: {box}")
    require(hero.locator('a[href="#waves"]').count() > 0, "Hero lacks the jump into the laboratory")
    range_to(quick, 1.5)
    read(hero, "quick-arrival", 1.5)
    quick.focus()
    quick.press("ArrowRight")
    require(float(quick.input_value()) > 1.5, "Quick distance cannot be changed using the keyboard")
    read(hero, "quick-arrival", float(quick.input_value()))
    range_to(quick, 2.5)
    read(hero, "quick-arrival", 2.5)
    maybe_shot(page, shots, width, "01-hero")
    # Scrolling is ordinary document scrolling, not advancement via a storyboard UI.
    initial = page.evaluate("window.scrollY")
    page.mouse.move(width / 2, min(450, height - 40))
    page.mouse.wheel(0, height * .65)
    page.wait_for_function("(old) => window.scrollY > old + 10", arg=initial)
    page.mouse.wheel(0, -height * .65)
    page.wait_for_function("(threshold) => window.scrollY <= threshold", arg=initial + 12)
    hero.locator('a[href="#waves"]:visible').first.click()
    expect(page).to_have_url(re.compile(r"#waves$"))
    scope = page.locator("#waves #homeObservatory")
    expect(scope).to_be_visible()
    read(scope, "distance-out", 2.5)  # Hero distance is the same model setting.
    return scope


def history_text(scope):
    # The latest event can be 甲's echo even when 乙 already arrived. Read the
    # chronological evidence, not just the last announcement. Real data table
    # is also valuable when the Canvas is hidden.
    history = scope.locator("[data-hobs-events], [data-hobs-history]")
    if history.count():
        return "\n".join(history.all_text_contents())
    state = scope.evaluate(
        """(el) => {
             const api=window.LandauHomeObservatory;
             try { return api?.getState?.(el) ?? api?.getState?.() ?? null; } catch { return null; }
           }"""
    )
    if isinstance(state, dict):
        events = state.get("events")
        if not isinstance(events, list) and isinstance(state.get("sample"), dict):
            events = state["sample"].get("events")
        if isinstance(events, list):
            return "\n".join(str(item) for item in events)
    raise AssertionError("The bench exposes no chronological event evidence through UI or its test API")


def assert_bench(scope, page, width, shots, reduced):
    distance = scope.locator("[data-hobs-distance]")
    time = scope.locator("[data-hobs-time]")
    expect(distance).to_have_accessible_name(re.compile(r"距|位置"))
    expect(time).to_have_accessible_name(re.compile(r"时间|时刻"))
    play = scope.locator("[data-hobs-play]")
    expect(play).to_be_visible()
    expect(play).not_to_have_text(re.compile(r"暂停"))
    if not reduced:
        expect(scope.locator("[data-hobs-canvas]")).to_be_visible()
    range_to(distance, 2.5)
    range_to(time, 2.25)
    read(scope, "distance-out", 2.5)
    read(scope, "time-out", 2.25)
    read(scope, "arrival", 2.5)
    far = history_text(scope)
    require(FIRST_A.search(far) and not FIRST_B.search(far), f"Far receiver at 2.25s: {far}")
    # A nearer test detector really changes the result at the same model time.
    range_to(distance, 1.5)
    range_to(time, 2.25)
    read(scope, "distance-out", 1.5)
    read(scope, "time-out", 2.25)
    read(scope, "arrival", 1.5)
    near = history_text(scope)
    require(FIRST_A.search(near) and FIRST_B.search(near), f"Near receiver at 2.25s: {near}")

    view = scope.locator("[data-hobs-view]")
    expect(view).to_be_visible()
    before_view = view.evaluate(
        "(el) => [el.value || '', el.getAttribute('aria-pressed'), el.textContent.trim(), el.closest('#homeObservatory').getAttribute('data-hobs-angle')]"
    )
    if view.evaluate("(el) => el.tagName === 'SELECT'"):
        options = view.locator("option").evaluate_all("(opts) => opts.map(o=>o.value)")
        candidate = next(candidate for candidate in options if candidate != view.input_value())
        view.select_option(candidate)
    else:
        view.focus()
        view.press("Enter")
    after_view = view.evaluate(
        "(el) => [el.value || '', el.getAttribute('aria-pressed'), el.textContent.trim(), el.closest('#homeObservatory').getAttribute('data-hobs-angle')]"
    )
    require(before_view != after_view, "Keyboard view change does not expose the new view state (value, name, pressed or angle)")
    read(scope, "distance-out", 1.5)
    read(scope, "time-out", 2.25)
    read(scope, "arrival", 1.5)
    require(history_text(scope) == near, "Camera changed the physics event sequence")
    maybe_shot(page, shots, width, "02-lab")
    step = scope.locator("[data-hobs-step]")
    step.focus()
    step.press("Enter")
    require(float(time.input_value()) > 2.25, "Single step does not advance model time")
    scope.locator("[data-hobs-reset]").click()
    read(scope, "time-out", 0)
    no_side_scroll(page, "main observatory")


def assert_crossing(page, width, shots, full_media):
    act = page.locator("#v5Cross")
    act.locator("#waveStage").scroll_into_view_if_needed()
    phase = act.locator("#phase")
    expect(phase).to_be_enabled()
    wave = act.locator("#wave")
    expect(wave).to_be_visible()
    path = wave.locator('[data-wave="3"]')
    if not path.count():
        path = wave.locator("path").last
    phase_zero = act.locator('[data-p="0"]')
    phase_zero.click()
    original = path.get_attribute("d")
    expect(act.locator("#amp")).to_have_text(re.compile(r"2(?:\.00)?\s*A"))
    act.locator('[data-p="180"]').focus()
    act.locator('[data-p="180"]').press("Enter")
    close(numeric(act.locator("#amp").inner_text()), 0, "equal-wave cancellation")
    require(original and original != path.get_attribute("d"), "2D curve does not redraw at cancellation")
    act.locator("#halfWave").click()
    close(numeric(act.locator("#amp").inner_text()), .5, "half-amplitude cancellation residual")

    film = act.locator("#homeFilmDisclosure")
    expect(film).to_be_visible()
    summary = film.locator("summary")
    expect(summary).to_be_visible()
    if film.get_attribute("open") is None:
        summary.focus()
        summary.press("Enter")
    video = film.locator("video")
    expect(video).to_be_visible()
    require(video.get_attribute("controls") is not None and video.get_attribute("autoplay") is None,
            "Course short film needs player controls and no autoplay")
    require(video.get_attribute("poster"), "Course film has no poster")
    require(video.get_attribute("aria-label") or video.get_attribute("aria-labelledby"),
            "Course film has no accessible name")
    caption = video.locator('track[kind="captions"]')
    expect(caption).to_have_attribute("srclang", re.compile(r"^zh", re.I))
    source_urls = (
        video.evaluate("(el) => el.poster"),
        caption.evaluate("(el) => el.src"),
        video.locator("source").first.evaluate("(el) => el.src"),
    )
    if full_media:
        for resource in source_urls:
            require(urlsplit(resource).path.startswith(PREFIX), f"Film resource escaped Pages prefix: {resource}")
        require(page.request.get(source_urls[0]).ok, "Local film poster returns an error")
        captions = page.request.get(source_urls[1])
        require(captions.ok and captions.text().lstrip("\ufeff").startswith("WEBVTT") and
                "-->" in captions.text(), "Course chapter captions missing or empty")
        has_video = page.request.get(source_urls[2], headers={"Range": "bytes=0-1023"})
        require(has_video.ok and has_video.headers.get("content-type", "").startswith("video/"),
                f"Course movie HTTP response is not video: {has_video.status} {has_video.headers}")
        video.evaluate("(el) => el.load()")
        page.wait_for_function("(q) => document.querySelector(q).readyState >= 1", arg="#homeFilmDisclosure video",
                               timeout=12000)
        require(video.evaluate("(el) => el.duration > 1 && el.videoWidth > 0"),
                "Chromium could not decode the course movie metadata")
    no_side_scroll(page, "follow-on wave/film")
    maybe_shot(page, shots, width, "03-film")
    phase.scroll_into_view_if_needed()
    maybe_shot(page, shots, width, "03-wave")


def assert_library(page, width, shots, verify_links):
    lessons = page.locator("#lessons")
    books = page.locator("#books")
    footer = page.locator("#cine-end")
    exist_once = ["#film", "#waves", "#v5Cross", "#lessons", "#books", "#cine-end",
                  "#atlas", "#finder", "#volumes"]
    for selector in exist_once:
        require(page.locator(selector).count() == 1, f"Missing or duplicate anchor {selector}")
    stops = [page.locator(f'[data-frame="{i:02}"]').first for i in range(1, 7)]
    tops = []
    for stop in stops:
        expect(stop).to_be_visible()
        tops.append(stop.evaluate("(el) => el.getBoundingClientRect().top + window.scrollY"))
    require(all(a < b for a, b in zip(tops, tops[1:])), f"Scroll chapters out of order: {tops}")
    expect(lessons).to_be_visible()
    expect(books).to_be_visible()
    links = books.locator("#volumes a[href]")
    expect(links).to_have_count(8)
    for i, link in enumerate(links.all(), start=1):
        href = link.evaluate("(el) => new URL(el.href).pathname")
        suffix = "/sample/index.html" if i == 1 else f"/vol{i}/index.html"
        require(href.endswith(suffix), f"Volume {i} href does not point to its index: {href}")
    for id_, lesson in [("frontierCharge", "L4-15"), ("frontierGlobe", "L6-05")]:
        link = page.locator(f"#{id_}")
        if link.evaluate("(el) => el.tagName !== 'A'"):
            link = link.locator(f'a[href="#{lesson}"]').first
        expect(link).to_be_visible()
        expect(link).to_have_attribute("href", f"#{lesson}")
        if verify_links:
            link.click()
            expect(page).to_have_url(re.compile(rf"#{lesson}$"))
            expect(page.locator(f'[data-spacetime-course="{lesson}"]')).to_be_visible()
            page.go_back()
            expect(page.locator("#film")).to_be_visible()
            require(page.locator("#waves #homeObservatory").count() == 1,
                    f"Returning from {lesson} duplicated or lost the home bench")
    books.scroll_into_view_if_needed()
    maybe_shot(page, shots, width, "05-atlas")
    footer.scroll_into_view_if_needed()
    expect(footer).to_be_visible()
    require(footer.locator("a[href]:visible").count() >= 1, "End of page has no useful link")
    no_side_scroll(page, "atlas/footer")
    maybe_shot(page, shots, width, "06-footer")


def check(page, url, width, height, reduced, shots, full):
    errors = []
    media_requests = []
    page.on("request", lambda request: media_requests.append(request.url) if urlsplit(request.url).path.endswith(".webm") else None)
    page.on("pageerror", lambda error: errors.append(str(error)))
    document = page.goto(url, wait_until="domcontentloaded")
    require(document and document.ok, f"Homepage failed {url!r}")
    no_side_scroll(page, "hero")
    scope = goto_hero_to_bench(page, width, height, shots)
    hero_text = page.locator("#film").inner_text()
    lab_text = page.locator("#waves").inner_text()
    require(re.search(r"黑洞|引力|吸积", hero_text), "Black-hole/astronomy intro is no longer visible")
    require(re.search(r"真空", lab_text) and re.search(r"理想|不模拟|惯性系|平直", lab_text),
            "Bench does not label the conditions separating it from the cinematic hero")
    assert_bench(scope, page, width, shots, reduced)
    require(not media_requests, f"Homepage preloaded course video before the reader opened it: {media_requests}")
    assert_crossing(page, width, shots, full_media=full)
    assert_library(page, width, shots, verify_links=full)
    require(not errors, "Unhandled page JS errors: " + "; ".join(errors))
    print(f"PASS {width}×{height} {'reduced motion' if reduced else 'normal motion'}"
          f"{' / real route, film and captions checks' if full else ''}", flush=True)


def run(args, url):
    shots = args.screenshots
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        launch = {"args": ["--no-sandbox"]}
        if args.chromium:
            launch["executable_path"] = args.chromium
        browser = playwright.chromium.launch(**launch)
        try:
            roster = [p for p in PORTS if not args.width or p[0] in args.width]
            roster = [(w, h, False) for w, h in roster] + [(w, h, True) for w, h in roster if w in (390, 1440)]
            for index, (width, height, reduced) in enumerate(roster):
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    reduced_motion="reduce" if reduced else "no-preference",
                    is_mobile=width <= 390,
                    has_touch=width <= 390,
                )
                try:
                    suffix = shots / "reduced" if shots and reduced else shots
                    if suffix:
                        suffix.mkdir(parents=True, exist_ok=True)
                    check(context.new_page(), url, width, height, reduced, suffix, full=index == 0 or width == 1440 and not reduced)
                finally:
                    context.close()
            if any(width == 390 for width, _, _ in roster):
                fallback = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
                try:
                    fallback.add_init_script(
                        """(() => {
                          const native = HTMLCanvasElement.prototype.getContext;
                          HTMLCanvasElement.prototype.getContext = function (...args) {
                            return this.hasAttribute('data-hobs-canvas') ? null : native.apply(this, args);
                          };
                        })();"""
                    )
                    page = fallback.new_page()
                    page.goto(url + ("" if url.endswith("/") else "/") + "#waves", wait_until="domcontentloaded")
                    bench = page.locator("#homeObservatory")
                    expect(bench).to_be_visible()
                    range_to(bench.locator("[data-hobs-distance]"), 1.5)
                    range_to(bench.locator("[data-hobs-time]"), 2.25)
                    read(bench, "arrival", 1.5)
                    require(FIRST_B.search(history_text(bench)), "Canvas-disabled learner cannot recover the receipt event")
                    no_side_scroll(page, "canvas-disabled fallback")
                    print("PASS 390×844 with bench Canvas context disabled / direct #waves entry", flush=True)
                finally:
                    fallback.close()
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Existing Pages-prefix preview URL; omitted starts a local static server")
    parser.add_argument("--chromium", default=os.environ.get("CHROMIUM_EXECUTABLE"))
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--width", action="append", type=int, choices=[w for w, _ in PORTS])
    config = parser.parse_args()
    if config.url:
        run(config, config.url)
    else:
        factory = functools.partial(ProjectPages, directory=ROOT)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), factory) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                run(config, f"http://127.0.0.1:{server.server_port}{PREFIX}")
            finally:
                server.shutdown()
