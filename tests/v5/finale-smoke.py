"""Cinematic homepage: true media use, lazy loading, accessible fallback, classroom handover."""
import os
from pathlib import Path
import runpy
from playwright.sync_api import expect, sync_playwright

module=runpy.run_path(str(Path(__file__).with_name("integration-smoke.py")),run_name='finale')
flags={"executable_path":os.environ["LANDAU_CHROMIUM"]} if os.getenv("LANDAU_CHROMIUM") else {}
with module['host']() as site, sync_playwright() as pw:
    browser=pw.chromium.launch(**flags)
    context=browser.new_context(viewport={'width':1440,'height':900},reduced_motion='no-preference')
    page=context.new_page()
    req=[]
    errors=[]
    page.on('request',lambda r:req.append(r.url))
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(site,wait_until='networkidle')
    expect(page.locator('#film h1')).to_have_text('数理炼气篇。')
    assert not any('aperture.ogg' in r or 'aperture.m4a' in r for r in req)
    assert not any('sample/assets/katex.css' in r for r in req)
    assert not any('/sky/galaxy' in r for r in req)
    expect(page.locator('#apertureSound')).to_have_attribute('aria-pressed','false')
    page.wait_for_function("document.querySelector('#apertureHeroVideo').videoWidth>500")
    page.get_by_role('button',name='开启配乐').click()
    expect(page.locator('#apertureSound')).to_have_attribute('aria-pressed','true')
    assert any('aperture.ogg' in r for r in req)
    page.locator('#filmMotion').click()
    expect(page.locator('#home')).to_have_attribute('data-journey-mode','reduced')
    page.wait_for_function("document.querySelector('#apertureHeroVideo').paused")
    picker=page.locator('#scenePicker')
    trigger=page.locator('header > nav [data-picker]')
    trigger.press('Enter')
    expect(picker).to_be_visible()
    expect(picker.locator('a')).to_have_count(8)
    page.keyboard.press('Escape')
    expect(trigger).to_be_focused()
    trigger.click()
    picker.locator('a[href="#volume-5"]').click()
    expect(picker).not_to_be_visible()
    expect(page.locator('#volume-5 h2')).to_be_in_viewport()
    assert not any(r.count('?release=')>1 for r in req)
    page.locator('#volume-5').get_by_text('读对应课节').click()
    expect(page.locator('#desk')).to_be_visible()
    expect(page.locator('#apertureSound')).to_be_hidden()
    expect(page.locator('#apertureSound')).to_have_attribute('aria-pressed','false')
    assert any('sample/assets/katex.css' in r for r in req)
    assert not errors,errors
    context.close()
    for width, height in [(320,568),(390,844),(568,320)]:
        page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
        page.goto(site,wait_until='domcontentloaded')
        expect(page.locator('#home')).to_have_attribute('data-journey-mode','reduced')
        expect(page.locator('.nineStart')).to_be_in_viewport(ratio=1)
        page.locator('.v5Nav summary').click()
        page.locator('.v5Nav [data-picker]').click()
        page.locator('#scenePicker a[href="#lessons"]').click()
        expect(page.locator('#lessons h2')).to_be_in_viewport()
        for node in page.locator('#home>[data-frame]').all():
            node.evaluate("(el)=>el.scrollIntoView({behavior:'instant'})")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert page.locator('#apertureHeroVideo').evaluate("(v)=>!v.getAttribute('src') && v.paused")
        page.locator('.brand').click()
        page.locator('.apertureGhost').click()
        expect(page.locator('#volumes > a').first).to_be_in_viewport()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.close()
    context=browser.new_context(java_script_enabled=False)
    page=context.new_page()
    page.goto(site)
    for link in page.locator('.apertureSource').all():
        assert '.html#s-L' in link.get_attribute('href')
    assert page.locator('.apertureSource').count()==8
    expect(page.locator('#home > [data-frame]')).to_have_count(9)
    page.locator('#nineIndex > summary').click()
    expect(page.locator('#volumes>a')).to_have_count(8)
    print('PASS cinema: opening film, opt-in audio, lazy plates, 320/390 static, original anchor and classroom handover',flush=True)
    browser.close()
