"""Attacks found while preparing Scan 15. Both verifiers must refuse them."""
import json, subprocess, sys
from pathlib import Path
import pytest
from proofloop import core as P
EXTERNAL = Path(__file__).parents[1] / "verifier" / "verify_bundle.py"

def bundle(out, **change):
    case = P.new_case("t", repro_command="x")
    case.update(before={"command": "x", "exit_code": 1}, after={"repro": {"command": "x", "exit_code": 0}, "full": None}, verdict="PROVED")
    case.update(change); P.write_bundle(case, out); return out

def accepted(out):
    return P.verify_bundle(out)["ok"], subprocess.run([sys.executable, str(EXTERNAL), str(out)], capture_output=True).returncode == 0

def test_consistent_bundle_passes(tmp_path):
    assert accepted(bundle(tmp_path / "b")) == (True, True)

@pytest.mark.parametrize("change", [{"before": {"command": "x"}}, {"before": {"command": "x", "exit_code": "0"}}, {"before": {"command": "x", "exit_code": True}},
                                    {"after": {"repro": {"command": "x", "exit_code": False}, "full": None}}, {"after": {"repro": {"command": "x", "exit_code": 0}, "full": {"exit_code": False}}}])
def test_only_integers_are_exit_codes(tmp_path, change):
    assert accepted(bundle(tmp_path / "b", **change)) == (False, False)

def test_an_unlisted_file_is_refused(tmp_path):
    out = bundle(tmp_path / "b"); (out / "note.txt").write_text("x")
    assert accepted(out) == (False, False)

def test_a_manifest_cannot_name_outside_files(tmp_path):
    out = bundle(tmp_path / "b"); (tmp_path / "s").write_text("s")
    m = json.loads((out / "manifest.json").read_text()); m.pop("manifest_sha256"); m["files"].append({"path": "../s", "sha256": P.sha256_bytes(b"s"), "bytes": 1})
    m["manifest_sha256"] = P.sha256_obj(m); (out / "manifest.json").write_text(json.dumps(m))
    assert accepted(out) == (False, False)
