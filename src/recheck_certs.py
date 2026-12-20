"""Guide 1.3: exact re-check of certificates with fractions.Fraction on random routes of cell (20,40).

  python recheck_certs.py --out OUT --manifest manifest.json --n 200 [--cell 20x40] [--seed 7]

KEPT routes (certificate (a*, b*, t*) from run_e1): mu_r(a*, b*) is recomputed exactly (the binary64 coefficients taken
exactly) and must be > 0, and must agree with t* up to 1e-7.
REJECTED routes: the LP is solved again, mu_r is recomputed exactly at the LP optimum and must be <= 1e-8 (a rejected route
never has a clearly positive margin).
D(r) is the one of the in-loop run: all other routes of the bundle, the idle route, the routes of K*^2 of the proper
sub-bundles (K*^2 is the accepted set of the run). Output: OUT/recheck_certs.json."""
import argparse
import csv
import gzip
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frontier2d as F  # noqa: E402
import pool_io  # noqa: E402


def planes_for(R_d, K2_d, S, i, q):
    kappa = F.KAPPA
    LW = [(K / kappa, W) for (K, W) in R_d[S]]
    sub = {}
    items = sorted(S)
    import itertools
    for r in range(1, len(S)):
        for T in itertools.combinations(items, r):
            T = frozenset(T)
            if K2_d.get(T):
                sub[T] = [(K / kappa, W) for (K, W) in K2_d[T]]
    return F.build_planes(LW[i], S, [LW[j] for j in range(len(LW)) if j != i], sub, q)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--n', type=int, default=200)
    ap.add_argument('--cell', default='20x40')
    ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    out = Path(a.out)
    cell = [int(x) for x in a.cell.split('x')]
    jobs = [j for j in json.loads(Path(a.manifest).read_text(encoding='utf8')) if j['cell'] == cell and j['a'] == 0.9]
    jobs = [j for j in jobs if (out / 'certs' / (j['key'] + '.csv.gz')).exists() and (out / 'pools' / (j['key'] + '.K2.jsonl.gz')).exists()]
    rng = random.Random(a.seed)
    res = dict(cell=cell, kept_checked=0, kept_bad=0, rejected_checked=0, rejected_bad=0, max_abs_t_diff=0.0, details=[])
    per_job = max(1, a.n // max(1, len(jobs)))
    for j in jobs:
        inp = pool_io.load_input(j['input_path'])
        q = inp['q']
        R = pool_io.load_pool(j['R_path'], j.get('R_sha256'))
        K2 = pool_io.load_pool(out / 'pools' / (j['key'] + '.K2.jsonl.gz'))
        certs = []
        with gzip.open(str(out / 'certs' / (j['key'] + '.csv.gz')), 'rt', encoding='utf8', newline='') as f:
            for r in csv.DictReader(f):
                certs.append(r)
        kept_set = set((c['driver'], c['bundle'], c['K_hex'], c['W_hex']) for c in certs)
        for c in rng.sample(certs, min(per_job, len(certs))):
            S = frozenset(c['bundle'].split('|'))
            K, W = float.fromhex(c['K_hex']), float.fromhex(c['W_hex'])
            i = R[c['driver']][S].index((K, W))
            pl = planes_for(R[c['driver']], K2[c['driver']], S, i, q)
            ae, be, te = float(c['a_star']), float(c['b_star']), float(c['t_star'])
            mu = F.exact_mu(pl, ae, be)
            res['kept_checked'] += 1
            d = abs(float(mu) - te)
            res['max_abs_t_diff'] = max(res['max_abs_t_diff'], d)
            if not (mu > 0 and d < 1e-7):
                res['kept_bad'] += 1
                res['details'].append(dict(key=j['key'], kind='kept', route=[c['driver'], c['bundle'], K, W], mu=float(mu), t_star=te))
        # rejected routes of the same input
        allr = [(d_, S, k) for d_, bundles in R.items() for S, rts in bundles.items() for k in range(len(rts))]
        picked = 0
        for (d_, S, k) in rng.sample(allr, min(len(allr), per_job * 4)):
            if picked >= per_job:
                break
            K, W = R[d_][S][k]
            if (d_, '|'.join(sorted(S)), float(K).hex(), float(W).hex()) in kept_set:
                continue
            pl = planes_for(R[d_], K2[d_], S, k, q)
            t, ao, bo, _ = F.lp_margin(pl)
            mu = F.exact_mu(pl, ao, bo)
            picked += 1
            res['rejected_checked'] += 1
            if not (mu <= 1e-8 and t <= F.EPS_FR + 1e-12):
                res['rejected_bad'] += 1
                res['details'].append(dict(key=j['key'], kind='rejected', route=[d_, '|'.join(sorted(S)), K, W], mu=float(mu), t=t))
    (out / 'recheck_certs.json').write_text(json.dumps(res, indent=1), encoding='utf8')
    print('kept %d (bad %d), rejected %d (bad %d), max |t* - exact mu| = %.2e' % (
        res['kept_checked'], res['kept_bad'], res['rejected_checked'], res['rejected_bad'], res['max_abs_t_diff']))


if __name__ == '__main__':
    main()
