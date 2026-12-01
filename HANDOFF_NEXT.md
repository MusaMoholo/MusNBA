# Handoff — C11 commitment unfinished; E2 and E2b development passed; confirmation (calendar-gated) and delivery remain

This is the sole executable charter. [AGENTS](AGENTS.md) owns rules, [MODEL](MODEL.md) evidence/contracts,
[PLAN](PLAN.md) strategy, [README](README.md) commands. Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1.
No release/import; owner 8766 stays running. No C12 exists until C11 passes confirmation and delivery.

## Status

**Product acceptance: unmet. E2 work readiness 70%** (checkpoints 1–3 accepted; confirmation/delivery 30% open). Spent 224,000 of 886,000
worlds (E1 76,000; E2 development 72,000; E2b 57,000; wiring, rehearsal and integration runs 19,000) and 0 of 8 fit hours; no budget reset.

- **E1 (learned rotations) closed:** recorded rotations leave team points unchanged (+1.2%) while player points gain 22% from minute totals alone; 88% of team-score variance is make/miss noise
  ([oracle](analysis/experiments/20261201_c11_oracle_v1.json), [floor](analysis/experiments/20261201_c11_team_floor_v1.json)).
- **Owner decisions (2026-12-01):** player-first bar (1% player-points and 3% minute gains; team non-inferiority instead of a team gain); team limit +0.10 CRPS points (about 1.6%),
  restored from C01/C05 because +1.0% sat at the sampling half-width ([v2](analysis/c11_contract_v2.json), [v3](analysis/c11_contract_v3.json)).
- **E2 development, 56 exposed games** ([receipt](analysis/experiments/20261201_c11_e2_development_v1.json), [audit](analysis/experiments/20261201_c11_e2_development_audit_v1.json)): learned minutes lower
  player-points CRPS 2.2% versus native (familywise 95% game −0.137 to −0.005 points) and minutes 8.0%; team points +0.8% (−0.9% to +2.4%). Every frozen check passed, but that run laid minutes onto a second, stored native pass.
- **Design change before any confirmation outcome ([contract v4](analysis/c11_contract_v4.json)).** Production cannot afford a second native pass: the nine-game 2026-11-25 slate (fifteen availability branches,
  150,000 worlds) took 1,667 of the 3,600 nightly seconds in world generation alone. The finalist is now one pass inside the engine: option `minute_law` ([scripts/learned_minutes.py](scripts/learned_minutes.py),
  default off) re-lays each world's own rotation tables with learned minutes for the players available in that world; confirmation runs that exact path ([analysis/c11_single.py](analysis/c11_single.py)).
  Verified: option off reproduces retained native worlds bit-for-bit ([receipt](analysis/experiments/20261201_c11_e2b_reproduction_v1.json)) and the saved 2026-11-25 production chunk;
  [train/serve parity](analysis/experiments/20261201_c11_e2_parity_audit_v1.json) is exact (84 days, 13,066 rows; an injected 1e-6 fault caught); the
  [integration dry run](analysis/experiments/20261201_c11_e2_integration_v1.json) on a saved production game (first and last availability branches) is legal and 9–11% slower than native.
  **Limit:** the law was fitted on participants, but production rosters list players who may not play: two/four/six extra non-playing bench players lower top-five minutes 0.7/1.3/1.7
  ([sensitivity](analysis/experiments/20261201_c11_e2_roster_sensitivity_v1.json)). Contract v4 registers an operational diagnostic on retained pre-tip states, reported after the reading;
  a familywise player-points CRPS upper bound above +1.0% blocks enabling the option.
- **E2b passed** ([receipt](analysis/experiments/20261201_c11_e2b_development_v1.json), [accounting](analysis/experiments/20261201_c11_e2b_development_audit_v1.json)): the single-pass finalist on the same 56 games
  lowers player-points CRPS 2.3% versus native (familywise 95% game −0.136 to −0.006 points) and 2.1% versus bridge, minutes 8.1%, assists 2.6%, rebounds 2.1%, 3PM 0.9%, both halves lower;
  team points +0.3% (−1.4% to +1.9%); critical stars unchanged (85 rows); every frozen check passed and it matches the two-pass result within 0.5%. A fresh-process replay is bit-identical.

