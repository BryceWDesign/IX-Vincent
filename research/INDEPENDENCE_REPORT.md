# Session 3: cognitive independence experiments

## Protocol

`python -m research.independence_benchmark --out independence-replay.json` reproduces the recorded JSON. Seed 831709; Python standard library only. All worlds are synthetic. The code defines explicit oracle functions separately from the learner; no oracle is passed into `investigate`. The bounded `experiment` callback returns labels only for requested eligible inputs. All test coordinates are disjoint from training and eligible inquiry sets. The objective-focused method receives test coordinates but never their labels during inquiry; this is goal-conditioned (transductive) evaluation, not a blind inductive test. Random and split-based baselines use the identical grammar, observations and maximum query budget. No claim of superiority to every possible active-learning policy.

## Goal-focused experimentation

240 four-channel worlds, six law families, 40 per family; three initial observations, seven eligible rows, six held-out rows per world. At most four new labels per world. 1,440 held-out predictions per strategy.

| Method | Correct | Incorrect | Abstained | New labels |
|---|---:|---:|---:|---:|
| Initial | 0 | 0 | 1440 | 0 |
| Random | 218 | 0 | 1222 | 960 |
| Maximum worst-case hypothesis elimination | 168 | 0 | 1272 | 960 |
| Objective-focused expected resolution | 338 | 0 | 1102 | 959 |

The initial maximum-elimination strategy underperformed random by 50 correct predictions. Goal-focused selection improved by 120 versus random and 170 versus maximum elimination. These are results on the same development campaign used to formulate the improved strategy, not an untouched external benchmark; a second campaign below freezes the policy and uses new families and seeds. Correct predictions remain a minority of all requests (23.47% for focused); abstentions are not successes. The narrow primary representation was refuted in 237/240 worlds after the maximum-elimination inquiry sequence. The learner can diagnose an inadequate view and search a richer supplied language, but cannot invent a new primitive language or discover missing sensors.

## Post-development validation

The selection policy was left unchanged for a separate campaign with seed 617043 and four new synthetic law families (120 worlds, 720 held-out predictions per strategy, 480 inquiries each). Random resolved 70, maximum elimination 78, and objective-focused inquiry 126; no incorrect in-class predictions. Remaining requests abstained (650, 642 and 594 respectively). This reproduces the direction of the effect on new synthetic inputs but is not a third-party evaluation. All methods share the grammar; focus receives unlabeled test coordinates. Reproduce with `python -m research.independence_validation --out independence-validation-replay.json`.

## Acquiring and reusing expressions

100 three-channel source worlds, each with a reserved audit row. Starting from two observations, up to five additional eligible labels are obtained. The learner issues 58 audited instruments; 42 do not meet the acquisition gate. For each acquired expression, a renamed/reordered four-channel target is generated with one extra nuisance channel. A stable target retains the original law; a changed target XORs the original law with the new channel. The explicit mapping is supplied, not learned. One initially consistent observation is provided; the transfer is unverified. Eventually the target receives 15 training observations and one disjoint audit observation, independently of source predictions.

| Target law | Cases | Prior mistakes over all early predictions | Ultimately verified | Rejected |
|---|---:|---:|---:|---:|
| Stable | 58 | 0 | 58 | 0 |
| Changed | 58 | 464 | 0 | 58 |

All 58 changed-law priors initially appear consistent; each would be wrong on half the 16 possible inputs. The program exposes them as unverified, never as target knowledge. No evidence that reuse reduces target inquiry cost, no learned channel mapping, and no claim of cumulative capability growth across unrelated domains. The tests do not reproduce Zero's acquired-instrument benchmarks; different mechanisms and protocols are involved.

## Out-of-grammar controls

40 complete random Boolean truth tables outside the three-operator grammar were rejected. In 80 additional out-of-grammar worlds with nine observations and seven held-out rows, the initial learner returned 114 correct, **101 incorrect**, and 345 abstentions out of 560 predictions. An audit contradicted inferred answers in 39 worlds, causing withdrawal. No instrument was issued for any of the 80 worlds. This demonstrates that unanimity inside a misspecified grammar is not reliable evidence of real-world truth. When the full grammar fails, Vincent reports the limitation rather than discovering an unrestricted replacement language.

## Verification

The automated tests include an independent tuple-valued grammar enumerator, expression replay, audit isolation, malformed inputs, budget/eligibility controls, focus-scoring reference, transfer checks, and persistent chat. Earlier benchmarks and source files are preserved except for interface wiring, documentation and a SQLite connection cleanup. The new mechanism operates independently of Zero or external language models. It is a bounded research result, not AGI or overall cognitive parity.
