# IX-Vincent

**Challenge the approach. Preserve the objective.**

IX-Vincent is an experimental, independent cognitive research project by Bryce Lovell. Its research question is whether an independent system can form and test alternatives that were missing from a supplied planning model, not merely select existing routes. The current local 1.0.0 checkpoint completes ten bounded development sessions spanning alternative formation, controlled-English dialogue, numerical and spatial abstraction, world learning, transfer, capability composition, and a final independent comparative evaluation. It includes structural transfer, goal-preserving assumption review, finite-domain instrument acquisition, and counterfactual resource analysis. The project is source-available for noncommercial evaluation; commercial rights are reserved.

## Run locally

Python 3.11 or newer. No runtime packages, GPU, cloud service, model weights or API key required. Extract the archive, open PowerShell in the `IX-Vincent` folder, and run:

```powershell
python -m vincent serve
```

Open **http://127.0.0.1:8765** in your browser. Use the Mountain shortcut, Repurpose a resource, or Discover a new alternative examples, ask `why`, `solve`, or `what is missing`, and inspect or modify the problem JSON in the right-hand panel. Click **Review & solve model** to submit it. To record a user's declaration that a previously unconfirmed action is available, use `confirm: exact action name`; to exclude it, use `exclude: exact action name`. A confirmation is a user assertion, not independent verification.

To stop the server press Ctrl+C. A different port or database can be selected with `--port` and `--db`. Conversations and the current model are stored locally in `~/.ix-vincent/sessions.sqlite3`. The most recent 80 messages per conversation are retained. New conversation creates a separate session; it does not erase old sessions. Stop the server and remove the database to erase stored conversations. The database is not encrypted by Vincent. Do not expose the local server to the internet; no multi-user authentication is implemented.

Command-line example:

```powershell
python -m vincent solve examples/mountain.json
python -m vincent solve examples/workshop.json
```

## What Vincent actually does

- Accepts explicit finite world models: initial facts, original goal facts, candidate actions, prerequisites, effects and costs.
- Computes a conventional-only plan and an alternative-aware plan using different search directions. The latter searches backward from the desired state and independently replays candidate results forward.
- Separates available actions from unconfirmed hypotheses. Excluded actions are never eligible for either search. Original goals and action prerequisites are not removed to manufacture success.
- Composes supplied actions into sequences that need not have been given as solutions. This is search and composition, **not invention of novel action primitives**.
- Provides a local chat UI with a small, explicit dialogue protocol and persistent session state. Unsupported natural-language requests receive an honest description of the interface instead of a fabricated answer.

The mountain example intentionally treats the shortcut as unconfirmed. The conventional trip costs 240 hypothetical minutes, and the alternative costs 40 hypothetical minutes if available. No actual location, road, permission, travel time or safety is verified. The workshop example combines shaping and installing a spare handle (17 hypothetical minutes) rather than buying one (90 minutes).

## Discover alternatives from observations

Click **Discover a new alternative** (or enter `resource lab`). The initial action model contains only a purchase option. Vincent uses hypothetical material attributes and past labeled observations to generate a new pairing, proposes a 17-minute conditional alternative to a 90-minute purchase, and identifies a missing discriminating observation.

Try `what should I test?` and, for the synthetic lab only, `observe: reuse strip drawer no`. Vincent narrows its explanation set and rejects the unsuitable pairing. In a separate fresh lab, enter `observe: reuse board drawer no` to see the inconsistent evidence cause the generated alternative to be withdrawn. These are user declarations in a hypothetical world, not physical experiments. A generated action cannot be promoted through chat; it remains unconfirmed. The original goal and exclusions are preserved.

```powershell
python -m vincent discover examples/resource_lab.json
python -m research.discovery_benchmark
```

The discovery engine grounds new object pairings from supplied typed roles, Boolean features and action-effect templates. It maintains all consistent conjunctions of at most three signed literals and recommends inquiries by worst-case elimination of competing rules. It does not learn new primitive effects, cost functions, arbitrary representations or unrestricted natural language. Its agreement is not independent validation of real-world facts, permission or safety. See [discovery model](DISCOVERY.md) and [experimental report](research/DISCOVERY_REPORT.md).

## Cognitive foundations (development session 1)

Click **Reasoning & memory** for supported chat commands. These operate independently of the optional language model and do not replace the active planning model. Example conversation:

