"""补充：对「计算样式无法判定」的图片/渐变背景文本做像素采样对比度（1280，chromium）。"""
import io
import json
import sys

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from lib import BASE, PAGES, save

CAND = r"""
() => {
  const parse = s => { const m=/rgba?\(([^)]+)\)/.exec(s||''); if(!m) return null;
    const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
  const bgOf = el => {
    let image=false, covered=true; const chain=[];
    for(let n=el;n&&n.nodeType===1;n=n.parentElement) chain.push(n);
    chain.reverse();
    for(const n of chain){ const cs=getComputedStyle(n);
      if(cs.backgroundImage&&cs.backgroundImage!=='none'){image=true;covered=false;}
      const c=parse(cs.backgroundColor); if(c&&c.a>=0.9) covered=true; }
    return {image,covered};
  };
  const sel='p,h1,h2,h3,h4,h5,h6,a,button,li,td,th,summary,label,small,strong,em,code,blockquote,figcaption,dt,dd';
  const out=[];
  for(const el of document.querySelectorAll(sel)){
    const own=[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().length);
    if(!own) continue;
    const r=el.getBoundingClientRect(), cs=getComputedStyle(el);
    if(!r.width||!r.height||cs.visibility==='hidden'||cs.display==='none') continue;
    const {image,covered}=bgOf(el); if(!image||covered) continue;
    const c=parse(cs.color); if(!c) continue;
    el.setAttribute('data-pix', String(out.length));
    out.push({pix:out.length, tag:el.tagName.toLowerCase(), cls:(el.className||'').toString().slice(0,30),
      text:(el.textContent||'').replace(/\s+/g,' ').trim().slice(0,30),
      color:[c.r,c.g,c.b], fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight,10)||400});
  }
  const n=out.length, pick=[];
  for(let i=0;i<8&&n;i++){ const k=Math.floor(i*(n-1)/7); pick.push(out[k]); }
  return {total:n, pick};
}
"""


def lum(rgb):
    v = np.asarray(rgb, dtype=float) / 255.0
    v = np.where(v <= 0.03928, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def ratio(fg, bg):
    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def main():
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (1280, 390):
            for path in PAGES:
                ctx = b.new_context(viewport={"width": width, "height": 800 if width == 1280 else 844})
                pg = ctx.new_page()
                pg.goto(BASE + path, wait_until="load")
                pg.add_style_tag(content="*,*::before,*::after{transition:none!important;animation:none!important}")
                pg.wait_for_timeout(700)
                for mode in ("night", "light"):
                    if mode == "light":
                        pg.evaluate("""()=>{ if(window.LabTheme) window.LabTheme.setMode('light');
                          else { const b=document.querySelector('.theme-toggle'); if(b) b.click(); } }""")
                        pg.wait_for_timeout(500)
                    cand = pg.evaluate(CAND)
                    rec = {"width": width, "page": path, "mode": mode, "total": cand["total"],
                           "samples": [], "fail": []}
                    for c in cand["pick"]:
                        found = pg.locator(f'[data-pix="{c["pix"]}"]').first
                        try:
                            found.scroll_into_view_if_needed(timeout=3000)
                            pg.evaluate("(i)=>document.querySelectorAll('[data-pix]')", c["pix"])
                        except Exception:
                            pass
                        pg.wait_for_timeout(60)
                        box = found.bounding_box()
                        if not box or box["width"] < 2 or box["height"] < 2:
                            continue
                        vh = pg.evaluate("()=>innerHeight")
                        x0, y0 = max(0, box["x"] - 8), max(0, box["y"] - 8)
                        clip = {"x": x0, "y": y0,
                                "width": min(width - x0, box["width"] + 16),
                                "height": min(vh - y0, box["height"] + 16)}
                        if clip["width"] < 4 or clip["height"] < 4:
                            continue
                        shot = pg.screenshot(clip=clip)
                        arr = np.asarray(Image.open(io.BytesIO(shot)).convert("RGB")).reshape(-1, 3).astype(float)
                        fg = np.array(c["color"], dtype=float)
                        dist = np.sqrt(((arr - fg) ** 2).sum(axis=1))
                        bgpix = arr[dist > 70]
                        if len(bgpix) < 30:
                            continue
                        med = np.median(bgpix, axis=0)
                        large = c["fs"] >= 24 or (c["fs"] >= 18.66 and c["fw"] >= 700)
                        need = 3.0 if large else 4.5
                        cr = round(float(ratio(fg, med)), 2)
                        rec["samples"].append({"text": c["text"], "ratio": cr, "need": need})
                        if cr < need:
                            rec["fail"].append({"text": c["text"], "ratio": cr, "need": need})
                    out.append(rec)
                    print(f'{width} {path:20} {mode:5} unmeasured={rec["total"]:3} sampled={len(rec["samples"])} '
                          f'min={min([s["ratio"] for s in rec["samples"]], default=None)} fails={len(rec["fail"])}',
                          flush=True)
                ctx.close()
        b.close()
    save("pixel-contrast.json", out)


if __name__ == "__main__":
    sys.exit(main())
