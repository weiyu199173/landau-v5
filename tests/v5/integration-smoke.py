#!/usr/bin/env python3
"""Browser smoke against the hosted checkout; no account/browser storage is used."""
import contextlib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import re
from pathlib import Path
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
COURSES = ('L0-01', 'L1-03', 'L2-01', 'L3-14', 'L4-15', 'L5-15', 'L6-22', 'L7-10')


class Quiet(SimpleHTTPRequestHandler):
    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


@contextlib.contextmanager
def host():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, 'landau-v5').symlink_to(ROOT, target_is_directory=True)
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=tmp)) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                yield f'http://127.0.0.1:{server.server_port}/landau-v5/'
            finally:
                server.shutdown()
                worker.join(3)


def desktop(page, url):
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url, wait_until='domcontentloaded')
    expect(page.locator('#v5Pathways')).to_be_attached()
    assert page.locator('#v5Pathways details').count() == 3
    full = page.evaluate('''async () => {
      const map = window.LandauV5LessonMap;
      let n = 0;
      for (const key of Object.keys(map)) {
        await new Promise((resolve,reject) => {
          const timer=setTimeout(() => reject(new Error('题目路由超时：'+key)),2500);
          window.addEventListener('hashchange',() => {clearTimeout(timer);resolve()},{once:true});
          location.hash=key;
        });
        const names=document.querySelectorAll('#v5MapPanel li a');
        if (document.getElementById('desk').hidden ||
            document.querySelector('#v5MapPanel h2').textContent !== key+' · 教材小节' ||
            names.length !== map[key][2].length ||
            !document.querySelector('#paper .v5-practiceLink')) {
          throw new Error('教材导航/练习入口不匹配：'+key);
        }
        n++;
      }
      return n;
    }''')
    assert full == 178, full
    print(f'PASS all {full} classroom routes and original practice links', flush=True)
    for key in COURSES:
        page.goto(url + '#' + key, wait_until='domcontentloaded')
        expect(page.locator('#desk')).to_be_visible()
        expect(page.locator('.v5-practiceLink')).to_have_count(1)
        button = page.locator('#v5MapToggle')
        expect(button).to_be_visible()
        button.click()
        panel = page.locator('#v5MapPanel')
        expect(panel).to_be_visible()
        expect(panel.locator('h2')).to_contain_text(key)
        nodes = panel.locator('li a')
        assert nodes.count() >= 2, key
        items = nodes.evaluate_all('(nodes) => nodes.map(node => Number(node.hash.startsWith("#s-")))')
        assert all(items), key
        anchor = nodes.nth(1).get_attribute('data-section-anchor')
        nodes.nth(1).click()
        expect(panel).not_to_be_visible()
        expect(page.locator('#desk')).to_have_attribute('data-view', 'pair')
        expect(page.frame_locator('#original iframe').locator('#' + anchor)).to_be_attached()
        assert page.locator('#fullText').get_attribute('href').endswith('#' + anchor), key
        print(f'PASS {key} · in-class section navigation', flush=True)
    page.locator('#fullText').click()
    page.wait_for_url('**/vol8/L7-10.html#*')
    assert page.locator('h1').count() > 0
    assert not errors, '\n'.join(errors)


def homepage(context, url):
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    for width, height in [(320,568),(390,844),(1280,800)]:
        page.set_viewport_size({'width':width,'height':height})
        page.goto(url, wait_until='domcontentloaded')
        button = page.locator('[data-p="180"]')
        expect(button).to_be_enabled()
        opening = page.locator('#film .frame')
        assert opening.bounding_box()['height'] >= height-2, (width,height)
        assert button.bounding_box()['y'] >= height, (width,height)
        expect(page.locator('#film h1')).to_be_visible()
        page.locator('#film .quiet').click()
        page.wait_for_url('**/#lessons')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        expect(page.locator('#resume')).to_be_visible()
        button.click()
        expect(page.locator('#amp')).to_have_text('0.00 A')
        page.locator('#halfWave').click()
        expect(page.locator('#amp')).to_have_text('0.50 A')
        page.locator('#waveSharePanel summary').click()
        value = page.locator('#waveShareValue')
        expect(value).to_have_value(re.compile(r'#waves/v1-180-50$'))
        share = urlparse(value.input_value())
        assert share.fragment == 'waves/v1-180-50' and not share.query
        page.locator('#waveEnter').click()
        page.wait_for_url('**/#L0-15/wave-v1-180-50')
        expect(page.locator('#desk .waveBridge')).to_be_visible()
        page.locator('#courseBack').click()
        expect(page.locator('#amp')).to_have_text('0.50 A')
        print(f'PASS {width}×{height} · homepage, share and classroom/resume bridge', flush=True)
    assert not errors, '\n'.join(errors)
    page.close()
    page = context.new_page()
    page.route('**/v4/catalog.js*', lambda route: route.abort())
    page.route('**/v4/courses.js*', lambda route: route.abort())
    page.goto(url + '#books', wait_until='domcontentloaded')
    assert page.locator('#volumes > a').count() == 8
    names = page.locator('#volumes > a').evaluate_all('(nodes)=>nodes.map(n=>n.getAttribute("href"))')
    assert names == ['sample/index.html']+[f'vol{i}/index.html' for i in range(2,9)]
    print('PASS without course/index bundle · eight original volume entrances', flush=True)
    page.close()


def mobile(context, url):
    page = context.new_page()
    page.goto(url + '#L4-15', wait_until='domcontentloaded')
    toggle = page.locator('#v5MapToggle')
    expect(toggle).to_be_visible()
    toggle.focus()
    page.keyboard.press('Enter')
    expect(page.locator('#v5MapPanel')).to_be_visible()
    page.keyboard.press('Escape')
    expect(toggle).to_be_focused()
    expect(toggle).to_have_attribute('aria-expanded','false')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    print('PASS 390×844 · keyboard and no whole-page horizontal overflow', flush=True)


if __name__ == '__main__':
    with host() as url, sync_playwright() as p:
        executable = os.getenv('LANDAU_CHROMIUM')
        kwargs = {'executable_path': executable, 'args':['--no-sandbox','--disable-gpu']} if executable else {}
        with contextlib.ExitStack() as sessions:
            browser = p.chromium.launch(**kwargs)
            sessions.callback(browser.close)
            desk = browser.new_context(viewport={'width':1280,'height':800}, reduced_motion='reduce')
            sessions.callback(desk.close)
            phone = browser.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, reduced_motion='reduce')
            sessions.callback(phone.close)
            homepage(desk, url)
            desktop(desk.new_page(), url)
            mobile(phone,url)