```text
calculate (2/3)+(1/4)
evidence: source1 | crate is inside room.
evidence: source2 | room is inside building.
is crate inside building?
evidence: source3 | room is not inside building.
is crate inside building?
retract: source3
is crate inside building?
logic: {"premises":["not A or B","A"],"conclusion":"B"}
remember: preference | prioritize low cost
recall: preference
document: workshop | A bicycle uses wheels.
Research bicycle: wheels
```

The result of a logic query is structured JSON, including a counterexample when one exists. The evidence commands reason about supplied containment assertions, not the truth of those assertions. Contradictions can cause abstention. Text retrieval searches imported text by token intersection; it does not access the internet or arbitrary files. Explicit notes, sources and documents persist in the same SQLite database, isolated by conversation. `forget: preference` removes an active note, not earlier messages. The database remains unencrypted. No automatic language understanding or automatic learning from chat is claimed.

See [cognitive foundations](FOUNDATIONS.md) and [Session 1 report](research/FOUNDATION_REPORT.md). The replay corpus contains only shared benchmark requests and expected outputs, not Zero source code or weights.

## Inventive intelligence (development session 2)

Click **Transfer a prior solution** (`analogy lab`) to infer a candidate action from before/after snapshots in a source scene, mapping relationships rather than matching entity names. The new action is absent from the base target model and remains conditional. Click **Question optional requirements** (`assumption lab`) to compare goal-preserving tradeoffs. Only explicitly optional endpoint facts may be relaxed; the required goal and action eligibility remain unchanged.

```powershell
python -m vincent transfer examples/analogy_lab.json
python -m vincent assumptions examples/assumption_lab.json
python -m research.invention_benchmark --out invention-replay.json
```

The 240 transfer cases, 150 randomized mapping cases and 80 assumption reviews agree with their respective reference checks. Among 120 conditional proposals, 40 were intentionally incompatible under withheld synthetic information. None were promoted to available; all 40 were withdrawn upon a supplied exclusion. This demonstrates the limits of structural analogy. No actual resource compatibility or generalized cross-domain intelligence is established. See [model](INVENTION.md) and [experimental report](research/INVENTION_REPORT.md).

## Cognitive independence (development session 3)

Click **Reconstruct a model** (`independence lab`). Vincent detects whether primary binary channels cannot explain observations, synthesizes composed Boolean relationships across declared channels, and selects discriminating observations. Use `what should I test?` and record independently obtained synthetic labels via `sample: 0,1,0 = 1`. It can export an audited finite-domain expression and test it as a fallible prior in a separately modeled domain. It does not create arbitrary code, new sensors, or new primitive operators.

```powershell
python -m vincent independence examples/independence_lab.json
python -m research.independence_benchmark --out independence-replay.json
```

In 240 synthetic worlds, objective-focused inquiry resolved 338/1,440 held-out predictions, versus 218 for random and 168 for worst-case hypothesis elimination. The rest abstained. A separate 120-world validation returned 126/720 versus random 70/720 and maximum elimination 78/720 at equal budgets. 58/100 finite-domain instruments passed acquisition; 58 stable transfers were independently verified and 58 changed-law transfers rejected after target evidence. Out-of-class partial evidence produced 101 incorrect predictions in a separate 560-prediction control; audits withdrew contradicted inferences. See [model](INDEPENDENCE.md) and [report](research/INDEPENDENCE_REPORT.md) for complete qualifications, including the same-campaign development comparison and lack of general parity.

## Native conversation and comparison (development session 4)

Click **Build a problem in chat** or use these messages, one at a time:

```text
I want delivered
I have document
I can post it if I have document to get delivered in 60 minutes; available
I can email it if I have document to get delivered in 4 minutes; alternative; unconfirmed
show draft
use this model
how much would I save?
what can I verify?
```

Vincent now maintains a staged model separately from the active problem, tracks a limited reasoning context across turns, and supports contextual arithmetic, evidence revision, explicitly retained finite-domain instruments and counterfactual resource sets. The staged draft is visible in the model panel. It still cannot infer an arbitrary world model from prose. All declared resources and costs are assumptions; a conditional plan is not an executed or verified action. See [conversation protocol](CONVERSATION.md).

