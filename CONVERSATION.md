# Native conversation and counterfactual resource analysis

Session 4 integrates existing native engines into a persistent controlled-English conversation. No language model is needed. This is a deterministic semantic protocol, not unrestricted language comprehension. It never executes actions or independently verifies the user-supplied world.

## Conversation state

Each SQLite session stores the active world model, a staged draft, the active reasoning focus, the most recent native result, evidence question identifiers, notes, documents and explicitly retained finite-domain instruments. The draft is independent of the active model until activation. The native parser recognizes whole utterances in a small grammar; unrecognized prose yields explicit guidance rather than guessed semantics. Legacy commands remain supported. The last 80 messages are retained; the SQLite database is not encrypted. Local server only; no multi-user authentication.

### Build a problem without JSON

```
start a problem
I want delivered
I have document
I can post it if I have document to get delivered in 60 minutes; conventional; available
I can email it if I have document to get delivered in 4 minutes; alternative; unconfirmed
show draft
use this model
how much would I save?
what can I verify?
```

Identifiers are case-sensitive fact labels, separated by commas. The recognized action grammar uses `if I have`, `to get`, `in N minutes` (or `cost units`), optionally `; consume fact1,fact2`, `; conventional` or `; alternative`, and `; available`, `; unconfirmed` or `; excluded`, in that order. Status defaults to unconfirmed. A user can explicitly confirm or exclude a declared action using legacy commands; that does not establish real-world validity. An excluded action cannot be silently restored through dialogue. Do not include permissions or safety as mere optional requirements. The interface is intended for benign modeled problems.

### Context and evidence

```
What is (2/3)+(1/4)?
now multiply by 12
why?
According to one, a is inside b.
According to two, b is inside c.
is a inside c?
According to three, a is not inside c.
is that still true?
withdraw source three
is that still true?
```

The arithmetic chain uses exact rational arithmetic. Evidence remains declared, not authenticated, and containment inference is intentionally conservative under conflict. A source identifier does not prove source independence. Unsupported pronoun references or absent context produce a clarification instead of a guess.

### Counterfactual resource analysis

The native engine enumerates subsets of up to six explicitly supplied candidate resource facts, searches only available actions, and independently replays the proposed action sequence. It prioritizes minimum cardinality of extra initial facts, then orders the resulting plans by supplied action costs. If any relevant search hits its expansion limit, the minimum is not certified. The required goal cannot itself be assumed as a resource. The original goal, active model and eligibility flags remain unchanged. No acquisition cost or actual feasibility is invented. `Which resources could help: tool,spare?` returns a conditional frontier, not acquisition instructions. This does not discover resources beyond those named by the caller.

### Retained instruments

From an active representation experiment with a completed, disjoint finite-domain audit, `keep this instrument as example` stores the audited expression within that conversation. `list instruments` and `apply example to 1,0,1` inspect or evaluate it in the recorded source-domain semantics. A new environment requires fresh independent observations and an explicit mapping through the transfer interface. No automatic promotion or generalization is implied.

## Limitations

The native dialogue has a deliberately small grammar. It is not a generative chatbot, and cannot parse arbitrary natural language or autonomously acquire a world model from ordinary prose. Context references are limited to implemented intents. The optional local language model adapter remains separate and is mock-tested only; it can draft a planning model, not supply verified truth. The research has not established general intellectual parity with IX-Zero, or autonomous invention of unrestricted action primitives or computational languages.

## Session 5: numeric rule model

Use "numeric lab" or "new numeric rule", "rule sample: 1,2,1 = 2", "rule predict: 4,5,4", and "what should I test?". The numeric model is separate from planning and Boolean instrument models. A held-out rule audit seals training for that epoch; a new model is required for new training. Source-scoped models require "rule sample SOURCE: ...". "solve equation: 3*x=6" uses a native exact linear solver. See [NUMERIC.md](NUMERIC.md).

## Spatial grid reasoning

Type spatial lab or new spatial rule. Supply input/output pairs as JSON after grid sample:, query a rectangular color grid after grid predict:, or record a held-out pair after grid audit:. The Model panel accepts the spatial envelope documented in SPATIAL.md; an optional representation value of orientation adds orientation-invariant shape hypotheses. An audit seals the training epoch. All full and preferred predictions are conditional on the declared grammar. No natural-language interpretation of a photograph or arbitrary scene is claimed.

## Unfamiliar-world and hidden-history reasoning

Type world lab, new world, or corroborated world. Provide exact before/after transitions with world observe: JSON receipt, query with world predict: JSON state/action, or request a modeled plan using world plan: JSON start/goal. To learn hidden state from reset traces, type history lab or new history, then history observe: JSON actions/outputs, history predict: JSON action sequence, or history audit: JSON trace. The full envelope and bounds are in WORLD.md. The observation source remains the caller; no action is executed by Vincent. Conditional forecasts do not authenticate evidence.

## Knowledge transfer and adaptation

Type `knowledge transfer lab` to initialize the structural example, or load an editable model with a `knowledge_transfer` envelope. Use `transfer source: {"input":[8,7,3],"output":5}` to append a source receipt, `transfer observe: {"input":[3,8,7],"output":5}` for a target receipt, `transfer predict: [5,7,11]` for an unlabeled query, and `transfer eligible: [[1,2,3],[3,2,1]]` to provide an unlabeled inquiry pool. These commands act on the current model and recompute its inference. Source and target schemas must each remain consistent. A receipt is caller-supplied evidence, not automatically verified truth.

Type `history transfer lab` to initialize the latent-state example. Use `history transfer source: {"actions":["t","r"],"outputs":[0,1]}`, `history transfer observe: {"actions":["g","f"],"outputs":[11,19]}`, or `history transfer predict: ["g","f","g"]`. Target role bindings and symbol recodings are inferred rather than requested from the user. Unknowns and unresolved predictions remain withheld. See [KNOWLEDGE_TRANSFER.md](KNOWLEDGE_TRANSFER.md) for the grammar and limitations.

## Cognitive capability formation

Type `capability lab` to load an editable three-stage demonstration, or `new capability library` for an empty model. Append a complete training/audit stage via `capability stage: JSON` using the receipt format in [CAPABILITY.md](CAPABILITY.md). The learner automatically proposes and audits composed executable tokens. Type `list capabilities` for their IDs, generations, parents and active/revoked status. Use `capability apply: {"capability":"id from library","input":[4,-3,2]}` to execute one active capability without modifying the event ledger. Use `capability challenge: {"capability":"id from library","receipt":{"input":[2,3],"output":[3,99]}}` only when supplying a new observation; conflicting evidence revokes that recorded capability and its descendants. The stored model replays the event ledger, not a mutable external code library. Historical forecasts preceding revocation should not be interpreted as current active results. Audit evidence is caller-declared, and preferred forecasts can still be wrong under biased observations.

## Hidden Boolean factorization (Session 10)

Type `factorization lab` or select **Infer hidden Boolean relationships** for a bounded example that discovers a hidden partition of binary channels and a combining operation. Submit an editable `factorization` envelope (see FACTORIZATION.md). `factorization observe: JSON` adds a receipt before audit, `factorization audit: JSON` adds a disjoint held-out receipt, `factorization predict: JSON` evaluates an unlabeled binary row without modifying the model, and `factorization eligible: JSON` supplies an unlabeled inquiry pool. Training is sealed after audit in chat; load a new experiment for further training. Ask `what should I test?` for a suggested inquiry. Coverage-gated output may be withheld despite full agreement; an audited fit is not evidence of a universally correct underlying law.
