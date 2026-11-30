# Handoff — C10 at 85%; C09 closed, C08 awaiting evidence

Updated 30 November 2026. Owner authorised completing C09 then C10 and preparing C11. This is the sole executable charter.
[MODEL](MODEL.md) owns results/contracts, [PLAN](PLAN.md) strategy, [README](README.md) commands, [AGENTS](AGENTS.md) workflow.
C09 is a completed negative search: no forecast gain or release. Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1.
No app publication/import; owner 8766 stays running. C08 is independent and unfinished.

## C10 — full-history challenge to separate possession decisions

**85% accepted.** Question: can a shared legal probability law over shooter/action and actorless events improve player scoring AND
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

The [frozen contract](analysis/c10_contract_v1.json) owns exact recipes, eight contrasts and numerical safety/support limits.
Use 10,000 paired game/week resamples and equal-game sensitivity. Component expansion needs 0.005 nats/choice lower joint log loss
than native AND profile baseline, familywise upper changes below zero, credible convergence and all event/critical/context harms
passing. Lower scores are better. Deliver all three two-game adapters regardless of component loss; at most two qualifiers expand.

The 20-game/200-game player AND team points CRPS gain requirements are 0.5%/1%, against native and compatible control. Both simulation
halves must improve; all practical critical-player, joint and coverage harms must pass (point estimates at 20; confidence bounds and
support at 200). CRPS is distribution error in points, lower better. Report bias, 50/80/95% coverage and opportunity calibration.
Insufficient precision stays unresolved. No automatic production promotion.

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

Source/freeze accepted as `954c53c`: [source](analysis/experiments/20261130_c10_source_v1.json) and
[independent audit](analysis/experiments/20261130_c10_source_audit_v1.json) agree on labels/features/phase; contract remains frozen.
Six boundary tests and baseline smoke 118/118 pass; source faults remain retained. All models converge; [matched scores](analysis/experiments/20261130_c10_events_v1.json)
and [independent audit](analysis/experiments/20261130_c10_score_audit_v1.json) agree. Best A improves −0.003772 nats/choice versus native,
below the frozen −0.005 useful gain; no qualifier, so 20/200-game expansion is forbidden. MODEL owns uncertainty and comparisons.
Checkpoints 2–3 accepted at 85% deliverables: all three adapters work on both games, with 6,000 new legal worlds.
The [independent stop audit](analysis/experiments/20261130_c10_decision_audit_v1.json) verifies 3,270 scalar/half and 30 joint scores,
rejects a broken score identity, and reports returned player/team/critical distributions. No complete-game accuracy claim follows.
Checkpoints 2/3 committed/pushed as `2dd1d6b`/`faa3954`. Reproduction is active in terminal session `33767`,
log `/tmp/c10_reproduction.log`; do not relaunch. Invocation, with README thread caps:

```sh
.venv/bin/python -u analysis/c10_reproduce.py --output data/derived/experiments/c10_reproduction_v1 > /tmp/c10_reproduction.log 2>&1
```

Repeat all selections/refits, exact probabilities and four independent worker replays.
Original fit/scoring/wiring/score-audit logs are `/tmp/c10_{fit,events,wiring,score_audit}.log`; stop audit `/tmp/c10_decision_audit.log`.
Source inventory retains seven missing panel `fta_per_use` values; context/usage are complete. No 20/200-game expansion.

C08 remains at 15%: seven registered source games, zero labels/certified forecasts. Preserve its contracts/cohort unchanged.
Index: `data/derived/experiments/c08_prospective_index_v3/initial/index.json`. First outcome source check is permitted from
1 December, 11:00 UK/06:00 ET using README's guarded reader; this does not complete the 300-game study. No collection is scheduled.
