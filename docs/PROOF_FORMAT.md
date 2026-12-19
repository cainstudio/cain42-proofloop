# PROOFLOOP Proof Format (v1)

## Files
- `case.json` — full case record
- `summary.json` — small summary
- `manifest.json` — SHA256 manifest of bundle files

## case.json (cain42.proofloop.case.v1)
- title, description, created_at
- repro_command, full_command
- before: {command, exit_code, passed, duration_s, stdout, stderr, ts}
- after: {repro:{...}, full:{...}|null, ts}
- verdict: `PROVED` when before failed, after.repro passed, and after.full passed (or absent)

## Verification
A valid proof requires:
1. manifest hashes match
2. before.exit_code != 0
3. after.repro.exit_code == 0
4. after.full.exit_code == 0 when present
5. verdict == PROVED
