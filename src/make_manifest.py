"""Build manifest.json on ws3: for every (cell, rep) at a = 0.9 find the saved R pool (hash from its .meta.json), the
Table-4 K* pool (K*^1) and the input file, and check that the input hash recorded with the pool equals the input file."""
import json
import sys
from pathlib import Path

SEC4 = Path(r'C:\Users\pc-3\sec4')
BASE = SEC4 / 'C6_expanded_budget_20261112'
INPUTS = SEC4 / 'C6_candidate_20261112' / 'synthetic_reconstructed_inputs'
CELLS = [(20, 40), (40, 40), (40, 80), (80, 80), (80, 160)]


def find_R(m, n, rep):
    pat = 't4_R_m%d_n%d_r%02d' % (m, n, rep)
    cands = []
    for root in (BASE / 'attempts', BASE / 'generation_staging_20261123' / 'attempts', BASE / 'snapshot_shutdown_20261120' / 'attempts'):
        if root.exists():
            for d in root.iterdir():
                if d.name.startswith(pat) and (d / 'pool.jsonl.gz.meta.json').exists() and (d / 'pool.jsonl.gz').exists():
                    cands.append(d)
    out = []
    for d in cands:
        meta = json.loads((d / 'pool.jsonl.gz.meta.json').read_text(encoding='utf8'))
        out.append((meta['pool_size'], str(d / 'pool.jsonl.gz'), meta))
    return out


def main():
    jobs, missing = [], []
    for (m, n) in CELLS:
        for rep in range(30):
            name = 'm%d_n%d_rep%02d.json' % (m, n, rep)
            inp = INPUTS / name
            Rs = find_R(m, n, rep)
            Kp = BASE / 'cache' / (name + '.K.jsonl.gz')
            if not Rs or not inp.exists():
                missing.append((m, n, rep, 'R' if not Rs else 'input'))
                continue
            sizes = set(x[0] for x in Rs)
            if len(sizes) != 1:
                missing.append((m, n, rep, 'R sizes disagree %s' % sorted(sizes)))
            _, path, meta = sorted(Rs)[0]
            import hashlib
            h = hashlib.sha256(inp.read_bytes()).hexdigest()
            if meta['input_sha256'] != h:
                missing.append((m, n, rep, 'input hash differs from pool meta'))
                continue
            jobs.append(dict(key='m%d_n%d_a0.9_r%02d' % (m, n, rep), cell=[m, n], a=0.9, rep=rep, input_path=str(inp),
                             R_path=path, R_sha256=meta['pool_sha256'], R_size=meta['pool_size'],
                             K1_path=str(Kp) if Kp.exists() else None))
    Path(sys.argv[1] if len(sys.argv) > 1 else 'manifest.json').write_text(json.dumps(jobs, indent=1), encoding='utf8')
    print('jobs', len(jobs), 'missing', missing)
    print('no K1:', [j['key'] for j in jobs if not j['K1_path']])


if __name__ == '__main__':
    main()
