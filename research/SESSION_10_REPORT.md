# Session 10: final comparative evaluation and targeted factorization

**December 17, 2026 | IX-Vincent 1.0.0 | Bryce Lovell**

The planned bounded development campaign is complete. General parity with IX-Zero 10.0.0 is not established. This is a local candidate, not a publication or merger. Test engines run independently. No external model inference was used in these experiments. Zero is a separately supplied, verified external reference and is neither bundled nor a runtime dependency. The evidence distinguishes live matched tasks, a retrospective replay, targeted post-comparison experiments, and archived comparisons.

## 1. Reference and inherited evidence

The supplied Zero manifest verified 1,263 entries with zero errors. Its actual test run executed 733 tests: 729 passed, four optional PyTorch tests skipped in this environment. The Vincent Session 9 parent manifest had 227 entries. All retained CI result artifacts were checked against their replays; see the reproduction logs and parent continuity record. Vincent's test count is a regression indicator, not a cognitive score.

The supplied 443-record capability challenge consists of 40 arithmetic tasks, 48 evidence questions, 60 evidence-setup entries, 20 route tasks, eight open questions, 11 local research requests (eight originals and three rephrased), and 256 pair forecasts. Setup entries are not independently scoreable questions. Live common-task cross-checks:

| Scored group | Vincent | Zero |
|---|---:|---:|
| Historical arithmetic | 40/40 | 40/40 |
| Historical evidence | 48/48 | 48/48 |
| Historical route | 20/20 | 20/20 |
| Fresh arithmetic | 60/60 | 60/60 |
| Fresh evidence | 40/40 | 40/40 |
| Fresh routes | 60/60 | 60/60 |
| Total | 268/268 | 268/268 |
| Open prose in separate common harness | 12 unsupported | 12 unsupported |

The eight original open prompts were also issued and unsupported. The exact 11 local-research cases lack the original local artifact/contract needed for a faithful replay; they are unscored rather than recreated with different data. The 256 original pair results have archived correct responses and labels, but not a complete original calibration transcript. A separate live recreation used Zero's own anchor and pair acquisition on the same four seed identifiers: 256/256 native forecasts correct, 56/128 shifted correct (72 wrong), 61/128 blind correct (67 wrong), and 128/128 denied withheld. These are separate cloned simulated target episodes, not a replay of unseen physical worlds. Vincent does not implement Zero's equivalent active-port acquisition interface. The static factorization test below measures something related but different.

## 2. Public ARC-AGI-1 evaluation

The actual Zero v10 milestone-5 public evaluation command was rerun on 400 tasks (419 test grids). Its decompressed output SHA-256 exactly matched the supplied archive. Vincent's baseline and optional orientation representations were evaluated on the same public split. A task is exact only if all its test grids have correct outputs. Withheld predictions are not correct; no test label was used by the solver in an individual evaluation.

| Arm | Exact tasks /400 | Correct /419 grids | Withheld | Wrong |
|---|---:|---:|---:|---:|
| Vincent full (both representations) | 4 | 4 | 415 | 0 |
| Vincent preferred (both representations) | 5 | 5 | 414 | 0 |
| Zero native | 9 | 9 | 409 | 1 |
| Zero geometry | 11 | 11 | 408 | 0 |
| Zero fixed | 11 | 11 | 407 | 1 |
| Zero learned | 11 | 11 | 407 | 1 |
| Zero learned without library | 11 | 11 | 407 | 1 |

Four exact tasks are Vincent-only across all five tested Zero arms; one exact task overlaps all of them. This is evidence of complementary solved cases, not superior general abstraction or official benchmark performance. Public historical data, prior selection and unequal algorithms/budgets mean it is not a blind comparison.

## 3. Actual unfamiliar-world replay

All 288 held-out rows were matched by input state, action and expected transition against the actual Zero output (144 initial, 48 pre-detection, 48 post-detection, 48 recovery). Both preferred systems scored 144/144 initially; Vincent full scored 130 correct and withheld 14. Before detection both preferred systems got 1 correct and 47 wrong; Vincent full got 1 correct, 4 withheld, 43 wrong. After detection both withheld 48/48. Recovery both 48/48. Both goal plans achieved their simulated targets.

