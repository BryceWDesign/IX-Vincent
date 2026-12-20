"""Replay all standalone CI evidence plus an optional separate Zero comparison."""
from pathlib import Path
import argparse, concurrent.futures, shlex, re, subprocess, tempfile, sys

def main():
    p=argparse.ArgumentParser();p.add_argument('--zero',type=Path);p.add_argument('--workers',type=int,default=4);args=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    lines=(root/'.github/workflows/ci.yml').read_text().splitlines()
    jobs=[]
    for i,line in enumerate(lines):
        if line.startswith('      - run: python -m research.') and '--out' in line:
            cmd=shlex.split(line.split('run: ',1)[1]);cmd[0]=sys.executable
            target=re.findall(r"Path\('([^']+\.json)'\)",lines[i+1])[-1]
            jobs.append((cmd,target))
    if args.zero:
        jobs.append(([sys.executable,'-m','research.compare_zero','--zero',str(args.zero.resolve()),'--out','zero-replay.json'],'research/zero-comparison-results.json'))
    def run(job):
        cmd,target=job
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'result.json';cmd=cmd.copy();cmd[cmd.index('--out')+1]=str(out)
            r=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
            if r.returncode:return target,'FAILED '+r.stderr[-1500:]
            if out.read_bytes()!=(root/target).read_bytes():return target,'DIFF'
            return target,'byte-identical'
    failed=False
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for target,result in ex.map(run,jobs):
            print(target+': '+result,flush=True)
            failed |= result!='byte-identical'
    sys.exit(failed)
if __name__=='__main__':main()
