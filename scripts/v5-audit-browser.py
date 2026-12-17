#!/usr/bin/env python3
"""Visit every shipped HTML page; inspect math and exercise formula/glossary cards."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PROBE = '''
() => {
  const result={title:document.title, count:{}, issues:{}, examples:{}};
  const els=(s)=>[...document.querySelectorAll(s)];
  const count=(k,n)=>{if(n)result.count[k]=n};
  const issue=(k,items)=>{if(items.length){result.issues[k]=items.length;result.examples[k]=items.slice(0,6)}};
  count('math',els('.katex').length);
  issue('mathParse',els('.katex-error').map(x=>[x.closest('.eq')?.id,x.getAttribute('title'),x.textContent.slice(0,200)]));
  const cards=window.LANDAU_FORMULA_CARDS||[];
  const refs=new Set(els('[data-eq-card]').map(x=>x.dataset.eqCard));
  count('formulaCards',cards.length);
  count('formulaTargets',refs.size);
  issue('unlinkedCard',cards.filter(c=>!refs.has(c.id)).map(c=>[c.id,c.eq_id,c.tex]));
  const texFailures=[];
  for(const e of els('[data-eq-card]')){
    e.click();
    const panel=document.querySelector('.fc-panel');
    const raw=panel?[...panel.querySelectorAll('.fc-tex-raw')]:[];
    for(const node of raw)texFailures.push([e.dataset.eqCard,node.textContent]);
    window.LANDAU_FORMULAS?.close();
  }
  issue('cardMathParse',texFailures);
  const terms=els('.gloss-item[data-term]');
  count('glossaryInstances',terms.length);
  const termIds=new Set(terms.map(x=>x.dataset.term));
  issue('orphansGlossary',els('.term[data-term]').filter(x=>!termIds.has(x.dataset.term)).map(x=>x.dataset.term));
  if (document.documentElement.scrollWidth>innerWidth+2) {
    const candidates=els('body *').filter(e=>!e.closest('svg') && e.getBoundingClientRect().right>innerWidth+2 && !e.parentElement.closest('.katex, .eq, .tabwrap'));
    issue('overflow',[...new Set(candidates.map(e=>e.tagName+'.'+String(e.className).split(' ')[0]))]);
  }
  return result;
}
'''

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def copyfile(self, src, dst):
        try: super().copyfile(src, dst)
        except (ConnectionResetError, BrokenPipeError): pass

def scan(paths,base,width,skip_cards):
    rows=[]
    with sync_playwright() as pw:
        opts = dict(executable_path=os.environ['LANDAU_CHROMIUM']) if os.environ.get('LANDAU_CHROMIUM') else {}
        browser=pw.chromium.launch(**opts,args=['--no-sandbox','--disable-dev-shm-usage'])
        context=browser.new_context(viewport={'width':width,'height':844},reduced_motion='reduce')
        page=context.new_page()
        errs, missing=[], []
        page.on('pageerror',lambda e: errs.append(str(e)))
        page.on('console', lambda m: errs.append(m.text) if m.type=='error' and ('KaTeX' in m.text or 'ParseError' in m.text) else None)
        page.on('response',lambda r: missing.append([r.status,urlsplit(r.url).path]) if r.status>=400 and r.url.startswith(base) else None)
        for path in paths:
            errs.clear();missing.clear()
            try:
                response=page.goto(base+path,wait_until='load',timeout=20000)
                if not response or response.status>=400: raise RuntimeError('page response unavailable')
                page.evaluate('Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,1500))])')
                probe=PROBE if not skip_cards else PROBE.replace("for(const e of els('[data-eq-card]')){","for(const e of []){")
                verdict=page.evaluate(probe)
                rows.append({'path':path,'errors':list(errs),'missing':list(missing),**verdict})
            except Exception as e:
                rows.append({'path':path,'errors':[str(e)]})
        browser.close()
    return rows

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--match',default='.')
    p.add_argument('--skip-cards',action='store_true')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    paths=[s for s in subprocess.check_output(['git','ls-files','*.html'],cwd=ROOT,text=True).splitlines() if re.search(args.match,s)]
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp,'landau-v5').symlink_to(ROOT,target_is_directory=True)
        with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=tmp)) as server, ThreadPoolExecutor(args.jobs) as pool:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            base=f'http://127.0.0.1:{server.server_port}/landau-v5/'
            futures=[pool.submit(scan,paths[i::args.jobs],base,args.width,args.skip_cards) for i in range(args.jobs)]
            rows=sorted([row for f in futures for row in f.result()],key=lambda r:r['path'])
            args.out.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
            counts, issues=Counter(), Counter()
            for row in rows:
                counts.update(row.get('count',{}));issues.update(row.get('issues',{}))
                issues['pageErrors']+=len(row.get('errors',[]));issues['failedLocalRequests']+=len(row.get('missing',[]))
            print(json.dumps(dict(pages=len(rows),width=args.width,counts=counts,issues=issues),ensure_ascii=False))
            server.shutdown()
