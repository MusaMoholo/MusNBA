# Handoff — C11 commitment unfinished; E1 rotations closed; E2 awaits one owner decision

This is the sole executable charter. [AGENTS](AGENTS.md) owns rules, [MODEL](MODEL.md) evidence/contracts,
[PLAN](PLAN.md) strategy, [README](README.md) commands. Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1.
No release/import; owner 8766 stays running. No C12 exists until C11 passes confirmation and delivery.

## Status

**Product acceptance: unmet. E1 (learned rotations): viability checkpoint accepted at 15%, then audited stop.**
Spent 76,000 of 886,000 worlds and 0 of 8 fit hours; 810,000 worlds remain, no budget reset.

- **Measured (E1 ceiling test, [receipt](analysis/experiments/20261201_c11_oracle_v1.json), [audit](analysis/experiments/20261201_c11_oracle_audit_v1.json),
  [contract](analysis/c11_contract_v1.json)):** replaying each game's recorded fives every second through the fixed engine (56 exposed
  development games) lowers player-points CRPS 22.1% (95% game interval −26.3% to −18.1%) but team-points CRPS rises 1.2% (−1.7% to +4.8%).
  CRPS measures forecast error in outcome units; lower is better. Recorded minutes alone, 20 games: player points −19.5%, team points +0.1%.
  Timing beyond minutes: −0.1% and −0.3% (intervals include zero). The frozen rule needed team ≤ −2.5% and timing ≤ −1%: **no-go.**
- **Why ([floor diagnostics](analysis/experiments/20261201_c11_team_floor_v1.json)):** given every attempt count, 88% of the engine's
  team-score variance is make/miss noise, so perfect pace, minutes, rotation and attempt knowledge could cut team CRPS at most about 6%.
  Engine pace error (4.75 possessions RMSE) equals a trailing-pace baseline (4.81); pooling in the team-strength baseline worsens team CRPS 1.3%.
- **Ruled out:** timing/rotation learning as the team-points lever and as a gain beyond learned minutes. **Unresolved:** whether a
  state-coherent process changes joint win/margin outputs (recorded schedules are incoherent with simulated flow; no acceptance metric rewards it).
- **Consequence:** all measured player headroom is minute totals (C05 learned minutes captured about 15% of it, player points −3.0%, team +0.5%,
  20 games). No dated, serving-supported mechanism has measured headroom for team points ≥1%, so the frozen AND bar cannot currently be met.

## Owner decision requested (blocks E2 freeze)

1. **Player-first re-baseline (recommended):** keep 1% player-points and 3% minute CRPS gains with simultaneous bounds; replace "team ≥1% better"
   with team non-inferiority (team-points upper bound ≤ +1.0%, existing total/margin/energy/win harms). E2 below runs; C11 closes only if met.
2. **Keep AND bar, source new pre-tip team information:** needs owner sign-off for a provider; evidence capture first, no model spend now.
3. **Availability first:** daily [C08](analysis/c08_prospective_contract_v2.json) captures (300 games, about end of January); no model spend now.

Until decided, no candidate fits. Do not open any game dated 2026-11-23 or later in any experiment before a recipe is frozen.

## Confirmation evidence

[Exposure ledger](analysis/experiments/20261201_c11_exposure_v1.json): all 655 regular-season games January–April 2026 and all 246 games
2026-10-20..11-22 are opened. Unopened: 2026-27 regular/Cup-group games from 2026-11-23 (13 final in stale fixtures; the 2026 postseason's 91
games are a different population). Fixtures project 100/150/200 by December 14/21/28, but show no games December 4–11: refresh first.
Precision (C07's committed spread, familywise z 2.8) at 150 games: team points detects a true 1% gain 52%, 1.5% 93%; player points 32% and 76%.
Confirmation opens once at least 150 eligible games are final after recipe, fits and hashes are frozen; one reading, no tuning against it.

## E2 (provisional on decision 1): dated learned minutes for the player half

Question: do dated learned-minute laws (C05 lineage, uncapped history, legal exact decoding) beat native on player points and minutes while keeping
team outcomes non-inferior, on unopened games? C05's critical-star harm (+2.49%, 34 rows) must be re-measured at 200 critical rows/30 games.
Worlds: short development 40,000; larger 80,000; reproduction 10,000; confirmation 450,000 (150 games × finalist, native, learned-minute control);
release 200,000; contingency 30,000. Fit hours: 8.

|Checkpoint|Weight|Acceptance|
|---|---:|---|
|1. Decision/freeze|15%|Decision recorded; contract v2 freezes slate, gates, cohort, budget, faults.|
|2. Minute-law competition|30%|Distinct comparable laws, convergence, independent scores, shortlist; no costly loser integration.|
|3. Returned forecasts|25%|At most two integrated, then one finalist; legal final distributions audited.|
|4. Confirmation/delivery|30%|One reading on ≥150 unopened games; reproduction; nightly, bundles, release.|

Weights describe work readiness, not accuracy; all stand at 0% pending the decision. A failed confirmation consumes that evidence.

```sh
git status --short --branch
.venv/bin/python scripts/smoke.py
.venv/bin/python scripts/check_docs.py
.venv/bin/python -m unittest tests.test_c11_oracle
.venv/bin/python analysis/c11_exposure.py analysis/experiments/<fresh-name>.json   # refresh the cohort count after fixtures update
```

Optional no-model evidence: `.venv/bin/python analysis/c08_prospective.py collect --day <ET today>` about 13 hours before tip; uncaptured days stay lost.
C08 remains unfinished at 15%; preserve `data/derived/experiments/c08_prospective_index_v3/initial/index.json`. A failed mechanism or exhausted
budget leaves C11 unfinished: record what is ruled out and the next discriminating experiment; never relax gates or relabel opened games.
