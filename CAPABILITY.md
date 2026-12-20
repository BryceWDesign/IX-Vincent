# Cumulative capability formation

Session 9 adds a native executable capability library to IX-Vincent. A capability is a learned composition of bounded, pure vector operations. It is a new callable *composite*, not a newly invented primitive, external tool, arbitrary program, general cognitive architecture, or proof of AGI.

## What changes between learning stages?

1. Infer a program from training input/output receipts using a finite token grammar.
2. Compare the shortest fitting programs against disjoint, caller-supplied audit receipts. The audit does not fit, select or repair candidates. All shortest fitting candidates must predict every audit output exactly. A truncated search never promotes.
3. If a nonprimitive, nonduplicate expansion passes, select a reproducible witness (fewest primitive steps, then lexical token order within the shortest-token committee). Store it as a new callable token with its exact executable expansion, source-evidence SHA-256, direct parent IDs, and generation.
4. Later tasks can use that token or other previously acquired tokens in the same two-token search. A parent may be used twice; two independently acquired parents may be combined. The same token budget now spans longer primitive programs. This is an increase in *bounded search language*, not a new mathematical operation that could not be expressed over the base language.
5. If a subsequent externally obtained receipt contradicts an active capability, revoke it and every direct or transitive descendant that used it. Independently learned definitions remain available. No automatic repair or truth authentication is promised. Rebuilding the event log preserves the earlier reports as historical observations, not currently active forecasts.

The engine deduplicates exact primitive expansions, not semantic equivalence. Therefore a different expansion with an equivalent function may be learned. A stored token's parents are those of the selected witness, not every alternate derivation. Generation 1 has no acquired parent; generation (1 + \max(\text{parent generations})) follows acyclic chronological provenance. Report actual parent sets rather than inferring formation from answer accuracy alone.

## Native grammar and bounds

Input and output are length-preserving integer vectors of 1–16 elements with absolute values at most 1,000,000. An intermediate out of bound is undefined. The primitive vocabulary consists of absolute value, add one, adjacent difference (first element retained), double, cyclic neighbor sum, negation, prefix sum, reversal, left rotation and ascending sort. They are all designer-authored and independently implemented in the benchmark oracle for comparison.

The normal learner enumerates one- and two-token programs. Search is deterministic and uses exact primitive-expansion deduplication. The Python research interface supports raw search depth 1–8 with an encoding-attempt cap of 30,000, maximum expansion length 16, and optional nonpromotion/active-ID ablations. A complete raw four-token baseline tests 11,110 candidate encodings when all ten primitives are available. No unrestricted deep exhaustive search is implied.

A stage requires 2–32 training receipts, 1–32 audit receipts and up to 32 unlabeled queries. Each set has distinct inputs, with no overlap between sets. An empty audit is rejected. The library records at most eight promotions, even if some later become revoked, and the model may contain at most 16 events. No candidate Python code or external function can be supplied through the API.

Two prediction policies are reported:

- **Full:** all fitting candidates pass the audit and agree on the defined query output. Any contradiction or undefined output withholds the forecast.
- **Preferred:** all shortest-token fitting candidates pass the audit and agree on a defined query output. This may be wrong outside the audited sample.
- Both withhold if search was truncated. Promotion follows the preferred audit gate, not the less permissive full gate. Auditing is not an independent proof of generalization.

Work counters distinguish candidate encodings, distinct expanded programs, actual execution calls, primitive applications and vector elements processed in each phase. These do not measure wall time, memory or all overhead (e.g., sorting and grammar construction).

## CLI and chat

```sh
python -m vincent capability examples/capability_lab.json
```

Example stage envelope; the actual lab contains more evidence and three generations:

```json
{
  "capability_formation": {
    "events": [
      {
        "train": [
          {"input":[2,-3,5],"output":[3,0,5]},
          {"input":[-4,1,2,-3],"output":[-3,-2,0,-3]}
        ],
        "audit":[{"input":[0,4,-7,2],"output":[1,5,-2,0]}],
        "queries":[[6,-2,1]]
      }
    ]
  }
}
```

Use `capability lab` for the complete demonstration or `new capability library` for an empty ledger. Append a complete stage using `capability stage: JSON`. To view the library, type `list capabilities`. To execute a known active capability, use `capability apply: {"capability":"<id from library>","input":[4,-3,2]}`. This is a one-off nonmutating execution, not a claim of verified prediction. To challenge one, use `capability challenge: {"capability":"<id from library>","receipt":{"input":[2,3],"output":[3,99]}}`. A matching challenge preserves the capability. A contradicting challenge cascades through the recorded dependency graph. Unknown or inactive capability IDs are rejected.

The direct JSON model also permits events of the form `{"challenge":{...}}` and `{"apply":{...}}`. The complete ledger is persisted by the existing local conversation store. All observations remain declarations by the caller. Replaying the ledger cannot authenticate them.

## Research evidence

```sh
python -m research.capability_benchmark --out capability-replay.json
python -m research.capability_recombination --out recombination-replay.json
```

The result JSON files include complete observations, held-out outputs, selected witnesses, dependency sets, the baseline arms, counterexample results and work counters. See [Session 9 report](research/SESSION_9_REPORT.md). These are authored synthetic diagnostics with separate development/validation seeds, not an independent general intelligence test. They do not use IX-Zero code, pretrained models, external inference, or an externally provided target program. Earlier Vincent engines are preserved; this new vector composition library does not automatically synthesize with all earlier engines.
