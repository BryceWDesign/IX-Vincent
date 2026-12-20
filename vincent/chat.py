"""Small, explicit conversational protocol. No general-language comprehension claim."""
import json
import copy
from .core import Problem, analyze
from .examples import EXAMPLES
from .discovery import discover, add_observation
from .discovery_examples import resource_lab
from .invention import transfer, review_assumptions
from .invention_examples import analogy_lab, assumption_lab
from .independence import investigate, transfer_instrument, lab, observe
from .numeric import investigate_numeric, add_numeric_observation, lab as numeric_lab, sequence, integer
from .spatial import investigate_spatial, add_spatial_pair, lab as spatial_lab, grid, rows
from .world import investigate_world, add_receipt, lab as world_lab, query as world_query
from .history import investigate_history, add_trace, lab as history_lab, actions as history_actions
from .transfer_learning import investigate_transfer_learning, lab as knowledge_lab
from .history_transfer import investigate_history_transfer, lab as history_transfer_lab
from .capability import investigate_capability, lab as capability_lab
from .factorization import investigate_factorization, lab as factorization_lab

HELP = ('I can compare methods and work backward from a goal in a finite action model. '
        'Try “mountain”, “workshop”, or paste a JSON problem using the Model panel. '
        'Then ask “solve”, “why”, “alternatives”, or “what is missing?”. '
        'I cannot infer a reliable world model from arbitrary prose. Use the editable model, '
        'or the optional local model draft tool, and review the assumptions yourself. '
        'To record your own assessment of an unconfirmed action, use “confirm: exact action name” or “exclude: exact action name”. '
        'Try “resource lab” to form alternatives from observations, “discover”, or “what should I test?”. Type “foundation help” in browser chat for native arithmetic, logic, evidence and memory commands. Try “analogy lab” or “assumption lab” for inventive reasoning, or “independence lab” for representation reconstruction. Try “numeric lab” to infer integer rules from examples. Try “spatial lab” to infer a grid transformation. Try “world lab” for opaque action learning, or “history lab” to reconstruct hidden states. Try “knowledge transfer lab” to infer new structural role bindings or “history transfer lab” to adapt a learned transducer, or “capability lab” to form and audit reusable executable capabilities, or “factorization lab” to infer unknown separable Boolean relationships.')


def explain(result):
    v, c, h = result['vincent'], result['conventional'], result['hypothesis']
    unit = result['unit']
    out = []
    if v['status'] == 'solved':
        out.append(f"Best available modeled plan: {v['cost']} {unit}. " + (' → '.join(v['steps']) or 'Goal already satisfied.'))
    else:
        out.append('No available plan found.' if v['status']=='unreachable' else 'Search limit reached; feasibility remains undetermined.')
    if c['cost'] is not None and v['cost'] is not None:
        out.append(f"Conventional-only baseline: {c['cost']} {unit}; modeled savings: {c['cost']-v['cost']} {unit}.")
    elif c['status']=='unreachable':
        out.append('Conventional-only search found no route in the supplied model.')
    elif c['status']=='limit':
        out.append('Conventional-only search reached its limit.')
    if h:
        out.append(f"Conditional alternative: {h['cost']} {unit}. " + ' → '.join(h['steps']) +
                   '. Not established: ' + ', '.join(h['unconfirmed']) + '.')
    if result['conditional_search_status']=='limit':
        out.append('Conditional search reached its limit; better hypotheses may remain unexplored.')
    out.append(result['scope'])
    return '\n\n'.join(out)


