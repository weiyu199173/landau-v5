#!/usr/bin/env python3
"""Hit-test the mobile workspace and reader at the Pages project subpath."""
import os
from pathlib import Path
import runpy
import re
import sys

from playwright.sync_api import expect, sync_playwright

host = runpy.run_path(str(Path(__file__).with_name('integration-smoke.py')))['host']
engine = sys.argv[1] if len(sys.argv)>1 else 'chromium'
widths = [(320,568),(390,844),(568,320),(700,390),(768,1024),(800,900),(1440,900)]

def inspect_controls(page):
    hidden = page.locator('#desk .readingModes > :not([hidden])').evaluate_all('''nodes=>nodes.flatMap(el=>{
      const b=el.getBoundingClientRect(),x=b.left+b.width/2,y=b.top+b.height/2;
      if(!b.width||!b.height||b.left<-1||b.right>innerWidth+1||!el.contains(document.elementFromPoint(x,y)))return [el.id||el.textContent];
      return [];
    })''')
    assert not hidden, hidden

def document_fit(page):
    metrics=page.evaluate('''()=>[document.documentElement.clientWidth,document.documentElement.scrollWidth,visualViewport?.width??innerWidth,scrollY]''')
    assert abs(metrics[0]-metrics[1])<=1 and abs(metrics[0]-metrics[2])<=1,metrics

