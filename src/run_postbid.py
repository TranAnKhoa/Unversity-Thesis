"""E2 / E3 / E4: post-bid pipeline (WDP + every Clarke removal) with two-dimensional reports. Python 3.7 + CPLEX 12.10.

  python run_postbid.py --manifest postbid_manifest.json --out OUT --workers 12 [--keys k1,k2]

Manifest row: key, cell, a, input_path (json with drivers, orders, q, theta, B), pools {R, K1, K2: path}, order [pool names
in the order they are solved], profile_list (e.g. [0..9]; 'T' = the true types, reported truthfully, for E4).

Reports (a_i, b_i) ~ U[0.38,0.68] x U[18,25], independent, for every driver, seed = key|profile (fixed, report independent of
the pool). Route cost at a report: (a_i / kappa) * K + b_i * W, i.e. a_i * L + b_i * W with L = K / kappa.
All pools of one (input, profile) are solved back to back in the same process (same batch), one CPLEX thread.
Output: OUT/postbid/<key>.jsonl, one line per (profile, pool); resumable."""
import argparse
import json
import multiprocessing as mp
import os
import random
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), os.environ['HICA_REPO'], os.environ['EXPANDED_CODE']]
os.environ['HICA_PROFILE_FILE'] = str(Path(os.environ['HICA_REPO']) / 'experiments/configs/final_locked_params.json')
os.environ['HICA_PROFILE'] = 'base'
import pool_io  # noqa: E402

KAPPA = 0.45
A_RANGE = (0.38, 0.68)
B_RANGE = (18.0, 25.0)


def draw_profile(key, profile, driver_ids, job=None, inp=None):
    kind = (job or {}).get('rep_kind', 'uniform')
    if kind == 'theta':          # Part I report of the input (a = kappa, b = the input's type theta_i)
        return {i: (KAPPA, float(inp['theta'][i])) for i in driver_ids}
    rng = random.Random('%s|profile|%s' % (key.split('|')[0], profile))
    if kind == 'menu':           # each driver reports a type drawn uniformly from the finite menu
        menu = job['menu']
        return {i: tuple(menu[rng.randrange(len(menu))]) for i in sorted(driver_ids)}
    return {i: (rng.uniform(*A_RANGE), rng.uniform(*B_RANGE)) for i in sorted(driver_ids)}


def transform(pool, rep):
    """Pool with K' = (a_i / kappa) K for the report; returns (pool', map (driver, bundle, K', W) -> (K, W))."""
    out, back = {}, {}
    for i, bundles in pool.items():
        a = rep[i][0]
        out[i] = {}
        for S, rts in bundles.items():
            lst = []
            for (K, W) in rts:
                K2 = (a / KAPPA) * K
                lst.append((K2, W))
                back[(i, S, K2, W)] = (K, W)
            out[i][S] = lst
    return out, back


def solve_one(ST, pool, rep, q, orders, limit):
    pool2, back = transform(pool, rep)
    theta = {i: rep[i][1] for i in pool2}
    t0 = time.perf_counter()
    try:
        v = ST.vcg_strict(pool2, theta, q, orders, None, seconds_per_problem=limit)
    except TimeoutError as e:
        return dict(status='TIMEOUT', error=str(e), wall=time.perf_counter() - t0), None
    except Exception as e:  # solver / ambiguity errors are reported, never hidden
        return dict(status='ERROR', error='%s: %s' % (type(e).__name__, e), wall=time.perf_counter() - t0), None
    base = v['base']
    sel = []
    for i, (bundle, K2, W, cost) in base['selected'].items():
        K, W0 = back[(i, frozenset(bundle), K2, W)]
        sel.append([i, sorted(bundle), K, W0, cost])
    res = dict(status='ok', Z=base['Z'], removal_Z={i: r['Z'] for i, r in v['removals'].items()},
               payments=v['payments'], selected=sel, fd_count=base['fd_count'],
               sec_base=base['seconds'], sec_removals=sum(r['seconds'] for r in v['removals'].values()),
               n_removals=len(v['removals']), wall=time.perf_counter() - t0)
    res['postbid_seconds'] = res['sec_base'] + res['sec_removals']
    return res, base


