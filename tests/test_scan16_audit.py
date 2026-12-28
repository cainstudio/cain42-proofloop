"""Finding of the Scan 16 audit: a command that never ran is not a reproduced failure."""
import importlib.util
from pathlib import Path
import pytest
from proofloop.core import verify_bundle, write_bundle
spec = importlib.util.spec_from_file_location("vb", Path(__file__).parents[1] / "verifier/verify_bundle.py")
vb = importlib.util.module_from_spec(spec); spec.loader.exec_module(vb)
CMD = "python3 missing.py"
def case(stderr, code=2):
    return {"title": "t", "verdict": "PROVED", "repro_command": CMD,
            "before": {"command": CMD, "exit_code": code, "stderr": stderr, "stdout": ""},
            "after": {"repro": {"command": CMD, "exit_code": 0, "stderr": "", "stdout": ""}}}

@pytest.mark.parametrize("verify", [verify_bundle, vb.verify])
@pytest.mark.parametrize("stderr,code", [("can't open file '/x/missing.py': [Errno 2] No such file or directory", 2),
                                         ("bash: missing.py: command not found", 127), ("", 126)])
def test_command_that_never_ran(tmp_path, verify, stderr, code):
    write_bundle(case(stderr, code), tmp_path); assert not verify(tmp_path)["ok"]

@pytest.mark.parametrize("verify", [verify_bundle, vb.verify])
def test_a_real_failure_still_proves(tmp_path, verify):
    write_bundle(case("E   assert 1 == 2\n1 failed", 1), tmp_path); assert verify(tmp_path)["ok"]