def explain_discovery(report):
    from collections import Counter
    counts=Counter(r['status'] for r in report['candidates'])
    out=['Alternative formation: ' + ', '.join(f'{n} {k}' for k,n in sorted(counts.items())) + '.']
    for row in report['schemas']:
        out.append(f"{row['schema']}: {row['surviving_rules']} surviving rules from {row['observations']} observations.")
        if row['state']=='inconsistent':
            out.append('No rule fits all observations within the allowed hypothesis class. Withdraw related generated actions; inspect evidence or change the representation.')
    for row in report['candidates']:
        out.append(f"{row['schema']}({row['source']},{row['target']}): {row['status']}" +
                   (f" ({row['supporting_rules']}/{row['total_rules']} rules accept)" if 'supporting_rules' in row else '')+'.')
    inquiry=report['next_inquiry']
    if inquiry:
        out.append(f"Suggested evidence to obtain: {inquiry['schema']}({inquiry['source']},{inquiry['target']}). "
                   f"Either result eliminates at least {inquiry['worst_case_eliminated']} of {inquiry['total_rules']} rules. "
                   f"Record an observation with: observe: {inquiry['schema']} {inquiry['source']} {inquiry['target']} yes (or no). "
                   'Use only independently obtained, appropriate observations; this is not an instruction to execute an action.')
    else:
        out.append('No discriminating inquiry among complete, eligible candidates. This does not prove the model is complete.')
    out.append(explain(report['augmented']))
    out.append(report['scope'])
    return '\n\n'.join(out)


def explain_invention(model):
    if 'transfer' in model:
        report=transfer(model)
        out=['Structural analogy: deriving candidate effects from source observations, not a supplied target action.']
        for r in report['episodes']:
            out.append(f"{r['episode']}: {r['status']}; {r['mapping_count']} mappings, {r['distinct_transitions']} distinct transitions.")
            if r['status']=='hypothesis':
                v=r['example_transitions'][0]
                out.append('Candidate requires '+', '.join(v['requires'])+'; adds '+', '.join(v['adds'])+'; removes '+', '.join(v['removes'])+'.')
            elif r['status']=='ambiguous':
                out.append('Different mappings imply different actions. Obtain additional relational evidence before choosing.')
        out.extend([explain(report['augmented']),report['scope']])
        return '\n\n'.join(out)
    report=review_assumptions(model)
    out=['Original goal stays fixed: '+', '.join(report['original_goal'])+'.',
         'All preferences retained: '+str(report['all_conditions']['plan']['cost'])+'; '+report['all_conditions']['plan']['status']+'.']
    for r in report['frontier']:
        out.append('Reconsider '+(', '.join(r['relaxed']) or 'nothing')+f"; cost {r['plan']['cost']}; "+(' → '.join(r['plan']['steps']) or 'goal already met')+'.')
    if not report['complete']: out.append('Search limit reached; frontier may be incomplete.')
    out.append(report['scope'])
    return '\n\n'.join(out)


def explain_independence(report):
    out=[f"Representation: {report['stage']}. {report['surviving_functions']} of {report['grammar_functions']} distinct functions survive."]
    if report['narrow_conflicts']:
        out.append('The original primary channels cannot explain the observed labels; additional declared channels are necessary.')
    if report['candidate']:
        out.append('Unique expression within the declared grammar: '+report['candidate']['text']+'.')
    if report['next_inquiry']:
        q=report['next_inquiry']
        out.append(f"Next useful observation: {q['x']}; eliminates at least {q['worst_case_eliminated']} candidates. Enter sample: {','.join(map(str,q['x']))} = 0 (or 1) only after obtaining a label.")
    else:
        out.append('No further discriminating eligible observation found.')
    if report['audit']['count']:
        out.append('Held-out audit: '+json.dumps(report['audit']))
    if report['instrument']:
        out.append('Finite-domain instrument acquired: '+json.dumps(report['instrument']))
    else:
        out.append('No audited instrument issued.')
    out.append(report['scope'])
    return '\n\n'.join(out)


