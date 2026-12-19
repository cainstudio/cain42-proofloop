#!/usr/bin/env python3
"""Independent bundle verifier (stdlib only)."""
import json, hashlib, sys
from pathlib import Path

def sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(obj): return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()

def verify(dir_path):
    out=Path(dir_path); issues=[]
    mpath=out/'manifest.json'
    if not mpath.exists(): return {'ok':False,'issues':[{'type':'missing','path':'manifest.json'}]}
    manifest=json.loads(mpath.read_text())
    m=dict(manifest); claimed=m.pop('manifest_sha256',None)
    if claimed and hashlib.sha256(canon(m)).hexdigest()!=claimed:
        issues.append({'type':'manifest_hash','message':'manifest_sha256 mismatch'})
    for e in manifest.get('files',[]):
        p=out/e['path']
        if not p.exists(): issues.append({'type':'missing','path':e['path']}); continue
        if sha(p)!=e.get('sha256'): issues.append({'type':'file_hash','path':e['path']})
    case_path=out/'case.json'
    if case_path.exists():
        case=json.loads(case_path.read_text())
        before=case.get('before'); after=case.get('after') or {}; repro=after.get('repro'); full=after.get('full')
        if not before or before.get('exit_code')==0: issues.append({'type':'semantic','message':'before must fail'})
        if not repro or repro.get('exit_code')!=0: issues.append({'type':'semantic','message':'after.repro must pass'})
        if full is not None and full.get('exit_code')!=0: issues.append({'type':'semantic','message':'after.full must pass'})
        if case.get('verdict')!='PROVED': issues.append({'type':'semantic','message':'verdict not PROVED'})
    return {'ok':len(issues)==0,'issues':issues}

if __name__=='__main__':
    r=verify(sys.argv[1]); print(json.dumps(r,indent=2)); raise SystemExit(0 if r['ok'] else 2)
