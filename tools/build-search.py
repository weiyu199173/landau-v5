#!/usr/bin/env python3
"""Build a search entry for each current textbook heading/anchor."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'data/search-index.js'
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
INVISIBLE = set('svg math script style template'.split())
BLOCKS = set('p li h2 h3 h4 div summary section article figure figcaption td th br blockquote'.split())
MATH = re.compile(r'\\\(.*?\\\)|\\\[.*?\\\]', re.S)
KEY = re.compile(r'L[0-7]-\d\d\Z')

class Textbook(HTMLParser):
    def __init__(self, lesson):
        super().__init__()
        self.heading = re.compile(f's-{lesson}-\\d+\\Z')
        self.stack = []
        self.rows = []
        self.in_heading = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        inside = any(item[1] for item in self.stack)
        ignored = any(item[2] for item in self.stack)
        classes = a.get('class','').split()
        self_skip = tag in INVISIBLE or any(c in classes for c in ('glossary-block','notes-fallback','eq','lab-controls','notes-block'))
        if self_skip and inside and not ignored and self.rows:
            self.rows[-1][2].append(' ')
        if tag not in VOID:
            self.stack.append((tag,tag=='article' and 'lesson' in classes,self_skip))
        if not inside or ignored or self_skip:
            return
        if tag=='h2' and self.heading.fullmatch(a.get('id','')):
            self.rows.append((a['id'],[],[]))
            self.in_heading = True
        elif tag in BLOCKS and not self.in_heading and self.rows:
            self.rows[-1][2].append(' ')

    def handle_endtag(self, tag):
        if tag == 'h2':
            self.in_heading = False
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.rows and any(x[1] for x in self.stack) and not any(x[2] for x in self.stack):
            self.rows[-1][1 if self.in_heading else 2].append(data)

def clean(pieces, strip_math=True):
    text=''.join(pieces)
    return re.sub(r'\s+',' ',MATH.sub(' ',text) if strip_math else text).strip()

def build():
    old=(ROOT/'v4/catalog.js').read_text()
    catalog=json.loads(old.split('=',1)[1].strip().removesuffix(';'))
    out=[]
    for lesson, volume, title, _tags, filename in catalog:
        if not KEY.fullmatch(lesson):
            raise ValueError(lesson)
        page=Textbook(lesson)
        page.feed((ROOT/filename).read_text(encoding='utf-8'))
        page.close()
        if not page.rows or len({a for a,*_ in page.rows}) != len(page.rows):
            raise ValueError(f'{filename}: missing or duplicated headings')
        for anchor,heading,text in page.rows:
            out.append(dict(v=volume+1,l=lesson,t=title,h=clean(heading,False),a=anchor,x=clean(text)))
    if len(catalog) != 178:
        raise ValueError(f'expected 178 lessons, got {len(catalog)}')
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    rows=build()
    value='/* 由 tools/build-search.py 生成；与正文的标题和锚同步。 */\nwindow.SEARCH_INDEX = '+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n'
    if ap.parse_args().check:
        if OUT.read_text(encoding='utf-8')!=value:
            raise SystemExit('Search index is stale: python3 tools/build-search.py')
    else:
        OUT.write_text(value,encoding='utf-8')
    print(f'{len(rows)} indexed textbook sections')
