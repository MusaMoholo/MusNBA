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
Product-chunk acceptance additionally requires the frozen material benefit and delivery; negative experiments cannot close it. Establish an adequate independent confirmation/release route before
large fits; unavailable evidence leaves the commitment unfinished. Historical research-completion receipts keep their original meaning.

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

C01's [oracle diagnostics](analysis/experiments/20261125_c01_localisation_v1.json) show minute/opportunity headroom, not deployable
gains. C02/C03's capped/mismatched possession packages lose without establishing an architecture ceiling. C04's
[minute screen](analysis/experiments/20261125_c04_minute_screen_v1.json) recovers conditional minute skill but all models fail
calibration; decoder tails/substitutions/fouls limit translation. [Reproduction](analysis/experiments/20261125_c04_reproduction_v1.json)
matches fits/draws/worker replays. These historical conditional results earn no release or executable backlog.

C05's [minute comparison](analysis/c05_contract_v1.json), 200 known games/4,292 player-games, reduces regulation-minute CRPS
3.522→3.202 (9.1%; lower is better; 95% game change −0.383 to −0.257 minutes), with acceptable learned-mixture calibration.
The [20-game integration](analysis/experiments/20261126_c05_short_v1.json), 427 player-games, reduces points CRPS 2.942→2.853
(3.0%; 95% change −0.141 to −0.031 points), but 34 critical rows worsen 2.49% versus native/2.09% versus decoder, exceeding 2%.
Expansion stops; returned minute coverage changes after fouls/substitutions/OT. Independent accounting and
[fresh reproduction](analysis/experiments/20261126_c05_reproduction_v1.json) agree. Conditional skill earns no release.

C06's [actor screen](analysis/experiments/20261126_c06_events_v1.json), 43,697 actions/200 games: best log-loss change −0.00038 nats/action (lower is better; 95% game −0.00123 to +0.00046)
fails the −0.005 gain. Trees hit their 1,500-round cap (convergence unresolved), the converged linear law loses, and package/phase differences prevent architecture-ceiling or
C05-harm attribution. [Reproduction](analysis/experiments/20261126_c06_reproduction_v1.json) matches fits/probabilities/three legal world replays. Negative search; no release.

C07's [159-game comparison](analysis/experiments/20261126_c07_final_v1.json), 3,416 player-games, reduces points CRPS 3.207→3.129 with team selection (2.43%; 95% game −0.1035 to −0.0518 points);
both halves and familywise intervals improve; high-usage points improve 3.51% (234 rows/131 games, upper harm +0.36%). Fixed pooling improves 1.90%; learned benefit beyond pooling
lacks support. These conditional results do not reverse C05's stop.

**No C07 candidate qualifies; production unchanged.** Team-points CRPS worsens 0.0464 points (95% +0.0033 to +0.0891); familywise upper bounds exceed team/total limits and 80% total-coverage
deterioration is unresolved; whole-game selection fails safety and fixed pooling fails margin-coverage precision (failed safety demonstrations, not proof every harm is exceeded).
[Accounting](analysis/experiments/20261126_c07_final_audit_v1.json) and [reproduction](analysis/experiments/20261126_c07_reproduction_v1.json) verify exact laws, fits and four worker replays.
Total new event worlds: 604,000/806,000. Known participants/explored games establish neither fresh confirmation nor availability skill.

C08 remains unfinished at 15%: [support accounting](analysis/experiments/20261130_c08_source_blocker_v1.json) finds 1,781/5,929 unknown
roster labels (30.0%, maximum 5%) and 19 omitted positives on 159 games. No evaluation team-game has complete inferred-roster labels;
only 182 historical team-games/2,560 rows support complete patterns versus 106,454 individual training labels. Reconstruction matches
148,269 rows/missingness; no candidate fit, accuracy gain or release. Membership versus absence remains unresolved.
The authorised [prospective capture](analysis/experiments/20261130_c08_prospective_capture_v2.json) retains 33 responses/30 rosters,
seven games/249 player entries, 11.9–14.9 hours before tip. These are source observations with zero labels/certified forecasts.
C08's contracts/decisions remain unchanged during later research.