## Confirmation evidence

[Exposure ledger](analysis/experiments/20261201_c11_exposure_v1.json): every January–April 2026 game and all 246 games 2026-10-20..11-22 are opened; the cohort is the first 150 final 2026-27
regular/Cup-group games dated 2026-11-23 or later (13 in stale fixtures, about December 21 projected: refresh first with the daily nightly, keeping lineups retained for the operational diagnostic). At 150 games a true 2% player-points
gain is detected 97%, 1% 32%; the team limit passes about two times in three at E2b's estimate (rough normal approximation). Failure consumes the single reading. Open no game dated 2026-11-23 or later before the freeze.
The claim is actual-participant (conditional): it certifies neither availability nor DNP skill; pre-tip skill accrues only from retained forecasts after release.

## Checkpoint 4 build (30%): confirmation and delivery

Not counted until accepted. Done and verified ([build audit](analysis/experiments/20261201_c11_e2_build_audit_v1.json), `tests/test_c11_*.py`, `tests/test_learned_minutes.py`):

1. **Rows** (`c11_rows.py`): the unchanged C04 `features()` reproduces all 96,632 cached rows exactly; 2026-27 rows through 2026-11-22 built (private).
2. **Dated refit** (`c11_refit.py`): origins cutoff−31 days, −5 months, −12 months; byte-identical to C05 at 2025-12-31; fitted at 2026-11-22 (weight 0.499); refuses a cutoff on or after the
   first confirmation date. Production nodes (v1.3) train through 2026-06-30, so are causal for the cohort.
3. **Option, harness and audits** (`learned_minutes.py`, `c11_single.py`, `c11_parity.py`, `c11_integration.py`). Three-arm rehearsal on an exposed game: 206 s;
   re-laying tables costs 1.7 s per 1,000 worlds.
4. **Confirmation runner** (`c11_confirm.py`): freeze manifest hashing code, nodes, refit, rows and production feature rows; opening needs a committed, pushed, unchanged freeze, clean code
   and 150 eligible finals; ten workers; one reading over 15 contrasts. Tests cover each refusal and known-good/known-bad readings.

Remaining, in order:

5. **Freeze, then open** when 150 eligible finals exist (re-freezing is allowed until opening): `c11_confirm.py freeze`, commit, push, `open-check`, `run` (about 55 minutes at ten workers),
   `c11_parity.py cohort --rows data/derived/experiments/c11_rotation_process_v1/confirmation/rows_<last date>.parquet`, `summarise` once, then the operational diagnostic. Pass: set `minute_law` in `ENGINE`
   (new runtime id), copy the refit artifacts to a stable `data/models` path, run a fresh full online nightly inside 3,600 seconds (about +10% world time), check affected views (app minute targets must
   show learned means), bundles, data-free shell and a fresh finalist reproduction. Fail: the evidence is consumed; record what is ruled out.

Reserves: confirmation 450,000 worlds, release 192,000, reproduction 2,000, contingency 18,000.

```sh
.venv/bin/python scripts/smoke.py   # 117 checks: its saved-chunk replay skips itself after any engine source change; run smoke.replay_saved_chunk by hand
.venv/bin/python scripts/check_docs.py
.venv/bin/python -m unittest tests.test_c11_oracle tests.test_c11_refit tests.test_c11_fresh tests.test_c11_confirm tests.test_c11_single tests.test_learned_minutes
.venv/bin/python analysis/c11_exposure.py analysis/experiments/<fresh-name>.json   # refresh the cohort count after fixtures update
.venv/bin/python analysis/c11_confirm.py open-check   # lists every refusal; opens nothing
```

C08 remains unfinished at 15%; preserve `data/derived/experiments/c08_prospective_index_v3/initial/index.json`; its daily capture (`analysis/c08_prospective.py collect --day <ET today>`)
is optional no-model evidence, uncaptured days stay lost (captured through 2026-12-01).
