# Handoff — C09 at 85%; C08 awaiting prospective evidence

Updated 30 November 2026. Owner requested a new chunk away from lineup work while C08 awaits later games. This is the only
executable modelling charter. Owner authorised completing C09 then evidence-led C10 in this session. [MODEL](MODEL.md) owns numerical
evidence/limits, [PLAN](PLAN.md) strategy, [README](README.md) commands and [AGENTS](AGENTS.md) workflow.
Production remains engine-v1.3-r3/report-bands-v1/team-pathway-v1. No release, app publication or import; owner 8766 stays running.

## C09 — learn shot conversion, improve coherent scoring

**85% accepted.** Question: can better dated miss/make/and-one probabilities improve player scoring and joint team forecasts with
participation, minute allocation and rotation policy held fixed? This can run now on retained historical data; C08 is not a dependency.

### Measured problem and intended product benefit

The [C01 localisation](analysis/experiments/20261125_c01_localisation_v1.json) finds excess above-the-break three-point conversion
in a separate generated replay; MODEL owns counts/uncertainty. Shot-mixture differences prevent attributing this directly to the
conversion head. Opponent associations establish neither personal defence nor causation.

Test: replay conversion error → dated shooter/opponent signal → better held-out shot probabilities → better player/team distributions.
Establish learnability on the three-outcome supervised task before expensive expansion. Distinguish probability error from generated
shot-mixture error. A corrected average or delivered model alone is not major product progress.

### Committed capability and three competing MVPs

Deliver an uncapped chronological shot-result dataset, three trained probability laws, legal adapters replacing only `shot_result`,
returned player/team distribution scoring, and independent fresh fit/probability/world reproduction. This is a reusable shooting
prediction path, not a diagnostic-only workbench. No new lineup, availability, minute, actor, shot-choice, location, clock or FT model;
no UI, tracking, provider expansion, aggregate score/shot budgets, offsets/clamps or arbitrary variance inflation.

All families receive the same supported shots/history and runtime-available information: broad zone/distance/lateral position,
sampled elapsed time, pre-result game context, and dated shooter/league/opponent-team zone outcome histories with exposure/support.
Existing causal shooter-profile inputs may be reused. No new defender/lineup representation; current shooter/location are already
sampled at this stage. Unknown source information remains missing. Freeze exact columns/transforms, state updates and capacities
before fitting; normalisation and empirical priors precede their origin.

- **A — hierarchical count law:** age-weighted miss/make/and-one counts, shrunk through league/zone, shooter/zone and opponent/zone
  pools, with coherent positive probabilities. Two training-only shrinkage configurations maximum.
- **B — additive probability model:** regularised multinomial logistic regression on the common causal package, including fixed
  zone/context interactions. Two training-only regularisation configurations; retain convergence/gradient evidence.
- **C — nonlinear shot model:** full-history LightGBM multiclass probabilities on the same package, two capacity configurations,
  chronological early stopping and complete learning curves. No training subsampling or reduced-history speed advantage.

Strong controls: unchanged native head and a shrunk league-zone three-outcome baseline. The simple baseline is scored on the
supervised task and delivered through two wiring games; full-panel comparisons use the native head. Native feature/package
provenance differences remain explicit; within-slate comparisons share information. No native in-sample prediction may enter a
training feature: offsets, if ever proposed later, require dated cross-fitting and a new prospective recipe.

### Truth, split and exposure boundary

Reuse retained ESPN/sportsdataverse/NBA Stats 2023–2026 histories from 1 December 2022; train through 30 September 2025,
select on October–November, final refit through 31 December. Reuse C01 source/observed-context accounting, C03/C06 chronological
readers and training/runtime phase checks, C01/C06 legal adapters, C07 returned-law/independent scoring where applicable.
No new provider, current-season loader, C08 outcomes or protected 2026–27 results. No dependency on December observations.

Use the exact 200 exposed B1 game IDs, ordered by ET date/game ID: first two wiring, conditional first 20 short screen, all 200
conditional final. These remain actual-participant historical development games, never fresh confirmation or operational availability
validation. Exact IDs/source hashes/support rules and training dates must be machine-frozen at checkpoint 1.

Source determines shot support before probabilities: reconcile actor/zone/location, miss/make/and-one, heaves, scoring/FT identities
and duplicates; retain unknown/unsupported counts and all full-game truth. Do not trim games to favourable targets. Historical state
updates use only strictly prior games, never same-day/future outcomes; candidate fit weights stay fixed during development.
All arms share original native participant/rotation inputs and fixed remaining heads. Changed events may legally alter rebounds,
fouls, substitutions and overtime; validate the final returned law after those effects, not just the replaced head.

