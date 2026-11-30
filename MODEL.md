# Prediction and evidence contract

Strategy: [PLAN](PLAN.md). Current charter: [HANDOFF](HANDOFF_NEXT.md). Working rules: [AGENTS](AGENTS.md).
This describes the inherited system and the standards for replacing it. Its architecture, features, labels, metrics, test suite
and release policy are all reviewable. Past qualification is provenance, not proof of optimal design or current predictive skill.

## What the product must earn

The primary task is a pre-game probability distribution over coherent play-by-play worlds: participation/minutes, events,
player boxes, periods, scores and winners must describe the same games. Accurate outcomes and calibrated uncertainty both matter.
The owner requires possession-level generation: team shots/points emerge from events, with no separately predicted full-game
targets, remaining-quota features or aggregate steering. Historical player/team context may inform event probabilities. Coaching
rotation/minutes priors are explicit assumptions under legal time budgets; they are not a precedent for shot/score budgets.
Observed-context next-event prediction is a separate, useful diagnostic; good next-event scores do not establish good complete-game
forecasts. Live in-game prediction is not currently certified. Season forecasts are downstream consumers of game uncertainty.

Compare player and team accuracy together. A team-only model cannot establish player or event accuracy; a player model with
reasonable individual averages can still have bad joint totals, margins or tails. More simulated worlds reduce Monte Carlo noise,
not model error or historical sampling uncertainty. Nobody can guarantee that each plausible research idea improves accuracy.

## Inherited implementation — replaceable incumbent

`engine-v1.3-r3`, configuration `models/v1.3.json`, uses sixteen LightGBM event/actor/conversion decisions, prior role/minute
allocation, independently fitted world rotations, legal foul-outs/exhaustion and contextual late timing. State-responsive substitutions
were not promoted. It has no explicit 24/14-second shot-clock state or team-strength rating in possession nodes. Neither omission
alone proves an accuracy defect; quantify consequences.

This does not mean opponent-blind scoring. Fitted nodes already use opposing lineup defence, likely-defender/zone shooting-allowed
features and, in selected nodes, opposing team style. Broad shot locations cover rim, paint, midrange, corner three and above-break
three; defender shooting-allowed history combines the two three-point areas. These inputs can affect opportunities and conversion;
feature presence alone does not prove useful or sufficiently strong effects.

`report-bands-v1` availability probabilities and independence assumptions are uncalibrated. Up to one important uncertain player
per team creates two/four explicit branches. Expected retains exact mass; world count is not probability mass.
Runtime uses 10k worlds/branch in deterministic 1k chunks.

Team-pathway-v1 consumes near-term worlds once, then evolves per-world offence/defence: K8, initial uncertainty .4, gain1, memory cap20.
No learned future absence/rest/travel hazard. Competition scheduling, postseason/OT calibration and dependence remain limitations.
Keep it operational while game accuracy is the main development priority.

## Truth and information boundaries

ESPN/sportsdataverse/NBA Stats supply boxes, plays, coordinates, reconstructed fives and aggregate matchups. Reconcile identifiers,
points/seconds/periods, ordering and competition membership; Cup finals are not regular games. Distinguish scoring from possession
definitions. Missing observations stay missing.
All statistical features, fits, normalisation, residual calibration and priors precede the evaluated origin. Contemporaneous injury
reports require original retrieval/publication evidence as known before tip; source event date alone does not prove availability.

Keep four populations explicit:

|Population|Permitted claim|
|---|---|
|Original immutable forecast captured before tip|Operational forecasting performance for its recorded information set|
|Causal historical reconstruction with fully evidenced inputs/fits|Labelled hindcast performance; never an original forecast|
|Actual-participant/real-context replay|Conditional model diagnosis; not availability/DNP or pre-game operational validation|
|Realised-input oracle/intervention|Information/error headroom under its stated assumptions; not deployable skill or general causal proof|

Explicit DNP evidence establishes zero participation/counts even if the provider leaves that box blank; retain the raw missingness.
An unknown participation record cannot receive that interpretation. Rounded box minutes and reconstructed on-court seconds are
different observations. Event actors outside the reconstructed offensive five fail strict context validation; retain the mismatch
and declare supported rows rather than inventing a lineup or discarding otherwise reconciled game truth.

