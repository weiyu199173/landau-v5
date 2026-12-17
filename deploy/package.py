#!/usr/bin/env python3
"""Build a verified, host-agnostic Landau V5 runtime without rewriting paths."""
import argparse
import hashlib
import json
import re
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]

def build(destination):
    destination = destination.resolve()
    if destination.exists() or destination == ROOT or ROOT in destination.parents and destination.parent != ROOT/'dist':
        raise SystemExit('Use a new output directory (inside this repository, use dist/<name>).')
    rules = json.loads((ROOT/'deploy/public-files.json').read_text())
    tracked = subprocess.check_output(['git','ls-files','-z'], cwd=ROOT).decode().rstrip('\0').split('\0')
    files = []
    for name in tracked:
        p = PurePosixPath(name)
        take = name in rules['root'] or (
            len(p.parts) > 1 and p.parts[0] in rules['directories'] and p.suffix in rules['extensions']
            and not any(part.startswith('.') for part in p.parts)
        )
        if take:
            source = ROOT/name
            if not source.is_file() or source.resolve() != source:
                raise SystemExit(f'Refusing missing or linked runtime file: {name}')
            files.append(name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.landau-',dir=destination.parent) as tmp:
        staging=Path(tmp)/'site'
        staging.mkdir()
        for name in files:
            out=staging/name
            out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,out)
        manifest = json.loads((staging/'v5/release.json').read_text(encoding='utf-8'))
        for name, expected in manifest['assets'].items():
            path=staging/name
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise SystemExit(f'Missing or stale release asset: {name}')
        assert all((staging/p).is_file() for p in manifest['volumes'])
        ids = {p.stem for p in staging.glob('*/*.html') if re.fullmatch(r'L[0-7]-[0-9]{2}',p.stem)}
        assert len(ids) == 178, f'Expected 178 original routes; got {len(ids)}'
        assert len(list((staging/'v5/classrooms').glob('vol*-*.json'))) == 24
        stamp=manifest['release']
        marker=f'<meta name="landau-release" content="{stamp}">'
        assert marker in (staging/'index.html').read_text()
        assert all(f'?courses={stamp}' in (staging/p).read_text() for p in manifest['volumes'])
        audit=runpy.run_path(str(ROOT/'scripts/v5-audit-links.py'))['audit']
        errors=audit(staging,files)
        if errors: raise SystemExit('\n'.join(errors))
        assert not destination.exists(),f'Output appeared while building: {destination}'
        staging.rename(destination)
    print(f'Landau V5 · {stamp} · {len(files)} runtime files · {destination}')

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    build(p.parse_args().output)
