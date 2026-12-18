"""landau-beta 20261218-07 最终门禁公共库（只读验收，不改仓库）。"""
import json
import os
from pathlib import Path

BASE = "http://127.0.0.1:8899/"
BASE_OLD = "http://127.0.0.1:8898/"
ROOT = Path(__file__).resolve().parent
REPO = ROOT / "landau-beta"

PAGES = [
    "index.html",
    "sample/L0-01.html",
    "vol4/L3-08.html",
    "vol8/L7-07.html",
    "search.html",
    "symbols.html",
    "progress.html",
    "vol4/index.html",
]

LESSONS = sorted(
    [p for p in (REPO / "sample").glob("L*.html")]
    + [p for v in range(2, 9) for p in (REPO / f"vol{v}").glob("L*.html")],
    key=lambda p: str(p.relative_to(REPO)),
)
LESSONS = [str(p.relative_to(REPO)) for p in LESSONS]


def save(name, obj):
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / name, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def track(page, errors, requests, failed):
    page.on("console", lambda m: errors.append({"type": m.type, "text": m.text[:300]})
            if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append({"type": "pageerror", "text": str(e)[:300]}))
    page.on("request", lambda r: requests.append(r.url))
    page.on("requestfailed", lambda r: failed.append({"url": r.url, "err": (r.failure or "")[:120]}))


def external(urls):
    return sorted({u for u in urls if not u.startswith(BASE) and not u.startswith("data:")})


CONTRAST_JS = r"""
() => {
  const parse = s => {
    const m = /rgba?\(([^)]+)\)/.exec(s || '');
    if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return {r:p[0], g:p[1], b:p[2], a:p.length > 3 ? p[3] : 1};
  };
  const over = (fg, bg) => ({
    r: fg.r * fg.a + bg.r * (1 - fg.a),
    g: fg.g * fg.a + bg.g * (1 - fg.a),
    b: fg.b * fg.a + bg.b * (1 - fg.a),
    a: 1,
  });
  const lum = c => {
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
  };
  const ratio = (a, b) => {
    const l1 = lum(a), l2 = lum(b);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };
  const bgOf = el => {
    let bg = {r:255,g:255,b:255,a:1}, image = false, covered = true, op = 1;
    const chain = [];
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) chain.push(n);
    chain.reverse();  // html → 元素，自下而上绘制
    for (const n of chain) {
      const cs = getComputedStyle(n);
      op *= parseFloat(cs.opacity || '1');
      if (cs.backgroundImage && cs.backgroundImage !== 'none') { image = true; covered = false; }
      const c = parse(cs.backgroundColor);
      if (c && c.a > 0) {
        bg = over(c, bg);
        if (c.a >= 0.9) covered = true;
      }
    }
    return {bg, image, covered, op};
  };
  const sel = 'p,h1,h2,h3,h4,h5,h6,a,button,li,td,th,summary,label,small,strong,em,code,blockquote,figcaption,dt,dd,input,select,textarea';
  const out = [];
  let measured = 0, unmeasured = 0, min = {ratio: 99};
  for (const el of document.querySelectorAll(sel)) {
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length);
    if (!own) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) === 0) continue;
    // 焦点态才显示的跳转链接等固定定位屏外元素不计入默认态基线
    if (r.bottom < 0 || r.top > document.documentElement.scrollHeight) continue;
    const fg0 = parse(cs.color);
    if (!fg0) continue;
    const {bg, image, covered, op} = bgOf(el);
    const bgc = {r: bg.r, g: bg.g, b: bg.b, a: 1};
    const fgc = over({...fg0, a: fg0.a * op}, bgc);
    const cr = ratio(fgc, bgc);
    const fs = parseFloat(cs.fontSize);
    const fw = parseInt(cs.fontWeight, 10) || 400;
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const need = large ? 3.0 : 4.5;
    measured++;
    if (image && !covered) { unmeasured++; continue; }
    if (cr < min.ratio) {
      min = {ratio: +cr.toFixed(2), tag: el.tagName.toLowerCase(),
             cls: (el.className || '').toString().slice(0, 30),
             text: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 28), need};
    }
    if (cr + 1e-9 < need) {
      out.push({
        tag: el.tagName.toLowerCase(),
        cls: (el.className || '').toString().slice(0, 40),
        text: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 36),
        ratio: +cr.toFixed(2), need, fs, fw,
      });
    }
  }
  return {measured, unmeasured, violations: out.length, min, sample: out.slice(0, 12)};
}
"""

TABBABLE_JS = r"""
() => {
  const els = [...document.querySelectorAll('body *')];
  els.forEach((el, i) => el.setAttribute('data-dom-i', String(i)));
  const q = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex]:not([tabindex="-1"]),[contenteditable="true"]';
  const out = [];
  for (const el of document.querySelectorAll(q)) {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    if (cs.display === 'none' || cs.visibility === 'hidden' || el.disabled) continue;
    if (el.closest('details:not([open])') && !el.matches('summary')) continue;
    if (r.width < 1 || r.height < 1) continue;
    out.push({
      dom: +el.getAttribute('data-dom-i'),
      tag: el.tagName.toLowerCase(),
      text: (el.getAttribute('aria-label') || el.textContent || el.getAttribute('placeholder') || '').replace(/\s+/g, ' ').trim().slice(0, 30),
      w: +r.width.toFixed(1), h: +r.height.toFixed(1),
      hiddenSize: r.width === 0 || r.height === 0,
      id: el.id || '',
    });
  }
  return out;
}
"""


def pct(a, b):
    return round(100.0 * a / b, 3) if b else None
