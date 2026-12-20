"""Second orchestrator on ws3 (3.13 venv): everything that chain.py left to hand, then the post-processing.

 1  E1 on (80,160) (manifest_b.json, 25 inputs with a saved R pool)
 2  E1 on the R pools that gen_inputs.py rmiss built for (80,80) and (80,160) reps 0-4 (manifest_gen2.json, without the r3_ inputs)
 3  E5 pools for (80,80) reps 0-4, then post-bid E2/E3 for (80,80) reps 0-4 and E5 post-bid
 4  Prop. p2-dom check (reps 0-4 of every cell), certificate re-check, certificate export, tables
Every run script is resumable (finished keys are skipped). Status lines go to chain2.status."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(r'C:\Users\pc-3\part2_part3')
sys.path.insert(0, str(HERE))
import chain as C  # noqa: E402  (paths, environments, run helpers)

PY13, PY37, ENV37, INPUTS_SYN = C.PY13, C.PY37, C.ENV37, C.INPUTS_SYN
W_E1_BIG = int(os.environ.get('P23_WORKERS_BIG', '24'))
DEST = HERE / 'dest'


def status(msg):
    with open(str(HERE / 'chain2.status'), 'a', encoding='utf8') as f:
        f.write('%s  %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg))


def run(args, log, env=None, fatal=True):
    status('RUN ' + ' '.join(str(x) for x in args[1:4]) + ' -> ' + log)
    with open(str(HERE / log), 'a', encoding='utf8') as f:
        rc = subprocess.call(args, stdout=f, stderr=subprocess.STDOUT, cwd=str(HERE), env=env)
    status('exit %d  %s' % (rc, log))
    if rc != 0 and fatal:
        status('CHAIN2 STOPPED')
        sys.exit(rc)
    return rc


def main():
    status('chain2 start')
    run([PY13, 'run_e1.py', '--manifest', 'manifest_b.json', '--out', 'out', '--workers', str(W_E1_BIG)], 'e1_b.log')
    run([PY13, 'make_manifests.py', 'gen_e1', str(HERE / 'gen'), 'manifest_gen2_all.json', INPUTS_SYN, '--all'], 'chain2_stage.log')
    rows = [j for j in json.loads((HERE / 'manifest_gen2_all.json').read_text(encoding='utf8')) if not j['key'].startswith('r3_')]
    (HERE / 'manifest_gen2.json').write_text(json.dumps(rows, indent=1), encoding='utf8')
    status('manifest_gen2: %d rows' % len(rows))
    run([PY13, 'run_e1.py', '--manifest', 'manifest_gen2.json', '--out', 'out', '--workers', str(W_E1_BIG)], 'e1_gen2.log')
    run([PY13, 'run_e56.py', '--manifest', 'manifest_gen2.json', '--out', 'out', '--workers', str(C.W_E1), '--cells', '40x40,80x80',
         '--e1out', 'out'], 'e56_gen2.log')
    run([PY13, 'make_manifests.py', 'postbid', 'manifest_gen2.json', '--e1out', 'out', '--out', 'pb_e234_gen2.json'], 'chain2_stage.log')
    run([PY37, '-u', 'run_postbid.py', '--manifest', 'pb_e234_gen2.json', '--out', 'out', '--workers', str(C.W_PB)],
        'postbid_e234_gen2.log', ENV37)
    run([PY13, 'make_manifests.py', 'e56', 'manifest_gen2.json', '--e56out', 'out', '--out', 'pb_e56_gen2.json'], 'chain2_stage.log')
    run([PY37, '-u', 'run_postbid.py', '--manifest', 'pb_e56_gen2.json', '--out', 'out', '--workers', str(C.W_PB)],
        'postbid_e56_gen2.log', ENV37)
    status('PIPELINE RUNS COMPLETE; post-processing follows')
    # post-processing
    (HERE / 'logs').mkdir(exist_ok=True)
    with open(str(HERE / 'logs' / 'unit_tests_part3_ws3.log'), 'w', encoding='utf8') as f:
        subprocess.call([PY13, 'test_part3.py'], stdout=f, stderr=subprocess.STDOUT, cwd=str(HERE))
    for f in ('unit_tests.log', 'unit_tests_part3.log'):
        if (HERE / f).exists():
            shutil.copy(str(HERE / f), str(HERE / 'logs' / f))
    for mf in ('manifest_a.json', 'manifest_gen2.json'):
        run([PY13, 'check_p2_dom.py', '--manifest', mf, '--out', 'out', '--reps', '0,1,2,3,4'], 'p2dom.log', fatal=False)
    run([PY13, 'recheck_certs.py', '--out', 'out', '--manifest', 'manifest_a.json', '--n', '200', '--cell', '20x40'], 'recheck.log',
        fatal=False)
    run([PY13, 'export_certs.py', '--out', 'out', '--dest', str(DEST)], 'export_certs.log', fatal=False)
    run([PY13, 'make_tables.py', '--out', 'out', '--dest', str(DEST), '--logs', str(HERE / 'logs')], 'make_tables.log', fatal=False)
    status('CHAIN2 COMPLETE; results in ' + str(DEST))


if __name__ == '__main__':
    main()
