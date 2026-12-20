"""Bounded executable capability formation, provenance and counterexample withdrawal.

A capability is a learned, audited composition of earlier operations, not new
Python code. Only receipts enter learning; query labels remain external.
"""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json

PRIMITIVES = ("abs", "add1", "diff", "double", "mix", "neg", "prefix", "reverse", "rotate", "sort")
MAX_LENGTH = 16
MAX_VALUE = 1_000_000
MAX_EXPANSION = 16
MAX_CAPABILITIES = 8
MAX_EVENTS = 16
MAX_CANDIDATES = 30_000


def vector(raw):
    if not isinstance(raw, (tuple, list)) or not 1 <= len(raw) <= MAX_LENGTH:
        raise ValueError("nonempty bounded vector required")
    if any(type(x) is not int or abs(x) > MAX_VALUE for x in raw):
        raise ValueError("bounded integer vector required")
    return tuple(raw)


def primitive(op, v):
    if op == "abs":
        r = tuple(abs(x) for x in v)
    elif op == "add1":
        r = tuple(x + 1 for x in v)
    elif op == "double":
        r = tuple(2 * x for x in v)
    elif op == "neg":
        r = tuple(-x for x in v)
    elif op == "reverse":
        r = v[::-1]
    elif op == "rotate":
        r = v[1:] + v[:1]
    elif op == "sort":
        r = tuple(sorted(v))
    elif op == "diff":
        r = (v[0],) + tuple(y - x for x, y in zip(v, v[1:]))
    elif op == "prefix":
        out = []
        s = 0
        for x in v:
            s += x
            out.append(s)
        r = tuple(out)
    elif op == "mix":
        r = tuple(x + y for x, y in zip(v, v[1:] + v[:1]))
    else:
        raise ValueError("unknown primitive")
    return r if all(abs(x) <= MAX_VALUE for x in r) else None


def execute(expanded, v, work=None, phase="inference"):
    if work is not None:
        work[phase + "_executions"] += 1
    for op in expanded:
        if work is not None:
            work[phase + "_primitive_steps"] += 1
            work[phase + "_vector_elements"] += len(v)
        v = primitive(op, v)
        if v is None:
            return None
    return v


def receipts(raw, minimum=1):
    if not isinstance(raw, list) or not minimum <= len(raw) <= 32:
        raise ValueError("receipt count outside allowed bounds")
    out = []
    for r in raw:
        if not isinstance(r, dict) or set(r) != {"input", "output"}:
            raise ValueError("receipt needs input and output")
        v, y = vector(r["input"]), vector(r["output"])
        if len(v) != len(y):
            raise ValueError("this grammar is length preserving")
        out.append((v, y))
    if len({x for x, _ in out}) != len(out):
        raise ValueError("duplicate receipt inputs")
    return out


def parse_stage(stage):
    if not isinstance(stage, dict) or set(stage) - {"train", "audit", "queries"}:
        raise ValueError("invalid capability stage")
    train = receipts(stage.get("train", []), 2)
    audit = receipts(stage.get("audit", []), 1)
    raw = stage.get("queries", [])
    if not isinstance(raw, list) or len(raw) > 32:
        raise ValueError("query count bound")
    queries = [vector(q) for q in raw]
    known = {v for v, _ in train}
    checked = {v for v, _ in audit}
    if known & checked or (known | checked) & set(queries) or len(set(queries)) != len(queries):
        raise ValueError("training, audit and forecast inputs must be disjoint")
    return train, audit, queries


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Capability:
    id: str
    tokens: tuple
    expanded: tuple
    parents: tuple
    generation: int
    evidence_sha256: str

    def record(self):
        return {"id": self.id, "tokens": list(self.tokens), "expanded": list(self.expanded),
                "parents": list(self.parents), "generation": self.generation,
                "evidence_sha256": self.evidence_sha256}


def consensus(values):
    return values[0] if values and values[0] is not None and all(v == values[0] for v in values) else None


def fit_programs(train, active, depth=2, budget=MAX_CANDIDATES, expanded_limit=MAX_EXPANSION):
    """Enumerate token programs, deduplicate exact primitive expansions.

    A truncated search certifies only its enumerated prefix. Work includes
    discarded candidate encodings as well as actually tested programs.
    """
    if type(depth) is not int or not 1 <= depth <= 8:
        raise ValueError("depth bound")
    if type(budget) is not int or not 1 <= budget <= MAX_CANDIDATES:
        raise ValueError("candidate budget bound")
    if type(expanded_limit) is not int or not 1 <= expanded_limit <= MAX_EXPANSION:
        raise ValueError("expanded length bound")
    work = Counter()
    bank = {op: (op,) for op in PRIMITIVES}
    bank.update({c.id: c.expanded for c in active})
    symbols = tuple(sorted(bank))
    seen = set()
    fits = []
    truncated = False
    for n in range(1, depth + 1):
        for tokens in product(symbols, repeat=n):
            if work["encodings_considered"] >= budget:
                truncated = True
                break
            work["encodings_considered"] += 1
            expanded = tuple(p for t in tokens for p in bank[t])
            if len(expanded) > expanded_limit or expanded in seen:
                continue
            seen.add(expanded)
            work["distinct_programs"] += 1
            if all(execute(expanded, v, work, "fit") == y for v, y in train):
                fits.append((tokens, expanded))
        if truncated:
            break
    return fits, work, truncated