def explain_numeric(report):
    out=[f"Numerical rule discovery: {report['stage']}. {report['distinct_behaviors']} distinct fitting behaviors on the declared input domain.",
         f"Positional representations: {report['positional_behaviors']}; including raw aggregate representations: {report['aggregate_behaviors']}."]
    if 'source_review' in report:
        src=report['source_review'];out.append(f"Declared calibrated source policy: {src['accepted_observations']} accepted and {src['ignored_observations']} ignored receipts. Actual source independence is not verified.")
    if report['witnesses']:
        out.append('Shortest fitting witnesses: '+ '; '.join(w['expression'] for w in report['witnesses'][:4])+'.')
    for row in report['predictions']:
        full='withheld' if row['full'] is None else str(row['full'])
        preferred='withheld' if row['preferred'] is None else str(row['preferred'])
        out.append(f"{row['x']}: full consensus {full}; preferred proposal {preferred}." + (' Measured label.' if row['observed'] else ''))
    if report['next_inquiry']:
        q=report['next_inquiry']
        out.append(f"Suggested next observation: {q['x']}. At least {q['worst_case_eliminated']} projected behaviors can be distinguished under the finite contract. Enter rule sample: "+','.join(map(str,q['x']))+' = value after obtaining a label (or rule sample SOURCE: ... for a source-scoped model).')
    else:
        out.append('No discriminating inquiry from the eligible pool.')
    if report['audit']['count']:
        out.append('Held-out audit (declared evidence): '+json.dumps(report['audit']))
    if report['audit']['withdrawn']:
        out.append('Audit contradicted the candidate space or preferred prediction. Unmeasured forecasts withdrawn; acquire fresh evidence in a new epoch.')
    out.append(report['scope'])
    return '\n\n'.join(out)


def parse_numeric_row(text):
    return list(sequence([int(x.strip()) for x in text.strip().split(',')]))


def explain_spatial(report):
    expanded=report["expanded"];pixel=report["pixel"]
    out=[f"Spatial structure discovery: {report['status']}. {report['fitting_programs']} of {report['attempted_programs']} programs fit the training examples.",
         f"Projected behaviors: {expanded['distinct_behaviors']} across the expanded grammar; {pixel['distinct_behaviors']} pixel-only."]
    if expanded["witnesses"]:
        out.append("Shortest fitting witnesses: "+json.dumps(expanded["witnesses"][:3]))
    for i,p in enumerate(expanded["predictions"],1):
        out.append(f"Query {i}: full consensus {json.dumps(p['full']) if p['full'] is not None else 'withheld'}; preferred proposal {json.dumps(p['preferred']) if p['preferred'] is not None else 'withheld'}.")
    if report["next_inquiry"]:
        out.append("Suggested discriminating input (label must be obtained separately): "+json.dumps(report["next_inquiry"]["input"]))
    else:
        out.append("No discriminating eligible input selected.")
    if expanded["audit"]["count"]:
        out.append("Held-out audit: "+json.dumps(expanded["audit"]))
    out.append(report["scope"])
    return "\n\n".join(out)


def explain_world(report):
    l=report["learner"]
    out=[f"Unfamiliar-world learning: {l['ledger_receipts']} observed receipts across {len(l['actions'])} opaque actions."]
    for t,a in l["actions"].items():
        out.append(f"{t}: {a['status']}; epoch {a['epoch']}, {a['receipts']} active receipts, predictions {'enabled' if a['prediction_gate'] else 'quarantined or insufficient evidence'}.")
    for row in report["predictions"]:
        out.append("Full consensus: "+json.dumps(row["full"])+"; preferred proposal: "+json.dumps(row["preferred"]))
    if report["inquiry"]:out.append("Suggested legal pool observation: "+json.dumps(report["inquiry"]))
    if l["suspected_changes"]:out.append("Suspected changes (not verified causes): "+json.dumps(l["suspected_changes"]))
    if "corroboration" in l:out.append("Corroboration: "+json.dumps(l["corroboration"]))
    if "plan" in report:out.append("Conditional modeled plan: "+json.dumps(report["plan"]))
    out.append(report["scope"])
    return "\n\n".join(out)

def explain_history(report):
    out=[f"Hidden-history reconstruction: {report['status']}; minimum inferred states {report['states']}; {report['model_count']} fitting minimal partial transducers."]
    for row in report["predictions"]:
        out.append(json.dumps(row["actions"])+": "+("withheld" if row["prediction"] is None else json.dumps(row["prediction"])))
    if report["next_inquiry"]:out.append("Suggested reset trace to observe: "+json.dumps(report["next_inquiry"]))
    if report["audit"]["count"]:out.append("Held-out audit: "+json.dumps(report["audit"]))
    out.append(report["scope"])
    return "\n\n".join(out)