The 218 new dialogue and counterfactual scenarios matched their expected results, including eight explicit unsupported-prose negative controls. A separate live comparison against an independently supplied Zero v10.0.0 tree matched 268/268 common arithmetic, evidence and unweighted route tasks for both systems (108 earlier and 160 fresh). Both returned unsupported on 12 open-ended questions. This does not establish full cognitive parity, especially on acquired-instrument lifecycle, general learning, grid reasoning or natural language. See [Session 4 report](research/SESSION_4_REPORT.md), which includes reproduction commands and limitations.

## Final comparative evaluation (development session 10)

Session 10 evaluated the independent engines using matched structured tasks, actual Zero historical world and public spatial replays, and declared native search comparisons. A failed six-channel raw-input test motivated a new finite hidden-partition inference engine. It learns an aggregate Boolean law without being supplied the channel groups or local labels, and can withhold outputs when low-order joint input patterns have not been observed. It is a separate native mechanism, not a copy of Zero's active-port acquisition. The new learner delivered 336 correct, 176 withheld and zero wrong on 512 fresh stable factorized queries. A coherent held-out shift still caused errors; the coverage safeguard withheld 280 previously wrong pair/triple forecasts in additional controls, but admitted 44 wrong four-channel-shift forecasts. See [technical contract](FACTORIZATION.md) and [complete comparative report](research/SESSION_10_REPORT.md).

- CLI: `python -m vincent factorization examples/factorization_lab.json`.
- Chat: `factorization lab`, `factorization observe:`, `factorization audit:`, `factorization predict:`, `factorization eligible:`.
- Both engines scored 268/268 matched structured tasks and 144/144 preferred initial unfamiliar-world forecasts. On 400 public ARC-AGI-1 evaluation tasks, Vincent solved 5 exact tasks versus Zero's best tested arm at 11; four Vincent tasks were unique across those Zero arms. The public evaluation is not an official blind score.
- No overall parity or AGI claim. Zero remains separate and is not required to run Vincent.

## Cognitive capability formation (development session 9)

Vincent can now learn bounded vector compositions from examples, audit them separately, promote them as callable tokens, and synthesize further operations using previous learned tokens. A contradictory receipt revokes the recorded dependency closure while retaining unrelated capabilities. This changes the reachable computational language under a fixed two-token search, not the underlying designer-authored primitive semantics.

- CLI: `python -m vincent capability examples/capability_lab.json`.
- Chat: capability lab, new capability library, capability stage:, capability apply:, capability challenge:, list capabilities.
- See [technical contract](CAPABILITY.md) and [Session 9 research report](research/SESSION_9_REPORT.md).

Across two authored validation campaigns (80 chains), cumulative learning resolved 640/640 final-stage queries versus 192/640 with newer capabilities removed, no wrong outputs in either of those full-consensus arms. 56 chains formed actual generation-three capabilities. A separate recombination campaign formed two-parent operations in 24/32 chains. The four-primitive fresh baseline matched earlier equal-reach stages but not all later stages, and its more restricted reach prevents a general speed comparison at the final stage. Biased audit inputs still allow incorrect preferred forecasts (64/64 wrong on that deliberate negative control). No general intelligence or global parity claim.

## Knowledge transfer and adaptation (development session 8)

Vincent learns bounded executable source instruments from observations, automatically binds their roles to different target representations, composes an additional operation, and falls back to a fresh grammar when observations contradict the source prior. A second engine transfers learned partial latent-state machines through inferred symbol and response recoding.

- CLI: `python -m vincent knowledge-transfer examples/knowledge_transfer_lab.json`; `python -m vincent history-transfer examples/history_transfer_lab.json`.
- Chat: knowledge transfer lab, history transfer lab, transfer source:, transfer observe:, transfer predict:, transfer eligible:, history transfer source:, history transfer observe:, history transfer predict:.
- See [technical contract](KNOWLEDGE_TRANSFER.md) and [Session 8 research report](research/SESSION_8_REPORT.md).

On 144 authored validation worlds, structural transfer resolved 1,032/1,152 held-out queries at full consensus versus 522/1,152 fresh, with no wrong answers in either full arm. Latent transfer resolved 347/384 versus 194/384 fresh (eight wrong). Adaptive composition resolved 749/960 archived Zero v8 transfer queries versus 624/960 for its archived abstract arm; this uses the same selected target observations, but not a live identical-budget test, and the direct prior resolved fewer than Zero. A challenge inquiry detected all 12 misleading prefixes but reduced resolution in unrelated-law worlds. Conditional consensus alone failed on deliberately shifted inputs. General parity, arbitrary capability formation and AGI are not established.

