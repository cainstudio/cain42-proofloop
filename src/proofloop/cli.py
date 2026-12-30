from __future__ import annotations

import argparse, json
from pathlib import Path
from .core import _never_ran, new_case, record_before, record_after, write_bundle, verify_bundle


def _load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save(path: str, obj: dict) -> None:
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_init(args):
    case = new_case(args.title, args.description or "", args.repro or "", args.full or "")
    _save(args.case, case)
    print(json.dumps({"ok": True, "case": args.case, "verdict": case["verdict"]}, indent=2))
    return 0


def cmd_record_before(args):
    case = _load(args.case)
    case = record_before(case, args.repro, timeout=args.timeout)
    _save(args.case, case)
    started = not _never_ran(case["before"]); ok = started and case["before"]["exit_code"] != 0
    print(json.dumps({"ok": ok, "verdict": case["verdict"], "before_exit_code": case["before"]["exit_code"],
                      **({} if started else {"error": "the command did not start (missing file or command); this does not reproduce the bug"})}, indent=2))
    return 0 if ok else 2


def cmd_record_after(args):
    case = _load(args.case)
    case = record_after(case, args.repro, args.full, timeout=args.timeout)
    _save(args.case, case)
    print(json.dumps({"ok": case["verdict"] == "PROVED", "verdict": case["verdict"], "after_repro_exit_code": case["after"]["repro"]["exit_code"]}, indent=2))
    return 0 if case["verdict"] == "PROVED" else 2


def cmd_bundle(args):
    case = _load(args.case)
    manifest = write_bundle(case, args.out)
    print(json.dumps({"ok": True, "out": args.out, "files": [f["path"] for f in manifest["files"]]}, indent=2))
    return 0


def cmd_verify(args):
    r = verify_bundle(args.bundle)
    print(json.dumps(r, indent=2))
    return 0 if r["ok"] else 2


def cmd_run(args):
    case = new_case(args.title, args.description or "", args.repro, args.full or "")
    case = record_before(case, timeout=args.timeout)
    if case["before"]["exit_code"] == 0:
        _save(args.case, case)
        print(json.dumps({"ok": False, "error": "repro command passed before fix; expected failure", "case": args.case}, indent=2))
        return 2
    if _never_ran(case["before"]):
        _save(args.case, case)
        print(json.dumps({"ok": False, "error": "the repro command did not start (missing file or command); this does not reproduce the bug", "case": args.case}, indent=2))
        return 2
    case = record_after(case, timeout=args.timeout)
    _save(args.case, case)
    write_bundle(case, args.out)
    print(json.dumps({"ok": case["verdict"] == "PROVED", "verdict": case["verdict"], "case": args.case, "bundle": args.out}, indent=2))
    return 0 if case["verdict"] == "PROVED" else 2


def build_parser():
    p = argparse.ArgumentParser(prog="proofloop", description="CAIN-42 PROOFLOOP: prove a fix with a failing test, a passing rerun, and a verifiable bundle.")
    sub = p.add_subparsers(dest="cmd", required=True)

    i = sub.add_parser("init", help="Create a new proof case")
    i.add_argument("--case", required=True)
    i.add_argument("--title", required=True)
    i.add_argument("--description")
    i.add_argument("--repro")
    i.add_argument("--full")
    i.set_defaults(func=cmd_init)

    b = sub.add_parser("record-before", help="Run repro command and record failing-before state")
    b.add_argument("--case", required=True)
    b.add_argument("--repro")
    b.add_argument("--timeout", type=int, default=300)
    b.set_defaults(func=cmd_record_before)

    a = sub.add_parser("record-after", help="Run repro/full commands after fix and record result")
    a.add_argument("--case", required=True)
    a.add_argument("--repro")
    a.add_argument("--full")
    a.add_argument("--timeout", type=int, default=300)
    a.set_defaults(func=cmd_record_after)

    bu = sub.add_parser("bundle", help="Write a verifiable proof bundle")
    bu.add_argument("--case", required=True)
    bu.add_argument("--out", required=True)
    bu.set_defaults(func=cmd_bundle)

    v = sub.add_parser("verify", help="Verify a proof bundle")
    v.add_argument("bundle")
    v.set_defaults(func=cmd_verify)

    r = sub.add_parser("run", help="One-shot: record failing repro, then after-fix repro/full, then bundle")
    r.add_argument("--case", required=True)
    r.add_argument("--title", required=True)
    r.add_argument("--description")
    r.add_argument("--repro", required=True, help="Repro/test command (must fail before, pass after)")
    r.add_argument("--full", help="Optional full test suite command")
    r.add_argument("--out", required=True, help="Bundle output dir")
    r.add_argument("--timeout", type=int, default=300)
    r.set_defaults(func=cmd_run)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)

if __name__ == "__main__":
    raise SystemExit(main())
