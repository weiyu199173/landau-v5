"""通用项门禁：console/pageerror、外部请求、横溢、对比度、键盘、打印、reduced-motion、标题/alt。"""
import json
import sys

from playwright.sync_api import sync_playwright

from lib import BASE, PAGES, CONTRAST_JS, TABBABLE_JS, save, track, external

HEAD_JS = r"""
() => {
  const heads = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => +h.tagName[1]);
  let jumps = [];
  for (let i = 1; i < heads.length; i++) {
    if (heads[i] - heads[i - 1] > 1) jumps.push([heads[i - 1], heads[i]]);
  }
  const imgs = [...document.images];
  return {
    h1: document.querySelectorAll('h1').length,
    jumps: jumps.length,
    jumpSample: jumps.slice(0, 5),
    img: imgs.length,
    imgNoAlt: imgs.filter(i => !i.hasAttribute('alt')).length,
    svgImg: [...document.querySelectorAll('svg[role="img"]')].length,
    svgImgNoName: [...document.querySelectorAll('svg[role="img"]')].filter(s =>
      !s.getAttribute('aria-label') && !s.querySelector('title')).length,
    lang: document.documentElement.getAttribute('lang'),
    title: document.title,
  };
}
"""

OVERFLOW_JS = r"""
() => {
  const de = document.documentElement;
  const cw = de.clientWidth;
  const bad = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    if (cs.display === 'none' || cs.visibility === 'hidden' || !r.width) continue;
    if (r.right > cw + 1 || r.left < -1) {
      bad.push({tag: el.tagName.toLowerCase(), cls: (el.className || '').toString().slice(0, 36),
                left: +r.left.toFixed(1), right: +r.right.toFixed(1)});
    }
  }
  return {sw: de.scrollWidth, cw, docOverflow: Math.max(0, de.scrollWidth - cw),
          offenders: bad.length, sample: bad.slice(0, 6)};
}
"""