Zero acquired observations through 24 generated probes per action, six monitor observations, and 24 recovery queries. Vincent used selected legal pool probes (up to 32) plus a challenge. This is matched held-out forecasting, not a matched observation budget or a claim of equal active inquiry. The neutral record includes exact input and expected state. Both learned from simulated evidence.

## 4. Frozen direct comparison with bounded native search

The new protocol preceded its execution. Vincent entered as the unchanged Session 9 runtime. Zero's actual native search and audit interfaces were invoked in a separate process; expected held-out labels were never passed to either learner. Work grants measure engine-specific counters, not equal time. The exact recorded forecasts and errors are supplied in JSON.

| Fixed task and policy | Vincent correct / withheld / wrong | Zero correct / withheld / wrong |
|---|---:|---:|
| 30 numeric worlds, 240 test queries, preferred | 192 / 35 / 13 | 4 / 232 / 4 |
| Same, full consensus | 137 / 95 / 8 | 4 / 232 / 4 |
| 64 Boolean worlds, 384 queries, raw prior | 27 / 355 / 2 | tree 198 / 0 / 186 |
| Same, exact audit gate | 0 / 384 / 0 | tree 55 / 300 / 29 |
| Same, width-two table exact audit gate | not separately tested | 46 / 318 / 20 |
| Six raw bits, 256 queries, exact audit gate | 0 / 256 / 0 | tree and table both 0 / 256 / 0 |
| 20 authored capability chains, 68 stages, 544 queries | 544 / 0 / 0 | 16 / 528 / 0 |

The numeric task uses a 30,000 Zero candidate-input grant. Follow-up uses all same rows, 180,000 grant (13 correct, 216 withheld, 11 wrong), and separately the native transfer specialist at 100,000 work (15 correct, 224 withheld, 1 wrong). Vincent remains 192/35/13. The initial capability arm uses 60,000 grant; a follow-up 240,000 grant uses the first seed per family (10 chains, 34 stages, 272 queries). Vincent 272/272 correct; Zero 56/272 correct, 216 withheld. Both sensitivity comparisons had zero runner errors. These outcomes show that increasing the selected search budgets matters, but does not remove the observed gap on these particular tasks. They are not limits on Zero's other approaches.

The capability curricula were authored for Vincent's own bounded vector grammar, and direct comparison is correspondingly biased. Zero's actual native learner, audit and retained library were exercised. Audit labels were registered under two simulated roots from the *same oracle*, not two independent physical sources. The results accordingly do not establish general self-improvement or general capability-learning superiority. Session 9 separately recorded 640/640 final-stage predictions versus 192/640 with later capabilities removed, a conditional effect of retained composition under that authored grammar.

Earlier archived comparisons also remain in the repository: on 216 historical numeric tasks Vincent preferred 175 correct versus archived Zero 167; 48 nonnumeric queries are not supported by Vincent (archived Zero withheld). Historical transfer comparison had Vincent adaptive 749/960 versus Zero archived 624/960, but the pure abstract arm 425 and composition arm 605, different eligible mappings and different learner grammars. These are not live matched compute-budget superiority claims.

## 5. Targeted intervention: discover hidden partitions

The original failed raw-pair comparison motivated independent implementation of a finite latent partition search. See FACTORIZATION.md. A post-hoc replay of the 256 original raw-pair queries went from all withheld by the old Vincent arm to 256 correct and zero wrong with the new audited factorization. This is not a blind validation. A separate fresh protocol shuffled the hidden channel map in eight seeds for each of six profiles. All stable cases use 32 training, 16 audit, 16 test rows. No local labels or partition hints were given to the learner. The audit gate is the same exact-match gate for all listed arms.

| Fresh profile | Audited Vincent new: correct/withheld/wrong | Audited Zero raw tree | Audited Zero raw table |
|---|---:|---:|---:|
| Gated XOR | 128/0/0 | 0/128/0 | 0/128/0 |
| Swapped gated XOR | 128/0/0 | 0/128/0 | 0/128/0 |
| Gated AND | 32/96/0 | 16/112/0 | 0/128/0 |
| Gated OR | 48/80/0 | 0/128/0 | 0/128/0 |
| Random truth table | 0/128/0 | 0/128/0 | 0/128/0 |
| Coherent hidden shift | 0/0/128 | 16/96/16 | 0/128/0 |

