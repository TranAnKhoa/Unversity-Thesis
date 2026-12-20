"""E1: pool sizes and cost of the two-dimensional frontier test, one job = one input.

  python run_e1.py --manifest manifest.json --out OUT [--workers 24] [--keys k1,k2] [--lp-only all|none|firstN]

Manifest rows: key, cell [m,n], a, rep, input_path, R_path, R_sha256 (optional), K1_path (K*^1 of Table 4, optional).
Per input it writes  OUT/e1/<key>.json (summary + driver rows), OUT/pools/<key>.K2.jsonl.gz (K*^2, hash-checked) and
OUT/certs/<key>.csv.gz (one row per kept route: driver, bundle, K, W, a*, b*, t*, kind). Resumable: finished keys are skipped.
Timings are wall seconds of the test inside one worker (one core)."""
import argparse
import csv
import gzip
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frontier2d as F  # noqa: E402
import pool_io  # noqa: E402

KAPPA = F.KAPPA
LP_REPS = (5, 6, 7)      # large cells: LP-without-prefilter timing on these inputs only


def norm(pool):
    return {(S, K, W) for S, v in pool.items() for (K, W) in v}


def work(args):
    did, cls, pool, q, do_lp_only, do_vertex, b_lo, b_hi, restrict_k1 = args
    n_R = sum(len(v) for v in pool.values())
    t0 = time.perf_counter()
    certs = []
    kept, st = F.frontier_driver(pool, q, mode='hull_lp', certs=certs)
    t_hull_lp = time.perf_counter() - t0
    row = dict(driver=did, cls=cls, R=n_R, K2=sum(len(v) for v in kept.values()), hull_rejected=st['hull_rejected'],
               lp_solved=st['lp_solved'], t_hull_lp=t_hull_lp, t_hull_only=st['seconds_hull'],
               corner=st['corner'], edge=st['edge'], interior=st['interior'], t_lp_only=None, t_vertex=None,
               modes_agree=None)
    agree = True
    if do_lp_only:
        t0 = time.perf_counter()
        kept_lp, st2 = F.frontier_driver(pool, q, mode='lp')
        row['t_lp_only'] = time.perf_counter() - t0
        row['lp_only_solved'] = st2['lp_solved']
        agree = agree and (norm(kept_lp) == norm(kept))
    if do_vertex:
        t0 = time.perf_counter()
        kept_v, _ = F.frontier_driver(pool, q, mode='vertex_hull')
        row['t_vertex'] = time.perf_counter() - t0
        agree = agree and (norm(kept_v) == norm(kept))
    row['modes_agree'] = bool(agree)
    t0 = time.perf_counter()
    only = {S: set(v) for S, v in kept.items()} if restrict_k1 else None
    kept1, st1 = F.frontier_driver(pool, q, box=(KAPPA, KAPPA, b_lo, b_hi), mode='hull_lp', only=only)
    row['t_K1'] = time.perf_counter() - t0
    row['K1'] = sum(len(v) for v in kept1.values())
    row['K1_minus_K2'] = len(norm(kept1) - norm(kept))
    row['K2_minus_K1'] = len(norm(kept) - norm(kept1))
    return row, kept, certs, kept1


