# Session 9 | Cognitive capability formation
December 17, 2026. Version 1.0.0 unchanged.

## Research question

Session 8 transferred a learned representation between tasks. Session 9 asks whether a learned executable computation can itself become a callable component when constructing a further computation. Vincent now acquires a bounded hierarchical library, automatically synthesizes composite tokens from observation pairs, checks them with a separate audit, and records a direct dependency graph. No task expression, composition order or hidden mapping is provided to the learner. The independent fixture evaluator creates labels for compositional tasks; the protocol declares their structure. Only the training and audit labels enter inference, and no query labels enter the learner. The library can be rebuilt deterministically from the event ledger, with challenge-driven descendant withdrawal.

This is a bounded program-induction experiment, not invention of arbitrary new primitive semantics. Raw programs over the ten primitives could in principle express every successful composite given enough depth and search. The advantage investigated is what can be acquired within a fixed two-token search language as the available token library grows.

## Campaign 1: cumulative depth

Protocol: capability_protocol.json. Six composition families, four development seeds and eight separate validation seeds. The validation has 48 independent three-stage chains, 144 stages and 1,152 whole-vector queries. Five training and three audit pairs per stage; eight held-out queries. Inputs are disjoint across the entire chain. The audit gates but does not refit/select the candidate. The learner is not provided the evaluator's program. Source generation is recorded, including cases where a shorter equivalent function avoids a further generation.

| Stage | Cumulative full | Fresh two | Frozen first macro | Fresh four |
|---|---:|---:|---:|---:|
| 1 | 384/384 | 384/384 | n/a | n/a |
| 2 | 384/384 | 0/384 | 384/384 | 384/384 |
| 3 | 384/384 | 0/384 | 128/384 | 128/384 |

All remaining outputs were withheld, zero wrong, and preferred totals equal full totals in this validation. Development gave 192/192 at each cumulative stage, frozen first 64/192 at stage 3. Generation counts in validation: 48 first-generation promotions, 48 second-generation promotions on stage 2, 32 third-generation and 16 second-generation promotions at stage 3. Thus 32/48 chains actually required the recorded second-generation parent in the chosen third-stage witness; 16 learned a shorter route via an older parent. Correct forecasts do not by themselves establish dependency formation.

### Work and equal-reach comparison

Stage 2 fresh four has the same maximum expanded reach as every stage-2 fixture. Both full arms score 384/384. Cumulative stage-2 execution calls (fit, audit and forecast) 7,748, plus all stage-1 acquisition calls 6,954 = 14,702; fresh exhaustive four-operation search 537,411 calls, approximately 97.26% fewer candidate-input executions in the cumulative arm including source acquisition. Primitive applications 18,153 + 13,426 = 31,579 versus 2,088,509. Cumulative stage-2 encodings 6,336 versus fresh 533,280. Source acquisition uses 240 extra training and 144 extra audit labels; raw fresh sees only stage-2 receipts, not source labels. No claim of equal data or end-to-end speed/memory. Counts are actual instrumented work, not wall clock.

Stage 3 cumulative acquisition total over all stages is 23,741 execution calls, 59,155 primitive applications. Raw fresh four stage-3 alone 534,829 calls, 2,080,255 primitive applications. This comparison is *not equal expressive reach*: several third-stage target programs contain six to eight primitive operations, whereas the deeper baseline only reaches four. The frozen-first ablation constrains both policies to two tokens and tests the specific contribution of the newer acquired token. We did not exhaustively enumerate every six- or eight-primitive program. Thus the third-stage result demonstrates expanded bounded reach rather than proving a universal computational advantage over raw search.

## Campaign 2: independent parent recombination

Separate predeclared capability_recombination_protocol.json. Four new pairs of source laws, eight fresh seeds, 32 independent four-stage chains. Two separately acquired operations precede the combination problem. No target program is supplied. Same ordered training/audit receipts across all target arms; 256 disjoint whole-vector queries per stage.

| Stage | Cumulative full | Fresh two | Fresh four | Old skills only |
|---|---:|---:|---:|---:|
| First source | 256/256 | 256/256 | n/a | n/a |
| Second source | 256/256 | 256/256 | n/a | n/a |
| Combination | 256/256 | 64/256 | 256/256 | 64/256 using only A or only B |
| Formation using combination | 256/256 | 0/256 | 64/256 | 64/256 without combination |

