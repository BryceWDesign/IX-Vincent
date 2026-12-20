"""Local-only HTTP interface with persistent SQLite conversation sessions."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from uuid import uuid4
from urllib.parse import urlsplit
from .dialogue import converse
from .foundations import empty_context
from .local_model import draft

MAX_BODY = 262144
STATIC = Path(__file__).with_name('static')

class Store:
    def __init__(self,path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, model TEXT, messages TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS cognition(session TEXT PRIMARY KEY, state TEXT NOT NULL)')
    def create(self):
        sid = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT INTO sessions VALUES(?,?,?)',(sid,None,'[]'))
        return sid
    def read(self,sid):
        with closing(sqlite3.connect(self.path)) as db, db:
            row=db.execute('SELECT model,messages FROM sessions WHERE id=?',(sid,)).fetchone()
            stored=db.execute('SELECT state FROM cognition WHERE session=?',(sid,)).fetchone()
        if not row:
            raise ValueError('Unknown conversation. Create a new one.')
        ctx=json.loads(stored[0]) if stored else {}
        return {'session':sid,'model':json.loads(row[0]) if row[0] else None,'messages':json.loads(row[1]),'draft':ctx.get('dialogue',{}).get('draft')}
    def message(self,sid,msg):
        # Lock read/modify/write to prevent lost conversation turns.
        with closing(sqlite3.connect(self.path,timeout=30)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT model,messages FROM sessions WHERE id=?',(sid,)).fetchone()
            if not row:
                raise ValueError('Unknown conversation.')
            model=json.loads(row[0]) if row[0] else None
            messages=json.loads(row[1])
            stored=db.execute('SELECT state FROM cognition WHERE session=?',(sid,)).fetchone()
            context=json.loads(stored[0]) if stored else empty_context()
            answer,model=converse(msg,model,context)
            db.execute('INSERT INTO cognition(session,state) VALUES(?,?) ON CONFLICT(session) DO UPDATE SET state=excluded.state',(sid,json.dumps(context)))
            messages=(messages+[{'role':'user','text':msg},{'role':'vincent','text':answer}])[-80:]
            db.execute('UPDATE sessions SET model=?,messages=? WHERE id=?',(json.dumps(model),json.dumps(messages),sid))
        return {'session':sid,'model':model,'messages':messages,'draft':context.get('dialogue',{}).get('draft')}


def make_server(port,db_path,enable_model=False):
    store=Store(db_path)
    class Handler(BaseHTTPRequestHandler):
        server_version='IX-Vincent/1.0'
        def allowed(self):
            p=self.server.server_port
            hosts={f'127.0.0.1:{p}',f'localhost:{p}'}
            origin=self.headers.get('Origin')
            return self.headers.get('Host') in hosts and (not origin or origin in {'http://'+h for h in hosts})
        def send(self,code,data,ctype='application/json; charset=utf-8'):
            if not isinstance(data,bytes):
                data=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type',ctype)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            if not self.allowed():
                return self.send(403,{'error':'Local origin required.'})
            path=urlsplit(self.path).path
            files={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
            if path in files:
                name,ctype=files[path]; return self.send(200,(STATIC/name).read_bytes(),ctype+'; charset=utf-8')
            if path=='/api/config':
                return self.send(200,{'local_model':enable_model})
            if path.startswith('/api/session/'):
                try: return self.send(200,store.read(path.split('/')[-1]))
                except ValueError as e: return self.send(404,{'error':str(e)})
            return self.send(404,{'error':'Not found.'})
        def do_POST(self):
            if not self.allowed(): return self.send(403,{'error':'Local origin required.'})
            try:
                if self.headers.get_content_type()!='application/json':
                    return self.send(415,{'error':'JSON required.'})
                n=int(self.headers.get('Content-Length','0'))
                if not 1<=n<=MAX_BODY: return self.send(413,{'error':'Invalid request size.'})
                obj=json.loads(self.rfile.read(n))
                if not isinstance(obj,dict): raise ValueError('Expected a JSON object.')
                if self.path=='/api/session':
                    return self.send(201,store.read(store.create()))
                if self.path=='/api/chat':
                    msg,sid=obj.get('message'),obj.get('session')
                    if not isinstance(msg,str) or not msg.strip() or len(msg)>MAX_BODY or not isinstance(sid,str):
                        raise ValueError('Invalid message or session.')
                    return self.send(200,store.message(sid,msg))
                if self.path=='/api/draft':
                    if not enable_model: return self.send(403,{'error':'Local model adapter is disabled.'})
                    return self.send(200,{'model':draft(obj.get('text'),obj.get('model')),'warning':'External model draft. All candidate actions require review. No action has been executed.'})
                return self.send(404,{'error':'Not found.'})
            except (ValueError,TypeError,KeyError) as e:
                return self.send(400,{'error':str(e)})
            except Exception as e:
                return self.send(502,{'error':f'Request failed: {type(e).__name__}.'})
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)
