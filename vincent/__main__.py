import argparse
import json
from pathlib import Path
from .core import Problem,analyze
from .server import make_server
from .discovery import discover
from .invention import transfer, review_assumptions
from .independence import investigate, transfer_instrument
from .numeric import investigate_numeric
from .spatial import investigate_spatial
from .world import investigate_world
from .history import investigate_history
from .transfer_learning import investigate_transfer_learning
from .history_transfer import investigate_history_transfer
from .capability import investigate_capability
from .factorization import investigate_factorization


def main():
    p=argparse.ArgumentParser(prog='IX-Vincent')
    sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('serve',help='Start local chat')
    s.add_argument('--port',type=int,default=8765)
    s.add_argument('--db',type=Path,default=Path.home()/'.ix-vincent'/'sessions.sqlite3')
    s.add_argument('--enable-local-model',action='store_true')
    s=sub.add_parser('solve',help='Solve an explicit JSON problem')
    s.add_argument('file',type=Path)
    s=sub.add_parser('discover',help='Form alternatives from a structured observation model')
    s.add_argument('file',type=Path)
    for name in ('transfer','assumptions','independence','numeric','spatial','world','history','knowledge-transfer','history-transfer','capability','factorization'):
        s=sub.add_parser(name,help='Run a structured inventive reasoning experiment')
        s.add_argument('file',type=Path)
    args=p.parse_args()
    if args.cmd=='solve':
        print(json.dumps(analyze(Problem.parse(json.loads(args.file.read_text(encoding='utf-8')))),indent=2))
    elif args.cmd=='discover':
        print(json.dumps(discover(json.loads(args.file.read_text(encoding='utf-8'))),indent=2))
    elif args.cmd in ('world','history','knowledge-transfer','history-transfer','capability','factorization'):
        fn={'world':investigate_world,'history':investigate_history,'knowledge-transfer':investigate_transfer_learning,'history-transfer':investigate_history_transfer,'capability':investigate_capability,'factorization':investigate_factorization}[args.cmd]
        print(json.dumps(fn(json.loads(args.file.read_text(encoding='utf-8'))),indent=2))
    elif args.cmd=='spatial':
        print(json.dumps(investigate_spatial(json.loads(args.file.read_text(encoding='utf-8'))),indent=2))
    elif args.cmd=='numeric':
        print(json.dumps(investigate_numeric(json.loads(args.file.read_text(encoding='utf-8'))),indent=2))
    elif args.cmd=='independence':
        model=json.loads(args.file.read_text(encoding='utf-8'))
        print(json.dumps(transfer_instrument(model['reuse_instrument'],model,model['channel_mapping']) if 'reuse_instrument' in model else investigate(model),indent=2))
    elif args.cmd in ('transfer','assumptions'):
        fn=transfer if args.cmd=='transfer' else review_assumptions
        print(json.dumps(fn(json.loads(args.file.read_text(encoding='utf-8'))),indent=2))
    else:
        with make_server(args.port,args.db,args.enable_local_model) as server:
            print(f'IX-Vincent: http://127.0.0.1:{server.server_port}',flush=True)
            try: server.serve_forever()
            except KeyboardInterrupt: pass

if __name__=='__main__': main()