def run_job(job, out, workers, lp_only_mode, restrict_k1):
    key = job['key']
    done = out / 'e1' / (key + '.json')
    if done.exists():
        print('skip', key, flush=True)
        return
    t_all = time.perf_counter()
    inp = pool_io.load_input(job['input_path'])
    R = pool_io.load_pool(job['R_path'], job.get('R_sha256'))
    K1 = pool_io.load_pool(job['K1_path']) if job.get('K1_path') else None
    q = inp['q']
    cls = {d['id']: d['cls'] for d in inp['drivers']}
    order = sorted(R, key=lambda i: -sum(len(v) for v in R[i].values()))
    cell = tuple(job['cell'])
    do_vertex = (cell == (20, 40))
    tasks = []
    for rank, i in enumerate(order):
        lp_only = (lp_only_mode == 'all') or (lp_only_mode.startswith('first') and rank >= len(order) - int(lp_only_mode[5:]))
        tasks.append((i, cls[i], R[i], q, lp_only, do_vertex, inp['report_domain'][0], inp['report_domain'][1], restrict_k1))
    rows, K2, K1c, allc = [], {}, {}, []
    with mp.Pool(workers) as p:
        for row, kept, certs, kept1 in p.imap_unordered(work, tasks, chunksize=1):
            rows.append(row)
            K2[row['driver']] = kept
            K1c[row['driver']] = kept1
            allc.extend((row['driver'],) + c for c in certs)
    (out / 'pools').mkdir(parents=True, exist_ok=True)
    (out / 'certs').mkdir(parents=True, exist_ok=True)
    (out / 'e1').mkdir(parents=True, exist_ok=True)
    pk = out / 'pools' / (key + '.K2.jsonl.gz')
    sha = pool_io.save_pool({i: K2.get(i, {}) for i in R}, pk)
    sha1 = pool_io.save_pool({i: K1c.get(i, {}) for i in R}, out / 'pools' / (key + '.K1.jsonl.gz'))
    with gzip.open(str(out / 'certs' / (key + '.csv.gz')), 'wt', encoding='utf8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['driver', 'bundle', 'K_hex', 'W_hex', 'a_star', 'b_star', 't_star', 'kind'])
        for (d, S, K, W, a, b, t, kind) in allc:
            w.writerow([d, '|'.join(sorted(S)), float(K).hex(), float(W).hex(), repr(a), repr(b), repr(t), kind])
    # K*^1 recomputed (2D test with a fixed = kappa); compared with the saved Table-4 K* when it exists
    n1 = sum(r['K1'] for r in rows)
    only1 = sum(r['K1_minus_K2'] for r in rows)
    diff21 = sum(r['K2_minus_K1'] for r in rows)
    subset_ok = (only1 == 0)
    saved_match = None
    if K1 is not None:
        saved_match = all(norm(K1.get(i, {})) == norm(K1c.get(i, {})) for i in R)
    summary = dict(key=key, cell=job['cell'], a=job['a'], rep=job['rep'], input_sha256=inp['sha256'],
                   R_total=sum(r['R'] for r in rows), K1_total=n1, K2_total=sum(r['K2'] for r in rows),
                   K2_minus_K1=diff21, K1_minus_K2=only1, K1_subset_K2=subset_ok,
                   K2_pool_sha256=sha, K1_pool_sha256=sha1, K1_equals_saved_table4=saved_match, t_K1=sum(r['t_K1'] for r in rows), R_pool_sha256=job.get('R_sha256') or pool_io.sha256_file(job['R_path']),
                   hull_rejected=sum(r['hull_rejected'] for r in rows), lp_solved=sum(r['lp_solved'] for r in rows),
                   t_hull_lp=sum(r['t_hull_lp'] for r in rows),
                   t_lp_only=sum(r['t_lp_only'] for r in rows if r['t_lp_only'] is not None),
                   n_lp_only_drivers=sum(1 for r in rows if r['t_lp_only'] is not None),
                   t_vertex=sum(r['t_vertex'] for r in rows if r['t_vertex'] is not None),
                   corner=sum(r['corner'] for r in rows), edge=sum(r['edge'] for r in rows),
                   interior=sum(r['interior'] for r in rows), modes_agree=all(r['modes_agree'] for r in rows),
                   workers=workers, wall_seconds=time.perf_counter() - t_all, utc=time.time(), rows=sorted(rows, key=lambda r: r['driver']))
    done.write_text(json.dumps(summary), encoding='utf8')
    print('done %s |R|=%d |K1|=%s |K2|=%d hull_rej=%d lp=%d agree=%s K1<=K2:%s  %.0fs' % (
        key, summary['R_total'], n1, summary['K2_total'], summary['hull_rejected'], summary['lp_solved'],
        summary['modes_agree'], subset_ok, summary['wall_seconds']), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--keys', default='')
    ap.add_argument('--lp-only', default='auto', help='all | none | firstN (N drivers, smallest pools)')
    a = ap.parse_args()
    jobs = json.loads(Path(a.manifest).read_text(encoding='utf8'))
    if a.keys:
        want = set(a.keys.split(','))
        jobs = [j for j in jobs if j['key'] in want]
    out = Path(a.out)
    for job in jobs:
        lp = a.lp_only
        if lp == 'auto':
            small = tuple(job['cell']) in ((20, 40), (40, 40))
            lp = 'all' if (small or job['rep'] in LP_REPS) else 'none'
        run_job(job, out, a.workers, lp, tuple(job['cell']) not in ((20, 40),))


if __name__ == '__main__':
    mp.freeze_support()
    main()
