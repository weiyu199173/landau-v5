"""Published utility workflows with real browser storage and Pages-style URLs."""
from pathlib import Path
import importlib.util
import json
import os
from playwright.sync_api import expect, sync_playwright

spec=importlib.util.spec_from_file_location('site_host',Path(__file__).with_name('integration-smoke.py'))
site=importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

with site.host() as base, sync_playwright() as pw:
    opts={'executable_path':os.environ['LANDAU_CHROMIUM']} if os.environ.get('LANDAU_CHROMIUM') else {}
    browser=pw.chromium.launch(**opts)
    for width in (390,1280):
        ctx=browser.new_context(viewport={'width':width,'height':844},reduced_motion='reduce')
        page=ctx.new_page()
        page.goto(base+'search.html')
        assert page.evaluate('window.SEARCH_INDEX.length')==1330
        assert page.evaluate('new Set(SEARCH_INDEX.map(x=>x.a)).size')==1330
        q=page.locator('#q')
        q.fill('能约的只有因子')
        hit=page.locator('.sr-item').first
        expect(hit).to_have_attribute('href','sample/L0-01.html#s-L0-01-04')
        hit.click()
        expect(page.locator('#s-L0-01-04')).to_be_visible()
        page.goto(base+'search.html')
        page.locator('#q').fill('unfindable-zzzz-2484105')
        expect(page.locator('.sr-empty')).to_contain_text('没有匹配')
        page.goto(base+'symbols.html')
        expect(page.locator('#sym-count')).to_contain_text('共 160 条')
        page.locator('#sym-search').fill('unfindable-zzzz-2484105')
        expect(page.locator('#sym-all .sym-empty')).to_have_count(1)
        page.goto(base+'foundation.html')
        btn=page.locator('[data-sym][data-vol="7"]').first
        btn.click()
        expect(page.locator('.sym-card')).to_be_visible()
        page.keyboard.press('Escape')
        expect(page.locator('.sym-card')).to_have_count(0)
        page.goto(base+'progress.html')
        expect(page.locator('#prog-summary')).to_contain_text('共 178 节')
        state=page.get_by_role('button',name='切换 L0-01 的阅读状态')
        expect(state).to_have_text('未读')
        state.click()
        expect(state).to_have_text('在读')
        page.reload()
        expect(state).to_have_text('在读')
        page.goto(base+'notes/manage.html')
        expect(page.locator('#nm-stats tr')).to_have_count(8)
        seeded=page.evaluate('''async()=> (await NoteStore.all()).filter(x=>x.lesson[1]==='0').length''')
        expect(page.locator('#nm-stats tr').first.locator('td').nth(1)).to_have_text(str(seeded))
        sample={'version':3,'entries':[{'id':'audit-note','lesson':'L0-01','anchor':{'quote':'测量 < 仪器 & 数据'},'body':{'understanding':'终审测试'}}]}
        page.locator('#nm-file').set_input_files({'name':'test-notes.json','mimeType':'application/json','buffer':json.dumps(sample).encode()})
        expect(page.locator('#nm-log')).to_contain_text('导入完成：1 条')
        expect(page.locator('#nm-list .q').get_by_text('测量 < 仪器 & 数据')).to_have_count(1)
        expect(page.locator('#nm-stats tr').first.locator('td').nth(1)).to_have_text(str(seeded+1))
        with page.expect_download() as info:
            page.locator('#nm-export').click()
        dl=json.loads(info.value.path().read_text())
        assert any(x['id']=='audit-note' for x in dl['entries'])
        page.once('dialog',lambda d:d.accept())
        page.locator('#nm-clear').click()
        expect(page.locator('#nm-log')).to_have_text('本地改动已清空。')
        expect(page.locator('#nm-stats tr').first.locator('td').nth(1)).to_have_text(str(seeded))
        ctx.close()
        print(f'{width}px search + symbols + progress + notes passed',flush=True)
    browser.close()
