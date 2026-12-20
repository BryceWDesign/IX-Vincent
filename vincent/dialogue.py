"""Native, controlled-English dialogue. No learned language model or action execution.

A conversation can construct a planning model, revise it explicitly, query its
cost and inspect the evidence used by another cognitive engine. Unknown prose
is not treated as a world fact. All plan availability is user-declared.
"""
import copy
import json
import re
from fractions import Fraction
from .core import Problem, analyze
from .counterfactual import resource_frontier
from .examples import action
from .chat import reply, explain, HELP
from .foundations import command, calculate, assess
from .independence import investigate, evaluate, validate_expr, transfer_instrument

ID = r'[A-Za-z0-9_][A-Za-z0-9_.:-]{0,63}'
IDS = rf'{ID}(?:\s*,\s*{ID})*'
LABEL = r'[A-Za-z][A-Za-z0-9_]{0,31}'
ACTION = re.compile(rf'I can (.+?) if I have ({IDS}|nothing) to get ({IDS}) in (\d{{1,7}}) (minutes|cost units)(?:; consume ({IDS}))?(?:; (alternative|conventional))?(?:; (available|unconfirmed|excluded))?\.?', re.I)
PLAN_HELP = ('Start with “I want delivered” and “I have document”. Then declare an option: '
             '“I can email it if I have document to get delivered in 4 minutes; alternative; unconfirmed”. '
             'Say “show draft”, “use this model”, or “discard draft”. '
             'Every identifier is a fact label, and commas separate labels. '
             'Options default to unconfirmed. I do not infer physical feasibility from a sentence.')


def split_ids(s):
    return [x.strip() for x in s.split(',')]


def _mode(model):
    if not isinstance(model, dict): return 'none'
    for k in ('factorization','capability_formation','knowledge_transfer','history_transfer','world','history','spatial','numeric','independence','transfer','assumption_review','discovery'):
        if k in model: return k
    return 'planning'


def _report(model):
    if _mode(model) != 'planning':
        return None
    return analyze(Problem.parse(model))


def _draft(d, unit='minutes'):
    if 'draft' not in d:
        d['draft'] = {'initial': [], 'goal': [], 'actions': [], 'unit': unit}
    return d['draft']


def _instrument_report(model):
    if _mode(model) != 'independence': return None
    if 'reuse_instrument' in model:
        return transfer_instrument(model['reuse_instrument'], model, model['channel_mapping'])['target']
    return investigate(model)


