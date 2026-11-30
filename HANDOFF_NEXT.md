# Handoff — C10 at 15%; C09 closed, C08 awaiting evidence

Updated 30 November 2026. Owner authorised completing C09 then C10 and preparing C11. This is the sole executable charter.
[MODEL](MODEL.md) owns results/contracts, [PLAN](PLAN.md) strategy, [README](README.md) commands, [AGENTS](AGENTS.md) workflow.
C09 is a completed negative search: no forecast gain or release. Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1.
No app publication/import; owner 8766 stays running. C08 is independent and unfinished.

## C10 — full-history challenge to separate possession decisions

**15% accepted.** Question: can a shared legal probability law over shooter/action and actorless events improve player scoring AND
joint team forecasts, against a strong newly trained separate-head comparator on the same full supported history?

- Measured error: C01's realised-minute-and-attempt diagnostic removes 1.392 points of player scoring distribution error, but that
  oracle is not deployable skill. C06 actor-only and C09 conversion-only studies do not earn useful gains. C03's joint search lost
  with capped history and training; it does not settle shared versus separate learning. Test this architecture confound directly.
- Admissible signal: dated usage/shot/turnover/foul profiles, teammate/opponent team style, current five and pre-choice game state.
  Existing signals may already be exhausted by native; establish incremental chronological choice skill before large rollouts.
- Intended benefit: improve who gets which opportunities while keeping legal play-by-play, player sums and team scores coherent.
  Capability delivery alone is not major product progress. No improvement is guaranteed.

### Committed capability and frozen slate

Deliver an uncapped chronological 43-choice dataset, three trained working MVPs, legal event/who/what adapters, returned player/team
and critical-player distribution scoring, and fresh selection/refit/probability/worker reproduction. Reuse C03's supported labels,
causal feature reader and decoder, C06's uncapped history and convergence work, C09's paired scoring/audits where appropriate.
All forty player/action alternatives and three actorless outcomes exist before sampling. No truth-conditioned input or mask.

- **A — strong factorised trees:** independent 4-event, conditional 5-actor and conditional 8-action models; their product is the
  comparator joint law. Conditional actor loss respects the five-player denominator.
- **B — coupled additive law:** one globally normalised 43-choice model with shared player/action parameters, context/action and
  usage/context interactions, and explicit actorless scores. Regularised converged multinomial likelihood.
- **C — coupled nonlinear law:** one shared boosted scorer over five player rows plus an actorless row, with eight output channels;
  the 43 admissible scores share global normalisation and training gradients. Structural padding never becomes an outcome.

One fixed capacity/regularisation configuration per family; chronological early stopping is allowed. Freeze exact transforms,
capacities, labels, hashes and baseline formulas before fits. Trees get up to 4,000 rounds/patience 100 and full learning curves;
linear gets up to 600 iterations and gradient evidence. A capped fit remains unresolved. No smaller-history speed advantage.
Native remains the unchanged original-package control; within-slate architectural comparisons use identical supported inputs.
Include a trained shrunk event/profile-action baseline. B/C versus A determines shared-learning attribution, separate from native gains.

Only event/who/what may change. Keep participation, minute/rotation policy, clock, location, conversion, FT and remaining heads fixed.
Legal altered events can change realised fouls, substitutions, rebounds and overtime. Validate the final returned distribution.
No C08 outcomes, current-season loader, new provider, tracking, market fitting, aggregate targets or score offsets/clamps.

### Evidence and gates

Use retained 2023–2026 history from 1 December 2022; train through September 2025, select October–November, final refit through
31 December. Use the same 200 exposed B1 development games sorted by ET date/game ID: first two wiring, conditional first 20 short,
conditional full 200. These remain known-participant development, never fresh confirmation or availability validation.
Audit source support, current-five mapping and elapsed-time feature phase before fitting; source missingness stays explicit.

Freeze eight contrasts: each family versus native/profile baseline, plus B/C versus A. Retain all eight through selection;
10,000 paired whole-game/fixed-calendar-week resamples and equal-game sensitivity. Expansion requires at least 0.005 nats/event
lower joint log loss than both references, familywise upper changes below zero, credible convergence, event Brier harm at most .002,
high-usage actor-mass Brier harm at most .005 and absolute calibration gap at most .03. Close/no-high-usage context NLL harm <=.01.
Lower probability scores are better. Deliver all three two-game adapters even on a component loss; at most two qualifiers expand.

