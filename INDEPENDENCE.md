# Cognitive independence (Session 3)

A separate finite Boolean representation experiment, not a general scientific or language learner. No Zero implementation or weights are used. All input channels, possible binary values, and operator grammar are designer-specified. Vincent constructs expressions, not new sensor channels or fundamental operators.

## Model

Run `python -m vincent independence examples/independence_lab.json` or select **Reconstruct a model** in local chat.

The `independence` object accepts:

- `channels`: 1–4 distinct identifiers; fixed order defines the bits in each row.
- `primary`: nonempty subset of channels representing the original narrow view.
- `observations`: distinct rows `{"x":[0,1,0],"y":1}` with binary labels.
- `eligible`: optional distinct rows where the caller may obtain additional observations; defaults to the complete binary domain. Existing observations and reserved audit rows are excluded from inquiry.
- `focus`: optional distinct unlabeled rows representing the questions the caller wishes to resolve.
- `audit`: optional independent, disjoint observations; used only for evaluation and withdrawal, not synthesis or query ranking. This software cannot authenticate their independence or truth.

The engine enumerates Boolean expressions with at most three operators (`not`, `and`, `or`, `xor`) over declared input variables and constants. It retains one minimum-cost witness per distinct truth function on the complete domain. The grammar contains 4, 16, 171 and 845 distinct functions for one through four channels, respectively. It diagnoses a primary-only representation as impossible if the same projected input has conflicting labels. The primary-only diagnosis is valid even for unrestricted Boolean functions of those primary variables.

Full-grammar survivors are computed from training observations regardless of whether the primary view is refuted. A prediction is issued only when the surviving truth functions agree; no result is issued if they disagree or all are refuted. This is conditional on the declared grammar, not a universal confidence guarantee. If a held-out audit contradicts a prediction, inferred labels are withdrawn and no instrument is issued. Observed labels are not independently verified by the program.

`next_inquiry` chooses an eligible disagreement row. By default it maximizes the minimum number of hypotheses eliminated. If `focus` is supplied, it instead maximizes expected resolved focus rows under uniform weighting of distinct surviving functions, using minimum elimination as a tiebreaker. This weighting is an explicit heuristic, not a calibrated probability. The `experiment(model, observer, budget)` API implements a bounded observational feedback loop, with an explicitly provided Python callback and at most 16 queries. It is used with synthetic test oracles; the browser never invokes external tools or actions. The caller must independently obtain labels. In chat use `sample: 0,1,0 = 1` (synthetic example only) or edit the model. Chat persists the model and observations per conversation.

## Instrument acquisition and reuse

An instrument consists of ordered channel names and a validated Boolean expression AST. No arbitrary Python or generated executable text is evaluated. A unique surviving function is necessary but not sufficient: the audit must be nonempty, agree with the inferred function, and cover all unobserved rows of the finite domain. This intentionally conservative gate is not evidence of generalization beyond that domain. It can fail when even one remaining row cannot be resolved from training.

An instrument can be exported from the CLI JSON or chat report. To reuse it in a target, add top-level `reuse_instrument` (the serialized object) and `channel_mapping` (a source-channel to target-channel injective mapping) alongside the new `independence` model. The target may contain additional channels. The prior is evaluated, compared with target evidence and independently inferred target predictions, and kept unverified or rejected. It becomes `verified_within_target_domain` only when the independently acquired target instrument and all domain predictions agree. Prior predictions are not merged into the target observations or treated as truth. Imported instruments are untrusted expressions; their origin is not authenticated. The tool does not automatically retain them across unrelated sessions or acquire new operator grammars.

## Limitations

Noise, incomplete inputs, changing relationships, semantic mismatches and laws outside the declared grammar may produce wrong unanimous predictions. The experiment documents these failures. A contradictory audit causes withdrawal, but cannot reveal an unobserved missing variable by itself. Cross-domain reuse requires an explicitly supplied channel correspondence. No general cognitive parity with IX-Zero, general language understanding, self-modification or AGI is established. See [research results](research/INDEPENDENCE_REPORT.md).
