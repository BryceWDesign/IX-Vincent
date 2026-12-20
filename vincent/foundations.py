"""Bounded native reasoning. No eval, external inference, or action execution."""
from __future__ import annotations
import ast
from collections import deque
from fractions import Fraction
from itertools import product
import hashlib
import re

IDENT = r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}'
FACT = re.compile(rf'({IDENT}) is (not )?inside ({IDENT})\.?', re.I)
QUERY = re.compile(rf'is ({IDENT}) inside ({IDENT})\?', re.I)
MAX_SOURCES = 256
MAX_DOCS = 32
MAX_DOC_CHARS = 65536


def _bounded(x):
    if max(x.numerator.bit_length(), x.denominator.bit_length()) > 4096:
        raise ValueError('Arithmetic magnitude exceeds limit.')
    return x


def calculate(expression: str) -> str:
    """Exact rational evaluation of a deliberately small arithmetic grammar."""
    if len(expression) > 512:
        raise ValueError('Expression too long.')
    try:
        root = ast.parse(expression.strip(), mode='eval')
    except (SyntaxError, RecursionError) as exc:
        raise ValueError('Invalid arithmetic expression.') from exc
    if sum(1 for _ in ast.walk(root)) > 128:
        raise ValueError('Expression too complex.')
    def visit(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            # Read decimal token, not its binary float approximation.
            token = ast.get_source_segment(expression.strip(), n)
            if not token or not re.fullmatch(r'(?:\d+(?:\.\d*)?|\.\d+)', token):
                raise ValueError('Only ordinary decimal and integer literals are supported.')
            return _bounded(Fraction(token))
        if isinstance(n, ast.UnaryOp) and type(n.op) in (ast.UAdd, ast.USub):
            v = visit(n.operand)
            return v if isinstance(n.op, ast.UAdd) else -v
        if isinstance(n, ast.BinOp):
            a, b = visit(n.left), visit(n.right)
            if isinstance(n.op, ast.Add): return _bounded(a+b)
            if isinstance(n.op, ast.Sub): return _bounded(a-b)
            if isinstance(n.op, ast.Mult): return _bounded(a*b)
            if isinstance(n.op, ast.Div):
                if not b: raise ValueError('Division by zero.')
                return _bounded(a/b)
            if isinstance(n.op, ast.Pow):
                if b.denominator != 1 or abs(b) > 32 or (not a and b < 0):
                    raise ValueError('Only bounded integer powers are supported.')
                return _bounded(a**int(b))
        raise ValueError('Unsupported arithmetic operation.')
    return str(visit(root.body))


def _formula(s):
    if not isinstance(s, str) or len(s) > 512: raise ValueError('Invalid formula length.')
    try: node = ast.parse(s, mode='eval')
    except (SyntaxError, RecursionError) as exc: raise ValueError('Invalid Boolean formula.') from exc
    nodes=list(ast.walk(node))
    if len(nodes)>96: raise ValueError('Formula too complex.')
    for n in nodes:
        if not isinstance(n, (ast.Expression, ast.Name, ast.Load, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.Constant)) or (isinstance(n,ast.Constant) and type(n.value) is not bool):
            raise ValueError('Use names, True, False, and, or, not.')
    if any(isinstance(n,ast.UnaryOp) and not isinstance(n.op,ast.Not) for n in nodes): raise ValueError('Unsupported unary operator.')
    return node.body, {n.id for n in nodes if isinstance(n, ast.Name)}


def _bool(n, env):
    if isinstance(n,ast.Name): return env[n.id]
    if isinstance(n,ast.Constant): return n.value
    if isinstance(n,ast.UnaryOp): return not _bool(n.operand,env)
    if isinstance(n.op,ast.And): return all(_bool(v,env) for v in n.values)
    return any(_bool(v,env) for v in n.values)


def entail(premises, conclusion):
    """Exhaustive bounded model checking; counterexamples rather than guessing."""
    if not isinstance(premises,list) or len(premises)>32: raise ValueError('At most 32 premises.')
    parsed=[_formula(s) for s in [*premises,conclusion]]
    names=sorted(set().union(*(names for _,names in parsed)))
    if len(names)>10: raise ValueError('At most 10 Boolean variables.')
    models=0; yes=no=None
    for values in product((False,True),repeat=len(names)):
        env=dict(zip(names,values))
        if all(_bool(p,env) for p,_ in parsed[:-1]):
            models+=1
            if _bool(parsed[-1][0],env):
                if yes is None: yes=env
            elif no is None: no=env
    status='inconsistent' if not models else 'entailed' if no is None else 'refuted' if yes is None else 'underdetermined'
    return dict(status=status,models=models,supporting_model=yes,counterexample=no)


def empty_context(): return {'sources':{},'notes':{},'documents':{}}


def ingest(context,source,text):
    if not isinstance(source,str) or not re.fullmatch(IDENT,source): raise ValueError('Invalid source identifier.')
    if not isinstance(text,str): raise ValueError('Expected a containment assertion.')
    m=FACT.fullmatch(text.strip().removesuffix('.'))
    if not m: raise ValueError('Use: a is inside b. or a is not inside b.')
    a, neg, b=m.groups()
    if a==b: raise ValueError('Self-containment is outside this model.')
    if source not in context['sources'] and len(context['sources'])>=MAX_SOURCES: raise ValueError('Source limit reached.')
    context['sources'][source]={'a':a,'b':b,'positive':not bool(neg),'text':text}


def assess(context,a,b):
    """Conservative containment inference with source provenance and conflict cuts.

    Remove explicit disputed links; also detect indirect contradiction of a
    negative assertion and cut *all* positive edges participating in any such
    path. This is conservative, not complete paraconsistent entailment.
    """
    pos={}; neg={}
    for source,r in sorted(context['sources'].items()):
        (pos if r['positive'] else neg).setdefault((r['a'],r['b']),[]).append(source)
    def reach(edges, start, reverse=False):
        out={start}; q=deque([start])
        while q:
            x=q.popleft()
            for u,v in edges:
                if reverse: u,v=v,u
                if u==x and v not in out: out.add(v);q.append(v)
        return out
    # Containment is modeled as a strict relation; cycles are inconsistent.
    disputed=set(); conflicts=[]
    for u,v in sorted(pos):
        if u in reach(pos,v): disputed.add((u,v))
    for u,v in sorted(neg):
        left=reach(pos,u); right=reach(pos,v,True)
        if v in left:
            cut={(x,y) for x,y in pos if x in left and y in right}
            disputed.update(cut)
            conflicts.append({'negative_sources':neg[(u,v)],'positive_sources':sorted({s for e in cut for s in pos[e]})})
    clean={e:s for e,s in pos.items() if e not in disputed}
    q=deque([(a,[])]); seen={a}; proof=None
    while q:
        x,path=q.popleft()
        for (u,v),sources in sorted(clean.items()):
            if u!=x or v in seen: continue
            new=path+[{'from':u,'to':v,'sources':sources}]
            if v==b: proof=new; q.clear();break
            seen.add(v);q.append((v,new))
        if proof: break
    contested=(a,b) in neg and b in reach(pos,a)
    if a==b: status='unknown'; value=None
    elif proof: status='answer';value=True
    elif (a,b) in neg and not contested: status='answer';value=False
    else: status='unknown';value=None
    return dict(status=status,value=value,proof=proof or [],negative_sources=neg.get((a,b),[]),conflicts=conflicts,quarantined_edges=[list(e) for e in sorted(disputed)],scope='Declared evidence only; source truth and independence are not verified.')


def add_document(context,title,text):
    if not isinstance(title,str) or not re.fullmatch(IDENT,title): raise ValueError('Invalid document identifier.')
    if not isinstance(text,str) or not 0<len(text)<=MAX_DOC_CHARS: raise ValueError('Document length out of bounds.')
    if title not in context['documents'] and len(context['documents'])>=MAX_DOCS: raise ValueError('Document limit reached.')
    context['documents'][title]=text


def research(context,subject,property_name):
    """Exact token intersection on imported text; never reads arbitrary paths."""
    tokens=lambda s:set(re.findall(r'\w+',s.casefold()))
    required=tokens(subject)|tokens(property_name)
    if not required or not tokens(subject) or not tokens(property_name): raise ValueError('Two nonempty query terms required.')
    hits=[]
    for title,text in sorted(context['documents'].items()):
        lines=[{'line':i,'text':line.strip()[:1000]} for i,line in enumerate(text.splitlines(),1) if required<=tokens(line)]
        if lines: hits.append(dict(title=title,sha256=hashlib.sha256(text.encode()).hexdigest(),excerpts=lines[:3]))
    return dict(status='retrieved_evidence' if hits else 'unknown',sources=hits[:8],truth_verified=False,scope='Lexical matches in explicitly supplied documents; not fact verification.')


def command(message,context):
    """Structured text commands; None means delegate to original chat."""
    s=message.strip(); low=s.lower()
    if low.startswith('calculate '): return 'Exact result: '+calculate(s[10:])
    if low.startswith('solve equation:'):
        import json
        from .algebra import solve_equation
        return json.dumps(solve_equation(s.split(':',1)[1]),sort_keys=True)
    if low.startswith('logic:'):
        import json
        obj=json.loads(s.split(':',1)[1]); r=entail(obj['premises'],obj['conclusion']); return json.dumps(r,sort_keys=True)
    if low.startswith('evidence:'):
        source,sep,text=s.split(':',1)[1].strip().partition('|')
        if not sep: raise ValueError('Use evidence: source | assertion')
        ingest(context,source.strip(),text.strip());return 'Recorded declared evidence from '+source.strip()+'. Not independently verified.'
    if low.startswith('retract:'):
        source=s.split(':',1)[1].strip(); existed=context['sources'].pop(source,None)
        return 'Evidence retracted.' if existed else 'No such evidence source.'
    m=QUERY.fullmatch(s)
    if m:
        import json
        return json.dumps(assess(context,*m.groups()),sort_keys=True)
    if low.startswith('remember:'):
        key,sep,value=s.split(':',1)[1].strip().partition('|');key=key.strip();value=value.strip()
        if not sep or not re.fullmatch(IDENT,key) or not 0<len(value)<=4096: raise ValueError('Use remember: key | value (max 4096 characters).')
        if key not in context['notes'] and len(context['notes'])>=256: raise ValueError('Note limit reached.')
        context['notes'][key]=value;return 'Stored your supplied note, not a verified fact.'
    if low.startswith('recall:'):
        key=s.split(':',1)[1].strip();return 'Stored note: '+context['notes'][key] if key in context['notes'] else 'No stored note for that key.'
    if low.startswith('forget:'):
        key=s.split(':',1)[1].strip();return 'Note removed from active context; earlier chat history may still contain it.' if context['notes'].pop(key,None) is not None else 'No stored note for that key.'
    if low.startswith('document:'):
        title,sep,text=s.split(':',1)[1].strip().partition('|')
        if not sep: raise ValueError('Use document: identifier | text')
        add_document(context,title.strip(),text);return 'Document imported as unverified text.'
    if low.startswith('research '):
        import json
        a,sep,b=s[9:].partition(':')
        if not sep: raise ValueError('Use Research subject: property')
        return json.dumps(research(context,a,b),sort_keys=True,ensure_ascii=False)
    if low=='foundation help': return ('Native commands: calculate 2/3 + 1/4; solve equation: 3*x=6; evidence: source | a is inside b.; is a inside b?; retract: source; '
        'logic: {"premises":["not A or B","A"],"conclusion":"B"}; remember: key | text; recall: key; forget: key; '
        'document: title | text; Research subject: property. These are bounded grammars, not general conversation.')
    return None
