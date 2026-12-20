# Session 7: unfamiliar-world dynamics, history, and change recovery

IX-Vincent 1.0.0, December 17, 2026. Bryce Lovell. This is the next cumulative development checkpoint, not a release. It adds two native bounded inference mechanisms without including IX-Zero source, weights, or external inference. Existing research remains preserved. See WORLD.md for precise API, grammar, and limits.

## Relational action formation

From before/after state receipts and opaque action labels, the learner independently induces guarded synchronous field assignments. It does not receive action definitions or expected outputs for unobserved queries. It computes every fitting field effect in the bounded grammar, with full consensus versus a shorter-witness preferred proposal. An unlabeled inquiry pool is ranked by disagreement of a deterministic at-most-80-member candidate committee per field; full prediction uses the complete banks, not the committee. The external evaluator obtains each selected label. The planner uses only inferred transitions and a finite breadth-first search; supplied goal labels are not training outputs. The monitored ledger isolates suspected changes per token, retires incompatible old epochs, and permits continued learning under the original opaque name. The optional corroboration policy remains a separate choice, not a claim of authenticated observations.

## Fresh authored worlds

The predeclared primary campaign includes 12 action-law families; 72 development worlds with 576 held-out states and 96 validation worlds with 768 held-out states. Randomized opaque field names, action tokens, entity names, actor/target choices, distractors and integer values vary. Query states have more entities and wider value ranges. Each world starts with five labeled receipts and receives four additional observations in either the active or random arm from the same 16-input pool. Hidden conditions are intentionally absent from initial examples in three families. Score requires exact full resulting state, including unchanged distractors. These are developer-authored structured worlds and not independently designed AGI tests.

| Validation policy | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| Initial full | 29 | 0 | 739 |
| Random inquiry, full | 155 | 0 | 613 |
| Active inquiry, full | 148 | 0 | 620 |
| Initial preferred | 631 | 104 | 33 |
| Random inquiry, preferred | 725 | 0 | 43 |
| Active inquiry, preferred | 742 | 0 | 26 |

Preferred active inquiry improves by 17 correct outputs at the same observation budget, but **full consensus does worse than random by seven correct outputs**. Development likewise gives 103 full correct active versus 118 random, preferred 570 versus 549. The inquiry policy is not uniformly better; many plausible guarded alternatives for untouched fields remain uneliminated. Preferred's much higher coverage does not justify treating it as a certified law, and initial preferred had real errors.

## Matched historical unfamiliar-world replay

Neutral receipts and archived predictions were extracted from the supplied Zero v7 regression world.json (source hash recorded in world-historical-inputs.json). Original test labels and outputs, three actions, eight training examples, 192 unlabeled/label-paired pool records held in the evaluator, 16 held-out audit receipts per action, and maximum 32 additional probes. The runtime receives unlabeled pool queries; only selected receipt labels cross the boundary. The learner's 16 audit cases per action are evaluated separately, not fitted. This replay compares archived Zero v7 outputs, not a newly executed Zero v10 unfamiliar-world test. The prior live v10 common-task regression is separately repeated. Probe and complexity policies differ; no equal-compute claim.

| Initial held-out queries | Exact correct / wrong / withheld (Vincent full) | Vincent preferred | Archived Zero |
|---|---|---|---|
| tal (48) | 40 / 0 / 8 | 48 / 0 / 0 | 48 / 0 / 0 |
| vrek (48) | 48 / 0 / 0 | 48 / 0 / 0 | 48 / 0 / 0 |
| sorn (48) | 42 / 0 / 6 | 48 / 0 / 0 | 48 / 0 / 0 |
| Total (144) | 130 / 0 / 14 | 144 / 0 / 0 | 144 / 0 / 0 |

Separate initial audit results: full 44 correct, 4 withheld; preferred 48 correct, no wrong. The hidden changed rule initially produces one correct, 43 wrong, four withheld for full, and one correct/47 wrong for preferred (identical to archived Zero preferred output). On the historical contradictory receipt, Vincent retires the affected epoch and withholds all 48 subsequent queries. From the original recovery receipts, rename the original host's recovery lexeme tal2 back to tal at the neutral interface; Vincent recovers under the same token. Recovery full and preferred each score 48/48 correct, matching archived Zero's fresh-lexeme recovery. The initial and recovered plans reached their respective historical externally replayed goals using either policy. This confirms a bounded capability match in a specific historical test, not generalized parity. The result JSON records every receipt, selected inquiry, audit prediction and replayed final state.

## Shift and failure controls

Three fresh shift families (copy to difference, reversed condition, swap to copy), eight seeds each, eight held-out queries per world. All 24 suspected changes were detected after ordinary independent post-change receipts: 21 after one receipt, three after two. All 192 queries were withheld at first detected change. Unrelated action outputs before/after were byte-identical (preferred 192/192 both). The recovery uses eight new receipts total per world, not the query labels.

| 192 changed-world forecasts | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| Before detection, full | 0 | 40 | 152 |
| Before detection, preferred | 0 | 184 | 8 |
| Recovered full | 30 | 0 | 162 |
| Recovered preferred | 186 | 0 | 6 |

