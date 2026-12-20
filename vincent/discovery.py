"""Bounded relational alternative formation from labeled observations.

A version space of short Boolean conjunctions is maintained exactly. A candidate
is supported only when every surviving rule accepts it. No world action is run.
The action effect and cost templates are supplied, not learned; all synthesized
instances remain unconfirmed even after observations. This is not an authority
or safety evaluator. Intended only for benign, finite research models.
"""
from itertools import combinations, product
import re
from .core import Problem, analyze, ID, MAX_ACTIONS

MAX_FEATURES = 8
MAX_ROWS = 128
MAX_OBJECTS = 24
MAX_SCHEMAS = 4
MAX_PAIRS = 128
MAX_WIDTH = 3
KEY = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,23}\Z')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact(obj, keys, label):
    require(isinstance(obj, dict) and set(obj) == set(keys), f'Invalid {label} fields.')


def boolean_row(row, features):
    require(isinstance(row, dict) and set(row) == set(features) and all(type(v) is bool for v in row.values()),
            'Observation must contain every declared Boolean feature.')
    return tuple(row[f] for f in features)


def matches(rule, row):
    return all(row[i] == value for i, value in rule)


def version_space(features, observations):
    """All conjunctions of 0–3 signed literals and the always-false rule None."""
    require(isinstance(features, (tuple, list)) and 1 <= len(features) <= MAX_FEATURES and
            all(isinstance(f, str) for f in features) and len(set(features)) == len(features), 'Invalid features.')
    require(isinstance(observations, list) and len(observations) <= MAX_ROWS, 'Too many observations.')
    rows = []
    for ob in observations:
        exact(ob, ('features', 'success'), 'observation')
        require(type(ob['success']) is bool, 'Success must be Boolean.')
        rows.append((boolean_row(ob['features'], features), ob['success']))
    rules = [None] if not any(y for _, y in rows) else []
    for width in range(min(MAX_WIDTH, len(features)) + 1):
        for ids in combinations(range(len(features)), width):
            for signs in product((False, True), repeat=width):
                rule = tuple(zip(ids, signs))
                if all(matches(rule, row) == y for row, y in rows):
                    rules.append(rule)
    return tuple(rules)


def votes(rules, row):
    return sum(rule is not None and matches(rule, row) for rule in rules)


def verdict(rules, row):
    if not rules:
        return 'inconsistent'
    yes = votes(rules, row)
    return 'supported' if yes == len(rules) else 'contradicted' if yes == 0 else 'ambiguous'


def ground(template, source, target):
    require(isinstance(template, str), 'Fact template must be text.')
    # No arbitrary format-string attribute access or executable expressions.
    value = template.replace('{source}', source).replace('{target}', target)
    require(ID.fullmatch(value) is not None, 'Invalid grounded fact template.')
    return value


def validate(envelope):
    exact(envelope, ('discovery',), 'discovery envelope')
    d = envelope['discovery']
    exact(d, ('problem', 'objects', 'schemas'), 'discovery')
    base = Problem.parse(d['problem'])
    objects = d['objects']
    require(isinstance(objects, list) and 1 <= len(objects) <= MAX_OBJECTS, 'Invalid object count.')
    by_id = {}
    for obj in objects:
        exact(obj, ('id', 'kind', 'features'), 'object')
        oid, kind, attrs = obj['id'], obj['kind'], obj['features']
        require(isinstance(oid, str) and KEY.fullmatch(oid) and oid not in by_id, 'Invalid or duplicate object ID.')
        require(isinstance(kind, str) and KEY.fullmatch(kind), 'Invalid object kind.')
        require(isinstance(attrs, dict) and len(attrs) <= 24 and all(isinstance(k, str) and KEY.fullmatch(k) and type(v) is bool for k, v in attrs.items()), 'Invalid object features.')
        by_id[oid] = obj
    schemas = d['schemas']
    require(isinstance(schemas, list) and 1 <= len(schemas) <= MAX_SCHEMAS, 'Invalid schema count.')
    names = set()
    total = 0
    for s in schemas:
        exact(s, ('name','source_kind','target_kind','features','observations','requires','adds','removes','cost','blocked'), 'schema')
        name = s['name']
        require(isinstance(name, str) and KEY.fullmatch(name) and name not in names, 'Invalid or duplicate schema name.')
        names.add(name)
        for k in ('source_kind','target_kind'):
            require(isinstance(s[k], str) and KEY.fullmatch(s[k]), 'Invalid role kind.')
        fs = s['features']
        require(isinstance(fs, list) and 1 <= len(fs) <= MAX_FEATURES and all(isinstance(f, str) and re.fullmatch(r'(source|target)\.[A-Za-z][A-Za-z0-9_]{0,23}', f) for f in fs) and len(set(fs)) == len(fs), 'Invalid role features.')
        require(type(s['cost']) is int and 1 <= s['cost'] <= 1000000, 'Invalid schema cost.')
        for k in ('requires','adds','removes'):
            require(isinstance(s[k], list) and len(s[k]) <= 24, 'Invalid template list.')
            # Validate even when no matching objects exist.
            vals = [ground(t,'Source','Target') for t in s[k]]
            require(len(set(vals)) == len(vals), 'Duplicate template.')
        require(bool(s['adds']), 'Schema must add a fact.')
        require(not set(s['adds']) & set(s['removes']), 'Conflicting templates.')
        blocked = s['blocked']
        require(isinstance(blocked,list) and len(blocked) <= MAX_PAIRS, 'Invalid exclusions.')
        require(all(isinstance(b,list) and len(b)==2 and all(isinstance(i,str) and i in by_id for i in b) for b in blocked), 'Invalid blocked pair.')
        sources = [o for o in objects if o['kind']==s['source_kind']]
        targets = [o for o in objects if o['kind']==s['target_kind']]
        total += sum(a['id'] != b['id'] for a in sources for b in targets)
        require(total <= MAX_PAIRS, 'Candidate grounding limit exceeded; narrow the supplied objects or schemas.')
    return base, objects, schemas