## Unfamiliar-world learning and hidden history (development session 7)

Vincent now constructs bounded relational action laws from opaque before/after observations, chooses unlabeled inquiries from a caller-supplied pool, plans conditionally with inferred laws, and isolates suspected per-action law changes with same-token recovery. An optional corroborated evidence policy addresses isolated false receipts without pretending to verify their sources. A separate history engine reconstructs partial minimum-state deterministic transducers from observed reset traces without supplied hidden state IDs.

- CLI: python -m vincent world examples/world_lab.json; python -m vincent history examples/history_lab.json
- Native chat: world lab, world observe:, world predict:, world plan:, corroborated world, history lab, history observe:, history predict:, history audit:.
- Technical contract: [WORLD.md](WORLD.md). Evidence: [Session 7 report](research/SESSION_7_REPORT.md).

On the historical Zero v7 unfamiliar-world benchmark, Vincent's preferred policy matched 144/144 initial queries and 48/48 after rule recovery; conservative full consensus gave 130/144 initially and 48/48 after recovery. Both inferred plans achieved the external replayed goal, after change quarantine and recovery under the same opaque token. The comparison is against archived outputs, not a live Zero v10 unfamiliar-world comparison. On fresh authored worlds, preferred targeted inquiry resolved 742/768 (26 withheld, no wrong) versus 725/768 at equal random budget. Full consensus was lower and random beat targeted (155 versus 148 correct). Hidden-history targeted inquiry resolved 370/384 entire response sequences against 350/384 random and zero stateless. Coherent false evidence still induces wrong forecasts; the optional corroboration gate is not source verification. No general intelligence or broad parity claim.

## Structural and spatial abstraction (development session 6)

Vincent can now infer grid transformations from demonstrations: bounded reverse synthesis using output dimensions, object representations, geometric programs, constrained color functions, multiple fitting behaviors, and unlabeled target-directed inquiries. The native spatial engine has 3,731 baseline structural programs. An optional orientation-normalized object representation expands the grammar to 4,195 programs and was tested on fresh authored controls. The original baseline remains the default.

- CLI: python -m vincent spatial examples/spatial_lab.json
- Native chat: spatial lab, grid sample: JSON pair, grid predict: JSON grid, grid audit: JSON pair.
- See [technical contract](SPATIAL.md) and [Session 6 research report](research/SESSION_6_REPORT.md).

In authored held-out validation, full-consensus active inquiry produced 315 correct / 384 (69 withheld), whereas random inquiry produced 281 correct (103 withheld), at one additional label per world. Preferred policies produced 353 correct / 384 with three errors in the active arm. On public ARC-AGI-1, the baseline preferred engine solved 28/400 training tasks and 5/400 evaluation tasks (no issued wrong grids in those runs); the best archived Zero v10 arm solved 11/400 on the same evaluation split. The two solved sets were not identical. These are low-coverage public diagnostics, not official benchmark results or evidence of parity. The optional orientation extension improved rotated-motif prediction coverage in fresh authored trials, but did not close the generalization gap. Both positive and negative records are retained.

The ARC data and its unchanged upstream Apache-2.0 licenses are separate third-party fixtures, not covered by Vincent's source-available license. No Zero implementation or weights are included.

## Numerical abstraction and rule discovery (development session 5)

Vincent can now infer bounded integer relationships from supplied input/output demonstrations, including variable-length sequences. It constructs compositional scalar representations with declared lenses and reductions, solves small affine residuals backward from the observed outputs, and preserves competing behaviors. It recommends unlabeled inquiries based on the objective, separates full consensus from preferred conditional proposals, and withdraws forecasts when a held-out audit contradicts them.

Click **Discover an integer rule**, or try:

    numeric lab
    what should I test?
    rule sample: 3,9,9,3 = 2
    rule predict: 7,8,8
    solve equation: 3*(2*x-1)=x+4

The sample label is part of a hypothetical synthetic lab; obtain actual labels independently for a different problem. Use "new numeric rule" or import a numeric JSON model. Source-scoped training can exclude correlated or uncalibrated declarations. The system cannot verify actual calibration or prevent coherent false isolated references.

    python -m vincent numeric examples/numeric_lab.json
    python -m research.numeric_benchmark --out numeric-replay.json
    python -m research.source_benchmark --out source-replay.json
    python -m research.algebra_benchmark --out algebra-replay.json

