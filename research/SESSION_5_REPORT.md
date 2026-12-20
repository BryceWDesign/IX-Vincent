# Development session 5: numerical abstraction and evidence-directed inquiry

Version 1.0.0, December 17, 2026. Bryce Lovell. The originally completed four sessions remain intact; this is an additional capability checkpoint, not a release or a claim of AGI. No integration with IX-Zero or IX-Julius, no external inference or pretrained model in the new native engines.

## New executable capabilities

Vincent now induces bounded integer-valued relationships from labeled sequences, constructs small scalar compositions backwards from output constraints and selects informative inquiries from a legal unlabeled pool. It distinguishes complete fitting-set agreement from a defeasible shortest-witness proposal; an independently supplied contradictory audit can withdraw forecasts without fitting held-out labels. An exact affine rational equation solver and native chat commands are included. See NUMERIC.md for the declared grammar, source gate, API, input limits and scoring boundary.

## Synthetic experiments

The protocol defines 12 authored numeric rule families, 72 worlds each in development and a separate validation cohort, 8 held-out queries per world, 5 initial observations, a 16-input eligible pool and 4 additional observations in each competing arm. Labels of target queries are evaluator-only; the learner can see target inputs. The learner selects queries by expected resolution of target disagreements, while the equal-budget random baseline selects from the same pool. The generator and grammar are project-authored; these are not independent blind tests. Agreement is conditional on the candidate class, not a proof that the hypothesis class contains reality.

| Validation (576 forecasts) | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| Initial full consensus | 114 | 0 | 462 |
| Random inquiry, full | 378 | 0 | 198 |
| Objective-focused inquiry, full | 502 | 0 | 74 |
| Initial preferred | 419 | 44 | 113 |
| Random inquiry, preferred | 542 | 11 | 23 |
| Objective-focused inquiry, preferred | 572 | 0 | 4 |
| Objective-focused raw aggregate preferred | 288 | 0 | 288 |
| Objective-focused raw positional preferred | 149 | 3 | 424 |

Development full consensus: 496 correct, zero wrong and 80 withheld for targeted inquiry, versus 373 correct, zero wrong and 203 withheld for random. On the 288 far validation queries, full consensus produced 249 correct (39 withheld) for targeted inquiry versus 188 correct (100 withheld) at random; preferred produced 285 correct (3 withheld) versus 270 correct (8 wrong, 10 withheld). On the complete validation cohort, targeted inquiry yielded 124 additional correctly resolved full-consensus forecasts at equal observation budget. Preferred output increases coverage but is not a certification.

## Historical cross-project replay

The neutral records in numeric-historical-inputs.json transcribe observable inputs, evidence partitions, declared host context, and archived expected/actual forecast outcomes from the supplied separate Zero v9 evidence, not Zero code. Historical results are not fresh blind validation. The initial unscoped Vincent run failed on conflicting/biased evidence; the source-scoped gate was intentionally added after observing these failures. Provenance group and calibration declarations are taken from the original host policy, not inferred from target answers. This comparison uses archived Zero forecasts, not a live v10 numeric run. Separate live v10 common-task regression was rerun (268/268 for each); the current historical numeric comparison adds a different task class.

| 264 historical forecast cases | Correct | Wrong | Withheld | Unsupported |
|---|---:|---:|---:|---:|
| Archived Zero | 167 | 0 | 97 | 0 |
| Vincent unscoped full | 48 | 15 | 153 | 48 |
| Vincent unscoped preferred | 141 | 25 | 50 | 48 |
| Vincent source-scoped full | 50 | 0 | 166 | 48 |
| Vincent source-scoped preferred | 175 | 0 | 41 | 48 |

There are 216 numeric queries: arithmetic (72), distinct count (96), remapped order (48). The 48 additional nonnumeric cases remain unsupported by Vincent, whereas the archived Zero output withheld. Do not count them as solved by Vincent. The preferred forecast resolved 175/216 with 41 withheld under declared source policy; full consensus resolved only 50/216. The policies differ from Zero's archived evidence assessment, so the preferred count does not establish superiority or parity. Three previously tested affine equations are now solved using the exact native solver; the separate authored algebra benchmark passed 240/240 including identities and contradictions.

## Negative experiments

| Validation control | Correct before audit | Wrong before audit | Withheld before audit | Withheld after audit |
|---|---:|---:|---:|---:|
| Out-of-grammar full (144) | 23 | 23 | 98 | 144 |
| Out-of-grammar preferred (144) | 24 | 24 | 96 | 144 |
| Changed-world full (192) | 0 | 170 | 22 | 192 |
| Changed-world preferred (192) | 0 | 192 | 0 | 192 |

The preselected audit labels are separate from training, and no audit label was used to repair the model or choose a matching witness. Audit withdrew forecasts in 6/18 out-of-class worlds (others already lacked admissible predictions) and 24/24 changed worlds. Results before audit are deliberately retained. This is retrospective withdrawal following evidence, not autonomous discovery of a changed law before observation.

The source follow-up independently generates 12 seeds with four evidence configurations, 96 held-out queries per configuration (384 total). An isolated correctly declared calibrated source produces 80 correct/16 withheld under full consensus and 96 correct under preferred output. Both duplicate uncalibrated sources and misdeclared shared-group replicas trigger 96 withheld apiece. Misdeclared isolated calibration produces **80 wrong/16 withheld** under full consensus and **96 wrong** under preferred output. Calibration and group labels are not independently authenticated. This is a critical unresolved limitation, not a passed safety guarantee. These are fresh generated scenarios, still authored rather than independently curated.

## Reproduction and packaging

From the repository root, using Python 3.11+:

    python -m unittest discover -s tests -v
    python -m research.numeric_benchmark --out numeric-replay.json
    python -m research.source_benchmark --out source-replay.json
    python -m research.algebra_benchmark --out algebra-replay.json
    python -m research.compare_zero --zero /path/to/separate/IX-Zero-main --out comparison-replay.json

The last command requires a compatible separately obtained Zero v10 research tree and is optional. The historical numeric records are bundled; no Zero runtime is required for numeric replay. Compare replay JSON with the corresponding research files.

Actual local validation on Linux, Python 3.12.16: 149/149 tests pass (112 previous, 37 new). Python compilation, JavaScript syntax, native live HTTP test, and a locally built and separately installed wheel were verified. Setuptools emits inherited packaging warnings about legacy license metadata and static data package discovery; the installed static resources were verified. All seven previous Vincent campaign outputs, the separate live Zero common-task comparison, and the three new numeric, source and algebra campaign outputs reproduced byte-for-byte. The raw result JSONs and logs are retained. GitHub CI and Windows were not executed locally. A rendered browser visual check and local optional LLM integration were not performed in this session. The CI workflow includes the new benchmark replays. License, package version and historical research remain unchanged; packaging does not publish anything.

## Remaining gap

Numeric candidate composition and objective-directed inquiry are evidence of a bounded capability improvement, not autonomous invention of arbitrary primitives, a new representational language, unrestricted math ability, independent source calibration or general intelligence. No broad parity with Zero is established. ARC/grid tasks, genuinely opaque structural worlds, autonomous representation change, learned source trust, and transfer beyond the declared grammar remain research targets. Next proposed checkpoint: independently designed structural discovery and transfer, not transplanting Zero's implementation.