def explain_knowledge_transfer(report):
    src=report["source"];tr=report["transfer"];fresh=report["fresh"]
    out=[f"Knowledge transfer: {src['program_count']} source-fitting executable programs.",
         f"Target binding candidates still fitting: {tr['prior_fitting']}; active candidates {tr['active_count']}; fallback to fresh: {tr['adapted']}."]
    for i,(p,q) in enumerate(zip(tr["predictions"],fresh["predictions"])):
        out.append(f"Query {i+1}: transfer full {p['full']}, preferred {p['preferred']}; fresh full {q['full']}, preferred {q['preferred']}.")
    if report["next_probe"]:out.append("Suggested unlabeled challenge input: "+json.dumps(report["next_probe"]))
    out.append("Counted work (source / transfer / fresh): "+json.dumps([src["work"],tr["work"],fresh["work"]]))
    out.append(report["scope"])
    return "\n\n".join(out)

def explain_history_transfer(report):
    src=report["source"];tr=report["transfer"];fresh=report["fresh"]
    out=[f"Latent-state transfer: source minimum states {src['states']}; {tr['candidate_count']} target candidates; fallback to fresh: {tr['adapted']}."]
    for i,(p,q) in enumerate(zip(tr["predictions"],fresh["predictions"])):
        out.append(f"Query {i+1}: transfer {p}; fresh {q}.")
    out.append("Counted work (source / transfer / fresh): "+json.dumps([src["work"],tr["work"],fresh["work"]]))
    out.append(report["scope"])
    return "\n\n".join(out)


def explain_capability(report):
    out = ["Cognitive capability formation (bounded executable compositions)."]
    if report["events"]:
        latest = report["events"][-1]
        if "status" in latest:
            out.append(f"Latest stage: {latest['status']}; {latest['fit_count']} fitting programs; preferred audit pass: {latest['preferred_audit_pass']}.")
            for i,p in enumerate(latest["predictions"],1):
                out.append(f"Query {i}: full {json.dumps(p['full'])}; preferred {json.dumps(p['preferred'])}.")
        elif "revoked" in latest:
            out.append("Challenge: revoked " + (", ".join(latest["revoked"]) or "none") + ".")
        else:
            out.append("Active-capability execution: "+json.dumps(latest["prediction"]) + ". Conditional, not independently verified.")
    for c in report["library"]:
        out.append(f"{c['id']} (generation {c['generation']}, {'active' if c['active'] else 'revoked'}): " + " → ".join(c["tokens"]))
    out.append(report["scope"])
    return "\n\n".join(out)


def explain_factorization(report):
    out=[f"Factorization: {report['status']}; {report['fit_count']} distinct fitting functions; audit passed: {report['audit_pass']}."]
    for p in report["predictions"]:
        line=f"{json.dumps(p['x'])}: full {p['full']}; audited {p['audited']}."
        if "coverage_audited" in p:
            line+=f" Coverage-gated {p['coverage_audited']}; {len(p['missing_projections'])} unobserved channel projections."
        out.append(line)
    if report["instrument"]:out.append("Audited finite witness: "+json.dumps(report["instrument"]))
    if report.get("coverage_probe"):out.append("Suggested unlabeled coverage inquiry: "+json.dumps(report["coverage_probe"]))
    elif report["next_inquiry"]:out.append("Suggested unlabeled disagreement inquiry: "+json.dumps(report["next_inquiry"]))
    out.append(report["scope"])
    if report.get("coverage_scope"):out.append(report["coverage_scope"])
    return "\n\n".join(out)


