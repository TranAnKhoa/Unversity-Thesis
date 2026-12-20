"""Orchestrator on ws3 (run with the 3.13 venv). Stages run one after the other; the first failure stops the chain.

 0  wait for the main E1 run (all a = 0.9 inputs with a saved R pool) and for the regeneration of the 60 inputs of a = 0.5/0.7
 1  E1 on the regenerated inputs (and on any R pool generated for (80,80), (80,160) reps 0-4)
 2  E5 + E6 pool construction on (40,40) and (80,80)
 3  post-bid: E2/E3 (+E4), then E5, then E6
Status lines are appended to chain.status. Nothing here touches other users' processes."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(r'C:\Users\pc-3\part2_part3')
PY13 = r'C:\Users\pc-3\lz_run\venv\Scripts\python.exe'
PY37 = r'C:\KhoanDat\hica37\python.exe'
PKG = r'C:\Users\pc-3\sec4\extra_runs_20261203\results'
INPUTS_SYN = PKG + r'\common\inputs\synthetic'
ENV37 = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', HICA_REPO=PKG + r'\common\code\repo', HICA_WORK=PKG + r'\common\code\work',
             EXPANDED_CODE=PKG + r'\common\code\workers',
             CPLEX_PYTHON_PATH=r'C:\Program Files\IBM\ILOG\CPLEX_Studio1210\cplex\python\3.7\x64_win64')
W_E1 = int(os.environ.get('P23_WORKERS', '24'))
W_PB = int(os.environ.get('P23_PB_WORKERS', '12'))


def status(msg):
    with open(str(HERE / 'chain.status'), 'a', encoding='utf8') as f:
        f.write('%s  %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg))


def pid_alive(pid):
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    return str(pid) in r.stdout


def run(args, log, env=None):
    status('RUN ' + ' '.join(args[1:4]) + ' -> ' + log)
    with open(str(HERE / log), 'a', encoding='utf8') as f:
        rc = subprocess.call(args, stdout=f, stderr=subprocess.STDOUT, cwd=str(HERE), env=env)
    status('exit %d  %s' % (rc, log))
    if rc != 0:
        status('CHAIN STOPPED')
        sys.exit(rc)


def split_manifest():
    jobs = json.loads((HERE / 'manifest.json').read_text(encoding='utf8'))
    A = [j for j in jobs if tuple(j['cell']) != (80, 160)]
    B = [j for j in jobs if tuple(j['cell']) == (80, 160)]
    (HERE / 'manifest_a.json').write_text(json.dumps(A, indent=1), encoding='utf8')
    (HERE / 'manifest_b.json').write_text(json.dumps(B, indent=1), encoding='utf8')
    return len(A), len(B)


def main():
    status('chain start; manifests A/B = %s' % (split_manifest(),))
    # stage 0: E1 for every a = 0.9 input with a saved R pool except (80,160)
    run([PY13, 'run_e1.py', '--manifest', 'manifest_a.json', '--out', 'out', '--workers', str(W_E1)], 'e1.log')
    gen = HERE / 'gen'
    while len(list((gen / 'R').glob('r3_*.R.jsonl.gz.meta.json'))) < 60:
        time.sleep(60)
    status('run3 inputs regenerated (60)')
    # stage 1
    run([PY13, 'make_manifests.py', 'gen_e1', str(gen), 'manifest_gen.json', INPUTS_SYN], 'chain_stage1.log')
    run([PY13, 'run_e1.py', '--manifest', 'manifest_gen.json', '--out', 'out', '--workers', str(W_E1)], 'e1_gen.log')
    # stage 2: E5 / E6 pools (needs K2 of (40,40) for the conv column)
    for mf in ('manifest_a.json', 'manifest_gen.json'):
        run([PY13, 'run_e56.py', '--manifest', mf, '--out', 'out', '--workers', str(W_E1), '--cells', '40x40,80x80',
             '--e1out', 'out'], 'e56.log')
    # stage 3: post-bid
    run([PY13, 'make_manifests.py', 'postbid', 'manifest_a.json', 'manifest_gen.json', '--e1out', 'out', '--out', 'pb_e234.json'],
        'chain_stage3.log')
    run([PY37, '-u', 'run_postbid.py', '--manifest', 'pb_e234.json', '--out', 'out', '--workers', str(W_PB)], 'postbid_e234.log', ENV37)
    run([PY13, 'make_manifests.py', 'e56', 'manifest_a.json', 'manifest_gen.json', '--e56out', 'out', '--out', 'pb_e56.json'],
        'chain_stage3.log')
    run([PY37, '-u', 'run_postbid.py', '--manifest', 'pb_e56.json', '--out', 'out', '--workers', str(W_PB)], 'postbid_e56.log', ENV37)
    status('CHAIN PART 1 COMPLETE (E1-E6 on the inputs with a saved R pool); (80,160) E1 and the regenerated R pools follow by hand')


if __name__ == '__main__':
    main()
