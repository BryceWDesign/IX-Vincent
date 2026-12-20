# Session 7: unfamiliar-world learning and hidden history

Vincent has two native, deliberately bounded models of unknown dynamics. The environment owns the laws and the observed responses. Neither model accesses a hidden simulator, a language model, or external inference. A user or independent evaluator supplies observations, not the law. The mechanisms are original bounded implementations, not evidence of general intelligence.

## Relational world interaction

    python -m vincent world examples/world_lab.json

In chat select "Learn an unfamiliar world" or type world lab, new world, or corroborated world. Use the editable model panel for a full JSON envelope:

    {"world":{"receipts":[{"state":{"a":{"x":5},"b":{"x":1}},"action":["a","nex","b"],"observed":{"a":{"x":5},"b":{"x":5}}}],"queries":[{"state":{"u":{"x":2},"v":{"x":8}},"action":["u","nex","v"]}],"eligible":[]}}

Commands:

- world observe: followed by a JSON receipt (state, action, observed).
- world predict: followed by a JSON query (state, action only). Does not change the active model.
- world plan: followed by JSON with start, goal (partial state), optional policy (full/preferred), max_depth and state_budget. Does not execute an action or modify the learner.
- what should I test? reports the suggested index of the supplied unlabeled eligible input pool.
- A model may set change_policy to corroborated to use the optional alternative below; immediate is the default and is the policy used in the primary historical replay.

The envelope contains chronological evidence, not serialized trusted models. The native runtime reconstructs all epochs deterministically when loading it. An action is the triple [actor, opaque token, target]; labels have no supplied meanings. Each state consists of 2–12 named entities, identical schemas of 1–4 named integer fields, and values bounded by ±1,000,000. Actor and target must differ and exist. Entity or field inventory cannot change in a receipt. Other entities are distractors: the relational contract says only actor/target fields may change. Unknown fields, changed distractors, incompatible schemas and unsupported expressions may invalidate model formation. Up to 80 receipts per epoch and 960 chronological ledger entries, 64 prediction queries, and 192 unlabeled eligible inputs from one token. Exact duplicate current receipts do not increase evidence count. The gate of three distinct accumulated receipts is not a proof of independence or truth.

### Inverse discovery and inquiry

Encode actor and target pre-state fields in a deterministic positional vector. For each destination field independently, construct candidates:

    destination after = expression(prestate) if guard(prestate) else destination before

Primitive expressions are field reference, constant -1/0/1, negation, unit decrement/increment, pairwise sum, difference, min, max, and absolute distance. Guards include always, pairwise order/equality/inequality and comparison to zero. All updates read the **same pre-state** and are applied synchronously, so swaps and simultaneous effects emerge from the demonstrations rather than from predefined action-token interpretations. A changed destination must be inside a candidate guard's true mask, and the expression must exactly fit every observed guarded output. Bitmask filtering removes incompatible candidates across all receipts in the active epoch. The factorized product of destination candidate sets avoids building every combined program; no output independence beyond this declared synchronous assignment grammar is assumed.

The complete fitting alternatives are retained for each destination. Full consensus predicts a state only if every candidate for every destination agrees and the output is within bounds. Preferred makes a separate shorter-witness proposal using explicitly authored complexity costs. Full consensus remains conditional on the grammar and trustworthy observations; preferred is not a verified rule. Plans use bounded breadth-first search over inferred transitions, not access to a true environment; full/ preferred scope is recorded. Search is at most four steps and 20,000 attempted actions. A simulated plan is a proposal, not executed.

For inquiry, the model ranks supplied unlabeled inputs using disagreement over an at-most-80-candidate deterministic committee per destination, including short witnesses and evenly spaced longer alternatives. The disagreement statistic is the normalized fraction of ordered candidate pairs that differ, summed over fields. It is not a calibrated probability, and no claim is made that it is optimal or target-specific. Committee sampling is solely for inquiry; prediction uses the complete candidate banks. If no candidate fits, a legal first pool input is suggested, but repetition cannot guarantee representation discovery.

