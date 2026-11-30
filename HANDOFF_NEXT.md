# Handoff — C08 unfinished at source checkpoint (15%)

Updated 30 November 2026. [MODEL](MODEL.md) owns results/limits, [PLAN](PLAN.md) strategy,
[README](README.md) commands and [AGENTS](AGENTS.md) workflow. User requested C08 completion, then C09 completion and a C10
charter. Those later steps remain unfulfilled. Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1. No release,
UI change, active job or manual import. Owner 8766 stays running; review on 8767.

## C08 — dated participation and whole-roster minutes

Question: can dated participation forecasts improve unconditional player minutes/points and joint team outcomes without the
realised participant list? Intended chain: measured absence/cohort error → prior participation/role signal → calibrated joint
roster/minute laws → better returned event-world forecasts. Neither source reconstruction nor oracle headroom proves improvement.

**Source blocker; do not mark C08 complete or advance to C09.** The
[frozen contract](analysis/c08_contract_v1.json) owns exact recipes, splits, gates, multiplicity and compute.
[Independent support accounting](analysis/experiments/20261130_c08_source_blocker_v1.json) cannot support the agreed fair
three-model whole-roster comparison; MODEL owns counts. Missing records cannot become DNP labels; current boxes cannot select
forecast rosters. The frozen unknown-label limit fails before fitting. No candidate fits, event worlds, qualified forecast gains
or real certified forecast captures exist.

Accepted 15%: chronological source/cohort cache, baseline/support audit, frozen comparison and source faults. Source reconstruction,
legal sampling and timed capture are supporting code; promised fitted models, event adapters, returned-distribution evaluation and
fit/draw/worker reproduction remain missing. Checkpoints 2–4 are unaccepted.

### Authorised prospective source route

Historical collection manifests were checked without opening protected outcomes; none belongs to development.
Providers remain ESPN/sportsdataverse/NBA Stats; no historical backfill, roster oracle or new provider. Source event dates do not
prove original information timing.

The owner authorised a prospective cohort on 30 November. The [v2 source contract](analysis/c08_prospective_contract_v2.json),
pushed as e8fa42d before collection, prospectively replaces v1's unavailable population/dates; v1 stays failed. Collect current
ET-day metadata/rosters/injury bytes in isolated exclusive namespaces. Injury features remain excluded without original publication
timing. Source snapshots are not certified forecasts; production pointers stay fixed.
The first 300 registered games have fixed chronological roles: 100 training, 50 selection, 150 evaluation. Only later registered-game
outcomes may be admitted under v2; prior protected outcomes remain closed. Source support and executable fit/date manifests must
pass before fitting. Later games are required; this cannot complete C08/C09 today.

The [first genuine source capture](analysis/experiments/20261130_c08_prospective_capture_v2.json) is complete and independently
audited, including changed-byte/late-time faults. It is source evidence only, with zero outcomes/certified forecasts. Exact first
training keys are sealed privately; subsequent registrations must audit the full immutable stream, never reset chronological roles.
The [v3 truth contract](analysis/c08_truth_contract_v3.json) freezes the cumulative index and exact-ID final-response reader before
outcomes: wait eight hours after tip, require explicit final status, preserve unknown/DNP distinctions and reconcile reconstructed
seconds/points. Maximum three truth attempts/game, 900 total. Synthetic tests pass; no real truth request has run.
The [readiness receipt](analysis/experiments/20261130_c08_prospective_readiness_v3.json) verifies all seven initial training keys
and proves the runtime constructs no outcome client before eligibility. The cumulative index is sealed; future observations remain necessary.

### Committed comparison if source support is resolved

- A: shrunk participation-state cells from prior explicit play/DNP and run/role history.
- B: nonlinear LightGBM hurdle on identical supported examples, chronological training selection and convergence evidence.
- C: joint team-pattern analogue law retaining roster dependence, mapped through forecast roles.

Deliver all three full-history laws, all mechanically supported first-two legal event adapters, final player/team proper scoring,
independent fit/draw/world replay and source-timed C01 ledger capture. Two training-only configurations/family maximum; no replacement
candidate or evaluation repair. Baselines are training prevalence, shrunk prior10 and all-cohort-active fallback. All share dated
conditional minutes/noise and fixed event heads. Actual-participant captures are not fair unconditional baselines.

V2 preserves model families/useful-gain/harm limits. All models share supported prospective labelled examples; historical records
supply prior features, not unequal labelled fit sets. Explicit DNP means zero; positive participation needs source reconciliation.
Unknown/conflicting labels remain unknown; omitted positives and unknown forecast mass remain visible. Every returned world needs
legal eligible fives, clocks/fouls, scoring/minutes and exact conditional probability mass; no invented replacements.

|Checkpoint|Weight|Acceptance|
|---|---:|---|
|1. Source population and freeze|15%|Accepted and pushed as b348181; source blocker independently reproduced afterward.|
|2. Working participation laws|35%|Three fairly supported fits, training credibility, constrained probability/minute scores and all two-game adapters; freeze shortlist.|
|3. End-to-end decision|35%|Qualified 20-game/conditional final comparison, or independently audited bounded stop after promised models/adapters; real captures separate.|
|4. Reproduce and deliver|15%|Fresh fits/probabilities/worker replay; independent decision; capability/skill/release conclusions; next concrete 0% charter.|

Source support precedes training. If it passes, frozen participation/minute/calibration gates qualify at most two paths for 20 games,
then player/team/critical/coverage limits govern the frozen evaluation panel with six-comparison game/week uncertainty. No automatic promotion.
At accepted checkpoints: tests/accounting, lean live docs, staged inspection, commit/push before dependent work. Progress measures
deliverables; engineering/source audits alone are not major product progress. C09/C10 depend on resolving C08, not renaming it done.

### Compute, retained state and exact next action

Private cache `data/derived/experiments/c08_dated_participation_v1`; fresh source reconstruction
`data/derived/experiments/c08_source_reconstruction_v1`; aggregate receipts `analysis/experiments/20261130_c08_*`.
Logs `/private/tmp/c08_data.log` and `/private/tmp/c08_source_reconstruction.log`; both complete, no running session.
Ten heavy threads maximum, BLAS/Arrow 1; event-world ceiling 606,000 including attempts/replays, currently zero used.
Prospective source run `data/raw/espn/c08_prospective_v2/20261130T120614548778Z`; log
`/private/tmp/c08_prospective_collect.log`, complete. Private registration `data/derived/experiments/c08_prospective_registration_v2`.
One invocation/seven registrations used of 150/300 maximum; period ends 31 March 2027. No scheduled collector or background job.
No production rebuild/nightly.
Preserve completed evidence; no output overwrite.

```sh
git status --short --branch
.venv/bin/python analysis/c08_support.py
.venv/bin/python analysis/c08_prospective.py audit --folder data/raw/espn/c08_prospective_v2/20261130T120614548778Z
.venv/bin/python -m unittest discover -s tests -p 'test_c08_*.py'
.venv/bin/python scripts/check_docs.py
```

Next after 1 December 2026, 11:00 UK (06:00 ET):
`.venv/bin/python analysis/c08_cohort.py collect-truth --index data/derived/experiments/c08_prospective_index_v3/initial/index.json`.
This is the eight-hour eligibility gate for all seven games, not guaranteed final-source availability. Then capture the new current
ET day and freeze a new index under `data/derived/experiments/c08_prospective_index_v3/`, passing this initial index as `--previous`.
Preserve roles and unknowns; freeze simultaneous-game/fit-completion guards before scoring. Baseline smoke 118/118; C07 8/8;
C08 24/24; C01 ledger 5/5. No further current-turn labels exist.
