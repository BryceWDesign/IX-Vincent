# Model and algorithm specification

A problem consists of a finite set of Boolean facts, an initial set S, a nonempty positive goal G, and actions with positive preconditions P, add effects A, delete effects D and positive integer cost. A and D must be disjoint. No variables, negative preconditions, probabilities, numeric state variables, time-dependent transitions or concurrent actions are implemented. Facts absent from a state are false in the model; this is a closed-world assumption, not a statement about the outside world.

```json
{
  "initial": ["at_A", "truck"],
  "goal": ["at_B"],
  "unit": "minutes",
  "actions": [
    {"name":"Drive ordinary road","requires":["at_A"],"adds":["at_B"],"removes":["at_A"],"cost":240,"conventional":true,"status":"available"},
    {"name":"Consider trail","requires":["at_A","truck"],"adds":["at_B"],"removes":["at_A"],"cost":40,"conventional":false,"status":"unconfirmed"}
  ]
}
```

Action names must be unique. Each fact is a short identifier. At most 128 unique facts, 128 actions, 1,000,000 cost units per action, and 20,000 expanded nodes per search. Costs are additive and share a single unit. They do not represent multiple competing objectives.

## Three searches

- Conventional baseline: forward uniform-cost search over available conventional actions.
- Vincent: backward uniform-cost search over all available actions. Regress a goal set R through an action only when A intersects R and D does not intersect R. Predecessor requirements are `(R - A) | P`. Stop when the initial state satisfies the residual requirements. Reverse the selected sequence, then independently replay it forward.
- Conditional analysis: same regression, also allowing unconfirmed actions. A cheaper conditional solution is separately identified, never promoted to an available plan. Excluded actions cannot participate. Equal-cost hypotheses are not reported as improvements. A conditional search limit is exposed separately.

Forward replay checks action eligibility, prerequisites, transition effects, final original goals and cumulative cost. Within these finite model assumptions and absent the expansion limit, uniform-cost search returns minimum additive cost. Search failure after exhausting the frontier is `unreachable`; reaching the expansion cap is `limit`, not proof of impossibility. State-space growth can be exponential. A goal may be already satisfied at zero cost.

## Status semantics

`available`: declared usable by the model author, not externally verified. `unconfirmed`: hypothetical, requiring separate review; `excluded`: disallowed in the supplied model. Conventional is an action-class flag; it is not a safety label. All facts and cost estimates remain model inputs. The software does not validate real-world permissions or safe operation, and is not suitable for consequential autonomous use.

A real-world solution requires independent verification of the model itself. The software provides only modeled feasibility and cost comparisons. No action execution, web access, filesystem tools, autonomous external API calls or self-modification are part of the planner.

## Alternative formation extension

The original planning format and solver are unchanged. A separate discovery envelope is documented in [DISCOVERY.md](DISCOVERY.md). It augments a planning model only with conditional generated actions; learned feature compatibility cannot make an action available.

## Cognitive foundations extension

See [FOUNDATIONS.md](FOUNDATIONS.md) for the separate bounded arithmetic, propositional deduction, containment evidence, text retrieval and per-session context interfaces. These do not silently mutate the planning model.

## Inventive reasoning extension

See [INVENTION.md](INVENTION.md) for bounded structural episode transfer and explicit optional-goal review. The core planning semantics remain unchanged. Candidate transitions are hypotheses, not verified interventions.

## Cognitive independence extension

See [INDEPENDENCE.md](INDEPENDENCE.md) for bounded Boolean expression synthesis, primary-representation diagnosis, objective-focused inquiry and audited expression reuse. It uses a separate model and does not promote hypothetical actions to available.
