"""Each bundle passed `proofloop verify` before 28 December 2026."""
import json
import pathlib
import subprocess
import sys
import pytest
from proofloop import core

VERIFIER = pathlib.Path(__file__).resolve().parents[1] / 'verifier/verify_bundle.py'

def both(folder):
    p = subprocess.run([sys.executable, str(VERIFIER), str(folder)], capture_output=True, text=True)
    return core.verify_bundle(folder)['ok'], p.returncode == 0

def proved(tmp_path):
    f = tmp_path / 'state'; case = core.new_case('x', repro_command=f'test -e {f}')
    core.record_before(case); f.touch(); return core.record_after(case, full_command='true')

def test_honest_bundle_passes(tmp_path):
    case = proved(tmp_path); assert case['verdict'] == 'PROVED'
    core.write_bundle(case, tmp_path / 'b'); assert both(tmp_path / 'b') == (True, True)

def test_another_command_after_the_fix_proves_nothing(tmp_path):
    case = core.record_after(core.record_before(core.new_case('x', repro_command='false')), repro_command='true')
    assert case['verdict'] == 'NOT_PROVED'
    case['verdict'] = 'PROVED'; core.write_bundle(case, tmp_path / 'b'); assert both(tmp_path / 'b') == (False, False)

@pytest.mark.parametrize('files', [[], ['summary.json'], ['case.json']])
def test_a_manifest_that_leaves_files_out_is_refused(tmp_path, files):
    b = tmp_path / 'b'; m = core.write_bundle(proved(tmp_path), b)
    m = {'type': m['type'], 'files': [e for e in m['files'] if e['path'] in files]}; m['manifest_sha256'] = core.sha256_obj(m)
    (b / 'manifest.json').write_text(json.dumps(m)); assert both(b) == (False, False)

def test_a_manifest_without_its_own_hash_is_refused(tmp_path):
    b = tmp_path / 'b'; m = core.write_bundle(proved(tmp_path), b); del m['manifest_sha256']
    (b / 'manifest.json').write_text(json.dumps(m)); assert both(b) == (False, False)

def test_a_summary_that_tells_another_story_is_refused(tmp_path):
    b = tmp_path / 'b'; m = core.write_bundle(proved(tmp_path), b); s = json.loads((b / 'summary.json').read_text()); s['title'] = 'other'; s['case_sha256'] = '0' * 64
    (b / 'summary.json').write_text(json.dumps(s)); m.pop('manifest_sha256')
    for e in m['files']: e.update(sha256=core.sha256_bytes((b / e['path']).read_bytes()), bytes=(b / e['path']).stat().st_size)
    m['manifest_sha256'] = core.sha256_obj(m); (b / 'manifest.json').write_text(json.dumps(m)); assert both(b) == (False, False)
