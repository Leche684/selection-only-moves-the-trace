#!/usr/bin/env python3
"""Verify bundled evidence from an isolated scratch copy. No network calls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'reproduction'
REF = SRC / 'reference'

def run(cwd, script):
    print("Running", script,flush=True)
    return subprocess.check_output([sys.executable, '-B', script], cwd=cwd)

def four_check(folder):
    target = folder/'four'
    shutil.copytree(SRC/'four', target, ignore=shutil.ignore_patterns('build','evidence','__pycache__'))
    print(run(target,'verify.py').decode(),end='')
    print(run(target,'audit_directions.py').decode(),end='')
    actual = json.loads((target/'evidence/summary.json').read_text())
    expected = json.loads((REF/'four.json').read_text())
    for key in ('source_sha256','exactRows','tests'):
        if actual[key] != expected[key]:
            raise RuntimeError('Certificate mismatch in '+key)
    print('PASS  source hashes, row fractions and certified tests at both precisions')

def main():
    if sys.version_info < (3,9) or not __debug__:
        raise SystemExit("Use Python 3.9+ with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python-only', action='store_true',help="omit four-state C++ certificates")
    args=parser.parse_args()
    manifest=ROOT/'SHA256SUMS'
    if manifest.exists():
        for line in manifest.read_text().splitlines():
            key,name=line.split('  ',1)
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=key:
                raise RuntimeError("File mismatch: "+name)
        print('PASS  archive manifest')
    with TemporaryDirectory(dir=ROOT/'build' if (ROOT/'build').is_dir() else None) as tmp:
        scratch = Path(tmp)
        for stem in ('audit','persistent'):
            shutil.copy2(SRC/(stem+'.py'),scratch)
            raw=run(scratch,stem+'.py')
            if json.loads(raw)!=json.loads((REF/(stem+'.json')).read_bytes()):
                raise RuntimeError('JSON mismatch for '+stem)
            print('PASS ',stem,'reference JSON',flush=True)
        if not args.python_only:
            four_check(scratch)
    print('Verified Python checks only.' if args.python_only else 'All reproduction checks passed.')

if __name__=='__main__':
    main()