The 20-game screen requires 0.5% lower player AND team points CRPS, both 500-world halves improving, all point harms passing.
Final 200 games require 1% gain on both with familywise game/week upper changes below zero and confidence harm bounds passing.
CRPS is distribution error in points, lower better. Harms: player MIN/REB/AST +.05, 3PM +.02; total/margin and joint energy +.15;
win Brier +.01; high-usage PTS/3PM +2%; 80% coverage-distance deterioration +3 percentage points for player MIN/PTS, team PTS,
total/margin. High usage >=.25; final support >=100 games and >=200 critical player-games across >=30 games. Insufficient precision
is unresolved. Report bias, 50/95% coverage and opportunity calibration without tuning. No automatic production promotion.

### Four modular checkpoints

|Checkpoint|Weight|Acceptance|
|---|---:|---|
|1. Source and freeze|15%|Full-history common support/phase inventory, exact source/recipes/baselines/gates/budget; future-label, structural-mask and mapping faults; commit/push before fits.|
|2. Working architectures|35%|All three full-history models, convergence/learning evidence, matched component scores and all first-two legal adapters; frozen shortlist.|
|3. End-to-end decision|35%|Qualified 20/conditional 200-game comparison or independent bounded-stop accounting; player/team/critical/joint returned-law audits.|
|4. Reproduce and deliver|15%|Fresh selection/refits/probabilities and four worker replays, independent decision/accounting; honest skill/capability/release conclusions and next 0% C11 charter.|

Tests/accounting, lean docs, staged inspection, commit/push at every accepted checkpoint before dependent work. Progress measures
accepted deliverables, never accuracy gains or launched jobs. Missing promised working models/adapters/reproduction leaves C10 open.
If shared models lose, distinguish information/phase, convergence and factorisation before choosing C11; no architecture-ceiling
claim from a capped or unequal package. If component gains fail to transfer, examine opportunity dynamics/decoding next.

### Compute and exact first actions

Private `data/derived/experiments/c10_possession_architecture_v1`; aggregate `analysis/experiments/20261130_c10_*`.
Ten heavy threads total, BLAS/Arrow 1; fits then at most 10 one-thread workers. No nested pools. Eight hours total fitting wall time,
including one fresh selection/refit repeat; 666,000 new worlds including controls/attempts/four replays. No time promises before logs.
Exclusive immutable outputs; retain faults before technical resumption. No production generation or unchanged-production export.

```sh
git status --short --branch
git --no-pager log --oneline -5
.venv/bin/python scripts/check_docs.py
```

Checkpoint 1 accepted: [source](analysis/experiments/20261130_c10_source_v1.json),
[independent audit](analysis/experiments/20261130_c10_source_audit_v1.json) and `analysis/c10_contract_v1.json` freeze recipes and inputs.
893,079 uncapped training choices; 47,284 panel choices/200 games. All 13,239,520 reconstructed feature values match tolerance;
labels match. Five boundary/gradient/future/mapping tests pass. Baseline smoke 118/118 this session. A Unicode date-summary fault
was retained under `faults/source_audit_v1`; completed source/phase outputs were reused with verified hashes, no model outcomes.
Checkpoint committed/pushed as `954c53c`. Profile baseline complete. Full model job is active in terminal session `73597`,
log `/tmp/c10_fit.log`; A and B are fully fitted/converged; C selection is active. Do not relaunch into this
exclusive namespace. Next: poll that log/session; after exit 0 run `analysis/c10_evaluate.py`, then
`analysis/c10_rollout.py wiring --jobs 2` and `analysis/c10_audit.py scores` with README thread caps. Native baseline is already
cached and reproduces C03 original-phase scores exactly. Input inventory retains missing training values; panel inputs are complete.
Source logs `/tmp/c10_source.log`, `/tmp/c10_source_audit_resumed.log`. No C10 evaluation/worlds yet.

C08 remains at 15%: seven registered source games, zero labels/certified forecasts. Preserve its contracts/cohort unchanged.
Index: `data/derived/experiments/c08_prospective_index_v3/initial/index.json`. First outcome source check is permitted from
1 December, 11:00 UK/06:00 ET using README's guarded reader; this does not complete the 300-game study. No collection is scheduled.
