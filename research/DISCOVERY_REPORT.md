# Alternative formation research checkpoint

December 17, 2026. IX-Vincent 1.0.0. Bryce Lovell. Original Milestone 1 evidence retained separately in `REPORT.md` and `results.json`.

## Hypotheses and controls

1. Grounding an abstract operation from a learned compatibility rule can expose a plan that the original explicit-action planner cannot see, without changing the goal or declaring hypotheses available.
2. Minimax evidence selection can improve the coverage of correct held-out predictions compared with random selection of observations from the same available pool.
3. Missing features, exclusions, and inconsistent observations should prevent inappropriate generation, not manufacture success.

`discovery_benchmark.py` generates 160 synthetic hidden-rule worlds (one to three signed literals over five Boolean features). Six training contexts, twelve possible inquiry contexts and fourteen held-out contexts per world are disjoint. The oracle is a separately evaluated conjunction from the same hypothesis class, so correct selective prediction here is an in-class property, not a demonstration of open-world generalization. The active and random strategies both have at most four queries, with active stopping when no pool item discriminates the remaining rules. A separate ternary-pattern truth-table enumeration checks the initial version space on all 32 contexts in every world. A majority-label baseline uses only the initial six observations and never abstains; it is a weak descriptive control, not the principal comparison. The random strategy uses the identical learner and more observations overall. The benchmark is deterministic and developer-designed, not blinded or independently replicated.

| Strategy | Correct / 2240 | Wrong | Abstentions | Queries |
|---|---:|---:|---:|---:|
| Before inquiry | 1148 | 0 | 1092 | 0 |
| Active minimax | 2036 | 0 | 204 | 361 |
| Random inquiry | 1700 | 0 | 540 | 640 |
| Initial majority label | 1509 | 731 | 0 | 0 |

Active inquiry resolved 336 more held-out predictions than random (15 percentage points of the full set), with 279 fewer observations. No confident wrong answers occurred in these constructed in-class worlds. This is not a general error rate. The out-of-class XOR test shows that two positive examples can force a falsely unanimous rule: the learner incorrectly predicts the unobserved all-false context as positive, then withdraws when a counterexample arrives. This failure is important. Agreement inside a misspecified class cannot establish truth.

## End-to-end and regression

The resource-lab case begins with a 90-minute synthetic purchase plan. Vincent derives a new board/drawer pairing not listed in the original actions, generating a 17-minute **conditional** plan. The available plan remains 90 minutes. An ambiguous pairing distinguishes two rules; a supplied negative observation removes the incompatible rule. A contradictory observation on a supported pairing empties the version space and removes the generated plan. `tests/test_discovery.py` also checks 120 new complete-table worlds with five novel object identities each, multi-schema action composition, goal/resource preservation, exclusions, validation, and the chat/storage/HTTP interface. Complete tables test grounding to unseen identities, not learning from unseen contexts; the latter is measured in the disjoint held-out benchmark above.

The original 300-case planning benchmark and 32 tests are retained. The upgrade is deliberately complementary to IX-Zero: bounded relation formation and information acquisition for missing alternative actions, not a copy of Zero's code or a claim of capability parity. Ordinary free-form chat remains limited; the optional external language model remains mock-tested only. No action execution or real-world experimentation was performed.

Reproduce from the project root:

```powershell
python -m unittest discover -s tests -v
python -m research.benchmark --out replay.json
python -m research.discovery_benchmark --out discovery-replay.json
```

Compare the replay JSON objects to `research/results.json` and `research/discovery-results.json`. See the raw logs for local validation. No GitHub publication was performed.

## Local verification

47/47 unit tests passed (32 inherited, 15 added), including 120 randomized grounding scenarios and the inherited 400 forward-reference comparisons. Both benchmark outputs reproduced; discovery JSON was byte-identical and the original JSON was equal as parsed data. Package wheel build, Python compilation, JavaScript syntax, CLI and loopback HTTP tests passed. The Chromium browser smoke test remained blocked by administrator policy; live Ollama, Windows and remote CI were not tested. The previous Zero comparison harness was rerun and all outcome counts were unchanged (see `capability-regression-summary.json`); the new capability is measured by the dedicated discovery benchmark, not by pretending that unsupported Zero-specific tests now pass.
