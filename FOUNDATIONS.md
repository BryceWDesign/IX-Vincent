# Native cognitive foundations — Session 1

Version 1.0.0 retained. No Zero code, imported models, pretrained weights or inference service are used. Shared benchmark questions are comparison data only. The original planner and discovery engine are preserved. New operations are separately testable Python functions in `vincent/foundations.py`, dispatched through local browser chat and backed by a separate SQLite context record for each conversation.

## Arithmetic

`calculate(expression)` parses a restricted Python expression AST and interprets allowed nodes directly, without eval or execution. Decimal token strings are converted to exact rational values. Supports +, -, *, /, unary signs, parentheses, bounded integer powers. No variables, function calls, scientific notation, floating point approximations or symbolic calculus. Length 512, 128 AST nodes, absolute exponent <=32, rational numerator/denominator <=4096 bits. Division by zero or unsupported forms raise a validation error.

## Logic

`entail(premises, conclusion)` enumerates all valuations of up to 10 Boolean names, with at most 32 premises. Formulas use identifiers, True/False, and/or/not. It returns `entailed`, `refuted`, `underdetermined`, or `inconsistent`; an inconsistent premise set does not entail arbitrary propositions in this interface. The first supporting model and counterexample in deterministic enumeration are returned, if present. This is finite propositional reasoning, not first-order theorem proving.

## Containment and evidence

`ingest(context, source, text)` records one positive or negative containment statement per source identifier; updating a source replaces its prior statement. A terminal period is punctuation. Identifiers are case-sensitive. `assess` builds a directed positive graph and explicit negative edge set. Positive cycles are quarantined because containment is strict in this model. For every negative assertion contradicted by a positive path, all positive edges participating in such paths are conservatively quarantined. Remaining positive paths are searched and returned with source IDs. An explicit uncontested negative assertion supports a negative answer. Otherwise the answer is unknown. A source withdrawal recomputes the graph from remaining assertions. The algorithm deliberately prioritizes avoiding unsupported positive conclusions; it is not a complete paraconsistent logic or minimal repair solver.

Known limitation: if an edge participates in an indirect contradiction, it may be quarantined even for a separate query where a more nuanced repair-based reasoner could preserve it. E.g. `a inside b`, `b inside c`, `a not inside c` leaves both component edges quarantined. It cannot determine which source is false, infer source independence, detect concealed provenance, or validate physical containment. Source IDs do not certify truth. No arbitrary predicates or negative transitivity are supported.

## Explicit context and retrieval

Notes, document text and evidence are stored as JSON in an additive SQLite table keyed by session. The existing conversation schema is preserved; old databases migrate on opening. The same database transaction updates chat and context. Up to 256 notes, 256 evidence sources and 32 documents per session. Notes up to 4096 characters and documents up to 65536 characters. Context is not shared between sessions. There is no automatic learning from natural conversation. Forgetting a note does not erase old conversation messages. Local text retrieval matches all case-folded word tokens from both query fields on a single imported line, returns at most eight documents and three excerpts each, with line references and a hash of the imported text. It is lexical retrieval, not fact verification or semantic search. The engine never opens paths supplied through these commands.

## Research boundary

These are conventional computational foundations integrated into Vincent independently, not claims of novel algorithms or general intelligence. Their role is to provide exact calculations, explicit counterexamples and auditable evidence for future alternative-formation experiments. Session 2 will need to establish whether these capabilities can be used together to discover solutions across genuinely different problems. No automatic bridge promotes evidence or generated proposals into verified available actions.
