import json, subprocess, sys, os, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]

def run(*args,cwd=None):
    env=os.environ.copy(); env['PYTHONPATH']=str(ROOT/'src')
    return subprocess.run([sys.executable,'-m','proofloop',*args], text=True,capture_output=True,env=env,cwd=cwd)

def test_independent_verifier(tmp_path):
    target=tmp_path/'state.txt'; target.write_text('broken\n')
    repro=f"grep -q fixed {target}"; case=tmp_path/'case.json'; bundle=tmp_path/'bundle'
    run('init','--case',str(case),'--title','demo','--repro',repro)
    run('record-before','--case',str(case))
    target.write_text('fixed\n')
    run('record-after','--case',str(case))
    run('bundle','--case',str(case),'--out',str(bundle))
    p=subprocess.run([sys.executable,str(ROOT/'verifier/verify_bundle.py'),str(bundle)],text=True,capture_output=True)
    assert p.returncode==0
    assert json.loads(p.stdout)['ok'] is True