### Frozen decision structure and four checkpoints

Checkpoint 1 freezes executable rules before C09 fits/candidate comparisons, using the following committed useful-gain/harm policy;
no score-driven recipe repair, replacement family or threshold relaxation. Count six planned contrasts: three families versus native
and three versus league-zone, including every attempted configuration through training-only selection. Retain full-slate multiplicity
through shortlisting. Use 10,000 paired whole-game/fixed-calendar-week resamples, both simulation halves and equal-game sensitivity.

Component expansion requires at least 0.005 nats/shot lower three-class log loss versus native and league-zone, familywise game/week
upper bounds below zero, Brier harm at most 0.002 and credible training convergence. Lower probability scores are better. Deliver all
three mechanically valid two-game adapters regardless of component loss. At most two component qualifiers enter 20 games.

The 20-game screen requires 0.5% lower player AND team points CRPS, both simulation halves improving and all practical harms passing.
Final 200-game evidence requires 1% gain on both, familywise game/week upper changes below zero and confidence harm bounds within
limits. CRPS is distribution error in points; lower is better. The frozen [contract](analysis/c09_contract_v1.json) owns exact
harm, coverage and critical-player support thresholds. Insufficient support/precision stays unresolved. Report 50/80/95% coverage,
bias and zone calibration without tuning. No automatic promotion: release needs separate frozen evidence and full online nightly.

|Checkpoint|Weight|Acceptance|
|---|---:|---|
|1. Source, signal and freeze|15%|Reuse inventory, source/shot-mixture audit, exact recipes/support/splits/gates/budget; meaningful future-result/probability/mapping faults; commit/push before fits.|
|2. Working shooting laws|35%|All three full-history fits, training-only selection/convergence, matched shot scores and all first-two legal adapters; frozen shortlist.|
|3. End-to-end decision|35%|Qualified paired 20-game/conditional 200-game player/team/critical comparison, otherwise independent bounded-stop accounting.|
|4. Reproduce and deliver|15%|Fresh selection/fits/probabilities and worker replays, independent decision/accounting, separate skill/capability/release conclusions; evidence-led next 0% charter.|

At each accepted checkpoint: relevant tests/accounting, lean affected docs, staged inspection, commit/push before dependent work.
Progress 15/50/85/100% measures accepted deliverables, not forecast gains. Missing promised models/adapters/reproduction leaves C09
unfinished. A loss rules out these supported recipes only; if supervised improvement fails to transfer, distinguish generated shot
mixture, accumulated game dynamics and uncertainty before proposing the next chunk. A completed negative search is not major progress.

### Compute, first actions and C08 carryover

Private namespace `data/derived/experiments/c09_shot_conversion_v1`; aggregate receipts `analysis/experiments/20261130_c09_*`.
Ten heavy threads total; BLAS/Arrow 1; fits then workers 10×1, no nested pools. One source build, at most two configurations/family
plus one independent selection/refit repeat. Hard limits: eight hours total fitting wall time and 666,000 new event worlds including
controls, all attempts and four independent worker replays. A fit reaching its cap is budget-bound, not evidence of convergence or
an architecture ceiling. No time estimates without measured logs. Exclusive artifacts; preserve faults before technical resumption.

```sh
git status --short --branch
git --no-pager log --oneline -5
.venv/bin/python scripts/smoke.py
.venv/bin/python scripts/check_docs.py
```

Recipes/splits/hashes: `analysis/c09_contract_v1.json`. Checkpoints 1–3 accepted: audited source, all six training attempts,
three converged refits, matched component scores and A/B/C/league adapters on both wiring games. Component shortlist is empty;
no larger panel is permitted. Baseline smoke 118/118; five boundary tests pass. MODEL owns the negative score result.
Independent returned-world audit matches 3,924 full/half scores and rejects a scoring-identity fault. Next:
`analysis/c09_reproduce.py --output data/derived/experiments/c09_reproduction_v1` with README's thread caps.
Logs: `/tmp/c09_{source,source_audit,fit,events,score_audit,wiring}.log`; private completed state is under the namespace above.

C08 remains unfinished at 15%, with seven registered training games and no labels/certified forecasts; its immutable v1–v3 contracts
and readiness receipt remain evidence. Initial index: `data/derived/experiments/c08_prospective_index_v3/initial/index.json`.
Its first seven outcomes can be checked from 1 December, 11:00 UK/06:00 ET using README's guarded reader. That is an initial source
check, not completion of its 300-game study. No collection/background job is scheduled. C09 does not consume or alter that cohort;
return to C08 explicitly after the source check, preserving its missing deliverables and original decisions. C10 stays conditional.
