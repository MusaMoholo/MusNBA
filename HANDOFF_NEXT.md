# Handoff — C11 at 0%; C09/C10 closed, C08 unfinished

This is the sole executable charter.
[MODEL](MODEL.md) owns evidence/results, [PLAN](PLAN.md) strategy, [README](README.md) commands, [AGENTS](AGENTS.md) workflow.
C09 earns no useful shooting gain; C10 earns small observed-choice skill but misses its expansion gate. Neither earns a release.
Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1. No app publication/import; owner 8766 stays running.

## C11 — learn the legal rotation process

**0% accepted.** Can learned substitution/stint processes retain predictable minute skill while improving player AND team scoring
distributions after legal game generation?

- **Measured error:** C05 learns materially better minute distributions; C07 translates some skill into player points but fails team/calibration
  qualification. MODEL owns sizes, changes and uncertainty. C05's decoder does not model realistic substitution timing; that omission alone proves no accuracy defect.
  C10 gives no useful sharing advantage; further local head tuning stays provisional.
- **Admissible signal:** prior player/team rotation histories, roles, current five/bench, elapsed stint/rest, period/clock, margin and accumulated
  fouls, read strictly before the substitution decision. These exist in retained plays and generated state; no tracking or future stint length.
- **Intended benefit:** learn when players enter/leave so minutes and shared scoring opportunities develop together. Existing minute skill is
  recoverable evidence, not proof this mechanism will retain it. No major accuracy gain is promised without returned-law results.

### Committed capability and competing MVPs

Deliver an audited chronological transition/timing dataset, three working full-history rotation laws, legal adapters, final minute/player/team/
critical-player distribution scoring, and fresh fit/probability/worker reproduction. Reuse the existing source, scoring and Rule3 infrastructure.

1. **Hierarchical semi-Markov hazards:** shrunk stay/leave/enter probabilities using stint/rest and prior roles; an explicit legal-set normalisation.
2. **Boosted competing risks:** learned state-dependent exit and replacement choices with a proper legal transition/timing law.
3. **Team-template mixture:** prior-game joint rotation patterns with learned stochastic phase/stint variation and a supported backoff for roster changes.

Include a trained profile-hazard baseline, the C05 learned-minute/exact-decoder comparator and native/compatible controls. All new families use the same supported
history/information, including a strong newly fitted comparator; record unequal capacities and compute. At most two training-only configurations
per family, then at most two finalists. Freeze exact labels, features, recipes, convergence/selection rules and multiplicity before candidate outcomes.
The decisive mechanism contrast is new rotations versus learned-minute decoding. Do not invent incumbent transition probabilities.

Only the rotation process changes. Precommit each comparator’s opening-five treatment and audit its contribution; keep event/actor/conversion/clock heads and profiles fixed. Substitutions occur
at explicitly supported legal windows; mandatory foul/Rule3 handling remains authoritative. Score the final returned law after all constraints/OT.
No scoring/shot quotas, final-score corrections, market fitting, variance inflation or production changes.

### Evidence, acceptance and failure route

Use retained history from December 2022 through December 2025: train through September, select October–November, refit through December 31.
Audit simultaneous-clock ordering, pre-window state, censoring, inferred fives and source seconds independently. Freeze source-only exclusions
and common support before predictions. Missingness stays explicit; actual participants define conditional diagnosis, never availability skill.

Use only the same exposed B1 development population, ordered ET date/game ID: first two mandatory wiring, conditional first 20, conditional
full eligible panel. No C08/current-season/protected outcomes; old games never become fresh confirmation. Freeze exact IDs at checkpoint 1.

The supervised expansion screen needs at least 0.005 nats/window lower transition log loss and 1% lower timing CRPS than the profile baseline,
with familywise game/week bounds below zero. A capped fit stays unresolved; freeze numerical convergence/calibration limits before fitting. Timing CRPS is distribution error in seconds; lower is better.
Use 10,000 paired game/week resamples, twelve-contrast simultaneous limits and equal-game sensitivity; retain all attempts/comparisons.
Deliver every two-game adapter even after a screen loss. Never infer a rotation defect from oracle headroom alone.

Against native AND compatible control, 20/full-panel qualification requires player AND team points CRPS gains of 0.5%/1%, both halves improving; full-panel minute CRPS
must improve 3%. Full-panel benefit bounds must exclude zero. Practical harm limits: player REB/AST +0.05, 3PM +0.02; total/margin/energy +0.15;
win Brier +0.01; critical-player MIN/PTS/3PM +2% (dated usage ≥0.25); 80% coverage-distance +3 percentage points for MIN/PTS/team points/total/margin. Use point limits at
20 and simultaneous upper limits at full support: at least 100 games, 200 critical rows across 30 games. Against learned-minute decoding, require team points CRPS improvement of 0.5% and player points harm ≤0.05; full-panel bounds must support both. Report bias and 50/80/95% coverage.
Freeze implementation/precision/support details in a versioned contract before outcomes; no retrospective C05/C07/C10 rescue.

If source timing/support is inadequate, stop before fits and record the blocker; promised missing models leave the chunk unfinished.
If candidates lose, complete mandatory wiring, independent stop accounting and reproduction. Distinguish weak transition signal from
training/runtime phase or legality distortion using paired recorded-state versus returned-state audits. A negative search is not major product progress.
No automatic promotion: independent release evidence/runtime/full-nightly requirements remain separate.

### Four checkpoints

|Checkpoint|Weight|Acceptance|
|---|---:|---|
|1. Source/freeze|15%|Retained minute/lineup error localisation; independent timing/five/cutoff support; exact slate/baselines/gates/budget; future-state, illegal-five and ordering faults; commit/push.|
|2. Working laws|35%|All three fitted MVPs, training-only learning/convergence evidence, component comparison and all two-game adapters; frozen shortlist.|
|3. Returned-law decision|35%|Qualified 20/conditional full-panel experiment or audited bounded stop; independent player/team/critical/joint/calibration accounting.|
|4. Reproduce/close|15%|Fresh selections/refits/probabilities/five worker replays; honest forecast/release conclusions and next concrete 0% charter.|

Tests/accounting, lean canonical docs, staged inspection, commit and push precede dependent work at each accepted checkpoint.

### Compute and exact first actions

Private `data/derived/experiments/c11_rotation_process_v1`; public aggregates `analysis/experiments/`. Eight hours for all fitting, including baseline/selection/refits and fresh reproduction; 886,000 new worlds including controls/attempts/replays. Ten heavy threads total, BLAS/Arrow 1; benchmark before runtime estimates.
Exclusive immutable outputs; preserve faults before technical resumption. No collectors, production refresh or unchanged-production export.

```sh
git status --short --branch
git --no-pager log --oneline -5
.venv/bin/python scripts/smoke.py
.venv/bin/python scripts/check_docs.py
rg -n 'def walk|period_starters|lineup_tables|before_segment' scripts/rotations.py scripts/lineup_forecast.py scripts/engine.py
```

Then quantify retained planned-versus-returned minute/calibration error and inventory decoder/state-policy evidence. Implement the independent
source/phase audit and freeze the C11 contract before fitting. Prior state-policy losses remain evidence; old decisions stand.

C08 remains unfinished at 15%: seven registered source games, zero labels/certified forecasts. Preserve its contracts/cohort.
Index `data/derived/experiments/c08_prospective_index_v3/initial/index.json`; first permitted truth check 1 December 11:00 UK/06:00 ET.
No collection is scheduled; source observations do not complete the 300-game study.
