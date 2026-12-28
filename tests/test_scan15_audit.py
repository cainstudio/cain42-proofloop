"""Findings of the Scan 15 audit. Both verifiers must refuse."""
import hashlib, importlib.util, json
from pathlib import Path
import pytest
from proofloop.core import sha256_obj, verify_bundle, write_bundle
spec=importlib.util.spec_from_file_location("vb",Path(__file__).parents[1]/"verifier/verify_bundle.py"); vb=importlib.util.module_from_spec(spec); spec.loader.exec_module(vb)
def case(cmd="pytest"): return {"title":"t","verdict":"PROVED","repro_command":cmd,"before":{"command":cmd,"exit_code":1},"after":{"repro":{"command":cmd,"exit_code":0}}}
def reseal(d):
    m=json.loads((d/"manifest.json").read_text()); m.pop("manifest_sha256")
    for f in m["files"]: f["sha256"]=hashlib.sha256((d/f["path"]).read_bytes()).hexdigest()
    m["manifest_sha256"]=sha256_obj(m); (d/"manifest.json").write_text(json.dumps(m))

@pytest.mark.parametrize("verify",[verify_bundle,vb.verify])
def test_repeated_key(tmp_path,verify):
    write_bundle(case(),tmp_path); assert verify(tmp_path)["ok"]
    for name in ("case.json","summary.json"):
        p=tmp_path/name; old=p.read_text(); p.write_text(old.replace("{",'{"verdict":"FAILED",',1)); reseal(tmp_path)
        assert not verify(tmp_path)["ok"]; p.write_text(old); reseal(tmp_path)
    p=tmp_path/"manifest.json"; p.write_text(p.read_text().replace("{",'{"type":"x",',1)); assert not verify(tmp_path)["ok"]

@pytest.mark.parametrize("verify",[verify_bundle,vb.verify])
@pytest.mark.parametrize("cmd",["","  ",None])
def test_empty_command(tmp_path,verify,cmd): write_bundle(case(cmd),tmp_path); assert not verify(tmp_path)["ok"]

@pytest.mark.parametrize("verify",[verify_bundle,vb.verify])
def test_broken_json(tmp_path,verify): write_bundle(case(),tmp_path); (tmp_path/"case.json").write_text("{"); assert not verify(tmp_path)["ok"]
