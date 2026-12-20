# Milestone 1: controlled alternative planning

Date: 2026-12-17. Version: 1.0.0. Author: Bryce Lovell.

## Hypothesis

Given an explicit world model and an original goal, allowing valid alternative actions may improve reachability or modeled cost compared with a planner restricted to conventional actions. Backward regression should agree with an unrestricted forward uniform-cost reference on supported finite problems. This is a deliberately limited hypothesis, not evidence for general intelligence.

## Protocol

Twelve fixed pseudorandom seeds (1701–1712), five generated task families (routes, resource composition, multiple goals, reserve tradeoffs, unreachable tasks), five alternative conditions (available, more expensive, unconfirmed, excluded, missing resource). Total: 300 synthetic cases. Models vary in action structure and cost. These are developer-designed tasks, not blinded external benchmarks; conditions were intentionally constructed to test expected advantages and failures. The full forward reference is a separately implemented search direction sharing the same representation and action filtering; it is not an independently authored solver.

## Recorded outcomes

| Metric | Value |
|---|---:|
| Cases | 300 |
| Conventional-only solved | 240 |
| Vincent solved | 252 |
| Lower cost on jointly solved cases | 48 |
| Newly reachable | 12 |
| Equal cost | 192 |
| Both unsolved | 48 |
| Worse than conventional | 0 |
| Cheaper/newly reachable conditional hypotheses | 60 |
| Match to full forward reference | 300/300 |
| Total backward expansions | 985 |
| Total full-forward expansions | 999 |

The expansion reduction is small (~1.4%) in this selected suite. No universal speed or quality superiority over standard planning is demonstrated. The conventional baseline intentionally omits explicitly tagged alternatives; the unrestricted standard planner reaches the same costs. The main measured result is correctness and useful alternative-aware search under declared assumptions, not novelty of the algorithm or autonomous invention.

Separate randomized tests generate 200 small multi-effect models and compare both eligible-action settings (400 comparisons) against unrestricted forward search. These are deterministic developer-authored tests, separate from the 300 campaign records, not an AGI benchmark.

## Validation and limits

See `test-log.txt`, `browser-log.txt`, and raw `results.json`. The runtime is Python-only; the optional browser smoke script uses Playwright and Chromium. The browser navigation was blocked by the execution environment administrator policy, so end-to-end visual/browser interaction is not verified here. HTTP endpoints were tested using a real loopback server; JavaScript passed syntax checking. The local model adapter was tested with a mocked response only. Windows and remote CI were not executed. The license is adapted from the owner-approved evaluation strategy, not independent legal advice.

No persistent learning of new skills, autonomous knowledge acquisition, general natural-language competence, cross-domain transfer or real-world verification is demonstrated. The database retains conversation/model data, not a self-improving cognitive system. No IX-Zero or IX-Julius code has been modified. No publication to GitHub was performed.
