# Handoff — C11 commitment unfinished; E2 development passed; confirmation and delivery build remain

This is the sole executable charter. [AGENTS](AGENTS.md) owns rules, [MODEL](MODEL.md) evidence/contracts,
[PLAN](PLAN.md) strategy, [README](README.md) commands. Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1.
No release/import; owner 8766 stays running. No C12 exists until C11 passes confirmation and delivery.

## Status

**Product acceptance: unmet. E2 work readiness 70%** (checkpoints 1–3 accepted; confirmation/delivery 30% open). Spent 148,000 of 886,000
worlds (E1 76,000; E2 development 72,000) and 0 of 8 fit hours; 738,000 worlds remain, no budget reset.

- **E1 (learned rotations) closed.** Replaying every recorded substitution through the fixed engine ([receipt](analysis/experiments/20261201_c11_oracle_v1.json))
  lowers player-points CRPS 22.1% but team points rise 1.2% (95% −1.7% to +4.8%); recorded minutes alone give the same player gain, so
  timing adds nothing. Given every attempt count, 88% of team-score variance is make/miss noise ([floor](analysis/experiments/20261201_c11_team_floor_v1.json)).
- **Owner decisions (2026-12-01):** player-first bar (1% player-points and 3% minute gains; team non-inferiority instead of a team gain), then team limit
  +0.10 CRPS points (about 1.6%), restored from C01/C05 because +1.0% sat at the sampling half-width. See [contract v2](analysis/c11_contract_v2.json), [v3](analysis/c11_contract_v3.json).
- **E2 development, 56 exposed games ([receipt](analysis/experiments/20261201_c11_e2_development_v1.json), [audit](analysis/experiments/20261201_c11_e2_development_audit_v1.json)):**
  C05's learned-minute law lowers player-points CRPS 2.2% versus native (familywise 95% game interval −0.137 to −0.005 points) and 2.1% versus its
  bridge control, minutes 8.0%, assists 2.5%, rebounds 1.8%; both simulation halves lower. Critical stars (usage ≥0.25, 85 rows) −0.9%: C05's
  earlier +2.5% on 34 rows was noise. Team points +0.8% (−0.9% to +2.4%): a +0.12-point shift on the engine's existing +1.7 over-prediction of totals.
  Every frozen development check passed; accounting and a fresh-process replay agree. A pre-game team-strength/rest signal was screened and is immaterial (≤0.3% minute error).

## Confirmation evidence

[Exposure ledger](analysis/experiments/20261201_c11_exposure_v1.json): all January–April 2026 regular-season games and all 246 games 2026-10-20..11-22
are opened; the primary cohort is the first 150 final 2026-27 regular/Cup-group games dated 2026-11-23 or later (13 in stale fixtures).
Fixtures project 100/150/200 by December 14/21/28 but show no games December 4–11: refresh first. At 150 games a true 2% player-points gain is
detected 97%, 1% 32%; the team limit passes roughly one time in three at the development estimate. Failure consumes the single reading and leaves C11 unfinished.
Do not open any game dated 2026-11-23 or later in any experiment before the recipe is frozen.

## Checkpoint 4 build (30%): confirmation and delivery

Not counted until accepted. Done and verified ([build audit](analysis/experiments/20261201_c11_e2_build_audit_v1.json), `tests/test_c11_refit.py`):

1. **Rows** (`analysis/c11_rows.py`): the unchanged C04 `features()` on 2026-27 sources reproduces all 96,632 cached rows exactly; rows through 2026-11-22 built (private).
2. **Dated refit** (`analysis/c11_refit.py`): origins cutoff−31 days, −5 months, −12 months; at cutoff 2025-12-31 it reproduces C05's artifacts byte-for-byte;
   fitted at 2026-11-22 (weight 0.499, 2,906 residual and 460 weight-window team-games). Refuses a cutoff on or after the first confirmation date. Production nodes (v1.3) train through 2026-06-30, so are causal for the cohort.

Remaining, in order:

3. **Fresh-game replay.** Follow `scripts/backtest.py run_game` (pregame rows from `data/derived/features/pregame.parquet`, D29 minute states via `minutes.build`,
   actual participants, `Engine.simulate`) with current-season adapters: segments `data/derived/segments.parquet`, stints history/2026 plus `rotations/stints.parquet`,
   truth `player_games.csv`/`team_games.csv`, a new fold entry. Native run must capture traces so the bridge/finalist arms reuse C05's decoder on stored-schedule-equivalent tables.
   Acceptance: reproduces C05's native/bridge/C arrays exactly on two exposed games under the development configuration, plus worker/resume determinism.
   Wire and test only on exposed games (January–April 2026 or 2026-10-20..11-22); scoring a game dated 2026-11-23 or later before the freeze opens it.
4. **Confirmation runner** refusing to open without hashed recipe, fits and harness, a pushed commit, or fewer than 150 eligible finals; one reading on contract v2/v3 criteria.
5. **Production integration after a pass:** learned law as an engine runtime option on production states and availability branches, train/serve parity audit,
   runtime within the 3600-second nightly ceiling, fresh full nightly, bundles, data-free shell.

Measured rate: 72,000 worlds in 513 seconds on ten workers, so 450,000 confirmation worlds take about 55 minutes. Reserves: confirmation 450,000, release 200,000,
reproduction 10,000, contingency 78,000.

```sh
git status --short --branch
.venv/bin/python scripts/smoke.py
.venv/bin/python scripts/check_docs.py
.venv/bin/python -m unittest tests.test_c11_oracle tests.test_c11_refit
.venv/bin/python analysis/c11_exposure.py analysis/experiments/<fresh-name>.json   # refresh the cohort count after fixtures update
```

C08 remains unfinished at 15%; preserve `data/derived/experiments/c08_prospective_index_v3/initial/index.json`; its daily capture
(`analysis/c08_prospective.py collect --day <ET today>`) is optional no-model evidence, uncaptured days stay lost. A failed confirmation or exhausted
budget leaves C11 unfinished: record what is ruled out and the next discriminating experiment; never relax gates or relabel opened games.
