#!/usr/bin/env python3
"""Independent bundle verifier (stdlib only)."""
import json, hashlib, re, sys
from pathlib import Path

def sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

NEVER_RAN = ("no such file", "can't open file", "command not found", "not found\n", "cannot find the path", "can't cd to",
             "file or directory not found", "error: not found:", "no tests ran", "no rule to make target", "requirestack: []",
             "start directory is not importable", "unable to access jarfile", "could not find or load main class")
TEST_FILE = re.compile(r"failed to import test module: (\S+).*?no module named '\1'", re.S)      # unittest: the test file itself is missing
NO_MODULE = re.compile(r"python[\d.]*(?:\.exe)?: no module named ")      # the interpreter itself, not an import inside a program

def never_ran(r):
    """True when the recorded command could not start at all."""
    if not isinstance(r,dict): return False
    if code(r) in (126,127) or r.get('missing_file') or r.get('did_not_start'): return True
    t=(str(r.get('stderr',''))+str(r.get('stdout',''))).lower(); return any(m in t for m in NEVER_RAN) or bool(NO_MODULE.search(t) or TEST_FILE.search(t))

def code(r):
    """The exit code, only if it is a real integer."""
    c=r.get('exit_code') if isinstance(r,dict) else None
    return c if type(c) is int else None

def load(p):
    """Refuses a repeated key: one reader would see the first value and another the last."""
    def pairs(items):
        if len({k for k,_ in items})!=len(items): raise ValueError('a key appears twice')
        return dict(items)
    d=json.loads(p.read_text(encoding='utf-8'),object_pairs_hook=pairs)
    if not isinstance(d,dict): raise ValueError('not a JSON object')
    return d

def verify(dir_path):
    out=Path(dir_path); issues=[]
    mpath=out/'manifest.json'
    links=[n for n in ('manifest.json','case.json','summary.json') if (out/n).is_symlink()]
    if links: return {'ok':False,'issues':[{'type':'link','path':n} for n in links]}
    if not mpath.exists(): return {'ok':False,'issues':[{'type':'missing','path':'manifest.json'}]}
    data={}
    for n in ('manifest.json','case.json','summary.json'):
        if (out/n).exists():
            try: data[n]=load(out/n)
            except (ValueError,OSError) as e: return {'ok':False,'issues':[{'type':'json','path':n,'message':str(e)}]}
    manifest=data['manifest.json']
    m=dict(manifest); claimed=m.pop('manifest_sha256',None)
    if hashlib.sha256(canon(m)).hexdigest()!=claimed:
        issues.append({'type':'manifest_hash','message':'manifest_sha256 mismatch'})
    if len({e.get('path') for e in manifest.get('files',[])})!=len(manifest.get('files',[])): issues.append({'type':'path','message':'the manifest names a file twice'})
    for n in sorted({'case.json','summary.json'}-{e.get('path') for e in manifest.get('files',[])}): issues.append({'type':'missing','path':n,'message':'not listed in the manifest'})
    for n in sorted({p.relative_to(out).as_posix() for p in out.rglob('*') if p!=mpath}-{e.get('path') for e in manifest.get('files',[])}): issues.append({'type':'unlisted','path':n})
    for e in manifest.get('files',[]):
        if e['path'] not in ('case.json','summary.json'): issues.append({'type':'path','path':e['path']}); continue
        p=out/e['path']
        if not p.exists(): issues.append({'type':'missing','path':e['path']}); continue
        if sha(p)!=e.get('sha256'): issues.append({'type':'file_hash','path':e['path']})
    case_path=out/'case.json'
    if case_path.exists():
        case=data['case.json']
        before=case.get('before'); after=case.get('after') or {}; repro=after.get('repro'); full=after.get('full')
        summary=data.get('summary.json',{})
        if summary.get('case_sha256')!=hashlib.sha256(canon(case)).hexdigest() or any(summary.get(k)!=case.get(k) for k in ('title','verdict')): issues.append({'type':'semantic','message':'summary.json does not describe case.json'})
        if before and repro and not before.get('command')==repro.get('command')==case.get('repro_command'): issues.append({'type':'semantic','message':'the command before the fix is not the command after it'})
        if not isinstance(case.get('repro_command'),str) or not case['repro_command'].strip(): issues.append({'type':'semantic','message':'repro_command is empty'})
        if code(before) in (None,0): issues.append({'type':'semantic','message':'before must fail'})
        elif never_ran(before): issues.append({'type':'semantic','message':'before did not run at all (missing file or command)'})
        if code(repro)!=0: issues.append({'type':'semantic','message':'after.repro must pass'})
        if full is not None and code(full)!=0: issues.append({'type':'semantic','message':'after.full must pass'})
        if case.get('verdict')!='PROVED': issues.append({'type':'semantic','message':'verdict not PROVED'})
    return {'ok':len(issues)==0,'issues':issues}

if __name__=='__main__':
    r=verify(sys.argv[1]); print(json.dumps(r,indent=2)); raise SystemExit(0 if r['ok'] else 2)