Zero wrong and equal preferred/full scores; unresolved forecasts withheld. The combination stage formed two-parent second-generation capabilities in 24/32 chains; eight found shorter generation-one expressions. Final stage formed 24 third-generation capabilities and eight second-generation capabilities. We count actual selected DAG edges, not all successes as two-parent formation. On the equal-reach combination stage, cumulative acquisition including both sources 4,562 + 5,661 + 6,179 = 16,402 execution calls versus fresh four 364,313, approximately 95.50% fewer. Primitive applications 35,746 versus 1,416,310. Cumulative has extra source evidence and a narrower search through prior tokens; this is not a general speed measurement.

All 32 post-campaign contradictions to source A revoked its recorded dependency closure and preserved independent source B. Closure sizes: 24 chains revoked three capabilities, eight revoked two. In the primary negative-control cascade, all eight contradicted source contracts revoked three capabilities (the source and two descendants), preserved an independent unrelated learned capability, and withheld all 64 attempted third-stage outputs afterward. These are intentionally constructed caller receipts; the learner cannot authenticate the observation or recover the modified law merely by revoking prior knowledge.

## Negative controls (8 seeds, 64 queries per profile)

| Profile | Cumulative full | Cumulative preferred | Fresh two full |
|---|---|---|---|
| Audit exposes contradictory law | 64 withheld | 64 withheld | 64 withheld |
| Coherent misleading prefix | 64 withheld | 64 wrong | 64 wrong |
| Unrelated task | 64 correct | 64 correct | 64 correct |
| Dependency challenge and reuse | 64 withheld | 64 withheld | 64 withheld |

The coherent-prefix true law is deliberately conditional and outside the authored grammar. Training and audit both cover the positive region; queries come from the negative region. Preferred consensus fails despite a passed audit because the audit shares the same sampling bias. Full consensus happens to withhold here because of ambiguity in the richer candidate bank; that is not immunity to coherent wrong evidence. In the changed audit, negative receipts expose the contradiction and block promotion. The unrelated task does not benefit in accuracy from accumulated skills.

## Combined interpretation

Across the two main validation campaigns, cumulative final-stage 640/640 correct, old-capability-only ablation 192/640, raw four 192/640, fresh two 0/640. Zero wrong in each final-stage campaign arm. 56 of 80 chains actually issued a third-generation capability. These tasks were designed to be compositional and use the same vector domain. The result is not general intelligence accuracy. Extra labeled source tasks are required. The learner does not autonomously choose the curriculum, invent feature extractors or primitive semantics, prove the audit covers all future inputs, reason from arbitrary prose, operate external systems, or autonomously design/rebuild its entire intelligence. A finite library size, maximum expansion, fixed primitives and explicit receipts impose ceilings. The new mechanism is independent from the other Vincent research engines; it does not automatically integrate their representations or use Zero code.

## Reproduction and verification

See CAPABILITY.md for CLI and chat. Protocols and complete raw result files include train/audit/query splits, evaluator programs (kept outside the model), exact predictions and work counters. Local tests cover parsing, deterministic acquisition, cold and ablated search, audit rejection, nonpromotion, provenance, revocation, direct application, SQLite persistence, HTTP chat and rejection of malformed requests. The primary campaign and independent recombination campaign are included in the CI replay workflow. Historical numerical, spatial, world, latent-history and transfer outputs are retained unchanged; the separate replay log records actual reproduction outcomes. The inherited live common-task Zero comparison is run separately from Vincent's learner. These new capability experiments do not compare directly to Zero. The next planned session is a final common comparative assessment, not an automatic claim of equality or AGI.

### Local verification record

- Python 3.12: 304/304 unit tests passed (41 additional tests compared with Session 8).
- 27/27 benchmark JSON replays reproduced byte-for-byte: 24 inherited Vincent-only diagnostics, two new capability diagnostics, and one separately executed common-task Zero comparison. See reproduction-session9.log.
- Python compilation, JavaScript syntax, wheel build and installation, installed CLI and installed static UI controls verified. The inherited setuptools license-table and static-package configuration warnings remain; static files are present in the installed wheel. Windows execution, hosted CI and visual browser rendering were not performed.
- Version 1.0.0 and license unchanged. No externally published changes, no Zero code or model weights added.
