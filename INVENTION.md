# Inventive reasoning (development session 2 of 4)

Session 2 extends the independent planner in two directions: relational transfer of observed transitions and review of optional goal conditions. Both use explicitly supplied finite, fictional or benign research models. Neither executes any real-world action.

## 1. Transfer an observed transition rather than a supplied action

The transfer envelope contains a base `problem`, a `target` scene and up to six `episodes`. Each scene contains 1–8 unique entity identifiers and up to 64 directed relation triples `[entity, predicate, entity]`. An episode has an `id`, its `scene`, two local state snapshots `before` and `after` (lists of `[predicate, entity]` pairs), and a `target_cost` estimate supplied by the model author. Predicates must have the same meaning in both domains; entity names need not match. Example:

```json
{
  "transfer": {
    "problem": {
      "initial": ["ready:cart", "empty:crate"],
      "goal": ["filled:crate"],
      "unit": "hypothetical minutes",
      "actions": [{"name":"Order filled crate","requires":[],"adds":["filled:crate"],"removes":[],"cost":90,"conventional":true,"status":"available"}]
    },
    "target": {"entities":["cart","crate"],"relations":[["cart","fits","crate"]]},
    "episodes": [{"id":"prior_transfer","scene":{"entities":["tray","box"],"relations":[["tray","fits","box"]]},"before":[["ready","tray"],["empty","box"]],"after":[["ready","tray"],["filled","box"]],"target_cost":12}]
  }
}
```

The target initially has no 12-minute action. Vincent finds injective maps from source entities to target entities using directed positive relation constraints. It constructs candidate preconditions from all source `before` facts, additions from `after - before`, and deletions from `before - after`, translating entities through each mapping. Snapshots are declared complete for the local dynamic predicates being modeled: omission in the after snapshot implies deletion. Other target facts are unaffected. This is a conservative positive-precondition abstraction, not identification of minimal causal prerequisites or proof of a physical intervention. Source observations and target costs are supplied, not independently verified or learned.

Candidate domains are pruned by relation incidence; partial maps must preserve every relation whose endpoints are assigned. All remaining mappings are enumerated (shared 60,000 visited-node budget). Negative relations are not represented and extra target relations do not invalidate a positive match. An episode generates a transition only when enumeration is complete and every matching map implies the same exact grounded transition. Different maps yielding the same transition are permitted. If maps imply different transitions, the engine withholds the proposal. A limit is not proof of agreement or absence. Every generated action remains `unconfirmed`, and the original model is not mutated. Original exclusions with identical add/remove effects block transfer; this narrow equivalence check is not a general safety or permission verifier. Costs are target estimates, not measured or transferred durations. Multiple inferred actions may be composed through the existing backward planner and checked by forward replay.

**Known failure:** structurally identical scenes may have different causal behavior. Even a unique mapping cannot establish physical compatibility. A newly declared exclusion can withdraw a candidate; it is not independent detection of the omitted physical property. The engine cannot invent predicate meanings, discover arbitrary causal mechanisms, or transfer across domains without a common relational representation.

## 2. Review assumptions without weakening the required objective

`{"assumption_review":{"problem":...,"soft_goals":["printed","bound"]}}` enumerates subsets of at most five explicitly optional positive endpoint conditions. Every search retains all original goal facts, action prerequisites, eligibility rules and exclusions. It uses available actions only. The Pareto frontier retains alternatives that cannot be dominated by another alternative with a superset of the preferences and equal or lower additive cost. It does not automatically accept a relaxation, silently edit the original model, or remove physical constraints. The per-search cap is 2,000 expanded nodes and the shared cap is 20,000. If any search is incomplete, the result flags the frontier as potentially incomplete. A missing solution cannot be interpreted as impossibility when a cap was reached.

Example: the required outcome is receipt of a document. An explicitly optional printed/bound format costs more than a digital delivery. Vincent proposes tradeoffs rather than making a new user objective.

## 3. Interfaces

```powershell
python -m vincent transfer examples/analogy_lab.json
python -m vincent assumptions examples/assumption_lab.json
python -m research.invention_benchmark --out replay.json
```

Browser chat: use **Transfer a prior solution** (`analogy lab`) or **Question optional requirements** (`assumption lab`). Edit the JSON in the model panel for new structured cases. Ask `why`, `solve`, or `alternatives` to review the current model. Chat cannot promote generated hypotheses. Full natural-language problem reconstruction is still not implemented. No LLM, Zero integration or external services are required for these mechanisms.