### Change detection and recovery

For the immediate policy, a new independently obtained declared receipt is checked against the *entire* fitting product, not merely one preferred forecast. Once the previous epoch has at least three receipts, an incompatible receipt retires that token's old evidence, marks a suspected change, and starts an epoch under the same name. Until at least three current receipts are accumulated, predictions are withheld. Other token banks retain their evidence. Retired evidence remains in the chronology. New compatible receipts refine the model. The mechanism cannot know the real cause: a changed law, erroneous receipt or insufficient grammar may look identical. One false receipt can cause irreversible loss of useful predictions in this basic policy.

The optional corroborated policy quarantines the action immediately, retaining the old model while collecting a shadow epoch. It restores the old candidate bank only when three distinct compatible inputs and exactly one distinct incompatible input are present and the combined old/compatible evidence is jointly consistent. It adopts a candidate new epoch only with at least three distinct inputs including at least two incompatible with the old bank, and a jointly fitting shadow model. Conflicting reports on the same input do not support independent corroboration. Up to 16 pending receipts per token; otherwise create a new world or resolve the evidence explicitly. Pending predictions are withheld. The decision flags do not authenticate sources. Correlated or coherent false input can still induce an entirely wrong law, and subtle changes can require more evidence. The optional policy is tested separately and is not retroactively applied to the archived comparison.

## Temporal representation discovery

    python -m vincent history examples/history_lab.json

In chat select "Reconstruct hidden history" or type history lab or new history:

    history observe: {"actions":["t","r","t","r"],"outputs":[0,1,0,0]}
    history predict: ["t","t","t","r"]
    history audit: {"actions":["r","t","r"],"outputs":[0,0,1]}

A trace is a sequence from an explicit reset; output integers are externally observed. The history envelope contains traces, queries (action sequences only), eligible (unlabeled trace sequences), optional audit traces, max_states and search_limit. Limits: 32 traces, 1–24 actions per trace, 256 prefix-tree nodes, 1–5 latent states, 1–300,000 search steps, at most 4,096 partial model witnesses before a search-limit return. The default is four states and 60,000 steps.

Construct a labeled prefix tree. Identical reset prefixes must have identical responses, regardless of which receipt contains the prefix. Then constrain node-to-state assignments in breadth-first prefix order:

    (latent state, action) -> (next latent state, response)

If a transition is already assigned, its response and destination must be consistent; otherwise explore canonical state IDs in order of first creation. Search increasing state counts, exhausting all canonical consistent assignments at the first feasible count. This is a minimum-state **partial** deterministic transducer, learned from evidence with no supplied hidden states. Unknown transitions are not fabricated. Prediction requires every retained minimal transducer to provide the same complete response sequence. A cap hit withholds all learned predictions, even if some witnesses were found. Minimum-state choice may be wrong; larger models may also explain evidence. The one-state control uses the same search, but cannot encode history-dependent responses.

A candidate inquiry trace is ranked by the fraction of partial models with unknown complete response and the pair-disagreement statistic; acquisition requires the evaluator to return a new observed trace. This policy is a heuristic and can tie or select a noninformative trace. Held-out audit never fits a transition; reject candidates if any known audit prefix response disagrees, leave undefined transitions unknown. If no compatible candidate or a consensus contradiction exists, withdraw the primary forecasts and keep their pre-audit values. Audit seals the training epoch via chat. No-reset histories, false observations and true state counts beyond the limit remain unresolved.

## Evidence

See research/SESSION_7_REPORT.md. The historical replay uses neutral input, pool and output records from Zero's supplied v7 world test (including archived predictions), not any Zero implementation. The history campaign is a separate authored control, not a new official AGI test or a direct matched comparison against all Zero v10 cognition. The separate previous spatial, numerical, dialogue and planning campaigns remain intact.