def discover(envelope):
    base, objects, schemas = validate(envelope)
    raw = base.to_dict()
    rows, inquiries, model_info = [], [], []
    for s in schemas:
        fs = s['features']
        rules = version_space(fs,s['observations'])
        model_info.append({'schema':s['name'],'surviving_rules':len(rules),'observations':len(s['observations']),
                           'state':'inconsistent' if not rules else 'consistent',
                           'examples_of_rules':[None if r is None else [[fs[i],v] for i,v in r] for r in rules[:5]]})
        for a in sorted(objects,key=lambda o:o['id']):
            for b in sorted(objects,key=lambda o:o['id']):
                if a['kind']!=s['source_kind'] or b['kind']!=s['target_kind'] or a['id']==b['id']:
                    continue
                src,tgt = a['id'],b['id']
                name = f"Hypothesis {s['name']}({src},{tgt})"
                record = {'schema':s['name'],'source':src,'target':tgt,'name':name}
                rows.append(record)
                grounded = {k:[ground(t,src,tgt) for t in s[k]] for k in ('requires','adds','removes')}
                # A candidate cannot resurrect a declared excluded transition under a new name.
                # Conservative effect-only equivalence may block legitimate alternatives.
                if [src,tgt] in s['blocked'] or any(x.status=='excluded' and x.adds==frozenset(grounded['adds']) and x.removes==frozenset(grounded['removes']) for x in base.actions):
                    record['status']='excluded'; continue
                roles = {'source':a,'target':b}
                values = {f:roles[f.split('.')[0]]['features'].get(f.split('.')[1]) for f in fs}
                if any(v is None for v in values.values()):
                    record.update(status='missing_features',missing=[f for f,v in values.items() if v is None]); continue
                row = boolean_row(values,fs)
                n = votes(rules,row)
                status = verdict(rules,row)
                record.update(status=status,features=values,supporting_rules=n,total_rules=len(rules))
                if status=='ambiguous':
                    # Minimax partition: maximize worst-case count removed, normalized per schema.
                    inquiries.append({'schema':s['name'],'source':src,'target':tgt,'features':values,'worst_case_eliminated':min(n,len(rules)-n),'total_rules':len(rules)})
                if status=='supported':
                    candidate = dict(name=name,**grounded,cost=s['cost'],conventional=False,status='unconfirmed')
                    require(not any(x['name']==name for x in raw['actions']), 'Generated action name collision.')
                    raw['actions'].append(candidate)
    require(len(raw['actions']) <= MAX_ACTIONS, 'Too many grounded actions; narrow the discovery problem.')
    augmented=Problem.parse(raw)
    # Exact comparison without the generated actions, using the same original goals.
    original=analyze(base)
    improved=analyze(augmented)
    inquiries.sort(key=lambda r:(-r['worst_case_eliminated']/r['total_rules'],r['schema'],r['source'],r['target']))
    return {'schemas':model_info,'candidates':rows,'next_inquiry':inquiries[0] if inquiries else None,
            'original':original,'augmented':improved,'augmented_model':augmented.to_dict(),
            'scope':'Rule agreement is conditional on supplied features, observations and the bounded conjunction hypothesis class. Effects and costs are supplied. Generated actions remain unconfirmed; no physical action, authority or safety is verified.'}


def add_observation(envelope, schema, source, target, success):
    """Record a user's observation about an eligible candidate, not permission to act."""
    import copy
    require(type(success) is bool,'Observation must be Boolean.')
    report=discover(envelope)
    choices=[r for r in report['candidates'] if (r['schema'],r['source'],r['target'])==(schema,source,target)]
    require(len(choices)==1 and 'features' in choices[0], 'No complete, non-excluded candidate matches that inquiry.')
    out=copy.deepcopy(envelope)
    s=next(s for s in out['discovery']['schemas'] if s['name']==schema)
    require(len(s['observations'])<MAX_ROWS,'Observation limit reached.')
    s['observations'].append({'features':choices[0]['features'],'success':success})
    return out
