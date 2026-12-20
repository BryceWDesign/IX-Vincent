# Finite hidden-channel factorization

Session 10 introduced an independent representation search after the original native numeric and Boolean systems failed to resolve six-bit aggregate observations. Unlike a supplied feature mapping, the learner sees only binary input vectors and aggregate binary outputs. It searches every unordered bipartition into two nonempty groups of at most three channels and all group-local truth functions allowed by that partition. It combines the local outputs with XOR, AND or OR. Every candidate is represented by its truth mask over all possible inputs, so different encodings of the same function count once. XOR uses a training-signature join; AND and OR use necessary bitmask constraints. A fit-limit interruption withholds rather than presenting partial search as exhaustive.

## Interface

```text
python -m vincent factorization examples/factorization_lab.json
python -m vincent serve
```

Click **Infer hidden Boolean relationships** or type `factorization lab`. A model can be loaded through the JSON panel. For example:

```json
{
  "factorization": {
    "channels": 3,
    "observations": [{"x":[0,0,0],"y":0},{"x":[1,1,1],"y":1}],
    "audit": [{"x":[0,1,0],"y":1}],
    "queries": [[1,0,1]],
    "eligible": [[1,0,0],[0,1,1]],
    "coverage_order": 2
  }
}
```

The complete lab is a more informative six-channel example. This smaller envelope is valid but intentionally ambiguous. All values must be integers 0 or 1 (not JSON booleans); training requires two or more distinct rows. Audit, training and unlabeled pools must be disjoint. Queries and eligible probes may overlap each other. Two to six channels are supported, and coverage order is optional, at most three and no higher than the number of channels. Training is sealed after the first audit in chat; to train again, load a new unaudited model. Loading JSON constitutes a caller-declared new experiment, not a cryptographically protected historical audit.

- `factorization observe: {"x":[0,0,1],"y":1}` adds a labeled training row before audit.
- `factorization audit: {"x":[0,1,1],"y":0}` adds a disjoint audit receipt.
- `factorization predict: [1,0,1]` queries the current model without altering it.
- `factorization eligible: [[1,0,0],[0,1,1]]` specifies allowable unlabeled inquiry inputs.
- `what should I test?` reports a suggested discriminating or coverage-maximizing inquiry, if available.

## Evidence policy

Full output is the agreement of every fitting distinct complete truth function, or null if unknown. The audited output is gated by exact nonempty audit agreement; audit labels are not used for fitting. A single fitting audited function can expose a bounded executable witness, not an authenticated or physically measured instrument. The optional coverage-gated output requires all projections of the query with up to the selected order to have been previously observed in training or audit inputs. Missing projections take priority when suggesting an inquiry; disagreement breaks ties. The caller must supply any actual measurements. The three-channel coverage policy is the default demonstration, not a proof of universal safety.

Neither this learner nor the inquiry selects physical probe actions, changes the sensing interface, invents a new Boolean primitive, or certifies a cause. It cannot detect all higher-order hidden interactions or fabricated evidence. Multiple witnesses may be equivalent functions; the witness is not necessarily the unique underlying physical grouping. The negative controls in the [Session 10 report](research/SESSION_10_REPORT.md) are essential to interpreting this functionality.