Total for four stable families: new Vincent 336 correct, 176 withheld, zero wrong across 512 predictions. Its old numeric arm withheld all 512. The native Zero tree and table are static raw-input arms, NOT Zero's active probe learner. Sparse 16-training variants did not pass the audit for any of the six profiles. Negative control: a law deliberately flipped in the held-out joint condition was incorrectly predicted 128/128 by ordinary Vincent audit. The gate validated only observations from a biased region. No physical or general sensing claim is made.

### Coverage-based safeguard

A second original addition explicitly checks whether low-order channel combinations present in the test input have been observed, without access to test labels. The default lab checks through order three. Fresh within-slot scenarios showed 176 correct and 16 withheld stable, 192 withheld pair shift, 96 correct and 96 withheld triple shift; coverage did not improve those outcomes. Four-channel shift remained 132 correct, 16 withheld and **44 wrong**. Additional cross-slot pair and triple campaigns separated previously missed interactions: the original audit admitted 192 wrong on pair shift and 88 wrong on triple shift. Coverage withheld all 280 of those wrong forecasts while retaining the 88 correct triple forecasts. This is controlled evidence of a safeguard, not comprehensive out-of-distribution detection. Fully covered low-order marginals are not proof of a stable joint law.

## 6. Reproduction

From the candidate root:

```powershell
python -m unittest discover -s tests -v
python -m research.replay_suite
python -m research.factorization_coverage --out coverage.json
python -m research.factorization_coverage --protocol research/factorization_coverage_cross_protocol.json --out cross.json
```

For optional external comparisons, replace the paths with your separately obtained *exact* Zero 10.0.0 tree and capability challenge JSON. The candidate does not include these external inputs or install Zero.

```powershell
python -m research.replay_suite --zero PATH_TO_ZERO
python -m research.final_comparison --zero PATH_TO_ZERO --challenge PATH_TO_CHALLENGE_JSON --out direct.json
python -m research.final_budget_sensitivity --zero PATH_TO_ZERO --kind numeric --out numeric.json
python -m research.final_budget_sensitivity --zero PATH_TO_ZERO --kind capability --out capability.json
python -m research.factorization_benchmark --zero PATH_TO_ZERO --out factorization.json
```

From the verified separate Zero root, run:

```powershell
python -m ix_zero.lifecycle_arc_v10 results/v10_m1/campaign.json.gz --limit 400 --out ZERO_LIVE_ARC.json.gz
python tools/continuous_world_replay.py --out ZERO_LIVE_WORLD.json
```

Then from Vincent:

```powershell
python -m research.final_arc_comparison --zero-live ZERO_LIVE_ARC.json.gz --zero-archive PATH_TO_ZERO/results/v10_m5/arc.json.gz --out arc.json
python -m research.final_world_comparison --zero-live ZERO_LIVE_WORLD.json --out world.json
```

The data, declared evaluation protocols, direct comparison scripts, row-level forecasts, external release integrity and test logs are included. The initial comparison and the follow-on factorization were each rerun byte-for-byte. The final regression run passed 329 unit tests. All 29 recorded evidence replays (28 standalone and one separate Zero common-task harness) were byte-identical. The final standalone CI comparison includes the two coverage benchmarks. Native browser HTTP integration and JavaScript syntax checks passed; visual Playwright launch failed because the environment lacks the Chromium binary targeted by its installed launcher. A full visual browser smoke test was not completed. Windows CI is configured but not executed in this local environment. No published third-party score, official external AGI validation, or independently authenticated physical observations are represented by these results.

## 7. Conclusion

Vincent demonstrates its own alternative formation, representation search, composition and revision mechanisms. It matches Zero on the common structured tasks and historical preferred world forecasts, differs on public spatial tasks, and has a useful independent finite factorization method. It still lacks a comparable active-port acquisition lifecycle, unrestricted language understanding, broad cross-domain abstraction, and robust detection of coherent hidden shifts. Its open prose interface requires explicit supported commands or structured models. Zero also has limitations, including the actual shifted-pair failures. General parity is unresolved; no general AGI demonstration, merger, or GitHub publication occurred. This report does not turn the numerical test count into an AGI rating.
