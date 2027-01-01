# CAIN-42 PROOFLOOP (Open Core)

## Current technical status — January 1, 2027

CAIN-42 is an AGI research and development platform by FIRME AI CORPORATION.
**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · Sustained second-order RSI: NOT ESTABLISHED.**

This open-core CLI captures failed-before and passed-after reproduction and verifies local bundles; the documented tests do not establish general correctness or trusted execution. The separate signed historical evidence repository is not this CLI. No independent evaluator integration was deployed by D004/D005.

Grokbot's owner-commissioned Scan 23 passed 7/7 on December 30, 2026, on the public-evidence scope only. It is not a security or release certification or scientific replication. Private engines were not tested. Class E independent scientific replication remains open; the signed external KSR-81R frozen-engine rerun is Class D.

Directive 004 reached **Level 3 witness-observed completion** for one harmless MCPGate operation using scoped permits, authenticated witness communication, signed receipts and offline verification. The witness and evaluator shared one administrator. Directive 005 added local checkpoint, trust revision, revocation and replay checks. Neither established independent administration, cross-host trust, Level 4, or a customer production deployment. Compromised-executor and out-of-band execution risks remain unresolved.

[Dated evidence, benchmark conditions, limitations and reproduction commands](https://github.com/cainstudio/cain-42-public-evidence/blob/488458870c2714f6744527b417150028716df292/evidence/2027-01-01-research-and-engineering.md).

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
- **Tests:** 54. Run `pip install -e . pytest && pytest`.
- **Fixed on 28 December 2026:** a different command after the fix than before it was accepted as proof, and `verify` accepted a manifest that left files out.
- **Also fixed, found while preparing Scan 15:** a bundle passed when an exit code was missing, text or `false`, when it held an unlisted file, and when its manifest named a file outside the bundle.
- **Changed after the Scan 15 audit:** a repeated JSON key and an empty command are refused.
- **Changed after the Scan 16 audit:** the audit found that a "before" run which never started at all, such as `python3 missing.py` with no such file, counted as the reproduced failure and gave `PROVED`. **That repair was not enough.** The Scan 17 audit got `PROVED` again with `sh MISSING.sh`, a missing pytest file and a failed `cd`.
- **Changed after the Scan 17 audit:** `record-before` now looks for the script or test file before it runs the command, and `record-before`, `record-after` and `verify` all refuse a run that never started. A link or a folder inside a bundle, and a manifest naming a file twice, are reported.
- **Still open:** this check is not complete. It looks for the file only when the command begins with a shell, Python, pytest or a similar program and the file is named directly after it. Otherwise it reads the output. A missing script whose error message is hidden behind another command still gives `PROVED`, for example `true; sh MISSING.sh 2>/dev/null`; there is a test that shows it. Read the recorded output yourself.
- **The price:** a real failure is refused too when the program itself prints words such as "not found" or "No such file". Then use a command that does not print them.
- **Still open:** bundles are not signed. Someone who invents a record and writes a new bundle gets a valid one. `verify` shows damage and contradictions, not who made the bundle or that the commands really ran.

**Independent checks: none.** All tests are our own. What FIRME AI claims about CAIN-42, with evidence and failures, is kept in one place: [status](https://github.com/cainstudio/cain-42-public-evidence/blob/main/README.md). This repository holds no result of the CAIN-42 research.

## Open core boundary

**Open (this repo):** local case runner, bundle format, verifier, CLI.  
**Commercial/hosted (separate):** CI/PR orchestration, multi-repo workflows, approvals, hosted evidence vault, team dashboards.

## Status

v0.1.0 open-core preview. No AGI claims. No third-party certification claimed.

## License

Apache-2.0 © 2026 FIRME AI CORPORATION. See [LICENSE](LICENSE).


## January 1, 2027 — Directive 004 evidence

[Proposed evaluation handoff](https://github.com/cainstudio/cain-42-public-evidence/blob/ae943e11b104888554714cc51a96fee5e1ddfad7/evidence/2027-01-01-directive-004/PROOFLOOP.md) · [Fixture and verification](https://github.com/cainstudio/cain-42-public-evidence/blob/ae943e11b104888554714cc51a96fee5e1ddfad7/evidence/2027-01-01-directive-004/README.md). The handoff uses signed result bindings as data and calls for separate evaluator custody; the demonstrated result check was local, not independent. PROOFLOOP runtime was not changed.


## January 1, 2027 — ClawX and governed research contracts

ClawX ingests the D004 PROOFLOOP-style artifact and checks its result/receipt binding. It remains an inconclusive evaluation projection, not a deployed evaluator integration.

[ClawX prototype and local reproduction](https://github.com/cainstudio/clawx/blob/d43b431f9ac23c983d1ec95d021b305856deabf5/README.md) · [Engineering and acceptance report](https://github.com/cainstudio/clawx/blob/d43b431f9ac23c983d1ec95d021b305856deabf5/docs/directive-007.md) · [Evidence and status registries](https://github.com/cainstudio/clawx/blob/d43b431f9ac23c983d1ec95d021b305856deabf5/institutional/CURRENT_STATUS.json) · [GRSI draft](https://github.com/cainstudio/clawx/blob/d43b431f9ac23c983d1ec95d021b305856deabf5/standards/GRSI-1.0.json).

AGI and sustained second-order RSI are not established. RSI is experimental; Class E remains open. Governed execution remains at Level 3, not Level 4.