Historical reconstruction is a source/feasibility decision, not permanently forbidden or automatically valid. Audit what can really
be reconstructed. Prospective immutable capture is required where historical information timing cannot be recovered.

Broad-zone defender responsibility is already inferred from role/size/history. Ranks do not mean physical proximity. ESPN shot
coordinates/on-court fives and NBA aggregate matchups do not reveal every defender's location or verified primary/help roles.
Observed player defence maps are on-court exposure. No outcome-based assignment, invented tracking or false spatial precision.

## Four separate quality layers

1. **Truth/causality:** independent source reconciliation, identifiers, exclusions, timestamp/fit provenance and leakage injection.
2. **Mechanical correctness:** legal state transitions, clocks, five available teammates, fouls/OT, exact weights and conservation.
3. **Predictive skill:** future/out-of-sample player, event and joint team performance against strong baselines, with uncertainty.
4. **Operational reliability:** repeatable generation, immutable pre-tip capture, bounded runtime, import/offline/upgrade behaviour.

Passing one layer never establishes the others. The inherited 118-check smoke suite is an operational regression signal,
not an accuracy certificate. Existing tests/gates must be inventoried by failure mode and evidence independence before reuse.

Use hand-reconciled source fixtures and independent reference scorers; avoid checking a helper against itself.
Use property/metamorphic tests for conservation, player/team relabelling, legal bounds, worker/resume independence and future-input
injection. Known-good and deliberately bad forecasts must exercise scoring/ranking/acceptance behaviour, including zero-probability
log loss, missing support and values outside histogram support. Synthetic tests validate arithmetic/logic, not NBA predictive skill.
Keep deterministic, synthetic unit tests separate from real-source integration, statistical experiments and browser/release tests.
Real-source fixture data stays private/ignored with immutable hash manifests. Source rows do not belong in committed unit fixtures.
Retire duplicate, brittle or incumbent-behaviour-locking tests only after identifying their real protection and replacing it where needed.
Browser tests should use bounded calls, explicit document/data readiness and isolated fixtures rather than fragile navigation/count chains.

## Evaluation contracts

C01's [versioned contract](analysis/c01_contract_v1.json) defines its closed research comparison, not production promotion policy.
New experiments freeze their own recipes, benefit/harm/support criteria and stopping before outcomes. Common scores require the
same keys/truth and native units, keeping both sides/all players within each game and reporting calendar-block sensitivity.
Independent arithmetic and synthetic faults establish scoring logic, not NBA predictive skill.

Start with a common schema and exact population/period/availability semantics for incumbent and baselines. Score player MIN/PTS/REB/
AST/3PM distributions by prior role/support and team points/total/margin/wins together. Report CRPS or an appropriate proper probability
score, MAE/bias, interval/reliability behaviour and joint/tail diagnostics. Event classification uses probability scores; durations
also need conditional timing error/support. Do not turn every diagnostic into a mandatory significance test or optimise signed bias alone.

Check training/runtime feature parity on the same recorded history before blaming model capacity. Connect observed-context prediction to free-running rollouts. Diagnose participation/minutes, opportunities, allocation, conversion
and joint dependence; use exact scoring identities rather than multiplying marginal expectations and ignoring covariance.
Realised-input diagnostics must declare what was fixed, what changed and interactions. Do not sum their gains as independent causal effects.

Development is exploratory within logged exposure; confirmation uses an unchanged recipe on an independent chronological block.
Track prior inspection: reorganising does not make old folds fresh. Protected 2026–27 exposures remain consumed as recorded.
Honour each charter's outcome boundary; later splits change prospectively, preserving selection/monitoring/audit separation.
Never rescore an explored candidate under revised criteria and call it independent evidence.

Before any new promotion, freeze the candidate class, useful primary gain, practical critical-player/team harm limits, support,
calibration/joint requirements, multiplicity, precision/stopping rules and runtime/integration checks. Set numerical margins from
product stakes and outcome-blind precision/reference tests before candidate outcomes. Independent games/appropriate time blocks,
not players or Monte Carlo worlds, provide historical uncertainty. More worlds cannot resolve too few real games.
Unresolved evidence is not demonstrated harm or proof of safety. Known material harm blocks promotion; inadequate precision needs
more evidence or a research-only result. New policies are versioned; old decisions/thresholds are never rewritten retrospectively.
The three files under `docs/protocols/` are frozen historical reproduction inputs used by old tools, not the new operating policy.