def reply(message, model):
    cmd = message.strip().lower().rstrip('?! .')
    if cmd=="factorization lab":
        obj=factorization_lab();return explain_factorization(investigate_factorization(obj)),obj
    if message.lstrip().startswith("{"):
        obj=json.loads(message)
        if isinstance(obj,dict) and "factorization" in obj:
            return explain_factorization(investigate_factorization(obj)),obj
    if isinstance(model,dict) and "factorization" in model:
        if cmd.startswith(("factorization observe:","factorization audit:","factorization predict:","factorization eligible:")):
            header,body=message.split(":",1);value=json.loads(body);new=copy.deepcopy(model);m=new["factorization"]
            kind=header.strip().lower()
            if kind=="factorization predict":
                m["queries"]=[value];return explain_factorization(investigate_factorization(new)),model
            if kind=="factorization eligible":m["eligible"]=value
            else:
                if not isinstance(value,dict) or set(value)!={"x","y"}:raise ValueError("binary receipt needs x and y")
                if kind=="factorization observe" and m.get("audit"):
                    raise ValueError("Training is sealed after audit; load a new unaudited model for another experiment.")
                m.setdefault("audit" if kind=="factorization audit" else "observations",[]).append(value)
                for key in ("queries","eligible"):
                    if key in m:m[key]=[x for x in m[key] if x!=value["x"]]
            return explain_factorization(investigate_factorization(new)),new
        if cmd in {"discover","solve","why","alternatives","what is missing","what should i test","analyze","compare","explain"}:
            return explain_factorization(investigate_factorization(model)),model
    if cmd in {"capability lab", "new capability library"}:
        obj=capability_lab() if cmd=="capability lab" else {"capability_formation":{"events":[]}}
        return explain_capability(investigate_capability(obj)),obj
    if message.lstrip().startswith("{"):
        obj=json.loads(message)
        if isinstance(obj,dict) and "capability_formation" in obj:
            return explain_capability(investigate_capability(obj)),obj
    if isinstance(model,dict) and "capability_formation" in model:
        if cmd.startswith(("capability stage:","capability challenge:","capability apply:")):
            header,body=message.split(":",1);value=json.loads(body);new=copy.deepcopy(model)
            kind=header.strip().lower()
            event=value if kind=="capability stage" else {"challenge" if kind=="capability challenge" else "apply":value}
            new["capability_formation"]["events"].append(event)
            answer=explain_capability(investigate_capability(new))
            return answer,model if kind=="capability apply" else new
        if cmd in {"discover","solve","why","alternatives","what is missing","what should i test","analyze","compare","explain","list capabilities"}:
            return explain_capability(investigate_capability(model)),model
    if cmd=="knowledge transfer lab":
        obj=knowledge_lab();return explain_knowledge_transfer(investigate_transfer_learning(obj)),obj
    if cmd=="history transfer lab":
        obj=history_transfer_lab();return explain_history_transfer(investigate_history_transfer(obj)),obj
    if message.lstrip().startswith("{"):
        obj=json.loads(message)
        if isinstance(obj,dict):
            if "knowledge_transfer" in obj:return explain_knowledge_transfer(investigate_transfer_learning(obj)),obj
            if "history_transfer" in obj:return explain_history_transfer(investigate_history_transfer(obj)),obj
    if isinstance(model,dict) and "knowledge_transfer" in model:
        if cmd.startswith(("transfer observe:","transfer source:","transfer predict:","transfer eligible:")):
            header,body=message.split(":",1);value=json.loads(body);new=copy.deepcopy(model)
            if header.strip().lower()=="transfer observe":new["knowledge_transfer"].setdefault("target",[]).append(value)
            elif header.strip().lower()=="transfer source":new["knowledge_transfer"].setdefault("source",[]).append(value)
            elif header.strip().lower()=="transfer eligible":new["knowledge_transfer"]["eligible"]=value
            else:
                new["knowledge_transfer"]["queries"]=[value]
                return explain_knowledge_transfer(investigate_transfer_learning(new)),model
            return explain_knowledge_transfer(investigate_transfer_learning(new)),new
        if cmd in {"discover","solve","why","alternatives","what is missing","what should i test","analyze","compare","explain"}:
            return explain_knowledge_transfer(investigate_transfer_learning(model)),model
    if isinstance(model,dict) and "history_transfer" in model:
        if cmd.startswith(("history transfer observe:","history transfer source:","history transfer predict:")):
            header,body=message.split(":",1);value=json.loads(body);new=copy.deepcopy(model)
            if header.strip().lower()=="history transfer observe":new["history_transfer"].setdefault("target",[]).append(value)
            elif header.strip().lower()=="history transfer source":new["history_transfer"].setdefault("source",[]).append(value)
            else:
                new["history_transfer"]["queries"]=[value]
                return explain_history_transfer(investigate_history_transfer(new)),model
            return explain_history_transfer(investigate_history_transfer(new)),new
        if cmd in {"discover","solve","why","alternatives","what is missing","what should i test","analyze","compare","explain"}:
            return explain_history_transfer(investigate_history_transfer(model)),model
    if cmd in {"world lab","new world","corroborated world"}:
        obj=world_lab() if cmd!="new world" else {"world":{"receipts":[],"queries":[],"eligible":[]}}
        if cmd=="corroborated world":obj["world"]["change_policy"]="corroborated"
        return explain_world(investigate_world(obj)),obj
    if cmd in {"history lab","new history"}:
        obj=history_lab() if cmd=="history lab" else {"history":{"traces":[],"queries":[],"eligible":[]}}
        return explain_history(investigate_history(obj)),obj
    if message.lstrip().startswith("{"):
        obj=json.loads(message)
        if isinstance(obj,dict):
            if "world" in obj:return explain_world(investigate_world(obj)),obj
            if "history" in obj:return explain_history(investigate_history(obj)),obj
    if isinstance(model,dict) and "world" in model:
        if cmd.startswith("world observe:"):
            new=add_receipt(model,json.loads(message.split(":",1)[1]))
            return explain_world(investigate_world(new)),new
        if cmd.startswith("world predict:"):
            q=world_query(json.loads(message.split(":",1)[1]));new=copy.deepcopy(model);new["world"]["queries"]=[q]
            return explain_world(investigate_world(new)),model
        if cmd.startswith("world plan:"):
            new=copy.deepcopy(model);new["world"]["plan"]=json.loads(message.split(":",1)[1])
            return explain_world(investigate_world(new)),model
        if cmd in {"discover","solve","why","alternatives","what is missing","what should i test","analyze","compare","explain"}:
            return explain_world(investigate_world(model)),model
    if isinstance(model,dict) and "history" in model:
        if cmd.startswith(("history observe:","history audit:")):
            header,body=message.split(":",1);new=add_trace(model,json.loads(body),audit=header.strip().lower()=="history audit")
            return explain_history(investigate_history(new)),new
        if cmd.startswith("history predict:"):
            q=history_actions(json.loads(message.split(":",1)[1]));new=copy.deepcopy(model);new["history"]["queries"]=[q]
            return explain_history(investigate_history(new)),model
        if cmd in {"discover","solve","why","alternatives","what is missing","what should i test","analyze","compare","explain"}:
            return explain_history(investigate_history(model)),model
    if cmd in {"spatial lab","new spatial rule"}:
        obj=spatial_lab() if cmd=="spatial lab" else {"spatial":{"train":[],"queries":[],"eligible":[]}}
        return explain_spatial(investigate_spatial(obj)),obj
    if message.lstrip().startswith("{"):
        obj=json.loads(message)
        if isinstance(obj,dict) and "spatial" in obj:
            return explain_spatial(investigate_spatial(obj)),obj
    if isinstance(model,dict) and "spatial" in model:
        if cmd.startswith(("grid sample:","grid audit:")):
            header,body=message.split(":",1);obj=json.loads(body)
            if not isinstance(obj,dict) or set(obj)!={"input","output"}:raise ValueError("grid pair needs input and output")
            new=add_spatial_pair(model,obj["input"],obj["output"],audit=header.strip().lower()=="grid audit")
            return explain_spatial(investigate_spatial(new)),new
        if cmd.startswith("grid predict:"):
            query=rows(grid(json.loads(message.split(":",1)[1])))
            new=copy.deepcopy(model);new["spatial"]["queries"]=[query]
            return explain_spatial(investigate_spatial(new)),model
        if cmd in {"discover","solve","why","alternatives","what is missing","what should i test","analyze","compare","explain"}:
            return explain_spatial(investigate_spatial(model)),model
    if cmd in {'numeric lab','new numeric rule'}:
        obj=numeric_lab() if cmd=='numeric lab' else {'numeric':{'observations':[],'queries':[],'eligible':[]}}
        return explain_numeric(investigate_numeric(obj)),obj
    if message.lstrip().startswith('{'):
        obj=json.loads(message)
        if isinstance(obj,dict) and 'numeric' in obj:
            return explain_numeric(investigate_numeric(obj)),obj
    if isinstance(model,dict) and 'numeric' in model:
        if cmd.startswith(('rule sample:','rule sample ')):
            header,body=message.split(':',1);x,y=body.split('=',1)
            source=header.strip()[len('rule sample'):].strip() or None
            obj=add_numeric_observation(model,parse_numeric_row(x),integer(int(y.strip())),source)
            return explain_numeric(investigate_numeric(obj)),obj
        if cmd.startswith('rule predict:'):
            x=parse_numeric_row(message.split(':',1)[1])
            obj=copy.deepcopy(model);obj['numeric']['queries']=[x]
            # This is a query, not a new observation. Preserve original model.
            return explain_numeric(investigate_numeric(obj)),model
        if cmd.startswith('rule audit:'):
            x,y=message.split(':',1)[1].split('=',1);x=parse_numeric_row(x);y=integer(int(y.strip()))
            obj=copy.deepcopy(model);m=obj['numeric']
            m.setdefault('audit',[]).append({'x':x,'y':y})
            m['eligible']=[q for q in m.get('eligible',[]) if q!=x]
            return explain_numeric(investigate_numeric(obj)),obj
        if cmd in {'discover','solve','why','alternatives','what is missing','what should i test','analyze','compare','explain'}:
            return explain_numeric(investigate_numeric(model)),model
        if cmd.startswith(('sample:','confirm:','exclude:','unconfirm:','observe:')):
            return 'Use rule sample: 1,2,1 = 2; rule predict: 4,5,4; or rule audit: 4,5,4 = 2 for declared integer evidence.',model
    if cmd == 'independence lab':
        obj=lab()
        return 'Loaded a synthetic representation experiment.\n\n'+explain_independence(investigate(obj)),obj
    if message.lstrip().startswith('{'):
        obj=json.loads(message)
        if isinstance(obj,dict) and 'independence' in obj:
            if 'reuse_instrument' in obj:
                reuse=transfer_instrument(obj['reuse_instrument'],obj,obj['channel_mapping'])
                return 'Transferred prior: '+reuse['prior_status']+'.\n\n'+explain_independence(reuse['target']),obj
            return explain_independence(investigate(obj)),obj
    if isinstance(model,dict) and 'independence' in model:
        if cmd.startswith('sample:'):
            left,right=message.split(':',1)[1].split('=',1)
            obj=observe(model,[int(x.strip()) for x in left.split(',')],int(right.strip()))
            if 'reuse_instrument' in obj:
                r=transfer_instrument(obj['reuse_instrument'],obj,obj['channel_mapping'])
                return 'Transferred prior: '+r['prior_status']+'.\n\n'+explain_independence(r['target']),obj
            return explain_independence(investigate(obj)),obj
        if cmd in {'solve','why','alternatives','what is missing','what should i test','discover','analyze','compare','explain'}:
            if 'reuse_instrument' in model:
                r=transfer_instrument(model['reuse_instrument'],model,model['channel_mapping'])
                return 'Transferred prior: '+r['prior_status']+'.\n\n'+explain_independence(r['target']),model
            return explain_independence(investigate(model)),model
        if cmd.startswith(('confirm:','exclude:','unconfirm:','observe:')):
            return 'Use sample: binary,row = label or edit the representation model explicitly.',model
    if cmd in {'analogy lab','assumption lab'}:
        obj=analogy_lab() if cmd=='analogy lab' else assumption_lab()
        return 'Loaded a synthetic inventive reasoning experiment.\n\n'+explain_invention(obj),obj
    if message.lstrip().startswith('{'):
        obj=json.loads(message)
        if isinstance(obj,dict) and ('transfer' in obj or 'assumption_review' in obj):
            return explain_invention(obj),obj
    if isinstance(model,dict) and ('transfer' in model or 'assumption_review' in model):
        if cmd in {'discover','solve','why','alternatives','what is missing','what should i test','analyze','compare','explain'}:
            return explain_invention(model),model
        if cmd.startswith(('confirm:','exclude:','unconfirm:','observe:')):
            return 'Edit the original model or source observations explicitly. Generated actions cannot be promoted through chat.',model
    if cmd == 'resource lab':
        obj=resource_lab()
        return 'Loaded a synthetic resource experiment.\n\n'+explain_discovery(discover(obj)),obj
    if message.lstrip().startswith('{'):
        obj=json.loads(message)
        if isinstance(obj,dict) and 'discovery' in obj:
            return 'Discovery model accepted.\n\n'+explain_discovery(discover(obj)),obj
    if isinstance(model,dict) and 'discovery' in model:
        if cmd.startswith('observe:'):
            args=message.strip().split(':',1)[1].split()
            if len(args)!=4 or args[-1].lower() not in ('yes','no'):
                return 'Use observe: schema source target yes (or no).',model
            obj=add_observation(model,*args[:3],args[3].lower()=='yes')
            return 'Recorded your declared observation; generated actions remain unconfirmed.\n\n'+explain_discovery(discover(obj)),obj
        if cmd in {'discover','solve','why','alternatives','what is missing','what should i test','analyze','compare','explain'}:
            return explain_discovery(discover(model)),model
        if cmd.startswith(('confirm:','exclude:','unconfirm:')):
            return 'Discovery proposals cannot be promoted through chat. Edit the original problem or blocked pairs explicitly; new hypotheses remain unconfirmed.',model

    if cmd in EXAMPLES:
        p = EXAMPLES[cmd]()
        return 'Loaded a hypothetical example.\n\n' + explain(analyze(p)),p.to_dict()
    if cmd in {'help','hi','hello','hey','what can you do'}:
        return HELP,model
    if message.lstrip().startswith('{'):
        p = Problem.parse(json.loads(message))
        return 'Model accepted.\n\n'+explain(analyze(p)),p.to_dict()
    # Explicit, user-declared changes only; never silently promote hypotheses.
    if cmd.startswith(('confirm:','unconfirm:','exclude:')):
        if model is None:
            return 'No problem loaded. '+HELP,model
        verb,name=message.strip().split(':',1)
        p=Problem.parse(model).to_dict()
        matches=[a for a in p['actions'] if a['name'].casefold()==name.strip().casefold()]
        if len(matches)!=1:
            return 'Use the exact action name from the Model panel.',model
        a=matches[0]
        if a['status']=='excluded':
            return 'Excluded actions stay excluded in chat. Review the complete model explicitly if the original entry was incorrect.',model
        a['status']={'confirm':'available','unconfirm':'unconfirmed','exclude':'excluded'}[verb.lower()]
        return 'Recorded your declaration; this is not independent verification.\n\n'+explain(analyze(Problem.parse(p))),p
    if cmd in {'solve','why','alternatives','what is missing','analyze','compare','explain'}:
        if model is None:
            return 'No problem loaded. '+HELP,model
        p = Problem.parse(model)
        result = analyze(p)
        if cmd == 'why':
            return ('I work backward from the original goal, searching for actions that could achieve it. '
                    'I then replay the selected actions forward, checking prerequisites, effects and cost. '
                    'The conventional baseline excludes actions marked alternative.\n\n'+explain(result)),model
        if cmd == 'what is missing':
            unknown = [a.name for a in p.actions if a.status=='unconfirmed']
            return ('Unconfirmed actions: '+(', '.join(unknown) if unknown else 'none declared')+
                    '. Missing real-world facts may still exist outside the model.\n\n'+explain(result)),model
        return explain(result),model
    return HELP,model