with host() as site, sync_playwright() as p:
    opts = {'executable_path':os.environ['LANDAU_CHROMIUM']} if engine=='chromium' and os.getenv('LANDAU_CHROMIUM') else {}
    browser=getattr(p,engine).launch(**opts)
    for w,h in widths:
        is_touch=w<1000
        ctx=browser.new_context(viewport={'width':w,'height':h},has_touch=is_touch,is_mobile=is_touch,reduced_motion='reduce')
        page=ctx.new_page()
        page.set_default_timeout(9000)
        reader_network = []
        page.on('request', lambda r: reader_network.append(('request', r.url)) if '?iv=embed' in r.url else None)
        page.on('response', lambda r: reader_network.append(('response',r.status,r.url)) if '?iv=embed' in r.url else None)
        page.on('requestfailed', lambda r: reader_network.append(('failed',r.failure,r.url)) if '?iv=embed' in r.url else None)
        page.on('pageerror', lambda e: reader_network.append(('error',str(e))))
        def press(loc):
            # Linux WebKit's simulated touch stalls when a subframe is still reflowing.
            # Its mobile geometry and actual hit targets are verified with pointer input.
            return loc.tap() if is_touch and engine=='chromium' else loc.click()
        page.goto(site+'#L4-15')
        expect(page.locator('.v5ClassHook')).to_be_attached()
        assert page.locator('.v5ClassHook').evaluate('(el)=>getComputedStyle(el).position')!='fixed'
        inspect_controls(page)
        practice=page.locator('.v5-practiceLink')
        press(practice)
        expect(page.locator('#desk')).to_have_attribute('data-view','text' if w<=600 or h<=440 else 'pair')
        expect(page.locator('#original iframe')).to_be_visible()
        original=page.frame_locator('#original iframe')
        try:
            expect(original.locator('article.lesson h1')).to_be_visible(timeout=20000)
        except AssertionError:
            info=page.locator('#original iframe').evaluate('''f=>{
                const doc=f.contentDocument;
                const box=f.getBoundingClientRect();
                return {src:f.src,url:doc?.URL,state:doc?.readyState,hasArticle:!!doc?.querySelector('article.lesson'),
                  h1:doc?.querySelector('h1')?.textContent,box:[box.x,box.y,box.width,box.height],
                  view:document.querySelector('#desk').dataset.view,scrollY,innerWidth,
                  status:document.querySelector('.readerStatus')?.textContent}
            }''')
            print('READER DIAGNOSTICS',engine,w,h,info,reader_network[-20:],flush=True)
            raise
        expect(page.locator('#original iframe')).not_to_have_attribute('aria-busy','true',timeout=15000)
        assert page.evaluate('scrollY')<=1
        inspect_controls(page)
        press(page.locator('[data-read=pair]'))
        assert page.locator('#original iframe').bounding_box()['height']>=120
        inspect_controls(page)
        press(page.locator('#v5MapToggle'))
        panel=page.locator('#v5MapPanel')
        expect(panel.locator('.v5-mapClose')).to_be_focused()
        press(panel.locator('li a').nth(2))
        expect(panel).to_be_hidden()
        anchor=page.locator('#fullText').get_attribute('href').split('#')[1]
        target=page.frame_locator('#original iframe').locator('#'+anchor)
        expect(target).to_be_attached()
        page.wait_for_function('''id=>{const f=document.querySelector('#original iframe'),node=f?.contentDocument?.getElementById(id);
          const y=node?.getBoundingClientRect().top;return Number.isFinite(y)&&y>=-2&&y<45&&scrollY<=1;}''',arg=anchor)
        document_fit(page)
        if w<=700:
            page.close()
            page=ctx.new_page()
            page.set_default_timeout(9000)
            page.goto(site+'vol8/index.html')
            expect(page.locator('.premiere a').first).to_be_in_viewport()
            menu=page.locator('.reader-menu')
            press(menu.locator('summary'))
            links=menu.locator('nav a')
            assert links.count()>=5
            assert links.first.bounding_box()['height']>=44
            page.keyboard.press('Escape')
            expect(menu.locator('summary')).to_be_focused()
            assert not menu.get_attribute('open')
        print(f'PASS {engine}: {w}×{h} teaching workspace, tap or click, and fragment restoration',flush=True)
        ctx.close()
    ctx=browser.new_context(viewport={'width':320,'height':568},has_touch=True,is_mobile=True,reduced_motion='reduce')
    page=ctx.new_page()
    for directory in ['sample']+[f'vol{i}' for i in range(2,9)]:
        page.goto(site+directory+'/index.html')
        rows=page.locator('.v5-toc-pair')
        assert rows.count()
        raw=rows.first.locator('.toc-item')
        expect(raw).to_have_attribute('href',re.compile(r'^L[0-7]-\d{2}\.html$'))
        assert rows.first.locator('.v5-toc-class').bounding_box()['height']>=44
        expect(page.locator('.premiere .launch a').first).to_have_attribute('href',re.compile(r'#L[0-7]-\d{2}/ch1$'))
        document_fit(page)
    for slug in ['vol4/L3-17.html','vol4/L3-20.html','vol5/L4-06.html','vol5/L4-23.html','vol7/L6-15.html','vol7/L6-19.html','vol7/L6-22.html','vol8/L7-02.html','vol8/L7-04.html','vol8/L7-06.html','search.html','symbols.html','progress.html','notes/manage.html','foundation.html','spec.html']:
        page.goto(site+slug)
        document_fit(page)
        if slug=='progress.html':
            expect(page.locator('.pstat')).to_have_count(178)
            assert page.locator('.pstat').first.bounding_box()['height']>=44
        if slug=='symbols.html':
            button=page.locator('.symbol-table .sym-hit').first
            button.tap() if engine=='chromium' else button.click()
            expect(page.locator('.sym-card')).to_be_visible()
            page.keyboard.press('Escape')
            expect(button).to_be_focused()
    page.goto(site+'vol5/L4-15.html')
    for trigger,panel,close in [('.term[tabindex="0"]','.gloss-panel','.gloss-close'),('[data-eq-card]','.fc-panel','.fc-close')]:
        hit=page.locator(trigger).first
        hit.tap() if engine=='chromium' else hit.click()
        expect(page.locator(panel)).to_have_attribute('aria-modal','true')
        expect(page.locator(close)).to_be_focused()
        for _ in range(9):
            page.keyboard.press('Tab')
            assert page.locator(panel).evaluate('(e)=>e.contains(document.activeElement)')
        page.keyboard.press('Escape')
        expect(hit).to_be_focused()
    paper_mode=page.locator('.theme-toggle')
    paper_mode.tap() if engine=='chromium' else paper_mode.click()
    expect(page.locator('html')).to_have_attribute('data-mode','light')
    document_fit(page)
    print(f'PASS {engine}: eight volume entrances, narrow formulas, six utilities, modal focus and paper mode',flush=True)
    browser.close()