For multiple MVPs, freeze the initial family/configuration slate, equal training-only selection allowances, shortlist rule, maximum
finalists and total compute/stopping budget before outcomes. Log every attempted recipe, including failures. Include all development
comparisons in multiplicity/selection-aware uncertainty; selecting a finalist does not reset exposure. Short complete-game tests can
inform the shortlist, but their games remain selection data. A best development score is not independently confirmed improvement.

The measurement basis is [proper probability scoring](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf)
and [chronological forecast evaluation](https://otexts.com/fpp3/toolbox.html#time-series-cross-validation). The specific architecture,
thresholds and bottleneck choices remain empirical product decisions.

## Invariants and credible alternatives

Within a world: player points equal team points, periods sum to the game, PTS = 2×FGM + 3PM + FTM, rebounds reconcile, and legal
minutes total 240/team in regulation plus 25/OT. Exact weights, unavailable-player constraints and source/world identities survive
branching, conditioning, aggregation and season coupling. A correction must preserve truths, not clamp/fabricate observations.
The same inputs/seeds reproduce independently of worker assignment. Serving only reads stored results.

Team/context priors, hierarchical shared game factors, different learners or a replacement generator are legitimate challengers.
Learn/calibrate them on prior data and connect them coherently to player events; no market fitting, arbitrary final-score correction
or unsupported spread multiplier. Stronger complexity earns its place through end-to-end evidence and manageable runtime.

Separately fitted conditional probabilities already define a joint law when multiplied along the event/actor/action chain.
A shared-learning claim requires common learned parameters or another explicit statistical coupling. Its legal next-choice law and
derived conditional probabilities must agree, including actorless outcomes. Compare architectures on identical supported information,
history and feature phase with declared capacity/selection budgets; keep legacy-package comparisons distinct. Joint learning has no
presumed accuracy advantage. A current-event label may condition a later head only after that event is sampled, never a joint input/mask.

## Evidence worth knowing, not repeating by default

The historical defence comparison (`20261120T120827Z_compare_defence_F4.json`) measured an opponent-rating association ratio
of about 41%. It is not current r3 accuracy or a causal share of defence; forcing it to 100% is not a modelling goal.

C01's [benchmark](analysis/experiments/20261125_c01_benchmark_v1.json) and [oracle diagnostics](analysis/experiments/20261125_c01_localisation_v1.json)
show minute/opportunity headroom, not deployable gains; its ledger has no real certified entries. C02's
[completion](analysis/experiments/20261125_c02_completion_v1.json) and C03's [completion](analysis/experiments/20261125_c03_completion_v1.json)
record losing possession learners with capped/mismatched packages; neither establishes an architecture ceiling. C04's
[minute screen](analysis/experiments/20261125_c04_minute_screen_v1.json) recovers predictable minute skill but fails calibration across
all three models. [Reproduction](analysis/experiments/20261125_c04_reproduction_v1.json) matches all fits, minute draws and worker replays.
Old decoder tail errors and later substitutions/fouls limit translation. These are historical conditional development results;
production is unchanged and historical receipts are not a backlog.

C05's [comparison](analysis/c05_contract_v1.json) evaluates 200 known games and 4,292 player-games. Learned-mixture regulation-minute
CRPS falls from 3.522 to 3.202 (9.1%; lower is better), with 95% game interval for change −0.383 to −0.257 minutes. Coverage at
50/80/95% is 46.7/76.5/92.5%; critical-player 80% coverage is 80.3%, within frozen limits. Other laws fail calibration.
The [20-game integration](analysis/experiments/20261126_c05_short_v1.json), 427 player-games, improves player-points CRPS from 2.942
to 2.853 (3.0%; change −0.089 points, 95% game interval −0.141 to −0.031). However, 34 critical player-games worsen 2.49% versus
native and 2.09% versus decoder control, exceeding 2%. Expansion stops despite limited precision. Returned minute coverage differs
from standalone calibration after substitutions/fouls/OT. [Independent accounting](analysis/experiments/20261126_c05_short_independent_v1.json)
agrees; [fresh reproduction](analysis/experiments/20261126_c05_reproduction_v1.json) matches fits, minute draws and four world replays.
C05 establishes conditional development skill with a qualification block; production unchanged.

C06's [actor screen](analysis/experiments/20261126_c06_events_v1.json) covers 43,697 actions in 200 known games. Actor negative log
probability (nats/action; lower is better) is 1.54055 native, 1.54017 pointwise trees, 1.56350 conditional logit, 1.54062 grouped trees.
Best change −0.00038 (95% game interval −0.00123 to +0.00046) fails the −0.005 useful-gain threshold and familywise support. All stop.
Final fits use 827,097 common historical actions; both trees hit 1,500 selection rounds, leaving nonlinear convergence unresolved.
The converged linear law loses. Incumbent/common features and actor-time phase differ; no architecture ceiling or explanation of
C05's critical-player harm is established. [Source parity](analysis/experiments/20261126_c06_parity_v1.json) and
[independent scoring](analysis/experiments/20261126_c06_decision_v1.json) agree. All three adapters generate legal wiring worlds.
[Fresh reproduction](analysis/experiments/20261126_c06_reproduction_v1.json) matches fits, 655,455 probabilities and three world replays.
Training-only selection recipes remain retained inputs. C06 is a completed negative search without qualified gain or release.

C07's [frozen comparison](analysis/c07_contract_v1.json) fits three coherent expert selectors on 41 earlier games. All converge;
player selection fails the fixed 20-game screen. The [159-game comparison](analysis/experiments/20261126_c07_final_v1.json),
3,416 player-games, reduces player-points CRPS from 3.207 native to 3.129 team selection (2.43%), 3.131 whole-game (2.37%) and 3.146
fixed 50/50 pool (1.90%). Lower is better. Team-selector change −0.0779 points has 95% game interval −0.1035 to −0.0518; seven-comparison
familywise game/week intervals also exclude zero. Both simulation halves improve. High-usage points improve 3.51% on 234 player-games
across 131 games; the upper harm bound is +0.36%, below 2%. This broader panel does not reverse C05's stopped decision.

**No C07 candidate qualifies; production unchanged.** Team selection worsens team-points CRPS by 0.0464 points (95% game interval
+0.0033 to +0.0891). Its familywise upper bound 0.1036 exceeds the 0.1 harm margin; game-total upper 0.2142 exceeds 0.15. Its 80% total
coverage is 76.1% versus 76.7% native; the deterioration upper bound 3.77 percentage points exceeds 3. Whole-game selection also fails
team/total/calibration safety. The fixed pool clears score safeguards but not margin-coverage precision: upper deterioration 5.16 points.
These are failed safety demonstrations, not proof that every permitted harm is exceeded. Learned gains over the pool lack required
familywise support. Known historical participants and explored games cannot establish fresh confirmation or pre-tip availability.

[Independent accounting](analysis/experiments/20261126_c07_final_audit_v1.json) checks 656,000 returned world records, 219,402 scalar/half
scores, exact mass/conservation and source mappings. Every returned law has 1,000 worlds. All 51 retained source files rehash exactly.
[Fresh reproduction](analysis/experiments/20261126_c07_reproduction_v1.json) matches all three fits, 438 player-gate probabilities, all
returned distributions and four single-worker world replays. Total new event worlds: 604,000 against the 806,000 ceiling. C07 delivers
coherent expert selection and weighted validation, with conditional player skill but no qualified product-wide gain or release.

Older B1 role/shot/rotation diagnostics and B2 season comparisons remain immutable evidence under `analysis/experiments/`.
They impose no executable work. The inherited app/runtime remains operational; selected replays illustrate mechanics, not probabilities.

C08 is unfinished at its source checkpoint: [independent support accounting](analysis/experiments/20261130_c08_source_blocker_v1.json)
retains 1,781 unknown labels among 5,929 inferred-roster player-games (30.0%, frozen maximum 5%) and 19 omitted positive players
on 159 exposed games. None of 318 evaluation team-games has a fully labelled inferred roster. Only 182 historical team-games
(2,560 player rows) support complete joint patterns, versus 106,454 individually labelled training rows. All 27 retained collection
manifests postdate development. Fresh reconstruction matches 148,269 cohort rows and missingness exactly. No candidate was fitted,
no new event worlds generated, no accuracy gain established and no release earned. Unknown membership versus absence remains unresolved.
