from __future__ import annotations

import hashlib, json, os, re, shlex, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_obj(obj: Any) -> str:
    return sha256_bytes(canonical(obj))


INTERPRETERS = re.compile(r"(?:sh|bash|dash|zsh|ksh|source|\.|cd|python[\d.]*|pypy[\d.]*|pytest|perl|ruby|node|php|Rscript|lua)$")


def missing_file(command: str) -> str | None:
    """The script, test file or folder that the first part of a command names and that does not exist. None if nothing is seen.
    It looks before the run, so it does not depend on what the shell prints or in which language."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True); lexer.whitespace_split = True; words = list(lexer)
    except ValueError:
        return None
    while words and re.match(r"[A-Za-z_]\w*=", words[0]): words = words[1:]
    if not words or not INTERPRETERS.match(os.path.basename(words[0])): return None
    shell = re.match(r"(?:sh|bash|dash|zsh|ksh)$", os.path.basename(words[0]))
    for word in words[1:]:
        if set(word) <= set("();<>|&"): return None
        if word.startswith("-"):
            if word.startswith("--") or re.fullmatch(r"-[efuvxn]+" if shell else r"-[qvxsuBEIbl]+", word): continue      # switches without a value
            return None                                                                     # -c, -m, -k and unknown ones: no file to look for
        if re.search(r"[$`*?\[~]", word.split("::")[0]): return None                        # the shell changes this word first
        return None if os.path.exists(word.split("::")[0]) else word
    return None


def run_cmd(command: str, timeout: int = 300) -> dict[str, Any]:
    t0 = time.time()
    missing = missing_file(command)
    p = subprocess.run(command, shell=True, text=True, capture_output=True, timeout=timeout)
    dur = round(time.time() - t0, 3)
    def trunc(s: str, n: int = 8000) -> str:
        return s if len(s) <= n else s[:n] + f"\n...<truncated {len(s)-n} chars>"
    return {
        "command": command,
        "exit_code": p.returncode,
        "passed": p.returncode == 0,
        "duration_s": dur,
        "stdout": trunc(p.stdout),
        "stderr": trunc(p.stderr),
        "missing_file": missing,
        "did_not_start": p.returncode != 0 and _says_not_started(p.stderr + p.stdout),      # read before the output is cut
        "ts": now_iso(),
    }


def new_case(title: str, description: str = "", repro_command: str = "", full_command: str = "") -> dict[str, Any]:
    return {
        "type": "cain42.proofloop.case.v1",
        "title": title,
        "description": description,
        "created_at": now_iso(),
        "repro_command": repro_command,
        "full_command": full_command,
        "before": None,
        "after": None,
        "verdict": "PENDING",
    }


def record_before(case: dict[str, Any], repro_command: str | None = None, timeout: int = 300) -> dict[str, Any]:
    cmd = repro_command or case.get("repro_command")
    if not cmd:
        raise ValueError("repro_command is required")
    case["repro_command"] = cmd
    result = run_cmd(cmd, timeout=timeout)
    case["before"] = result
    case["verdict"] = "PENDING"
    return case


def record_after(case: dict[str, Any], repro_command: str | None = None, full_command: str | None = None, timeout: int = 300) -> dict[str, Any]:
    repro = repro_command or case.get("repro_command")
    full = full_command or case.get("full_command")
    if not repro:
        raise ValueError("repro_command is required")
    case["repro_command"] = repro
    if full:
        case["full_command"] = full
    repro_result = run_cmd(repro, timeout=timeout)
    full_result = run_cmd(full, timeout=timeout) if full else None
    case["after"] = {"repro": repro_result, "full": full_result, "ts": now_iso()}

    before_failed = bool(case.get("before")) and case["before"]["exit_code"] != 0
    repro_passed = repro_result["exit_code"] == 0
    full_ok = (full_result is None) or (full_result["exit_code"] == 0)
    same_command = bool(case.get("before")) and case["before"].get("command") == repro_result["command"]
    started = not _never_ran(case.get("before"))
    case["verdict"] = "PROVED" if (same_command and started and before_failed and repro_passed and full_ok) else "NOT_PROVED"
    return case


def write_bundle(case: dict[str, Any], out_dir: str | Path) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    case_path = out / "case.json"
    summary = {
        "type": "cain42.proofloop.summary.v1",
        "title": case.get("title"),
        "verdict": case.get("verdict"),
        "repro_command": case.get("repro_command"),
        "full_command": case.get("full_command"),
        "before_exit_code": (case.get("before") or {}).get("exit_code"),
        "after_repro_exit_code": ((case.get("after") or {}).get("repro") or {}).get("exit_code"),
        "after_full_exit_code": (((case.get("after") or {}).get("full") or {}).get("exit_code")),
        "generated_at": now_iso(),
        "case_sha256": sha256_obj(case),
    }
    summary_path = out / "summary.json"
    case_path.write_text(json.dumps(case, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "type": "cain42.proofloop.manifest.v1",
        "files": []
    }
    for p in [case_path, summary_path]:
        manifest["files"].append({"path": p.name, "sha256": sha256_bytes(p.read_bytes()), "bytes": p.stat().st_size})
    manifest["manifest_sha256"] = sha256_obj(manifest)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


NEVER_RAN = ("no such file", "can't open file", "command not found", "not found\n", "cannot find the path", "can't cd to",
             "file or directory not found", "error: not found:", "no tests ran", "no rule to make target", "requirestack: []",
             "start directory is not importable", "unable to access jarfile", "could not find or load main class")
TEST_FILE = re.compile(r"failed to import test module: (\S+).*?no module named '\1'", re.S)      # unittest: the test file itself is missing
NO_MODULE = re.compile(r"python[\d.]*(?:\.exe)?: no module named ")      # the interpreter itself, not an import inside a program


def _never_ran(result: Any) -> bool:
    """True when the recorded command could not start at all. Then its failure proves nothing about the bug."""
    if not isinstance(result, dict): return False
    if _code(result) in (126, 127) or result.get("missing_file"): return True
    if result.get("did_not_start"): return True
    return _says_not_started(str(result.get("stderr", "")) + str(result.get("stdout", "")))


def _says_not_started(output: str) -> bool:
    text = output.lower()
    return any(mark in text for mark in NEVER_RAN) or bool(NO_MODULE.search(text) or TEST_FILE.search(text))


def _code(result: Any) -> int | None:
    """The exit code, only if it is a real integer. Missing, text, true and false are not exit codes."""
    code = result.get("exit_code") if isinstance(result, dict) else None
    return code if type(code) is int else None


def _strict_json(path: Path) -> Any:
    """Refuses a repeated key: one reader would see the first value and another the last."""
    def pairs(items):
        if len({k for k, _ in items}) != len(items):
            raise ValueError("a key appears twice")
        return dict(items)
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    return data


def verify_bundle(out_dir: str | Path) -> dict[str, Any]:
    out = Path(out_dir)
    issues = []
    manifest_path = out / "manifest.json"
    links = [n for n in ("manifest.json", "case.json", "summary.json") if (out / n).is_symlink()]
    if links:
        return {"ok": False, "issues": [{"type": "link", "path": n, "message": "a bundle holds real files, not links"} for n in links]}
    if not manifest_path.exists():
        return {"ok": False, "issues": [{"type": "missing", "path": "manifest.json"}]}
    data = {}
    for name in ("manifest.json", "case.json", "summary.json"):
        if (out / name).exists():
            try:
                data[name] = _strict_json(out / name)
            except (ValueError, OSError) as error:
                return {"ok": False, "issues": [{"type": "json", "path": name, "message": str(error)}]}
    manifest = data["manifest.json"]
    m = dict(manifest)
    claimed = m.pop("manifest_sha256", None)
    if sha256_obj(m) != claimed:
        issues.append({"type": "manifest_hash", "message": "manifest_sha256 mismatch"})
    listed = {entry.get("path") for entry in manifest.get("files", [])}
    if len(listed) != len(manifest.get("files", [])):
        issues.append({"type": "path", "message": "the manifest names a file twice"})
    for name in ("case.json", "summary.json"):
        if name not in listed:
            issues.append({"type": "missing", "path": name, "message": "not listed in the manifest"})
    for name in sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p != manifest_path):      # folders and links too
        if name not in listed:
            issues.append({"type": "unlisted", "path": name, "message": "not listed in the manifest"})
    for entry in manifest.get("files", []):
        if entry["path"] not in ("case.json", "summary.json"):
            issues.append({"type": "path", "path": entry["path"], "message": "a bundle holds case.json and summary.json only"})
            continue
        p = out / entry["path"]
        if not p.exists():
            issues.append({"type": "missing", "path": entry["path"]})
            continue
        actual = sha256_bytes(p.read_bytes())
        if actual != entry.get("sha256"):
            issues.append({"type": "file_hash", "path": entry["path"], "expected": entry.get("sha256"), "actual": actual})
    # semantic check
    case_path = out / "case.json"
    if case_path.exists():
        case = data["case.json"]
        before = case.get("before")
        after = case.get("after") or {}
        repro = after.get("repro")
        full = after.get("full")
        summary = data.get("summary.json", {})
        if summary.get("case_sha256") != sha256_obj(case) or summary.get("title") != case.get("title") or summary.get("verdict") != case.get("verdict"):
            issues.append({"type": "semantic", "message": "summary.json does not describe case.json"})
        if before and repro and not (before.get("command") == repro.get("command") == case.get("repro_command")):
            issues.append({"type": "semantic", "message": "the command before the fix is not the command after it"})
        if not isinstance(case.get("repro_command"), str) or not case["repro_command"].strip():
            issues.append({"type": "semantic", "message": "repro_command is empty"})
        if _code(before) in (None, 0):
            issues.append({"type": "semantic", "message": "before.repro must exist and fail (exit_code != 0)"})
        elif _never_ran(before):
            issues.append({"type": "semantic", "message": "before.repro did not run at all (missing file or command); its failure proves nothing"})
        if _code(repro) != 0:
            issues.append({"type": "semantic", "message": "after.repro must exist and pass (exit_code == 0)"})
        if full is not None and _code(full) != 0:
            issues.append({"type": "semantic", "message": "after.full exists but did not pass"})
        if case.get("verdict") != "PROVED" and not any(i["type"]=="semantic" for i in issues):
            issues.append({"type": "semantic", "message": f"verdict is {case.get('verdict')!r}, expected PROVED"})
    return {"ok": len(issues) == 0, "issues": issues}