def one(browser_name, p, page_path, width, height):
    browser = getattr(p, browser_name).launch()
    rec = {"browser": browser_name, "width": width, "page": page_path}
    ctx = browser.new_context(viewport={"width": width, "height": height})
    pg = ctx.new_page()
    errors, requests, failed = [], [], []
    track(pg, errors, requests, failed)
    pg.goto(BASE + page_path, wait_until="load")
    pg.wait_for_timeout(650)

    rec["console_errors"] = [e for e in errors]
    rec["requests"] = len(requests)
    rec["external"] = external(requests)
    rec["failed"] = [f for f in failed if not f["url"].startswith("data:")]
    rec["overflow"] = pg.evaluate(OVERFLOW_JS)
    rec["head"] = pg.evaluate(HEAD_JS)

    rec["contrast_dark"] = pg.evaluate(CONTRAST_JS)
    pg.evaluate("()=>window.LabTheme && window.LabTheme.setMode('light')")
    pg.wait_for_timeout(250)
    rec["contrast_light"] = pg.evaluate(CONTRAST_JS)
    rec["mode_light_bg"] = pg.evaluate("()=>getComputedStyle(document.documentElement).backgroundColor")
    pg.evaluate("()=>window.LabTheme && window.LabTheme.setMode('night')")
    pg.wait_for_timeout(150)

    # 键盘：真实 Tab 遍历，记录 DOM 顺序、尺寸与可访问名
    tab = pg.evaluate(TABBABLE_JS)
    rec["tabbable"] = len(tab)
    pg.evaluate("""()=>{document.activeElement && document.activeElement.blur();
      document.body.setAttribute('tabindex','-1'); document.body.focus();
      document.body.removeAttribute('tabindex'); window.scrollTo(0,0);}""")
    seq, seen, zero, noname, inversions = [], set(), 0, 0, 0
    for _ in range(700):
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(6)
        cur = pg.evaluate(
            """()=>{const a=document.activeElement; if(!a||a===document.body) return null;
            const r=a.getBoundingClientRect();
            return {tag:a.tagName.toLowerCase(), dom:a.getAttribute('data-dom-i'),
                    text:(a.getAttribute('aria-label')||a.textContent||a.getAttribute('placeholder')||'').replace(/\\s+/g,' ').trim().slice(0,30),
                    w:+r.width.toFixed(1), h:+r.height.toFixed(1), id:a.id||''};}"""
        )
        if not cur:
            continue
        key = (cur["dom"], cur["tag"], cur["text"])
        if key in seen:
            break
        seen.add(key)
        seq.append(cur)
        if cur["w"] < 1 or cur["h"] < 1:
            zero += 1
        if not cur["text"] and cur["tag"] in ("a", "button", "summary"):
            noname += 1
        if len(seq) > 1 and cur["dom"] is not None:
            prev = seq[-2]["dom"]
            if prev is not None and int(cur["dom"]) < int(prev):
                inversions += 1
    rec["focus_seq"] = len(seq)
    rec["focus_zero_size"] = zero
    rec["focus_noname"] = noname
    rec["focus_order_inversions"] = inversions
    rec["focus_sample"] = seq[:4] + (["..."] if len(seq) > 8 else []) + seq[-3:]
    rec["focus_unreached_vs_tabbable"] = max(0, len(tab) - len(seq))

    # 打印
    pg.emulate_media(media="print")
    pg.wait_for_timeout(200)
    rec["print"] = pg.evaluate(
        """()=>{const de=document.documentElement; const bar=document.querySelector('.topbar');
        const art=document.querySelector('article.lesson')||document.querySelector('main');
        return {sw:de.scrollWidth,cw:de.clientWidth,overflow:Math.max(0,de.scrollWidth-de.clientWidth),
        topbar:bar?getComputedStyle(bar).display:null,
        articleH:art?+art.getBoundingClientRect().height.toFixed(1):null,
        textLen:(document.body.innerText||'').trim().length};}"""
    )
    pg.emulate_media(media="screen")
    ctx.close()

    # reduced-motion
    ctx2 = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce")
    pg2 = ctx2.new_page()
    pg2.goto(BASE + page_path, wait_until="load")
    pg2.wait_for_timeout(700)
    rec["reduced_motion"] = pg2.evaluate(
        """()=>{
        const running=(document.getAnimations?document.getAnimations():[]).filter(a=>a.playState==='running');
        const bad=running.filter(a=>{const t=a.effect&&a.effect.getTiming?a.effect.getTiming():null;return t&&t.duration>20;});
        let maxTr=0, ex='';
        for(const el of document.querySelectorAll('.term,.topbar,.topbar a,.gloss-panel,.readbar i,article h2')){
          const durations=getComputedStyle(el).transitionDuration.split(',').map(s=>parseFloat(s)*1000);
          const m=Math.max(0,...durations); if(m>maxTr){maxTr=m;ex=el.className||el.tagName;}
        }
        return {animations:running.length,longAnimations:bad.length,maxTransitionMs:+maxTr.toFixed(1),example:ex,
                scrollBehavior:getComputedStyle(document.documentElement).scrollBehavior};}"""
    )
    ctx2.close()
    browser.close()
    return rec


def main():
    out = []
    with sync_playwright() as p:
        for bn in ("chromium", "firefox"):
            for width, height in ((1280, 800), (390, 844)):
                for pg in PAGES:
                    r = one(bn, p, pg, width, height)
                    out.append(r)
                    bad = (len(r["console_errors"]), len(r["external"]), r["overflow"]["docOverflow"],
                           r["contrast_dark"]["violations"], r["contrast_light"]["violations"],
                           r["focus_order_inversions"], r["print"]["overflow"],
                           r["reduced_motion"]["longAnimations"])
                    print(f'{bn:8} {width:4} {pg:20} err={bad[0]} ext={bad[1]} ovf={bad[2]} '
                          f'cD={bad[3]} cL={bad[4]} inv={bad[5]} print={bad[6]} rm={bad[7]} '
                          f'focus={r["focus_seq"]}/{r["tabbable"]}', flush=True)
            save("general.json", out)
    save("general.json", out)
    print("saved", len(out))


if __name__ == "__main__":
    sys.exit(main())
