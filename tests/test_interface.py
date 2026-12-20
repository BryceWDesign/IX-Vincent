import io
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from vincent.chat import reply
from vincent.examples import workshop
from vincent.server import make_server,Store
from vincent.local_model import draft

class InterfaceTests(unittest.TestCase):
    def test_chat_example(self):
        s,m=reply('mountain',None);self.assertIn('40 minutes',s);self.assertIn('Conditional',s);self.assertIsNotNone(m)
    def test_chat_followup(self):
        s,_=reply('why?',workshop().to_dict());self.assertIn('17 minutes',s);self.assertIn('backward',s)
    def test_chat_unsupported(self):
        s,m=reply('invent a new theory of everything',None);self.assertIn('cannot infer',s);self.assertIsNone(m)
    def test_chat_json(self):
        s,m=reply(json.dumps(workshop().to_dict()),None);self.assertIn('17 minutes',s)
    def test_explicit_confirmation_and_exclusion(self):
        _,m=reply('mountain',None)
        s,m=reply('confirm: Use mountain trail (hypothetical)',m)
        self.assertIn('Best available modeled plan: 40 minutes',s)
        s,m=reply('exclude: Use mountain trail (hypothetical)',m)
        self.assertIn('Best available modeled plan: 240 minutes',s)
        s,m=reply('confirm: Use mountain trail (hypothetical)',m)
        self.assertIn('Excluded actions stay excluded',s)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db.sqlite3';st=Store(path);sid=st.create();st.message(sid,'workshop');st2=Store(path);self.assertEqual(len(st2.read(sid)['messages']),2);self.assertIn('17 minutes',st2.message(sid,'solve')['messages'][-1]['text'])
    def test_adapter_mock(self):
        class Fake:
            def open(self,req,timeout):
                assert req.full_url=='http://127.0.0.1:11434/api/generate'
                return io.BytesIO(json.dumps({'response':json.dumps(workshop().to_dict())}).encode())
        obj=draft('repair a drawer','example',Fake());self.assertTrue(all(a['status']=='unconfirmed' for a in obj['actions']))
    def test_http(self):
        with tempfile.TemporaryDirectory() as d, make_server(0,Path(d)/'db.sqlite3') as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
            base=f'http://127.0.0.1:{server.server_port}'
            def req(path,body=None,headers=None):
                h=headers or {}; data=None
                if body is not None: data=json.dumps(body).encode();h={**h,'Content-Type':'application/json'}
                return urlopen(Request(base+path,data=data,headers=h),timeout=5)
            try:
                with req('/') as r:self.assertIn(b'IX-Vincent',r.read())
                for asset in ['/app.js','/style.css']:
                    with req(asset) as r:self.assertEqual(r.status,200)
                with req('/api/session',{}) as r:sid=json.load(r)['session']
                with req('/api/chat',{'session':sid,'message':'workshop'}) as r:self.assertIn('17 minutes',json.load(r)['messages'][-1]['text'])
                with req('/api/session/'+sid) as r:self.assertEqual(len(json.load(r)['messages']),2)
                with self.assertRaises(HTTPError) as e:req('/api/draft',{})
                self.assertEqual(e.exception.code,403)
                with self.assertRaises(HTTPError) as e:req('/api/session',{}, {'Origin':'https://example.org'})
                self.assertEqual(e.exception.code,403)
                with self.assertRaises(HTTPError) as e:req('/api/chat',{'session':sid,'message':'{invalid'})
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();th.join(timeout=5)
