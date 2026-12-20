# Native numerical abstraction (Session 5)

This is a bounded integer rule learner, not a general symbolic mathematician or a model of general intelligence. A user supplies observations of the form input sequence -> integer output, and new inputs to predict. The unknown rule is not supplied. Vincent constructs alternative representations, works backward from the observed label vector, and selects discriminating observations.

## API

Load examples/numeric_lab.json through the editable model panel, or use:

    python -m vincent numeric examples/numeric_lab.json

The native Python API is vincent.numeric.investigate_numeric(model). A numeric envelope contains observations (each with x and y), queries (input-only), eligible (unlabelled candidate inputs), and optional audit (held-out x/y records).

Chat:
- numeric lab loads the synthetic example.
- new numeric rule opens an empty structured model.
- rule sample: 3,9,9,3 = 2 adds a declared observation.
- rule predict: 7,8,8 queries without mutating the active model.
- what should I test? identifies a legal unlabeled inquiry, if supplied in the pool.
- rule audit: 5,5,5,5 = 1 records a held-out check and seals the training epoch. Audit rows never fix or select a fitting rule. Adding training after an audit requires a new explicit model.
- solve equation: 3*(2*x-1)=x+4 independently solves a bounded exact linear equation. It is not rule learning.

An observation is a user declaration. Vincent does not know whether it is physically truthful. An audit is an independently supplied label partition in the experiment, not automatic independent verification of its origin.

## Representation and backwards construction

The candidate feature bank contains raw positions (first/last/second/third), raw scalar reductions (length, sum, product, extrema, GCD, LCM, sign/zero/parity counts), and explicit lenses (distinct values in first occurrence order, absolute values, adjacent differences, absolute adjacent differences, consecutive runs, sorting). Each lens is paired with a declared subset of reductions. Positional models are a smaller comparison class; aggregate models also use raw reductions; expanded models include all lenses.

Every single feature and every pair of features combined by a declared binary operator (integer arithmetic, extrema, GCD, modulo, floor division, comparison, absolute difference) is an intermediate scalar candidate. For a candidate vector f on the observed rows, Vincent solves:

    y_i = a * f_i + b
    a in {-4,-3,-2,-1,1,2,3,4}; b integer in [-64,64]

If two observations have distinct f values, their differences uniquely constrain a. Otherwise, enumerate only the finite scale set, derive the offset from the first label, and check every remaining label. A constant hypothesis is available only when all observed labels agree. This constructs small compositions from observations, rather than prelisting a specific learned rule or retrieving a solution. The grammar, lenses, operators and limits are authored. It does not invent arbitrary primitives, unbounded expression trees, code or its own representational language.

Keep all observable fitting behavior vectors across the declared domain. Identical behavior vectors share a representative but are not assumed equivalent on arbitrary future input; every new query rebuilds the complete bounded catalog. Candidate descriptions are minimum-cost witnesses, never a certified executable tool for unrestricted inputs. Domain-specific costs favor raw positions, then aggregate reductions, then lens reductions; add operation and nonidentity affine costs.

Two separate outputs:
- **Full consensus:** all fitting behavior vectors must agree and be defined on the input.
- **Preferred proposal:** the minimum-complexity fitting witnesses must agree. This has greater coverage and can fail outside the declared grammar or when the observations are biased. It is never a proof of the actual law.

The positional and raw aggregate preferred fields provide restricted-vocabulary baselines. Previously observed query rows are explicitly marked measured.

## Inquiry and audit

Eligible input rows contain no labels. Query/audit rows are excluded from the inquiry pool. The learner compares distinct projected behavior vectors on eligible and target rows. Rank probes by expected target consensus under uniform projected behavior weighting, then worst-case elimination of candidates, then deterministic tie-break. Undefined alternatives are conservatively retained in utility computations. The weighting is a heuristic, not a calibrated probability.

Audit labels are excluded from fitting and do not select a new witness; held-out audit inputs may be present in the declared domain, but their labels never influence pre-audit predictions. If actual declared audit contradicts a full/preferred forecast, or no single fitting behavior can satisfy all audit labels, the engine withdraws all unmeasured forecasts and inquiry suggestions. It does not silently revise a law using held-out outcomes. The raw pre-audit predictions and counts remain visible. A new externally declared epoch is required for further training.

## Optional source-scoped evidence

For input from multiple declared channels, add a sources object to the numeric model. For example:

    "sources": {
      "reference": {"group": "calibration_group", "calibrated": true},
      "sensor": {"group": "other_group", "calibrated": false}
    }

Every training observation then requires a source field. Example chat:

    rule sample reference: 3,9,9,3 = 2

The conservative policy fits only source receipts marked calibrated whose declared provenance group contains exactly one configured source. Replicas from the same group cannot establish independent calibration. All ignored observations remain in the source review. A false, isolated calibrated source can still make the engine confidently wrong; neither source truth nor group independence is actually verified. The policy is a declaration gate, not learned trust. With no admissible calibrated receipt, predictions are withheld.

## Limits

1–16 integers per input, absolute input magnitude 10,000, bounded integer intermediates and outputs (absolute max 1,000,000,000), at most 64 observations, queries, audit rows or pool rows each, and 160 distinct total interrogated rows. Division/modulo by zero and undefined indices are not invented. Non-numeric labels are unsupported. Identical duplicated input-label observations are collapsed; conflicting labels quarantine the unscoped fitting model. Numeric and algebra engines never execute supplied code, use arbitrary Python evaluation, or make external requests.

The independent linear solver operates by preserving an exact rational affine pair for each subexpression and solving the final equality. Nonlinear products, variable denominators and arbitrary syntax are rejected. It works in x only; no general equation solving claim.

See [Session 5 report](research/SESSION_5_REPORT.md) for positive controls, protocol and limitations.
