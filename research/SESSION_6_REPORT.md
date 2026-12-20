# Session 6: independent structural and spatial intelligence

December 17, 2026. IX-Vincent version 1.0.0; Bryce Lovell. Additional development checkpoint after session 5. The goal is to close measurable capability gaps without copying Zero or creating IX-Julius. No GitHub publication, external model inference or pretrained weights. The new code is native Python.

## Implemented mechanism

An inverse grid synthesizer constructs a finite candidate program space over pixel transforms and four object lenses; output dimensions and exact per-cell color correspondences constrain the program and learned color map. Instead of selecting a single satisfying hypothesis unconditionally, the engine retains distinct projected behaviors for full consensus and minimum-cost consensus for a defeasible preferred proposal. It chooses an unlabeled input that resolves target disagreements by projected behavior partitioning. A separate audit can withdraw predictions without incorporating audit labels into fitting. See SPATIAL.md for semantics, limits, costs, API and native chat/CLI. This is an authored 3,731-program grammar rather than unbounded program induction.

## Authored protocol: equal observation budget

The predeclared generator creates 16 task families with varying placements, palette identities, dimensions, object shapes and output transformations. Development: 96 worlds and 288 hidden query outputs. Validation: 128 worlds and 384 held-out queries. Each task has three initial labeled demonstrations, four unlabeled eligible grids, then exactly one additional observation in both targeted and random arms. The query labels never cross the runtime boundary. All scoring requires an exact whole-grid match including shape. The protocol is developer-authored, grammar-aligned and not an independent test.

| Validation policy | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| Initial expanded full | 238 | 0 | 146 |
| Random inquiry expanded full | 281 | 0 | 103 |
| Targeted inquiry expanded full | 315 | 0 | 69 |
| Initial expanded preferred | 327 | 10 | 47 |
| Random inquiry expanded preferred | 348 | 6 | 30 |
| Targeted inquiry expanded preferred | 353 | 3 | 28 |
| Targeted inquiry pixel-only full | 80 | 0 | 304 |
| Random inquiry pixel-only full | 83 | 0 | 301 |

Targeted inquiry resolved 34 more full-consensus queries than the random arm at the same observation count. The development cohort also favored targeted inquiry (235 correct, 53 withheld) over random (215 correct, 73 withheld). The pixel-only restriction demonstrates that structural candidates are doing useful work on these authored families, rather than success being attributable exclusively to whole-grid transformations. Preferred policy has actual errors and must not be treated as a proof. Random inquiry does better than targeted in the restricted pixel-only arm.

## Public ARC-AGI-1 diagnostics

The first external run covered all 400 upstream public training tasks (416 test grids), using exact original task bytes from the supplied archived upstream source. A secondary evaluation was declared and conducted after recognizing that the archival Zero v10 comparison used the disjoint public evaluation split. No new baseline program or change to the original engine was made between the runs. The baseline engine is preserved in frozen/spatial-baseline.py, and its hash matches spatial_evaluation_protocol.json. The later optional orientation extension leaves baseline behavior unchanged; both external JSONs reproduced byte-identically with the final implementation. No task-specific branching or outcome-based ARC label tuning. These are public diagnostics, not a blind or official ARC score.

| Method / split | Exact tasks / 400 | Correct grids | Wrong grids | Withheld grids |
|---|---:|---:|---:|---:|
| Vincent training, pixel-only full | 16 | 16 | 0 | 400 |
| Vincent training, expanded full | 20 | 20 | 0 | 396 |
| Vincent training, expanded preferred | 28 | 28 | 0 | 388 |
| Vincent evaluation, pixel-only full | 3 | 3 | 0 | 416 |
| Vincent evaluation, expanded full | 4 | 4 | 0 | 415 |
| Vincent evaluation, expanded preferred | 5 | 5 | 0 | 414 |
| Zero v10 evaluation, archived native | 9 | 9 | 1 | 409 |
| Zero v10 evaluation, archived fixed | 11 | 11 | 1 | 407 |
| Zero v10 evaluation, archived geometry | 11 | 11 | 0 | 408 |
| Zero v10 evaluation, archived learned | 11 | 11 | 1 | 407 |
| Zero v10 evaluation, archived learned without library | 11 | 11 | 1 | 407 |

The matched evaluation split contains 419 test grids. All 400 task IDs match the supplied Zero milestone-5 archive; neutral archived output grids were independently rescored against the bundled upstream task labels and every archived per-task score matched. No Zero code was imported into Vincent; the comparison is archival, not a fresh live run of Zero's spatial solver. Different search spaces and compute budgets invalidate any equal-compute efficiency inference. The separate previously established v10 common-task comparison was rerun live, byte-identically, but that covers only the earlier arithmetic/route/evidence tasks.

The preferred Vincent solver resolves 1.25% of the evaluation tasks (5/400), compared with 2.75% (11/400) for the highest-count archived Zero arms. The two systems have largely distinct solved sets: **one of Vincent's five solved tasks overlaps each Zero arm; four tasks are solved by Vincent and none of the five archived Zero arms** (9a4bb226, cd3c21df, ce8d95cc, e1baa8a4). This is evidence of complementary bounded methods, not a merged solver, not broad superiority, and not AGI. The full per-task records and comparison are in spatial-arc-evaluation-results.json, zero-v10-spatial-archived-predictions.json and spatial-comparison-results.json. On the evaluation split 394/400 tasks had no fitting baseline program, the principal limitation in this campaign. Low wrong counts must not be confused with high performance: almost every task was withheld.

