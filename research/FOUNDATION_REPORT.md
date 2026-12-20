# Session 1 — Cognitive foundations

Baseline: the supplied 1.0.0 Alternative Formation checkpoint; all 39 manifest entries verified and 47 baseline tests passed before changes. No version, license, or Zero code changes. The original planner and discovery benchmarks were replayed against the upgraded engine. Both original result files matched byte-for-byte.

## Common benchmark replay

The available saved Zero challenge log was filtered to arithmetic, containment evidence setup/query and graph route requests. The input file stores original requests and expected scores, plus the source log SHA-256. It contains 168 records: 60 unscored evidence setup/withdrawal commands and 108 scored requests. No saved Zero answers are used in the implementation. Zero's recorded results are a historical reference, not a new run. Route requests require a manual structural adapter; evidence setup requires a command translation. Questions and mathematical expressions are unchanged. The evidence score measures answer/unknown status as in the original scoring; it is not a general truthfulness metric.

| Family | Earlier Vincent | New Vincent | Saved Zero |
|---|---:|---:|---:|
| Arithmetic | 0/40 supported | 40/40 | 40/40 |
| Containment evidence questions | 0/48 supported | 48/48 | 48/48 |
| Route discovery | 20/20 | 20/20 | 20/20 |

## Additional deterministic synthetic challenges

| Family | Passed |
|---|---:|
| Exact rational arithmetic, new expressions | 200/200 |
| Boolean deduction, refutation, ambiguity, inconsistency | 160/160 |
| Indirect contradiction and withdrawal, 30 episodes | 120/120 |
| Imported-document retrieval, positive and absent-token controls | 40/40 |
| Total | 520/520 |

These generated cases are repetitions of controlled families, not 520 unrelated open-world problems. Arithmetic reference uses Python Fraction, as does the evaluated engine for rational primitives. Separate unit tests compare reachability to a closure calculation on 100 randomized acyclic graphs, test 300 additional rational expressions and test persistence, isolation, input rejection, conflict and migration. The full unit suite contains 62 tests (47 existing and 15 new).

Reproduce: `python -m research.foundation_benchmark --out foundation-replay.json`. This output is deterministic and was compared byte-for-byte with `foundation-results.json`. `foundation-inputs.json` is the frozen comparison corpus. The previous benchmarks and raw results remain included.

## Limits and negative evidence

Initial implementation tests detected a parser bug that treated terminal punctuation as part of an identifier; it was corrected before the final run. The first benchmark execution also detected a shadowed variable, corrected before final results. Conflict quarantine is conservative and can discard useful edges, as documented in FOUNDATIONS.md. Evidence source independence is not inferred. Document retrieval was tested with a new synthetic corpus, not Zero's earlier 11 research queries; no score equivalence is claimed for retrieval. Open-ended scientific conversation and Zero's 256 acquired-instrument predictions are not comparable to this implementation. No full cognitive parity, novel planning algorithm, autonomous creativity, or AGI is established. No live external language model, Windows or remote CI run; browser rendering not exercised in this session. Local HTTP transport and session persistence are tested. No GitHub publication or merger.