def converse(message, model, context):
    """Return answer, model; caller persists context atomically.

    Only explicit declarations mutate the world. Model changes are staged and
    validated before activation. Legacy commands remain available unchanged.
    """
    s = message.strip(); low = s.lower().rstrip('?! .')
    d = context.setdefault('dialogue', {})
    if low in {'start a problem','new problem','build a model'}:
        d['draft'] = {'initial':[], 'goal':[], 'actions':[], 'unit':'minutes'}
        return 'New draft. '+PLAN_HELP, model
    if low in {'conversation help','how do i talk to you'}:
        return PLAN_HELP + '\n\nAsk “how much would I save?”, “what is the goal?”, “what can I verify?”, “which resources could help: tool,spare”, or “what was my last result?”. Use native labs for learning and analogy. General prose is not supported.', model
    if low == 'discard draft':
        d.pop('draft',None); return 'Draft discarded; active model unchanged.',model
    if low == 'show draft':
        return ('Draft: '+json.dumps(d['draft'],sort_keys=True) if 'draft' in d else 'No draft. '+PLAN_HELP),model
    m=re.fullmatch(rf'I (want|have) ({IDS})\.?',s,re.I)
    if m:
        key='goal' if m[1].lower()=='want' else 'initial'
        draft=_draft(d); candidate=split_ids(m[2]);
        from .core import facts
        facts(candidate); draft[key]=candidate;
        return f'Draft {key} set to '+', '.join(draft[key])+'. Active model unchanged.',model
    m=ACTION.fullmatch(s)
    if m:
        name,pre,add,cost,unit,rem,kind,status=m.groups()
        draft=_draft(d,unit.lower())
        if draft['actions'] and draft['unit']!=unit.lower(): return 'Use one cost unit throughout a draft.',model
        candidate=copy.deepcopy(draft);candidate['unit']=unit.lower()
        if any(a['name']==name for a in candidate['actions']): return 'An action with that name exists. Start a new draft or edit the model explicitly.',model
        candidate['actions'].append(action(name,[] if pre.lower()=='nothing' else split_ids(pre),split_ids(add),split_ids(rem) if rem else [],int(cost),kind is None or kind.lower()=='conventional',(status or 'unconfirmed').lower()))
        # Validate actions even before the user has supplied the actual goal.
        check=copy.deepcopy(candidate);check['goal']=check['goal'] or ['draft_placeholder']
        Problem.parse(check); d['draft']=candidate
        return 'Draft action added: '+name+'. Status: '+candidate['actions'][-1]['status']+' (user declaration, not verification).',model
    if low in {'use this model','solve my draft'}:
        if 'draft' not in d:return 'No draft to activate. '+PLAN_HELP,model
        p=Problem.parse(d['draft']); result=analyze(p); d.pop('draft');d['focus']='planning'
        return 'Draft activated.\n\n'+explain(result),p.to_dict()
    if low in {'what is the goal','what are we trying to achieve','what are we solving'}:
        if _mode(model)=='planning': return 'The active required goal is '+', '.join(sorted(Problem.parse(model).goal))+'.',model
        if _mode(model) in ('transfer','assumption_review','discovery'):
            p=Problem.parse(model[_mode(model)]['problem']);return 'The active required goal is '+', '.join(sorted(p.goal))+'.',model
        return 'No explicit planning goal in this conversation. '+PLAN_HELP,model
    if low in {'how much would i save','how much time would i save','is it cheaper','compare the costs'}:
        r=_report(model)
        if r is None:return 'Load a planning model with comparable costs first.',model
        a,b,h=r['conventional']['cost'],r['vincent']['cost'],r['hypothesis'];unit=r['unit']
        if a is None or b is None: return 'A numerical saving requires both an available plan and a conventional reference.\n\n'+explain(r),model
        text=f'Available modeled saving: {a-b} {unit} ({float(Fraction(a-b,a)*100):.2f}%).' if a else f'Available modeled saving: {a-b} {unit}; percentage undefined for zero baseline.'
        if h: text+=f' If the unconfirmed alternative were established: {a-h["cost"]} {unit} saved against the baseline. This is conditional.'
        return text+' All costs are supplied assumptions.',model
    m=re.fullmatch(rf'(?:what if I had|which resources could help:)\s+({IDS})[?.]?',s,re.I)
    if m:
        if _mode(model)!='planning':return 'Load a planning model first.',model
        p=Problem.parse(model);r=resource_frontier(p,split_ids(m[1]))
        d.update(last=json.dumps(r,sort_keys=True),focus='counterfactual')
        if not r['solutions']:return 'No supported counterfactual plan found. '+r['scope'],model
        out=['Counterfactual only; active model unchanged.']
        if r['minimum_additions'] is not None:out.append(f"Minimum added resource facts: {r['minimum_additions']}.")
        else:out.append('Search limits prevent establishing a minimum.')
        for sol in r['solutions']:
            out.append('Assume '+(', '.join(sol['assume']) or 'nothing')+f"; action cost {sol['cost']} {p.unit}; "+(' → '.join(sol['steps']) or 'goal already met')+'.')
        out.append(r['scope']);return '\n\n'.join(out),model
    if low in {'what can i verify','what needs verification','what is uncertain'}:
        mode=_mode(model)
        if mode=='planning':
            r=_report(model);h=r['hypothesis'];names=h['unconfirmed'] if h else ()
            return ('Verify the eligibility and modeled costs of: '+', '.join(names)+'.' if names else 'No cheaper conditional plan was found. The supplied facts and costs still require independent verification.'),model
        if mode!='none':return reply('what should i test',model)
        return 'No active model. State your objective and the evidence you have.',model
    if low in {'what was my last result','what was the last result'}:
        return ('Last native reasoning result: '+d['last'] if 'last' in d else 'No prior native reasoning result.'),model
    if low in {'why did you say that','explain your last answer'} or (low=='why' and d.get('focus') in {'arithmetic','evidence','logic','retrieval','counterfactual','instrument'}):
        focus=d.get('focus')
        if focus=='arithmetic':return 'I evaluated the supplied expression using exact rational arithmetic. I did not estimate or use external inference.',model
        if focus=='evidence':return 'I used declared containment links, rejected disputed relationships and checked whether a supported path remained. The original assertions are not verified facts.',model
        if focus=='logic':return 'I checked all assignments within the bounded Boolean grammar for consistency and counterexamples.',model
        if focus=='counterfactual':return 'I searched subsets of your declared candidate resources and replayed available actions. These are hypothetical assumptions, not verified acquisitions.',model
        if focus=='instrument':return 'I evaluated a previously retained expression on its audited source-domain input. It does not establish validity in another environment.',model
        if focus=='retrieval':return 'I matched words in imported documents; lexical overlap does not establish truth.',model
        if model is not None:return reply('why',model)
        return 'There is no active reasoning context to explain.',model
    m=re.fullmatch(r'(?:what is|what\x27s|compute)\s+([0-9.()+*/\-\s]+)\??',s,re.I)
    if m:
        value=calculate(m[1]);d.update(last=value,number=value,focus='arithmetic');return 'Exact result: '+value,model
    m=re.fullmatch(r'(?:now\s+)?(add|subtract|multiply by|divide by)\s+([0-9.()+*/\-\s]+)\??',s,re.I)
    if m:
        if d.get('focus')!='arithmetic' or 'number' not in d:return 'No current arithmetic result. Calculate an expression first.',model
        op={'add':'+','subtract':'-','multiply by':'*','divide by':'/'}[m[1].lower()]
        value=calculate(f'({d["number"]}){op}({m[2]})');d.update(last=value,number=value,focus='arithmetic');return 'Exact result: '+value,model
    m=re.fullmatch(rf'(?:according to|source) ({ID}),?\s+({ID} is (?:not )?inside {ID})\.?',s,re.I)
    if m:
        ans=command(f'evidence: {m[1]} | {m[2]}',context); d['focus']='evidence';return ans,model
    m=re.fullmatch(rf'(?:withdraw|remove) source ({ID})\.?',s,re.I)
    if m:
        ans=command(f'retract: {m[1]}',context);d['focus']='evidence';return ans,model
    if low in {'is that still true','is it still true'}:
        if 'evidence_query' not in d or d.get('focus')!='evidence': return 'Please specify the assertion you want me to reassess.',model
        r=assess(context,*d['evidence_query']);ans=json.dumps(r,sort_keys=True);d['last']=ans;return ans,model
    m=re.fullmatch(rf'keep this instrument as ({LABEL})\.?',s,re.I)
    if m:
        report=_instrument_report(model); bank=d.setdefault('instruments',{})
        if not report or not report['instrument']:return 'No independently audited finite-domain instrument is available to retain.',model
        if m[1] in bank:return 'That instrument name already exists; choose a new name.',model
        if len(bank)>=32:return 'Instrument storage limit reached.',model
        bank[m[1]]=report['instrument'];return 'Retained '+m[1]+' for its audited finite input domain only.',model
    if low=='list instruments':return 'Retained instruments: '+(', '.join(sorted(d.get('instruments',{}))) or 'none')+'.',model
    m=re.fullmatch(rf'apply ({LABEL}) to ([01](?:\s*,\s*[01]){{0,3}})\.?',s,re.I)
    if m:
        instrument=d.get('instruments',{}).get(m[1]);row=tuple(int(x) for x in m[2].split(','))
        if not instrument:return 'No retained instrument with that name.',model
        if len(row)!=len(instrument['channels']):return 'Row does not match the instrument input domain.',model
        expr,_=validate_expr(instrument['expression'],len(row));v=evaluate(expr,row)
        d.update(last=str(v),focus='instrument');return f'Audited source-domain prediction: {v}. A different environment requires fresh evidence.',model
    # Existing structured commands, including native laboratories, remain independent.
    ans=command(s,context)
    if ans is not None:
        if s.lower().startswith('calculate '):d.update(last=ans,number=ans.removeprefix('Exact result: '),focus='arithmetic')
        elif s.lower().startswith(('evidence:','retract:')):d['focus']='evidence'
        elif (q:=re.fullmatch(rf'is ({ID}) inside ({ID})\?',s,re.I)):
            d.update(focus='evidence',evidence_query=list(q.groups()),last=ans)
        elif s.lower().startswith('logic:'):d.update(focus='logic',last=ans)
        elif s.lower().startswith('research '):d.update(focus='retrieval',last=ans)
        else:d.update(focus='memory',last=ans)
        return ans,model
    ans,new=reply(s,model)
    if ans==HELP:
        # Do not use the old active model to silently answer an unrelated question.
        return 'I cannot yet interpret that request reliably. '+PLAN_HELP+' You can also import an explicit model or use the optional local draft adapter.',model
    if new is not None:d.update(focus=_mode(new),last=ans[:8192])
    return ans,new
