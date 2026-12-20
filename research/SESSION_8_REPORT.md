# Session 8 | Knowledge transfer and adaptation
December 17, 2026. IX-Vincent remains version 1.0.0.

## Question

Can a bounded executable capability discovered in one domain improve acquisition of a new capability under unfamiliar representations, labels and dynamics, rather than simply remembering the answer? Two mechanisms were implemented: structural role re-binding and latent transducer conjugacy. The latter invokes the actual Session 7 history learner; the former learns a separate typed arithmetic AST grammar rather than unifying all previous numerical, spatial or world mechanisms. No pretrained model or external inference is used. All fixtures are authored; validation uses separate declared seeds, not an independent third-party benchmark. Regeneration scripts, complete observations, held-out labels, predictions and work counters accompany the frozen JSON.

## Structural transfer

Six source laws, eight validation seeds and three unrelated target representations yield 144 worlds, 1,152 held-out outputs. Each of 48 source instruments receives eight training pairs and is reused in three targets. Source held-out validation: 371/384 correct, 13 withheld, zero wrong. Each target receives identical ordered observations across arms, four labeled pairs and eight held-out queries. The first receipt is also scored separately. No held-out target labels guide binding or fallback.

| Arm | Correct | Withheld | Wrong |
|---|---:|---:|---:|
| Source transfer, full | 1,032 | 120 | 0 |
| Source transfer, preferred | 1,038 | 114 | 0 |
| Fresh same grammar, full | 522 | 630 | 0 |
| Fresh same grammar, preferred | 874 | 247 | 31 |
| Exact source positions and schema | 0 | 1,152 | 0 |

Full predictions are conditional on each arm's grammar and available evidence. Exact withholding is expected under different schemas, not a surprising failure. After one target receipt, transfer full resolved 327/1,152 against fresh 28/1,152 with no errors. Development (72 worlds, 576 queries) full transfer 501 correct versus 249 fresh. Validation by domain: grid 350/384 vs 159; graph 316/384 vs 154; events 366/384 vs 209.

Evaluation work: source fit 98,289 candidate-input executions, source held-out audit 720; transfer target fit 22,500 and target forecast 4,632. Total including source fit and audit, 126,141 vs fresh 3,657,438 (3,482,046 fit + 175,392 forecast), approximately 96.55% fewer candidate-input executions. Source fitting is charged once per learned instrument across its three target worlds. Source receives 384 extra training labels; both arms receive the same 576 target training labels. Transfer also enumerated 33,012 role bindings, 19,089 distinct candidate programs across targets, and 12,096 projected target values. Counts do not measure wall-clock time, grammar construction, memory or external observation labor; no end-to-end speedup is claimed. All phase and AST-node counts are in the raw results.

## Composition and counterexamples

Eight independent composition fixtures (64 queries, six target training pairs per world): transferred composition and fresh three-operation chain both resolve 64/64, no errors. Direct two-operation transfer and fresh two-operation search withhold all 64. Macro transfer target fit/forecast count 1,303; source fit adds 16,017 (17,320 combined) versus fresh deeper search 1,598,675. Both use the same single-leaf extension grammar, with different priors. This demonstrates search reduction in these fixtures, not superior accuracy or unrestricted invention.

Separate controls of 64 outputs each:

- Unrelated law: direct source prior withholds all; adaptive fresh fallback recovers 64, matching fresh.
- Ambiguous source law: target evidence resolves all 64 in every arm. Sparse source agreement does not identify a true law.
- Novel projection: all arms withhold all 64.
- Misleading prefix: all arms confidently produce 64 wrong outputs despite full conditional consensus. Correct observations from the initial region do not certify extrapolation into a shifted region.

A separate challenge experiment used 12 fresh seeds per profile, eight queries per world, one initial receipt followed by exactly one inquiry. The inquiry pool is unlabeled. A novelty and disagreement priority caught all 12 misleading shifts; adaptive fallback then withheld 96/96, with zero wrong. Random caught eight shifts, withheld 64, gave 32 wrong. Challenge versus random resolved 88 vs 90 correct on matched worlds, 74 vs 91 on unrelated worlds, both without wrong forecasts. This is a robustness/coverage trade-off, not a universal improvement. The learner does not infer the omitted law in shifted worlds.

## Historical comparison (archived, not direct live transfer)

