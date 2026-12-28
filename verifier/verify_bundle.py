#!/usr/bin/env python3
"""Independent bundle verifier (stdlib only)."""
import json, hashlib, sys
from pathlib import Path

def sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def code(r):
    """The exit code, only if it is a real integer."""
    c=r.get('exit_code') if isinstance(r,dict) else None
    return c if type(c) is int else None

def verify(dir_path):
    out=Path(dir_path); issues=[]
    mpath=out/'manifest.json'
    if not mpath.exists(): return {'ok':False,'issues':[{'type':'missing','path':'manifest.json'}]}
    manifest=json.loads(mpath.read_text())
    m=dict(manifest); claimed=m.pop('manifest_sha256',None)
    if hashlib.sha256(canon(m)).hexdigest()!=claimed:
        issues.append({'type':'manifest_hash','message':'manifest_sha256 mismatch'})
    for n in sorted({'case.json','summary.json'}-{e.get('path') for e in manifest.get('files',[])}): issues.append({'type':'missing','path':n,'message':'not listed in the manifest'})
    for n in sorted({p.relative_to(out).as_posix() for p in out.rglob('*') if not p.is_dir() and p!=mpath}-{e.get('path') for e in manifest.get('files',[])}): issues.append({'type':'unlisted','path':n})
    for e in manifest.get('files',[]):
        if e['path'] not in ('case.json','summary.json'): issues.append({'type':'path','path':e['path']}); continue
        p=out/e['path']
        if not p.exists(): issues.append({'type':'missing','path':e['path']}); continue
        if sha(p)!=e.get('sha256'): issues.append({'type':'file_hash','path':e['path']})
    case_path=out/'case.json'
    if case_path.exists():
        case=json.loads(case_path.read_text())
        before=case.get('before'); after=case.get('after') or {}; repro=after.get('repro'); full=after.get('full')
        spath=out/'summary.json'; summary=json.loads(spath.read_text()) if spath.exists() else {}
        if summary.get('case_sha256')!=hashlib.sha256(canon(case)).hexdigest() or any(summary.get(k)!=case.get(k) for k in ('title','verdict')): issues.append({'type':'semantic','message':'summary.json does not describe case.json'})
        if before and repro and not before.get('command')==repro.get('command')==case.get('repro_command'): issues.append({'type':'semantic','message':'the command before the fix is not the command after it'})
        if code(before) in (None,0): issues.append({'type':'semantic','message':'before must fail'})
        if code(repro)!=0: issues.append({'type':'semantic','message':'after.repro must pass'})
        if full is not None and code(full)!=0: issues.append({'type':'semantic','message':'after.full must pass'})
        if case.get('verdict')!='PROVED': issues.append({'type':'semantic','message':'verdict not PROVED'})
    return {'ok':len(issues)==0,'issues':issues}

if __name__=='__main__':
    r=verify(sys.argv[1]); print(json.dumps(r,indent=2)); raise SystemExit(0 if r['ok'] else 2)
