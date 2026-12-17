#!/usr/bin/env python3
"""Check glossary IDs, real term triggers, source statuses and section references.

Legacy scanner offsets are snapshots, not independent editorial verification.
"""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class Lesson(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.anchors=set()
        self.definitions=set()
        self.triggers=set()
        self.feed(path.read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        classes=attrs.get('class','').split()
        if attrs.get('id'):
            self.anchors.add(attrs['id'])
        if attrs.get('data-term'):
            if 'gloss-item' in classes:
                self.definitions.add(attrs['data-term'])
            elif 'term' in classes:
                self.triggers.add(attrs['data-term'])

def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))

def audit():
    stats, issues, warnings = Counter(), [], Counter()
    ids=set()
    for vol in range(1,9):
        dirname='sample' if vol==1 else f'vol{vol}'
        src=read(f'glossary/vol{vol:02d}.json')
        ext=read(f'glossary/extras/vol{vol:02d}.json')['entries']
        pages={p.stem:Lesson(p) for p in (ROOT/dirname).glob('L?-??.html')}
        seen={x['id'] for x in src}
        if seen & ids or len(seen)!=len(src): issues.append(f'volume {vol}: duplicate IDs')
        ids|=seen
        ext_ids=Counter(x['id'] for x in ext)
        if set(ext_ids)!=seen or any(n!=1 for n in ext_ids.values()):
            issues.append(f'volume {vol}: supplemental IDs differ')
        stats.update(lessons=len(pages), base_entries=len(src), extra_entries=len(ext))
        for x in src:
            stats['status_'+x['status']]+=1
            if not all(isinstance(x[k],str) and x[k].strip() for k in ('id','name','explanation')):
                warnings['missing_definition_text']+=1
            for a in x['positions']:
                p=pages.get(a['lesson'])
                if p is None or a['dir']!=dirname or a['vol']!=vol:
                    issues.append(f'{x["id"]}: unknown page {a["lesson"]}')
                elif a.get('section_id') and a['section_id'] not in p.anchors:
                    warnings['historical_section_missing']+=1
                if a['start']<0 or a['end']<=a['start']:
                    issues.append(f'{x["id"]}: malformed historical offset')
                stats['historical_offsets']+=1
        for key,p in pages.items():
            stats['rendered_distinct_term_links']+=len(p.triggers)
            for missing in sorted(p.triggers-p.definitions):
                issues.append(f'{key}: term trigger without a local definition: {missing}')
            for unknown in sorted(p.definitions-seen):
                warnings['inline_ids_not_in_snapshot']+=1
    return stats,issues,warnings

if __name__=='__main__':
    stats,issues,warnings=audit()
    print(json.dumps(dict(counts=stats,warnings=warnings),ensure_ascii=False))
    print(*issues[:100],sep='\n')
    raise SystemExit(bool(issues))