def run_job(args):
    job, out, limit = args
    import strict_tie_numeric as ST
    key = job['key']
    f = out / 'postbid' / (key + '.jsonl')
    f.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if f.exists():
        for line in f.read_text(encoding='utf8').splitlines():
            r = json.loads(line)
            done.add((str(r['profile']), r['pool']))
    inp = json.loads(Path(job['input_path']).read_text(encoding='utf8'))
    q, orders = inp['q'], sorted(inp['orders'])
    ids = [d['id'] for d in inp['drivers']]
    cls = {d['id']: d['cls'] for d in inp['drivers']}
    pools, diff = {}, None
    for name in job['order']:
        pools[name] = pool_io.load_pool(job['pools'][name])
    if 'K1' in pools and 'K2' in pools:
        diff = set()
        for i, bundles in pools['K2'].items():
            k1 = pools['K1'].get(i, {})
            for S, rts in bundles.items():
                s1 = set(k1.get(S, []))
                for r in rts:
                    if r not in s1:
                        diff.add((i, S, r[0], r[1]))
    n_new = 0
    for p in job['profile_list']:        # ints for E2/E3, 'T' = true types (truthful reports) for E4
        rep = draw_profile(job.get('seed_key', key), p, ids, job, inp)
        for name in job['order']:
            if (str(p), name) in done:
                continue
            res, _ = solve_one(ST, pools[name], rep, q, orders, limit)
            row = dict(key=key, cell=job['cell'], a=job['a'], profile=p, pool=name, **res)
            row.update(job.get('tags', {}))
            if res['status'] == 'ok':
                row['uses_K2_minus_K1'] = bool(diff is not None and any(
                    (s[0], frozenset(s[1]), s[2], s[3]) in diff for s in res['selected']))
                row['winners_cls'] = {cls[s[0]]: 0 for s in res['selected']}
                for s in res['selected']:
                    row['winners_cls'][cls[s[0]]] += 1
                covered = set(o for s in res['selected'] for o in s[1])
                row['fd_cost'] = sum(q[o] for o in orders if o not in covered)
                row['n_orders'] = len(orders)
                row['orders_by_cls'] = {'GW': 0, 'OD': 0}                  # orders served by a route of a GW / OD driver
                for s in res['selected']:
                    row['orders_by_cls'][cls[s[0]]] += len(s[1])
                row['orders_fd'] = len(orders) - len(covered)
            with open(str(f), 'a', encoding='utf8') as fh:
                fh.write(json.dumps(row) + '\n')
            n_new += 1
            print('%s p=%s %s %s Z=%s post=%.1fs' % (key, p, name, res['status'], res.get('Z'),
                                                      res.get('postbid_seconds', res['wall'])), flush=True)
    return key, n_new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--keys', default='')
    ap.add_argument('--max-profiles', type=int, default=0, help='smoke test: only the first N profiles')
    ap.add_argument('--limit', type=float, default=3600.0, help='seconds per MIP')
    a = ap.parse_args()
    jobs = json.loads(Path(a.manifest).read_text(encoding='utf8'))
    if a.keys:
        want = set(a.keys.split(','))
        jobs = [j for j in jobs if j['key'] in want]
    if a.max_profiles:
        for j in jobs:
            j['profile_list'] = j['profile_list'][:a.max_profiles]
    out = Path(a.out)
    with mp.Pool(a.workers, maxtasksperchild=1) as pl:
        for key, n in pl.imap_unordered(run_job, [(j, out, a.limit) for j in jobs]):
            print('JOB DONE', key, n, flush=True)


if __name__ == '__main__':
    mp.freeze_support()
    main()
