"""Optional Ollama draft adapter. The engine never executes model output.
Only loopback HTTP, fixed endpoint, explicit user action, no tool calls.
"""
import json
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from .core import Problem

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('Redirects are not allowed.')


def draft(text, model_name, opener=None):
    if not isinstance(text,str) or not 1 <= len(text) <= 4000:
        raise ValueError('Draft request must contain 1–4000 characters.')
    if not isinstance(model_name,str) or not 1 <= len(model_name) <= 100:
        raise ValueError('Supply an installed local model name.')
    prompt = ('Translate a benign planning problem into JSON only. Do not produce instructions for harmful, '
              'illegal, unauthorized or high-risk activities. If unsuitable, return {}. Schema: '
              '{"initial":["fact"],"goal":["fact"],"unit":"minutes","actions":[{"name":"label",'
              '"requires":[],"adds":["fact"],"removes":[],"cost":1,"conventional":true,"status":"unconfirmed"}]}. '
              'Use positive integer costs; do not invent established facts or permissions. All actions will be '
              'marked unconfirmed by the application. This is an editable draft only. Request: '+text)
    body = json.dumps({'model':model_name,'prompt':prompt,'stream':False,'format':'json'}).encode()
    req = Request('http://127.0.0.1:11434/api/generate',data=body,headers={'Content-Type':'application/json'})
    opener = opener or build_opener(ProxyHandler({}),NoRedirect())
    with opener.open(req,timeout=45) as response:
        raw = response.read(262145)
    if len(raw)>262144:
        raise ValueError('Local model response too large.')
    obj=json.loads(json.loads(raw)['response'])
    p=Problem.parse(obj)
    result=p.to_dict()
    for a in result['actions']:
        if a['status']!='excluded':
            a['status']='unconfirmed'
    return result
