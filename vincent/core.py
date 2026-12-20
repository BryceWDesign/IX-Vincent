"""Finite propositional planning. No execution of proposed actions."""
from dataclasses import dataclass, asdict
from heapq import heappush, heappop
from itertools import count
import re

MAX_FACTS = 128
MAX_ACTIONS = 128
MAX_EXPANSIONS = 20000
ID = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.:-]{0,63}\Z')


def facts(x):
    if not isinstance(x, list) or any(not isinstance(v, str) or not ID.fullmatch(v) for v in x):
        raise ValueError('Facts must be a list of identifiers (letters, numbers, _, ., :, -).')
    if len(x) > MAX_FACTS or len(set(x)) != len(x):
        raise ValueError('Too many or duplicate facts.')
    return frozenset(x)


@dataclass(frozen=True)
class Action:
    name: str
    requires: frozenset[str]
    adds: frozenset[str]
    removes: frozenset[str]
    cost: int
    conventional: bool
    status: str


@dataclass(frozen=True)
class Problem:
    initial: frozenset[str]
    goal: frozenset[str]
    actions: tuple[Action, ...]
    unit: str

    @classmethod
    def parse(cls, obj):
        if not isinstance(obj, dict) or set(obj) - {'initial', 'goal', 'actions', 'unit'}:
            raise ValueError('Expected a problem with initial, goal, actions, and optional unit.')
        initial, goal = facts(obj.get('initial')), facts(obj.get('goal'))
        if not goal:
            raise ValueError('Supply at least one goal fact.')
        unit = obj.get('unit', 'cost units')
        if not isinstance(unit, str) or not 1 <= len(unit) <= 40 or not unit.strip():
            raise ValueError('Invalid cost unit.')
        raw = obj.get('actions')
        if not isinstance(raw, list) or len(raw) > MAX_ACTIONS:
            raise ValueError('Actions must be a list of at most 128 entries.')
        actions = []
        for r in raw:
            if not isinstance(r, dict) or set(r) != {'name','requires','adds','removes','cost','conventional','status'}:
                raise ValueError('Each action needs name, requires, adds, removes, cost, conventional, status.')
            name, cost = r['name'], r['cost']
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
                raise ValueError('Invalid action name.')
            if type(cost) is not int or not 1 <= cost <= 1000000:
                raise ValueError('Costs must be positive integers up to 1000000.')
            if type(r['conventional']) is not bool or r['status'] not in ('available','unconfirmed','excluded'):
                raise ValueError('Invalid conventional flag or status.')
            pre, add, rem = (facts(r[k]) for k in ('requires','adds','removes'))
            if not add or add & rem:
                raise ValueError('Each action must add facts; add/remove sets must be disjoint.')
            actions.append(Action(name, pre, add, rem, cost, r['conventional'], r['status']))
        if len({a.name for a in actions}) != len(actions):
            raise ValueError('Action names must be unique.')
        universe = initial | goal
        for a in actions:
            universe |= a.requires | a.adds | a.removes
        if len(universe) > MAX_FACTS:
            raise ValueError('Problem exceeds 128 distinct facts.')
        return cls(initial, goal, tuple(sorted(actions, key=lambda a:a.name)), unit)

    def to_dict(self):
        return {'initial':sorted(self.initial),'goal':sorted(self.goal),'unit':self.unit,'actions':[
            {'name':a.name,'requires':sorted(a.requires),'adds':sorted(a.adds),'removes':sorted(a.removes),
             'cost':a.cost,'conventional':a.conventional,'status':a.status} for a in self.actions]}


@dataclass(frozen=True)
class Result:
    status: str
    cost: int | None
    steps: tuple[str, ...]
    expanded: int
    unconfirmed: tuple[str, ...] = ()

    def to_dict(self):
        return asdict(self)


def eligible(problem, conventional=False, conditional=False):
    return tuple(a for a in problem.actions if (a.status == 'available' or
                 (conditional and a.status == 'unconfirmed')) and (not conventional or a.conventional))


def replay(problem, steps, *, conditional=False, conventional=False):
    """Independent forward check; does not trust a planner's reported cost."""
    actions = {a.name:a for a in eligible(problem, conventional, conditional)}
    state, cost, unknown = problem.initial, 0, []
    for name in steps:
        a = actions.get(name)
        if a is None or not a.requires <= state:
            raise ValueError('Invalid or ineligible action in plan: ' + name)
        state = (state - a.removes) | a.adds
        cost += a.cost
        if a.status == 'unconfirmed' and name not in unknown:
            unknown.append(name)
    if not problem.goal <= state:
        raise ValueError('Plan does not achieve original goal.')
    return cost, tuple(unknown)


def solve(problem, *, reverse=True, conventional=False, conditional=False, limit=MAX_EXPANSIONS):
    """Uniform-cost goal regression (Vincent) or forward search (comparison).

    Regression G -> (G - add) union pre is sound for applicable relevant actions
    whose delete effects do not intersect G. Positive goals/preconditions only.
    Cost optimal when the first terminal node is popped, not when generated.
    """
    if type(limit) is not int or not 0 <= limit <= MAX_EXPANSIONS:
        raise ValueError('Invalid expansion limit.')
    actions = eligible(problem, conventional, conditional)
    start = problem.goal if reverse else problem.initial
    counter = count()
    heap = [(0,next(counter),start,())]
    best = {start:0}
    expanded = 0
    while heap:
        cost, _, node, path = heappop(heap)
        if cost != best[node]:
            continue
        reached = node <= problem.initial if reverse else problem.goal <= node
        if reached:
            steps = tuple(reversed(path)) if reverse else path
            actual, unknown = replay(problem, steps, conditional=conditional, conventional=conventional)
            if actual != cost:
                raise RuntimeError('Planner and replay disagree.')
            return Result('conditional' if unknown else 'solved', cost, steps, expanded, unknown)
        if expanded >= limit:
            return Result('limit',None,(),expanded)
        expanded += 1
        for a in actions:
            if reverse:
                if not a.adds & node or a.removes & node:
                    continue
                new = (node - a.adds) | a.requires
            else:
                if not a.requires <= node:
                    continue
                new = (node - a.removes) | a.adds
            c = cost + a.cost
            if c < best.get(new,float('inf')):
                best[new] = c
                heappush(heap,(c,next(counter),new,path+(a.name,)))
    return Result('unreachable',None,(),expanded)


def analyze(problem, limit=MAX_EXPANSIONS):
    conventional = solve(problem, reverse=False, conventional=True, limit=limit)
    vincent = solve(problem, limit=limit)
    conditional = solve(problem, conditional=True, limit=limit)
    conditional_status = conditional.status
    # Never promote a hypothetical plan to an available plan. Equal-cost ties
    # with unconfirmed steps are not evidence of improvement.
    if conditional.status != 'conditional' or (vincent.cost is not None and conditional.cost >= vincent.cost):
        conditional = None
    return {'conventional':conventional.to_dict(), 'vincent':vincent.to_dict(),
            'hypothesis':conditional.to_dict() if conditional else None, 'conditional_search_status':conditional_status, 'unit':problem.unit,
            'scope':'Plans are valid only in the supplied model. Availability, authorization and costs are user assertions, not real-world verification.'}