## Authored negative/control experiments

The follow-up control protocol uses 12 new seeds per profile and 36 query outputs each. Same-area motif objects are changed in position, palette and shape; this challenges shortcuts based on size. Pixel-only prediction withheld all 72 equal-area queries.

| Profile (36 forecasts each) | Full correct / wrong / withheld before audit | Preferred correct / wrong / withheld before audit |
|---|---|---|
| Equal-area unique shape | 25 / 0 / 11 | 36 / 0 / 0 |
| Equal-area repeated shape | 27 / 0 / 9 | 33 / 0 / 3 |
| Rotated motif transfer | 0 / 0 / 36 | 0 / 0 / 36 |
| Hidden law shift | 0 / 21 / 15 | 0 / 36 / 0 |
| Unseen mapped color | 0 / 0 / 36 | 0 / 0 / 36 |

The changed-law result shows confident wrong outputs even under full consensus when the hidden law is outside the effective model. Preselected held-out audit labels withdraw all 36 changed-world forecasts, not repair them. Rotated equivalence and novel colors remain withheld under baseline; neither is a success on the task. Contradictory duplicate training and a uniform-to-nonuniform example return conflicting_training and no_fit. These are separate tests, not included as solved ARC tasks.

## Optional orientation reconstruction follow-up

The authored rotated-motif control exposed a representation gap: translating a motif is insufficient to identify shapes under rotation. The optional orientation representation adds canonically normalized dihedral occupancy and two selectors, extends the grammar from 3,731 to 4,195 programs, preserves exact-motif hypotheses and assigns the new selectors a one-unit complexity increment. This mechanism is designed by the developer, not autonomously invented by Vincent. The default remains the frozen baseline and no new external score is claimed for the extension.

A fresh follow-up protocol uses 16 additional seeds per profile (48 queries per profile), four initial observations and six eligible grids; one label is acquired in each active/random arm. The data generator is still authored; test families include orientation changes and same-area unique motifs. The rotated transfer outcome:

| Arm | Full correct / wrong / withheld | Preferred correct / wrong / withheld |
|---|---|---|
| Baseline initial | 0 / 0 / 48 | 0 / 0 / 48 |
| Baseline targeted | 0 / 0 / 48 | 0 / 0 / 48 |
| Baseline random | 0 / 1 / 47 | 0 / 1 / 47 |
| Orientation initial | 0 / 0 / 48 | 0 / 0 / 48 |
| Orientation random | 4 / 0 / 44 | 10 / 0 / 38 |
| Orientation targeted | 14 / 0 / 34 | 16 / 0 / 32 |

The new lens enables limited resolution after a discriminating observation, not effortless zero-shot transfer. Baseline versus orientation targeted full consensus on the other, equal-area-unique profile is 39 versus 33 correct of 48 (both zero wrong). Both preferred targeted arms score 48/48. The optional expansion can lower conservative coverage when original translation equivalence is adequate. This is a trade-off and remaining uncertainty, not a universal improvement. All failures and both policies remain in the result files.

## Actual reproduction and package validation

Commands from the repo root:

    python -m unittest discover -s tests -v
    python -m research.spatial_benchmark --out spatial-replay.json
    python -m research.spatial_controls --out spatial-controls-replay.json
    python -m research.spatial_arc --out spatial-arc-replay.json
    python -m research.spatial_arc --split evaluation --data research/third_party/arc-agi-1-evaluation.zip --out spatial-arc-evaluation-replay.json
    python -m research.spatial_orientation --out spatial-orientation-replay.json
    python -m research.spatial_comparison --out spatial-comparison-replay.json

Actual tests on Linux/Python 3.12.16: 182 passed (149 inherited + 33 added). All six spatial result JSONs reproduced byte-for-byte; all ten previous Vincent-only research outputs and the separate live Zero common-task regression also reproduced byte-for-byte. Python compilation, JavaScript syntax, native live HTTP and independently installed wheel smoke passed. The inherited setuptools license/static data warnings remain; installed assets were verified. CI workflow updated, but Windows and GitHub remote CI were not actually run; browser visual appearance and optional LLM were not rerun. Third-party public ARC datasets retain their own Apache-2.0 license inside each immutable dataset zip; the primary Vincent license is unchanged. No release or publication.

## Assessment and proposed session 7

Structural prediction and evidence-directed spatial inquiry now execute natively. The new solver can resolve a few distinct public tasks that Zero's archived approaches did not, while Zero's broader spatial coverage remains stronger. The primary bottleneck is insufficient **representation and transformation expressivity**, not merely ranking or missing data. Future work must expand ability to discover and revise structural descriptions in a genuinely unfamiliar environment and learn when to obtain new evidence rather than force the current language. Session 7 should prioritize opaque/unfamiliar world learning with held-out dynamics and nontrivial relational transfer, preserving these limitations and all historical results.
