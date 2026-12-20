# Session 2: Inventive intelligence — controlled evaluation

## Research question

Can Vincent derive a previously absent concrete action from a source episode, using structural correspondence rather than a supplied target action template? Can it preserve the required outcome while explicitly reviewing optional endpoint conditions?

## Method

`research/invention_benchmark.py` generates deterministic synthetic cases from seed 781029. The complete inputs and results are in `invention-results.json`. Each of six transfer families has 40 cases with opaque disjoint source/target entity labels, shuffled inputs, and varied target costs. Cases contain shared predicate semantics and small synthetic scenes. The reference matcher enumerates permutations independently of Vincent's partial-map pruning; the independent forward planner checks the conditional plan cost. The same-name baseline is deliberately weak; the unrestricted structural reference is the meaningful comparator. A separate set of 150 randomized directed graph pairs checks entire mapping sets. Eighty assumption-review cases compare Pareto frontiers against forward planning and independent subset enumeration. These are development benchmarks, not independent real-world holdouts or AGI tests. The hidden incompatibility labels are withheld from the engine.

## Executed results

| Transfer family | Cases | Conditional plan proposals | Interpretation |
|---|---:|---:|---|
| Unique | 40 | 40 | Compatible in the synthetic oracle |
| Ambiguous | 40 | 0 | Withheld when mappings imply different transitions |
| Missing relation | 40 | 0 | No positive structural correspondence |
| Explicit exclusion | 40 | 0 | Matching effect exclusion blocks generation |
| Composition | 40 | 40 | Two inferred transitions form a plan |
| Hidden mismatch | 40 | 40 | Structurally plausible but incompatible under withheld oracle |

- 240/240 transfer cases match the exhaustive mapping counts and forward plan cost reference; 150/150 randomized graph cases match complete mapping sets; 80/80 assumption frontiers match the reference.
- 120 conditional proposals: 80 compatible and 40 misleading in the synthetic oracle. None were promoted to available actions. The 40 misleading proposals were all withdrawn after a matching exclusion was supplied. This is evidence revision, not spontaneous discovery of hidden incompatibility.
- All 240 base available solutions cost 90 units; transfer did not change the available plan. Conditional improvements are not measured real-world savings.
- The disjoint-label same-name negative control mapped 0/240 cases; it is not evidence of superiority over general analogy algorithms. Vincent agrees with the unrestricted structural reference, not outperforms it in solution quality.
- Transfer matching visited 1,080 partial/complete search nodes versus 16,800 full permutations examined by the exhaustive reference. The randomized graph comparisons visited 2,423 nodes versus 57,118 full permutations. The counters measure different operations, so no runtime speedup is inferred.

## Verification

77 automated tests passed (62 inherited, 15 added); all four benchmark JSONs reproduced byte-for-byte. See local test/build/HTTP logs. Version 1.0.0 and the existing license remain unchanged. No Zero source code was accessed or merged for this session. Zero was not rerun; the saved common benchmark is inherited. The full browser, Windows and remote CI are not independently validated in this environment.

## Limits and next research question

The method is bounded symbolic analogical mapping plus finite planning. It does not discover new physical laws or new predicate meanings, validate real-world feasibility or autonomously reconstruct a natural-language description. A shared representation is still supplied. The next research objective is to recover from failures of that representation itself, acquiring and testing new reusable instruments without copying Zero. No overall parity or AGI claim follows from these results.