Neutral records of the Zero v8 transfer and confirmation campaigns are retained in transfer-historical-inputs.json. Each includes the source receipts, actual selected abstract-arm target receipts, same held-out inputs and labels, and archived outputs. Vincent does not receive the Zero rule, role map or program. This is a replay on the selected evidence, not an independent reproduction of Zero's active inquiry policy. Different hypothesis spaces and computational budgets limit comparison. The neutral archived records are not Zero code or inference. There are 24 primary tasks x 24 queries and 16 confirmation tasks x 24 queries.

| Full-consensus arm | Primary /576 | Confirmation /384 | Combined /960 |
|---|---:|---:|---:|
| Vincent direct abstract | 281 | 144 | 425 |
| Vincent abstract + composition | 369 | 236 | 605 |
| Vincent adaptive + composition | 465 | 284 | 749 |
| Vincent fresh two-operation | 372 | 186 | 558 |
| Vincent fresh bounded deeper | 457 | 225 | 682 |
| Archived Zero abstract | 384 | 240 | 624 |
| Archived Zero exact | 288 | 144 | 432 |
| Archived Zero no transfer | 288 | 144 | 432 |

These compared counts have zero wrong, with remaining queries withheld. Vincent adaptive preferred resolves 758/960 (202 withheld, zero wrong). The adaptive arm includes a fresh fallback, so 749/960 is not a direct transfer victory over Zero; the pure direct and composition arms resolve fewer than archived Zero. Stronger coverage is achieved here partly through a different grammar and recovery mechanism. Neither this result nor comparable public tasks establishes full cognitive parity.

## Latent-state transfer

Six source dynamics families across eight validation seeds: 48 worlds, 384 held-out whole response sequences. Eight source traces and four target traces, shared target evidence across arms. No hidden states, mapping, or held-out response values enter inference.

| Arm | Correct | Withheld | Wrong |
|---|---:|---:|---:|
| Abstract transfer | 347 | 37 | 0 |
| Adaptive transfer | 347 | 37 | 0 |
| Fresh minimal machine | 194 | 182 | 8 |
| Exact symbol match | 0 | 384 | 0 |

At one target trace, abstract gives 231 correct, 147 withheld, six wrong; fresh gives 18 correct, 263 withheld, 103 wrong. Both are conditional; minimality can be misleading with insufficient observations. Source search visits 191,104, 68 source models, 3,447 trace symbols; transfer target binding attempts 408, fit transition attempts 5,280, forecast transition attempts 5,242. Fresh search visits 102,760 and forecast transition attempts 29,498. Source cold search alone exceeds fresh search visits, and distinct work counters cannot be added as equivalent units. No full compute reduction is established. Adaptive adds three fallback worlds, 30,993 search visits and 11,407 fresh forecast transitions without improving the final count. Changed-machine controls withhold all 64 in direct transfer; adaptive and fresh resolve 51, withhold 13. Unseen actions and misleading trace prefixes withhold all 64 at the final stage. Early-stage changed machines can still produce wrong forecasts.

## Verification and next question

The unit suite ran 263 tests (42 added over Session 7). All four new benchmark JSON files were regenerated and compared byte-for-byte. Prior numerical, discovery, dialogue, grid, history, and world diagnostics were replayed; exact filenames are logged in the session8 reproduction logs. The inherited common-task Zero comparison was rerun separately using the supplied independent Zero tree, not integrated into Vincent. The new transfer experiments do not use that tree. Verification is local, not a hosted CI run. Python compilation, JavaScript syntax, wheel construction and installation, both installed CLI examples and the installed UI assets were checked. The inherited CLI has no --version flag; installed distribution metadata reports 1.0.0. Wheel construction emitted inherited setuptools license-table and static-package configuration warnings; the static assets are present in the installed wheel. No Windows execution or visual browser render was performed.

The defensible result is evidence of bounded acquisition and reuse across representations and latent symbol changes, with explicit failures. Authored feature extractors, operators, grammar depth, alphabet restrictions, active inquiry policy, and fallback are designer-supplied. Vincent still does not invent its own primitive operators, acquire arbitrary semantics, recognize all distribution shifts, or use every acquired capability to construct further capabilities. Its ordinary native conversation remains structured. The next research checkpoint is cognitive capability formation followed by independent comparative evaluation. AGI and overall parity with Zero are not demonstrated.
