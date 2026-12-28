# CAIN-42 PROOFLOOP (Open Core)

**Prove a fix worked. Don’t just trust "it passes now."**

PROOFLOOP captures a reproducible defect, records a failing test/command *before* the fix, reruns it *after* the fix, optionally runs the full suite, and writes a proof bundle that can be checked.

This is **Open Core #4** in the CAIN-42 open-core series by FIRME AI CORPORATION.

## Why this exists

AI agents can say "fixed" while changing the wrong thing, weakening tests, or hiding regressions. PROOFLOOP creates evidence:

1. **Before:** repro/test fails
2. **Fix applied**
3. **After:** repro/test passes (and full tests pass)
4. **Bundle:** hashes + manifest for offline verification

## 60-second quickstart

```bash
git clone https://github.com/cainstudio/cain42-proofloop.git
cd cain42-proofloop
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

Run a proof loop:

```bash
proofloop init --case case.json --title "Fix off-by-one" --repro "pytest tests/test_bug.py -q"
proofloop record-before --case case.json
# ... apply the fix ...
proofloop record-after --case case.json --full "pytest -q"
proofloop bundle --case case.json --out bundle/
proofloop verify bundle/
```

## One-shot mode

If you can run the before/after around a fix step manually or in CI, use explicit commands:

```bash
# 1) initialize case
proofloop init --case case.json --title "Fix bug" --repro "pytest tests/test_bug.py -q" --full "pytest -q"

# 2) record failing-before state (bug must be reproduced)
proofloop record-before --case case.json

# 3) apply the fix, then record after state
proofloop record-after --case case.json

# 4) write and verify bundle
proofloop bundle --case case.json --out bundle/
proofloop verify bundle/
```

`run` exists as a one-shot command, but the stepwise workflow above is recommended because it captures the real before/after states around your fix.

## What the bundle contains

```text
bundle/
  case.json      # full record (commands, outputs, timestamps, verdict)
  summary.json   # small human/machine summary
  manifest.json  # SHA-256 hashes of bundle files
```

Verify integrity + proof semantics:

```bash
proofloop verify bundle/
```

Verification fails if a file no longer fits the manifest, if the before step did not fail, if the repro did not pass after, if the two used different commands, or if the full suite failed.

## What this proves (and what it doesn’t)

**Proves (locally, with evidence):** the named repro command failed before and passed after, and optional full tests passed after.  
**Does not prove:** the fix is correct for all cases, the tests are good, or the environment was trusted. Pair with [cain42-falsework](https://github.com/cainstudio/cain42-falsework) to detect fake tests.

## Role, tests and limits

- **Role:** records that a named command failed before a fix and passed after it. It works on its own.
- **Tests:** 28. Run `pip install -e . pytest && pytest`.
- **Fixed on 28 December 2026:** a different command after the fix than before it was accepted as proof, and `verify` accepted a manifest that left files out.
- **Also fixed, found while preparing Scan 15:** a bundle passed when an exit code was missing, text or `false`, when it held an unlisted file, and when its manifest named a file outside the bundle.
- **Changed after the Scan 15 audit:** a repeated JSON key and an empty command are refused.
- **Changed after the Scan 16 audit:** the audit found that a "before" run which never started at all, such as `python3 missing.py` exiting 2 because the file is not there, counted as the reproduced failure and gave `PROVED`. A before run that exits 126 or 127, or whose output says the file or command was not found, is now refused. **This reads the output as text, so a program that prints those words itself is refused too, and one that fails silently in some other way still passes.**
- **Still open:** bundles are not signed, so a wholly invented bundle, or an edited one with new hashes, passes.
- **Still open:** bundles are not signed. Someone who invents a record and writes a new bundle gets a valid one. `verify` shows damage and contradictions, not who made the bundle or that the commands really ran.

**Independent checks: none.** All tests are our own. What FIRME AI claims about CAIN-42, with evidence and failures, is kept in one place: [status](https://github.com/cainstudio/cain-42-public-evidence/blob/main/README.md). This repository holds no result of the CAIN-42 research.

## Open core boundary

**Open (this repo):** local case runner, bundle format, verifier, CLI.  
**Commercial/hosted (separate):** CI/PR orchestration, multi-repo workflows, approvals, hosted evidence vault, team dashboards.

## Status

v0.1.0 open-core preview. No AGI claims. No third-party certification claimed.

## License

Apache-2.0 © 2026 FIRME AI CORPORATION. See [LICENSE](LICENSE).
