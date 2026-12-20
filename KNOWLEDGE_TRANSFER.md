# Knowledge transfer and adaptation

Session 8 extends Vincent with two native, executable transfer mechanisms. Both learn from source observations, not a supplied source solution, and receive target observations without the evaluator's latent mapping. They run without external inference, arbitrary code execution, or IX-Zero. They are bounded research instruments rather than general-purpose language understanding.

## Structural instrument

Run from the repository root:

```sh
python -m vincent knowledge-transfer examples/knowledge_transfer_lab.json
python -m vincent history-transfer examples/history_transfer_lab.json
```

The structural envelope is `{"knowledge_transfer":{"source":[{"input":[8,7,3],"output":5}],"target":[{"input":[3,8,7],"output":5}],"queries":[[5,7,11]],"fallback":true}}`. This is deliberately only a one-receipt illustration; it may withhold most predictions. The complete example supplies eight source receipts. Optional fields: `compose` (boolean, default false), `fallback` (boolean, default true), `depth` (1, 2 or 3, default 2 for fresh or fallback enumeration) and `eligible` (up to 64 unlabeled inputs). All output values are integers. Receipt and query lists are limited to 64 each.

The source and target can differ in representation. Projections are predefined and observable:

- List records: integer fields, length/distinct of short nested text or integer sequences, and sum/first/last for integer sequences.
- Grid: `{"kind":"grid","cells":[[1,0],[2,3]],"offset":4}`; height, width, sum, nonzero count, distinct count, maximum and offset.
- Graph: `{"kind":"graph","weights":[2,5,8],"edges":[[0,1]],"offset":3}`; node count, edge count, weight sum, component count, maximum degree, maximum node weight and offset. Simple undirected graph; indices are zero-based.
- Events: `{"kind":"events","events":[{"time":0,"value":2,"category":"A"},{"time":3,"value":5,"category":"B"}],"offset":1}`; count, value sum, time span, distinct categories, max/min value and offset.

Schemas must remain consistent within each environment. There are at most four source and eight target projected features; numeric values and intermediates are bounded to magnitude 1 billion, and the candidate cap is 300,000. Unsupported structures raise a validation error. Candidate programs are pure ASTs of variable leaves and add, subtract, multiply, integer floor division, modulo, minimum, maximum and absolute distance. Zero divisors and out-of-bound intermediates yield undefined. The source enumerates up to two single-leaf binary extensions and retains every exact fit. The target enumerates injective mappings of the used source roles onto candidate projected target features, preserving repeated-role identity. No role mapping is supplied by the caller. The exact arm needs the same feature schema and positions. The fresh arm enumerates the same bounded grammar without the source. Optional composition adds one operation using an unused projected role; it cannot invent new primitives. Optional fallback abandons the source prior only when the observed target receipts eliminate every fitting source-derived program. The larger fresh comparator is limited to the same chain shape with three operations and is used only where the candidate cap permits.

Full predictions require unanimity across all retained candidates, with no undefined output; preferred predictions require the same agreement across the minimum-cost subset. Neither is a calibrated probability or guarantees truth if the source prior or grammar is wrong. The source fit, target fit, fallback fit and forecast candidate-input executions are counted separately, along with AST node counts, role binding attempts, compositions and feature projection calls and values. These are not timing measurements or total computational cost.

The optional eligible pool contains unlabeled target inputs. The challenge policy ranks novelty in feature signs and ranges, committee disagreement, and scaled distance; only a subsequently supplied receipt provides a label. This protects against some misleading prefixes but may reduce ordinary query resolution.

## Latent-history instrument

`{"history_transfer":{"source":[{"actions":["t","r"],"outputs":[0,1]}],"target":[{"actions":["g","f"],"outputs":[11,19]}],"queries":[["g","f","g"]],"fallback":true}}`

The source is learned using the existing Session 7 partial minimal-state transducer engine. Target reset traces are used to infer an action-symbol permutation and an injective output-symbol recoding. A partial source path must actually be defined on the target receipt before the candidate can fit. Unknown response mappings, ambiguous predictions and undefined paths remain withheld. A missing compatible prior can invoke a fresh minimal machine search. No hidden state IDs or oracle outputs are supplied. The alphabet is limited to five action symbols, binding attempts to 100,000, and query lists to 32; the inherited history bounds also apply. The action vocabulary may include symbols seen in unlabeled queries. A short compatible prefix does not establish that the latent machine is unchanged.

## Native chat

Commands and complete examples are in [CONVERSATION.md](CONVERSATION.md). The labs populate editable JSON models. External observation values must be supplied by the user; Vincent never acts on the physical world.

## Reproduce

```sh
python -m research.transfer_benchmark --out transfer-replay.json
python -m research.transfer_historical --out historical-transfer-replay.json
python -m research.history_transfer_benchmark --out history-transfer-replay.json
python -m research.transfer_challenge --out transfer-challenge-replay.json
```

The archived historical comparison uses neutral records of previously selected observations and documented outcomes, not bundled IX-Zero code or a new run of its transfer engine. See [Session 8 report](research/SESSION_8_REPORT.md) for evidence, controls and limitations.