In the separate 72-world synthetic validation set (576 held-out predictions), full consensus resolved 502/576 with four objective-focused observations per world, versus 378/576 with random observations; there were no errors in either full-consensus arm within the authored grammar. The shortest-witness preferred output resolved 572/576, with four withheld and no errors in this validation set. On the original 264 v9 forecast records, the source-scoped preferred output produced 175 correct, 41 withheld from numeric tasks, and 48 unsupported nonnumeric cases. The conservative full-consensus output produced 50 correct, 166 withheld, and 48 unsupported, with no wrong forecasts under the declared source policy. These are bounded authored experiments, not global cognitive parity. Negative controls reveal severe false-source and changed-world errors; see [numerical model](NUMERIC.md) and the [research report](research/SESSION_5_REPORT.md).

## Optional local language model

An existing, separately installed Ollama service and locally available model can optionally help translate ordinary-language **benign planning** requests into editable structured drafts. Start Vincent with:

```powershell
python -m vincent serve --enable-local-model
```

Open the Optional local language model panel, enter the name of a model already installed on your machine, and request a draft. The adapter contacts only `127.0.0.1:11434` via HTTP, is disabled by default, refuses redirects, and never automatically installs models or executes model-generated actions. Every non-excluded proposed action is marked unconfirmed. Review the entire model, including its initial facts, before submitting it. External model output is untrusted; it does not establish safety, authorization or truth. The native search engine remains independent of the adapter. The adapter was tested using a mock response, not a live model. Third-party models have separate licenses and are not bundled.

## Evidence and reproduction

```powershell
python -m unittest discover -s tests -v
python -m research.benchmark
python -m research.discovery_benchmark
python -m research.foundation_benchmark --out foundation-replay.json
```

The benchmark records complete inputs, baseline and reference results, action sequences and search-expansion counts in `research/results.json`. See [research report](research/REPORT.md) for protocol, results and limitations. See [model specification](MODEL.md) to construct new problems.

This checkpoint is not AGI, not a generally conversational LLM, not an autonomous tool user, and not an independently validated scientific discovery engine. No inference about real-world legality, physical feasibility or safety is made by the planner. No actual actions are executed. The novelty of the research direction is not a claim of novelty of goal regression or uniform-cost search, both well-established planning techniques.

## Research roadmap

1. **Implemented:** constrained alternative-aware planning and local conversation, with reproducible controlled comparisons.
2. **Implemented, bounded:** forming missing concrete actions from declared schemas and feature observations; counterexample-driven withdrawal; discriminating inquiry; held-out synthetic transfer. Not implemented: learning arbitrary new effects or action schemas, validating physical observations, general language understanding, autonomous cross-domain representation transfer, or cumulative cognitive capability formation.
3. **Implemented, bounded:** primary-representation diagnosis, Boolean expression synthesis, objective-focused inquiry and finite-domain instrument transfer with audit. No unrestricted representation reconstruction or general capability acquisition.
4. **Implemented, bounded:** staged controlled-English dialogue, contextual reasoning, counterfactual resource analysis and direct comparison on common tasks. Unrestricted conversation and general parity remain unestablished.
5. **Implemented, bounded:** integer sequence rule discovery with lens composition, backward residual fitting, discriminating inquiry, source-scoped evidence and linear equation solving. Missing: general numeric semantics, independent trust inference, broader representation and lifecycle transfer.
6. **Implemented, bounded:** spatial transformation synthesis, object representation and inquiry.
7. **Implemented, bounded:** unfamiliar relational worlds, local rule recovery, and hidden-history learning.
8. **Implemented, bounded:** structural and latent-state knowledge transfer, role remapping, composition, counterexample-triggered fallback and challenge inquiry.
9. **Implemented, bounded:** cumulative executable composition, evidence-gated promotion, parent provenance, dependent withdrawal and independent-parent recombination.
10. **Completed, scoped:** comparative evaluation, hidden-channel factorization and projection-coverage inquiry. Overall parity and an equivalent active sensor interface remain unresolved.
11. **Future integration only:** evaluate interface compatibility with IX-Zero; do not merge until independent capabilities and licensing compatibility are established. No IX-Zero code or weights are included here.

## License

Copyright (c) 2026 Bryce Lovell. See `LICENSE`. The project is source-available, not OSI open source. Third-party software, if separately installed, retains its own terms. Commercial or production rights require separate authorization. This checkpoint has not been authorized for public distribution or pushed to GitHub.
