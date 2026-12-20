"""E5 (report cap raised) and E6 (finite type menus): one job = one input; per driver in parallel.

  python run_e56.py --manifest manifest.json --out OUT --workers 24 [--keys k1,k2] [--e1out OUT_E1]

E5 for every job: K*([18, cap]) for cap in 25, 30, 40, 60, inf (Part I, a = kappa = 0.45), the entry-threshold maximum
theta_hat_i and the FD-loss threshold b_i of every driver. E6 only for cell (40,40) and a = 0.9: menus Theta_3, Theta_5
(Part I) and Theta_3 x {0.38, 0.53, 0.68} (Part II): strict K*(Theta_fin), K^lex(Theta_fin), K*(conv Theta_fin).
Pools for the post-bid runs are saved to OUT/pools_e56/<key>.<name>.jsonl.gz. Rows: OUT/e56/<key>.json. Resumable."""
import argparse
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frontier2d as F  # noqa: E402
import part3 as P3  # noqa: E402
import pool_io  # noqa: E402

KAPPA = F.KAPPA
CAPS = [25.0, 30.0, 40.0, 60.0, math.inf]
MENUS = {
    'T3': [(KAPPA, 18.0), (KAPPA, 21.5), (KAPPA, 25.0)],
    'T5': [(KAPPA, 18.0), (KAPPA, 19.75), (KAPPA, 21.5), (KAPPA, 23.25), (KAPPA, 25.0)],
    'T3xA3': [(a, b) for b in (18.0, 21.5, 25.0) for a in (0.38, 0.53, 0.68)],
}


def capname(c):
    return 'inf' if c == math.inf else '%d' % c


def work(args):
    did, pool, q, do_e6, k2_driver = args
    out = dict(driver=did, R=sum(len(v) for v in pool.values()))
    pools = {}
    t0 = time.perf_counter()
    e5 = {}
    for cap in CAPS:
        kept, st, ent = P3.interval_frontier(pool, q, 18.0, cap)
        e5[capname(cap)] = sum(len(v) for v in kept.values())
        pools['Kc' + capname(cap)] = kept
    out['e5'] = e5
    # Prop. p:p3-unbounded(iv): theta_hat = max{18, largest breakpoint of E_r over all r in R_i}; K*([18, inf)) = K*([18, theta_hat])
    th = P3.theta_hat(pool, q, 18.0)
    out['theta_hat'] = th
    out['theta_hat_check'] = (sum(len(v) for v in P3.interval_frontier(pool, q, 18.0, th)[0].values()) == e5['inf'])
    out['fd_loss_threshold'] = P3.fd_loss_threshold(pool, q)
    out['t_e5'] = time.perf_counter() - t0
    if do_e6:
        t0 = time.perf_counter()
        e6 = {}
        for name, pts in MENUS.items():
            s, sst = P3.menu_frontier(pool, q, pts, 'strict')
            lx, lst = P3.menu_frontier(pool, q, pts, 'lex')
            e6[name] = dict(strict=sst['kept'], lex=lst['kept'], max_per_bundle_lex=lst['max_per_bundle'],
                            tie_bundles=lst['tie_bundles'], tie_sub_bundles=lst['tie_sub_bundles'])
            pools['S_' + name] = s
            pools['X_' + name] = lx
            if name != 'T3xA3':
                e6[name]['conv'] = e5['25']                    # conv of a Part I menu = [18, 25] = K*^1
            else:
                e6[name]['conv'] = sum(len(v) for v in k2_driver.values()) if k2_driver is not None else None
        out['e6'] = e6
        out['t_e6'] = time.perf_counter() - t0
    return out, pools


def run_job(job, out, workers, e1out):
    key = job['key']
    done = out / 'e56' / (key + '.json')
    if done.exists():
        print('skip', key, flush=True)
        return
    t_all = time.perf_counter()
    inp = pool_io.load_input(job['input_path'])
    R = pool_io.load_pool(job['R_path'], job.get('R_sha256'))
    q = inp['q']
    cell = tuple(job['cell'])
    do_e6 = (cell == (40, 40) and job['a'] == 0.9)
    K2 = None
    if do_e6 and e1out is not None and (e1out / 'pools' / (key + '.K2.jsonl.gz')).exists():
        K2 = pool_io.load_pool(e1out / 'pools' / (key + '.K2.jsonl.gz'))
    order = sorted(R, key=lambda i: -sum(len(v) for v in R[i].values()))
    tasks = [(i, R[i], q, do_e6, (K2.get(i, {}) if K2 is not None else None)) for i in order]
    rows, allpools = [], {}
    with mp.Pool(workers) as p:
        for row, pools in p.imap_unordered(work, tasks, chunksize=1):
            rows.append(row)
            for name, pl in pools.items():
                allpools.setdefault(name, {})[row['driver']] = pl
    (out / 'e56').mkdir(parents=True, exist_ok=True)
    (out / 'pools_e56').mkdir(parents=True, exist_ok=True)
    shas = {}
    for name, pl in allpools.items():
        shas[name] = pool_io.save_pool({i: pl.get(i, {}) for i in R}, out / 'pools_e56' / ('%s.%s.jsonl.gz' % (key, name)))
    rows.sort(key=lambda r: r['driver'])
    summ = dict(key=key, cell=job['cell'], a=job['a'], rep=job['rep'], input_sha256=inp['sha256'], pool_sha256=shas,
                R_total=sum(r['R'] for r in rows), rows=rows, wall_seconds=time.perf_counter() - t_all,
                e5_totals={c: sum(r['e5'][c] for r in rows) for c in rows[0]['e5']})
    if do_e6:
        summ['e6_totals'] = {m: {k: (sum((r['e6'][m][k] or 0) for r in rows) if k != 'max_per_bundle_lex' else
                                     max(r['e6'][m][k] for r in rows)) for k in rows[0]['e6'][m]} for m in MENUS}
    done.write_text(json.dumps(summ), encoding='utf8')
    print('done', key, summ['e5_totals'], summ.get('e6_totals', ''), '%.0fs' % summ['wall_seconds'], flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--keys', default='')
    ap.add_argument('--cells', default='', help='e.g. 40x40,80x80')
    ap.add_argument('--e1out', default='')
    a = ap.parse_args()
    jobs = json.loads(Path(a.manifest).read_text(encoding='utf8'))
    if a.keys:
        jobs = [j for j in jobs if j['key'] in set(a.keys.split(','))]
    if a.cells:
        want = set(tuple(int(x) for x in c.split('x')) for c in a.cells.split(','))
        jobs = [j for j in jobs if tuple(j['cell']) in want]
    jobs = [j for j in jobs if j['a'] == 0.9]          # E5/E6 are defined for a = 0.9
    for j in jobs:
        run_job(j, Path(a.out), a.workers, Path(a.e1out) if a.e1out else None)