C09 research is complete; **major product commitment unmet; none qualifies; production unchanged**. The [matched screen](analysis/experiments/20261130_c09_events_v1.json)
scores 35,168 shots/200 exposed games (three converged families, 668,376 training shots): best nonlinear log loss 0.729534 versus native 0.729030 nats/shot (lower better),
change +0.000503 (95% game −0.000696 to +0.001720; needed −0.005); native's broader profiles limit architecture attribution. Independent scoring and
[reproduction](analysis/experiments/20261130_c09_reproduction_v1.json) agree (12,000 new worlds). [Closure](analysis/experiments/20261130_c09_completion_v1.json): reusable shooting capability, negative search.
C10 research is complete; **major product commitment unmet; no qualifier or release**. [Matched scoring](analysis/experiments/20261130_c10_events_v1.json)
and [independent accounting](analysis/experiments/20261130_c10_score_audit_v1.json) agree on 47,284 choices/200 exposed games; three converged models use 893,079 training choices.
Best separate-head log loss 3.190947 versus native 3.194719 nats/choice (lower better): change −0.003772, 95% game −0.005422 to −0.002118; the frozen gate was −0.005, so no expansion,
though a true gain stays possible. Shared nonlinear loses to separate by +0.001817; coupled additive loses clearly; capacities differ and native keeps its broader package.
[Reproduction](analysis/experiments/20261130_c10_reproduction_v1.json) matches fits, 189,136 probability vectors and four worker replays (10,000 new worlds).
[Closure](analysis/experiments/20261130_c10_completion_v1.json): small observed-choice skill, no complete-game gain.
C11 is unfinished; **no qualifier; production unchanged**. The [exposure ledger](analysis/experiments/20261201_c11_exposure_v1.json) shows every January–April 2026
regular-season game and every 2026-27 game through 22 November already opened; confirmation needs games from 23 November on. The frozen
[ceiling test](analysis/experiments/20261201_c11_oracle_v1.json) replays recorded fives through the fixed engine on 56 exposed games (76,000 worlds): player-points
CRPS −22.1% (95% game −26.3% to −18.1%) but team-points CRPS +1.2% (−1.7% to +4.8%). Recorded minutes alone, 20 games: −19.5% player, +0.1% team; timing beyond
minutes −0.1%/−0.3%, intervals include zero. [Independent accounting](analysis/experiments/20261201_c11_oracle_audit_v1.json) agrees.
[Floor diagnostics](analysis/experiments/20261201_c11_team_floor_v1.json): given every attempt count, 88% of engine team-score variance is make/miss noise
(best case −6% CRPS); engine pace RMSE 4.75 versus 4.81 for a trailing baseline; pooling the team-strength baseline worsens team CRPS 1.3%.
Recorded schedules are incoherent with simulated flow, so state-responsive joint effects stay unresolved.
E2 (owner's player-first bar; contracts [v2](analysis/c11_contract_v2.json)/[v3](analysis/c11_contract_v3.json)/[v4](analysis/c11_contract_v4.json)): [development](analysis/experiments/20261201_c11_e2_development_v1.json),
56 exposed games, learned minutes versus native: player-points CRPS −2.2% (familywise game −0.137 to −0.005 points), minutes −8.0%, critical stars −0.9% (85 rows),
team points +0.8% (−0.9% to +2.4%); [independent accounting](analysis/experiments/20261201_c11_e2_development_audit_v1.json) agrees. The law ships as the engine's default-off `minute_law` option
(one pass re-lays each world's own tables; a second native pass would double the nightly's 1,667 world-generation seconds). [Train/serve parity](analysis/experiments/20261201_c11_e2_parity_audit_v1.json)
is exact and option-off [reproduction](analysis/experiments/20261201_c11_e2b_reproduction_v1.json) bit-identical; [E2b](analysis/experiments/20261201_c11_e2b_development_v1.json) on that path: player points −2.3%, minutes −8.1%, team +0.3%; every frozen check passed. Confirmation is unopened;
its claim is actual-participant (conditional), and production rosters list non-participants the law never saw (see HANDOFF).
