# Bounded relational alternative formation

Version remains **1.0.0**. This extension does not depend on IX-Zero, a language model, or network access. It is a symbolic alternative generator, not a general intelligence system.

## Representation

See `examples/resource_lab.json` for a complete runnable envelope. The top-level key is `discovery`; its contents are:

| Field | Meaning |
|---|---|
| `problem` | Original finite planning problem, as described in MODEL.md. |
| `objects` | List of unique `id`, `kind`, and Boolean `features` dictionaries. IDs and kinds are 1–24 letters/digits/underscores starting with a letter. |
| `schemas` | One to four supplied abstract operation schemas. Each selects `source_kind` and `target_kind`; all distinct object pairs of those kinds are considered. |

Each schema has `name`, `source_kind`, `target_kind`, `features` (e.g. `source.rigid`, `target.light`), `observations` (each with a complete Boolean `features` map and Boolean `success`), `requires`, `adds`, `removes` (fact templates using `{source}` and `{target}` placeholders), `cost` (positive integer), and `blocked` (explicit excluded `[source_id,target_id]` pairs). Features are static properties, not dynamic state facts. Observations are declarations about the schema in a feature context; their provenance, reliability and completeness are not independently established. Costs and transition effects are inputs, not discovered. No action code is executed.

## Algorithm

Enumerate every conjunction of zero to three signed literals over the declared Boolean features, plus an always-false rule. Retain exactly the rules agreeing with every observed outcome. For a complete new feature vector:

- unanimous positive: supported **inside the hypothesis class**;
- unanimous negative: contradicted inside the class;
- mixed: ambiguous;
- empty version space: inconsistent; generate no candidates for this schema.

Missing features cause a separate abstention. Explicit blocked pairs are excluded before scoring. A base action with the same add/delete effects that is marked excluded conservatively blocks matching generated effects (even when this might unnecessarily block a benign alternative). This is not a comprehensive real-world safety or authorization system. Never treat a supported rule as approval to act.

Ground supported pairings into new action instances with the supplied templates and cost. Every generated action is `unconfirmed`, never `available`; the original action model remains unchanged. Compare original and augmented plans using the existing backward solver and independent forward replay. Do not delete goals or waive prerequisites. The planner can combine multiple generated instances when their declared transitions permit it.

For ambiguous, complete, non-excluded candidates, rank inquiries by `min(positive_votes, negative_votes) / total_rules`. An answer to the top inquiry eliminates at least that fraction of the current rule set under the model assumptions. The engine does not actually perform an experiment; a new observation must be supplied explicitly. The selection is a greedy criterion, not a proof of global query optimality. It considers candidate pairings only and may miss informative contexts outside that pool.

## Bounds and failure modes

Eight features, 128 observations per schema, 24 objects, four schemas, 128 grounded pairings in total, 128 actions and 128 facts in the augmented planner. Limits produce explicit errors rather than silent truncation. Rule enumeration is bounded; planning can still reach its expansion limit. Contradictory labels or a relationship outside the hypothesis class may empty the rule space; partial data can also create false unanimity. The recorded XOR counterexample demonstrates this. The correct response to disagreement is not to weaken the goal or fabricate a rule. Feature selection and effect schema design remain human responsibilities.

No unrestricted conversational understanding, independent physical verification, learning of arbitrary primitive effects, unbounded self-improvement or cross-domain invention is claimed. The term 'alternative formation' refers precisely to new grounded action instances absent from the original action list. No integration with IX-Zero or IX-Julius is included.
