# Session 4 of 4: conversation and comparative assessment

## Scope and outcome

Version 1.0.0 is retained. Session 4 adds a controlled-English, persistent native dialogue, staging and activation of models without JSON, exact contextual arithmetic, explicit evidence revision, source-domain instrument retention and a finite counterfactual resource frontier. No Zero source or model weights are incorporated. The optional model adapter is not needed for these tests. The goal is not to claim unrestricted conversation or general intelligence.

## Executed dialogue benchmark

| Group | Passed | Cases |
|---|---:|---:|
| Multi-turn planning and status revision | 60 | 60 |
| Minimum counterfactual resource sets | 80 | 80 |
| Contextual exact arithmetic | 40 | 40 |
| Contextual evidence revision | 30 | 30 |
| Unsupported-prose negative controls | 8 | 8 |
| Total | 218 | 218 |

The planning cases use generated costs, identifiers and user-declared conditions. The counterfactual reference enumerates the same candidate subsets with independent forward search instead of backward regression. Negative controls count an explicit unsupported response with unchanged active model as the expected behavior, not as a solved creative problem. These are developer-authored synthetic scenarios, not independent or standardized AGI benchmarks. See `dialogue-results.json` for every input, output and expected result.

## Live comparison against IX-Zero v10.0.0

The supplied external Zero source archive was extracted into a separate temporary directory. The harness invoked its own `ResearchWorkspace.execute` in an isolated Python subprocess, without modifying Zero or including its implementation in the Vincent runtime. The source-tree fingerprint and raw responses are recorded in `zero-comparison-results.json` (179 Python files). The comparison was repeated, producing byte-identical JSON.

| Common task | Cases | Vincent | Zero |
|---|---:|---:|---:|
| Earlier arithmetic | 40 | 40 | 40 |
| Earlier containment evidence status | 48 | 48 | 48 |
| Earlier unweighted route tasks | 20 | 20 | 20 |
| Fresh arithmetic | 60 | 60 | 60 |
| Fresh unweighted directed route tasks | 60 | 60 | 60 |
| Fresh containment evidence and retraction | 40 | 40 | 40 |
| Total scored | 268 | 268 | 268 |

The prior tasks were executed against both implementations again; they are not fresh holdouts for Vincent. New arithmetic uses exact rational references, new graph tasks use a breadth-first oracle with path replay, and fresh evidence scenarios use explicit positive links, contradictions and withdrawals. Historical evidence scoring compares supported versus withheld status; conflict and unknown are both conservatively withheld when the prior expected answer is withheld. Fresh positive evidence responses also require the correct Boolean value, and the negative controls require the designated contradiction or unknown status. Neither system is assumed to authenticate evidence. Twelve additional open prose questions were submitted to both native interfaces and were unsupported in all twelve cases for both. They are not part of the 268 scored tasks. Zero's 256 earlier v10 instrument lifecycle predictions, grid and structural-learning mechanisms are not directly equivalent to Vincent's finite Boolean learner and remain outside this comparison. Vincent's counterfactual and dialogue experiments do not establish superiority over Zero on an equivalent task. No standardized AGI evaluation was performed.

## Reproduction

```
python -m unittest discover -s tests -v
python -m research.dialogue_benchmark --out dialogue-replay.json
python -m research.compare_zero --zero /path/to/separate/IX-Zero-main --out comparison-replay.json
```

The last command is optional and requires a separately obtained compatible Zero tree. It is not a runtime dependency and not part of standalone CI. The seven Vincent-only benchmark outputs reproduced byte-for-byte locally; CI compares parsed JSON for platform-independent line endings. The live comparison also reproduced byte-for-byte. Automated tests: 112 total, including 95 inherited and 17 additional. Package wheel build, Python compilation, JavaScript syntax and live HTTP dialogue passed. The browser smoke test was attempted but the environment refused navigation to localhost (ERR_BLOCKED_BY_ADMINISTRATOR), so rendered UI and interaction are unverified. Windows and remote CI were not run. No live local LLM test was performed.

## Scientific assessment

The four planned local development sessions have been completed as bounded implementations. The core shared benchmark gap has closed on these selected tasks, but full cognitive parity is not established. The earlier out-of-grammar prediction errors remain part of the record; the new conversational mechanisms do not cure them. A system that refuses unsupported prose is not an unrestricted conversational AI. Meaningful future work would require genuinely unfamiliar domains, independently designed benchmarks, richer representation acquisition, and natural-language grounding that is independently testable. No IX-Julius integration or GitHub publication is authorized by this checkpoint.
