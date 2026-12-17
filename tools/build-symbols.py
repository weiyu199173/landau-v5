#!/usr/bin/env python3
"""Publish the per-volume symbol source tables and catch inert symbol buttons."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]

class SymbolButtons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.keys=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='button' and a.get('data-sym'):
            self.keys.append((int(a['data-vol']),a['data-sym']))

def build():
    all_rows=[]
    keys=set()
    for v in range(1,9):
        directory='sample' if v==1 else f'vol{v}'
        rows=json.loads((ROOT/f'data/symbols/vol{v}.json').read_text(encoding='utf-8'))
        for row in rows:
            key=(v,row['key'])
            if row['vol']!=v or key in keys:
                raise ValueError(f'wrong volume or duplicate key: {key}')
            first=row['first']
            if not (ROOT/directory/f'{first}.html').is_file():
                raise ValueError(f'{key}: unknown first lesson {first}')
            if '<' in re.sub(r'</?(?:sup|sub|b)>','',row['disp']):
                raise ValueError(f'{key}: unsupported symbol markup')
            keys.add(key)
        all_rows.extend(rows)
    hits=0
    files=subprocess.check_output(['git','ls-files','*.html'],cwd=ROOT,text=True).splitlines()
    for f in files:
        scan=SymbolButtons()
        scan.feed((ROOT/f).read_text(encoding='utf-8'))
        for k in scan.keys:
            if k not in keys:
                raise ValueError(f'{f}: unknown symbol button {k}')
            hits+=1
    print(f'{len(all_rows)} symbol records and {hits} checked symbol buttons')
    return all_rows

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    check=p.parse_args().check
    rows=build()
    compact=json.dumps(rows,ensure_ascii=False,separators=(',',':'))
    h=sha256(compact.encode()).hexdigest()[:16]
    outputs={
        'data/symbols.json':json.dumps(rows,ensure_ascii=False,indent=2)+'\n',
        'assets/symbols-data.js':f'/* 由 tools/build-symbols.py 从 data/symbols/volN.json 生成。 */\n/* hash: {h} */\nwindow.SYMBOLS_DATA = {compact};\nwindow.SYMBOLS_HASH = "{h}";\n',
    }
    for name,wanted in outputs.items():
        path=ROOT/name
        if check:
            if path.read_text(encoding='utf-8')!=wanted:
                raise SystemExit(f'{name} 不一致，请运行 python3 tools/build-symbols.py')
        else:
            path.write_text(wanted,encoding='utf-8')
