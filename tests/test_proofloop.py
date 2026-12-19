import json, subprocess, sys, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]

def run(*args, cwd=None):
    env=os.environ.copy(); env['PYTHONPATH']=str(ROOT/'src')
    return subprocess.run([sys.executable,'-m','proofloop',*args], text=True, capture_output=True, env=env, cwd=cwd)


def test_end_to_end_proof(tmp_path: pathlib.Path):
    # create a "bug" and a repro command
    target = tmp_path / "state.txt"
    target.write_text("broken\n")
    repro = f"grep -q fixed {target}"
    case = tmp_path / "case.json"
    bundle = tmp_path / "bundle"

    # before (should fail)
    p1 = run("init","--case",str(case),"--title","demo","--repro",repro)
    assert p1.returncode == 0
    p2 = run("record-before","--case",str(case))
    assert p2.returncode == 0

    # apply "fix"
    target.write_text("fixed\n")

    # after (should pass/prove)
    p3 = run("record-after","--case",str(case))
    assert p3.returncode == 0
    data = json.loads(p3.stdout)
    assert data["verdict"] == "PROVED"

    p4 = run("bundle","--case",str(case),"--out",str(bundle))
    assert p4.returncode == 0

    p5 = run("verify", str(bundle))
    assert p5.returncode == 0
    v = json.loads(p5.stdout)
    assert v["ok"] is True


def test_verify_detects_tamper(tmp_path: pathlib.Path):
    target = tmp_path / "state.txt"
    target.write_text("broken\n")
    repro = f"grep -q fixed {target}"
    case = tmp_path / "case.json"
    bundle = tmp_path / "bundle"
    run("init","--case",str(case),"--title","demo","--repro",repro)
    run("record-before","--case",str(case))
    target.write_text("fixed\n")
    run("record-after","--case",str(case))
    run("bundle","--case",str(case),"--out",str(bundle))
    # tamper
    cj = bundle / "case.json"
    obj = json.loads(cj.read_text())
    obj["verdict"] = "NOT_PROVED"
    cj.write_text(json.dumps(obj))
    p = run("verify", str(bundle))
    assert p.returncode == 2
    v = json.loads(p.stdout)
    assert v["ok"] is False