The 24 detections are possible because the true new-law receipts contradict all fitting candidates in the old grammar; it cannot detect a shift before distinguishing evidence arrives. A detected contradiction is not proof of a physical change. For out-of-contract third-object effects, multiplication and hidden context controls, both policies withhold all 64 queries per profile. An isolated false receipt on a stable world invalidates the immediate epoch and leaves all 64 subsequent preferred queries withheld even after eight truthful follow-up receipts. These are explicit failures, not passes.

## Corroborated change-policy follow-up

Primary false-receipt failure motivated an optional status-quo/shadow hypothesis gate, tested with 12 fresh seeds per profile. Both policies receive identical sequences (nine initial receipts, eight incoming, eight held-out queries per world). Default immediate behavior and historical scores remain unchanged. The gate is authored, does not infer source truth, and pending states withhold.

| Fresh profile (96 queries each) | Immediate preferred correct / wrong / withheld | Corroborated preferred correct / wrong / withheld |
|---|---|---|
| One false receipt in stable world | 0 / 0 / 96 | 96 / 0 / 0 |
| Genuine change | 96 / 0 / 0 | 96 / 0 / 0 |
| Coherent false batch in stable world | 4 / 92 / 0 | 4 / 92 / 0 |
| Subtle conditional change | 79 / 0 / 17 | 71 / 0 / 25 |

Corroboration restores all 12 isolated-conflict worlds without treating the single anomalous receipt as ground truth; the entire chronology is retained. Full consensus after restoration gives 42 correct/54 withheld versus zero correct/96 withheld for immediate. Both adopt coherent false law in all 12 false-batch worlds, showing that coherent misinformation cannot be resolved from observations alone. In subtle changes the new gate has worse preferred coverage, with one false old-state restoration and one pending token at campaign end. Thus this is a narrow robustness improvement and additional caution mechanism, **not** a solved truth-assessment problem.

## Latent history formation

The independent history engine reconstructs partial minimum-state deterministic transducers as canonical consistent quotients of the prefix tree of externally observed reset traces. The evaluator supplies only action symbols and response sequences, never its hidden state IDs or transition table. Canonical state creation, exact output consistency and bounded exhaustive search at the smallest feasible state count are explicit, inspectable. A query must agree across every minimal fitting transducer, with unknown transitions or a search cap leading to withholding. A one-state control cannot represent history dependence. Minimum-state assumption is authored and may exclude the true larger model.

The predeclared history campaign uses six families (toggle, latch, cycle, gate, random two-state, random three-state), 36 development worlds/288 queries and 48 validation worlds/384 queries. Initial six traces, ten unlabeled eligible trace sequences, and three additional traces in each inquiry arm. Held-out traces are longer than training and complete response sequences must match exactly.

| Validation | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| Initial history consensus | 304 | 0 | 80 |
| Random inquiry | 350 | 0 | 34 |
| Active inquiry | 370 | 0 | 14 |
| Stateless control | 0 | 0 | 384 |

Development active 287/288 correct versus 269/288 random, initial 249/288. Active validation family counts (of 64 each): cycle 51, gate 64, latch 64, random three 63, random two 64, toggle 64. All 48 validation worlds obtained a minimum-state fit within the declared search limit. Exact-response sequence score is stricter than only evaluating the final output. Contradictory reset traces, novel action, true state count beyond the bound and deliberately exhausted search each withhold. This is meaningful evidence of constructing an internal history state representation from observation with an authored algorithm, not unbounded discovery of an arbitrary state language.

## Actual reproduction and package checks

From repo root:

    python -m unittest discover -s tests -v
    python -m research.world_benchmark --out world-replay.json
    python -m research.world_historical --out world-historical-replay.json
    python -m research.history_benchmark --out history-replay.json
    python -m research.world_corroboration --out world-corroboration-replay.json

All four new result JSONs reproduced byte-for-byte after final changes. All sixteen previous Vincent-only campaign result documents also reproduced byte-for-byte (ten through session 5, six spatial), together with the separate live Zero v10 common-task regression. Local Linux/Python 3.12.16: 221 automated tests passed (182 previous +39 new). Python compilation, JavaScript syntax, native HTTP dialogue and an independently installed wheel smoke check passed. Inherited setuptools license/static package warnings remain, and installed assets were verified. Windows and remote GitHub CI were not executed; browser visual appearance and optional LLM were not tested. CI replay steps were appended. The original Vincent license and version are unchanged; no GitHub publication or Zero combination.

## Assessment and proposed session 8

A direct historical capability gap has closed on an important bounded test, including planning, detection and same-lexeme recovery. Native recurrent state formation is new and has demonstrated generalization on longer authored trace sequences. The learner still cannot independently establish true source credibility, unbounded dynamic rules, arbitrary state evolution, or reliably distinguish noisy evidence from real changes. The full-consensus policy remains low-coverage even in authored relational worlds; the optional corroborated policy has a real subtle-change trade-off. The two new representations are separate engines rather than a general mechanism to choose and reuse learned instruments across domains. Session 8 should investigate knowledge transfer and adaptation, including transfer of a capability rather than copying a Zero mechanism, with held-out structurally different worlds and full-cost comparisons.
