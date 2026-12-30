"""Findings of the Scan 17 audit: a "before" run that never started still gave PROVED, and links inside a bundle were not reported."""
import importlib.util, json, os
from pathlib import Path
import pytest
from proofloop.cli import main
from proofloop.core import new_case, record_after, record_before, verify_bundle, write_bundle
spec = importlib.util.spec_from_file_location("vb17", Path(__file__).parents[1] / "verifier/verify_bundle.py")
vb = importlib.util.module_from_spec(spec); spec.loader.exec_module(vb)

def prove(tmp_path, monkeypatch, command, broken, fixed):
    """Really runs the command before and after, and asks both verifiers."""
    monkeypatch.chdir(tmp_path)
    def put(files):
        for name, text in files.items(): Path(name).parent.mkdir(exist_ok=True); Path(name).write_text(text)
    put(broken); case = record_before(new_case("t", repro_command=command)); put(fixed); case = record_after(case)
    write_bundle(case, tmp_path / "bundle")
    answers = verify_bundle(tmp_path / "bundle")["ok"], vb.verify(tmp_path / "bundle")["ok"]
    assert answers[0] == answers[1]
    return case["verdict"], answers[0]

@pytest.mark.parametrize("command,fixed", [
    ("sh MISSING.sh", {"MISSING.sh": "exit 0\n"}), ("sh ./MISSING.sh", {"MISSING.sh": "exit 0\n"}), (". ./MISSING.sh", {"MISSING.sh": "true\n"}),
    ("sh -e MISSING.sh 2>/dev/null", {"MISSING.sh": "exit 0\n"}), ("A=1 sh MISSING.sh 2>/dev/null", {"MISSING.sh": "exit 0\n"}),
    ("python3 MISSING.py 2>/dev/null", {"MISSING.py": ""}), ("python3 -m missing_mod", {"missing_mod.py": ""}),
    ("python3 -m pytest -q test_missing.py", {"test_missing.py": "def test_a(): pass\n"}),
    ("python3 -m unittest missing_test", {"missing_test.py": "import unittest\nclass T(unittest.TestCase):\n  def test_a(self): pass\n"}),
    ("cd missing && sh x.sh", {"missing/x.sh": "exit 0\n"}), ("yes abcdefgh | head -c 9000 >&2; sh MISSING.sh", {"MISSING.sh": "exit 0\n"})])
def test_never_started(tmp_path, monkeypatch, command, fixed):
    assert prove(tmp_path, monkeypatch, command, {}, fixed) == ("NOT_PROVED", False)

@pytest.mark.parametrize("command,broken,fixed", [
    ("python3 -B t.py", {"t.py": "assert 1 + 1 == 3\n"}, {"t.py": "assert 1 + 1 == 2\n"}), ("sh t.sh", {"t.sh": "exit 1\n"}, {"t.sh": "exit 0\n"}),
    ("python3 -B t.py", {"t.py": "import helper17\n"}, {"helper17.py": ""})])
def test_a_real_failure_still_proves(tmp_path, monkeypatch, command, broken, fixed):
    assert prove(tmp_path, monkeypatch, command, broken, fixed) == ("PROVED", True)

def test_known_limit_a_hidden_error_behind_another_command(tmp_path, monkeypatch):
    """Stated in the README, not hidden: nothing is printed and the missing script is not in the first command."""
    assert prove(tmp_path, monkeypatch, "true; sh MISSING.sh 2>/dev/null", {}, {"MISSING.sh": "exit 0\n"}) == ("PROVED", True)

def test_the_command_line_says_so_at_once(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path); main(["init", "--case", "c.json", "--title", "t", "--repro", "sh MISSING.sh"]); capsys.readouterr()
    assert main(["record-before", "--case", "c.json"]) == 2 and json.loads(capsys.readouterr().out)["ok"] is False

def good(tmp_path):
    run = lambda code: {"command": "x", "exit_code": code, "stdout": "", "stderr": ""}
    write_bundle({"title": "t", "verdict": "PROVED", "repro_command": "x", "before": run(1), "after": {"repro": run(0)}}, tmp_path / "b"); return tmp_path / "b"

@pytest.mark.parametrize("verify", [verify_bundle, vb.verify])
def test_links_and_folders_are_reported(tmp_path, verify):
    b = good(tmp_path); assert verify(b)["ok"]
    (b / "extra").symlink_to(tmp_path); assert not verify(b)["ok"]
    (b / "extra").unlink(); (b / "extra").mkdir(); assert not verify(b)["ok"]
    (b / "extra").rmdir(); os.rename(b / "case.json", tmp_path / "case.json"); (b / "case.json").symlink_to(tmp_path / "case.json"); assert not verify(b)["ok"]