class CapabilityLibrary:
    def __init__(self):
        self._capabilities = {}
        self._revoked = set()

    @property
    def active(self):
        return tuple(c for k, c in self._capabilities.items() if k not in self._revoked)

    def snapshot(self):
        return [{**c.record(), "active": k not in self._revoked} for k, c in self._capabilities.items()]

    def apply(self, request):
        if not isinstance(request, dict) or set(request) != {"capability", "input"}:
            raise ValueError("application requires capability and input")
        key = request["capability"]
        if not isinstance(key, str) or key not in self._capabilities or key in self._revoked:
            raise ValueError("active capability id required")
        v = vector(request["input"])
        work = Counter()
        prediction = execute(self._capabilities[key].expanded, v, work, "apply")
        return {"capability": key, "prediction": prediction, "work": dict(work),
                "scope": "Execution of an active audited hypothesis; not verified truth on this new input."}

    def challenge(self, challenge):
        if not isinstance(challenge, dict) or set(challenge) != {"capability", "receipt"}:
            raise ValueError("challenge requires capability and receipt")
        key = challenge["capability"]
        if not isinstance(key, str) or key not in self._capabilities or key in self._revoked:
            raise ValueError("active capability id required")
        v, y = receipts([challenge["receipt"]])[0]
        work = Counter()
        expected = execute(self._capabilities[key].expanded, v, work, "challenge")
        revoked = set()
        if expected != y:
            revoked.add(key)
            for cid, c in self._capabilities.items():
                if cid not in self._revoked and revoked.intersection(c.parents):
                    revoked.add(cid)
            self._revoked.update(revoked)
        return {"capability": key, "prediction": expected, "receipt": y,
                "revoked": sorted(revoked), "work": dict(work),
                "scope": "Caller-supplied evidence; contradictions revoke the recorded dependency closure, not independent alternative definitions."}

    def learn(self, stage, *, depth=2, budget=MAX_CANDIDATES, expanded_limit=MAX_EXPANSION, promote=True, allowed=None):
        train, audit, queries = parse_stage(stage)
        active = tuple(c for c in self.active if allowed is None or c.id in allowed)
        fits, work, truncated = fit_programs(train, active, depth, budget, expanded_limit)
        minimum = min((len(t) for t, _ in fits), default=None)
        preferred = [(t, e) for t, e in fits if len(t) == minimum]
        def audit_gate(candidates):
            if not candidates:
                return False
            # Audit does not select or refit a candidate.
            return all(all(execute(e, v, work, "audit") == y for _, e in candidates)
                       for v, y in audit)
        gate = audit_gate(preferred)
        full_gate = audit_gate(fits)
        result = []
        for v in queries:
            result.append({
                "full": consensus([execute(e, v, work, "forecast") for _, e in fits]) if full_gate and not truncated else None,
                "preferred": consensus([execute(e, v, work, "forecast") for _, e in preferred]) if gate and not truncated else None,
            })
        issued = None
        status = "no_fit" if not fits else "audit_rejected" if not gate else "search_truncated" if truncated else "audited"
        if promote and gate and not truncated:
            tokens, expanded = min(preferred, key=lambda x: (len(x[1]), x[0]))
            parents = tuple(sorted(set(tokens) - set(PRIMITIVES)))
            if len(expanded) < 2:
                status = "primitive_not_promoted"
            elif any(c.expanded == expanded for c in self.active):
                status = "already_available"
            elif len(self._capabilities) >= MAX_CAPABILITIES:
                status = "library_limit"
            else:
                generation = 1 + max((self._capabilities[p].generation for p in parents), default=0)
                evidence = digest({"train": train, "audit": audit})
                key = "cap_" + digest({"tokens": tokens, "expanded": expanded, "evidence": evidence})[:24]
                if key in self._capabilities:
                    status = "previously_recorded"
                else:
                    issued = Capability(key, tokens, expanded, parents, generation, evidence)
                    self._capabilities[key] = issued
                    status = "promoted"
        return {"status": status, "search_truncated": truncated, "depth": depth, "expanded_limit": expanded_limit,
                "fit_count": len(fits), "preferred_count": len(preferred), "minimum_tokens": minimum,
                "preferred_audit_pass": gate, "full_audit_pass": full_gate,
                "witnesses": [{"tokens": list(t), "expanded": list(e)} for t, e in preferred[:5]],
                "issued": issued.record() if issued else None, "predictions": result, "work": dict(work)}


def investigate_capability(model):
    m = model.get("capability_formation") if isinstance(model, dict) else None
    if not isinstance(m, dict) or set(m) != {"events"}:
        raise ValueError("invalid capability formation envelope")
    events = m["events"]
    if not isinstance(events, list) or len(events) > MAX_EVENTS:
        raise ValueError("event count bound")
    library = CapabilityLibrary()
    reports = []
    for event in events:
        if isinstance(event, dict) and set(event) == {"challenge"}:
            reports.append(library.challenge(event["challenge"]))
        elif isinstance(event, dict) and set(event) == {"apply"}:
            reports.append(library.apply(event["apply"]))
        else:
            reports.append(library.learn(event))
    return {"events": reports, "library": library.snapshot(),
            "scope": "Evidence-gated hierarchical composition of authored pure vector operations. No new primitive semantics, general reasoning or authenticated evidence is claimed."}


def lab():
    # Independent examples of a two-op transformation, then its self-composition.
    def law(v):
        return [sum(v[:i+1]) + 1 for i in range(len(v))]
    def stage(fn, offset):
        v = [[2+offset, -3, 5], [-4, 1+offset, 2, -3], [3, -2, 4+offset],
             [0, 4, -7, 2+offset], [-2, 5, 0, -1+offset], [6, -2, 1+offset]]
        return {"train": [{"input": x,"output": fn(x)} for x in v[:3]],
                "audit": [{"input": x,"output": fn(x)} for x in v[3:5]], "queries": v[5:]}
    return {"capability_formation": {"events": [stage(law,0),stage(lambda v: law(law(v)),1),
          stage(lambda v: law(law(law(law(v)))),2)]}}
