"""Unit tests and cross-checks of frontier2d (section 1.3 of guide.md).

  python test_frontier2d.py            random + synthetic tests, needs nothing else
  python test_frontier2d.py --real DIR  adds the real-data tests; DIR holds R_m20_n40_r00.jsonl.gz, K_m20_n40_r00.jsonl.gz
                                       and the input json is read from ../common/inputs/synthetic.
Examples ex:p2, ex:twin, ex:p3-finite of the theory text are NOT in the repository: those tests are reported as SKIPPED.
"""
import itertools
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frontier2d as F  # noqa: E402
import pool_io  # noqa: E402

results = []


def check(name, ok, detail=''):
    results.append((name, ok, detail))
    print(('PASS  ' if ok else 'FAIL  ') + name + ('  ' + detail if detail else ''), flush=True)


def random_planes(rng, n):
    return [(rng.uniform(-3, 3), rng.uniform(-60, 60), rng.uniform(-5, 40)) for _ in range(n)]


def t_hull_bruteforce():
    rng = random.Random(1)
    bad = 0
    for trial in range(300):
        n = rng.randint(1, 12)
        pts = [(rng.uniform(0, 10), rng.uniform(0, 2)) for _ in range(n)]
        rlo, rhi = 26.47, 65.79
        cand = set(F.hull_candidates(pts, rlo, rhi))
        # strict minimisers on a fine rho grid must all be candidates
        for k in range(2001):
            rho = rlo + (rhi - rlo) * k / 2000.0
            vals = [L + rho * W for (L, W) in pts]
            m = min(vals)
            arg = [i for i, v in enumerate(vals) if v <= m + 1e-12]
            if len(arg) == 1 and arg[0] not in cand:
                bad += 1
    check('hull prefilter never drops a strict minimiser (300 random bundles x 2001 rho)', bad == 0, 'violations=%d' % bad)


def t_lp_vs_vertex():
    rng = random.Random(2)
    worst = 0.0
    kinds = {}
    for trial in range(400):
        planes = random_planes(rng, rng.randint(2, 14))
        t1, a1, b1, k1 = F.lp_margin(planes)
        t2, a2, b2, k2 = F.vertex_margin(planes)
        worst = max(worst, abs(t1 - t2))
        kinds[k1] = kinds.get(k1, 0) + 1
    check('LP equals vertex enumeration (400 random plane sets)', worst < 1e-7, 'max|dt|=%.2e kinds=%s' % (worst, kinds))


def t_exact_certificate():
    rng = random.Random(3)
    bad = 0
    for trial in range(200):
        planes = random_planes(rng, rng.randint(2, 20))
        t, a, b, kind = F.lp_margin(planes)
        ex = F.exact_mu(planes, a, b)
        if abs(float(ex) - t) > 1e-7 or (float(ex) > F.EPS_FR) != (t > F.EPS_FR):
            bad += 1
    check('certificate re-evaluated with Fractions agrees with the LP (200)', bad == 0, 'bad=%d' % bad)


def t_1d_reduction():
    """With the box collapsed to a = kappa, the 2D margin must equal the 1D margin of hica.algorithm_a.frontier."""
    rng = random.Random(4)
    sys.path.insert(0, str(pool_io.COMMON / 'code' / 'repo'))
    try:
        from hica.algorithm_a.frontier import local_frontier
    except Exception as e:  # pragma: no cover
        check('2D with a fixed == 1D local_frontier', False, 'cannot import hica: %r' % (e,))
        return
    bad, total = 0, 0
    for trial in range(60):
        orders = ['o%d' % i for i in range(4)]
        q = {o: rng.uniform(4, 12) for o in orders}
        routes, pool = [], {}
        rid = 0
        for r in range(1, 4):
            for S in itertools.combinations(orders, r):
                S = frozenset(S)
                for _ in range(rng.randint(1, 3)):
                    K = rng.uniform(0.2, 1.0) * sum(q[o] for o in S) * 0.7
                    W = rng.uniform(0.05, 1.0) * r
                    routes.append(('r%d' % rid, S, K, W))
                    pool.setdefault(S, []).append((K, W))
                    rid += 1
        kept_1d, _ = local_frontier(routes, q, 18.0, 25.0)
        kept_1d = set(kept_1d)
        box = (F.KAPPA, F.KAPPA, 18.0, 25.0)
        # full definition of D(r): in-loop is equivalent (Prop inloop) but here compare with the full one
        kept_2d, st = F.frontier_driver(pool, q, box=box, mode='lp', full_pool_d=True)
        k2 = {(S, K, W) for S, v in kept_2d.items() for (K, W) in v}
        k1 = {(S, K, W) for (r, S, K, W) in routes if r in kept_1d}
        total += len(routes)
        if k1 != k2:
            bad += 1
        kept_h, _ = F.frontier_driver(pool, q, box=box, mode='hull_lp', full_pool_d=False)
        k3 = {(S, K, W) for S, v in kept_h.items() for (K, W) in v}
        if k3 != k1:
            bad += 1
    check('2D with a=kappa equals the 1D frontier (full D, and in-loop with hull prefilter), 60 random drivers',
          bad == 0, 'mismatching drivers=%d (routes=%d)' % (bad, total))


def t_modes_agree():
    rng = random.Random(5)
    bad = 0
    for trial in range(40):
        orders = ['o%d' % i for i in range(4)]
        q = {o: rng.uniform(5, 14) for o in orders}
        pool = {}
        for r in range(1, 4):
            for S in itertools.combinations(orders, r):
                S = frozenset(S)
                pool[S] = [(rng.uniform(0.2, 0.9) * sum(q[o] for o in S) * 0.6, rng.uniform(0.05, 0.9) * r)
                           for _ in range(rng.randint(1, 4))]
        a = F.frontier_driver(pool, q, mode='lp')[0]
        b = F.frontier_driver(pool, q, mode='hull_lp')[0]
        c = F.frontier_driver(pool, q, mode='vertex')[0]
        d = F.frontier_driver(pool, q, mode='lp', full_pool_d=True)[0]
        norm = lambda x: {(S, K, W) for S, v in x.items() for (K, W) in v}
        if not (norm(a) == norm(b) == norm(c) == norm(d)):
            bad += 1
    check('lp / hull+lp / vertex / full-D give the same frontier (40 random drivers, 2D box)', bad == 0, 'bad=%d' % bad)


def t_real(real_dir):
    real_dir = Path(real_dir)
    inp = pool_io.load_input(pool_io.COMMON / 'inputs' / 'synthetic' / 'm20_n40_rep00.json')
    R = pool_io.load_pool(real_dir / 'R_m20_n40_r00.jsonl.gz')
    Kst = pool_io.load_pool(real_dir / 'K_m20_n40_r00.jsonl.gz')
    q = inp['q']
    # (1) 2D with a fixed = 0.45 reproduces K*^1 of Table 4 from R
    box1 = (F.KAPPA, F.KAPPA, inp['report_domain'][0], inp['report_domain'][1])
    bad = 0
    tot_R = tot_K = 0
    for i, pool in R.items():
        kept, st = F.frontier_driver(pool, q, box=box1, mode='hull_lp')
        norm = lambda x: {(S, round(K, 9), round(W, 9)) for S, v in x.items() for (K, W) in v}
        if norm(kept) != norm(Kst.get(i, {})):
            bad += 1
        tot_R += pool_io.pool_size({i: pool})
        tot_K += pool_io.pool_size({i: Kst.get(i, {})})
    check('2D test with a=0.45 on the saved R pool reproduces the saved K* pool (20 drivers, real input)',
          bad == 0, 'drivers differing=%d  |R|=%d |K*|=%d' % (bad, tot_R, tot_K))
    # (2) K*^1 subset of K*^2, LP vs vertex on every route of two drivers
    sub_bad = 0
    n_cmp = 0
    n2 = 0
    for i in list(R)[:6]:
        pool = R[i]
        kept2, _ = F.frontier_driver(pool, q, mode='hull_lp')
        kept2b, _ = F.frontier_driver(pool, q, mode='lp')
        keptv, _ = F.frontier_driver(pool, q, mode='vertex')
        norm = lambda x: {(S, K, W) for S, v in x.items() for (K, W) in v}
        n_cmp += 1
        if not (norm(kept2) == norm(kept2b) == norm(keptv)):
            sub_bad += 1
        n2 += len(norm(kept2))
        if not norm(Kst.get(i, {})) <= norm(kept2):
            sub_bad += 1
    check('real input, 6 drivers: hull+lp == lp == vertex, and K*^1 subset of K*^2', sub_bad == 0,
          'bad=%d  |K*2| (6 drivers)=%d' % (sub_bad, n2))


def main():
    t_hull_bruteforce()
    t_lp_vs_vertex()
    t_exact_certificate()
    t_1d_reduction()
    t_modes_agree()
    if '--real' in sys.argv:
        t_real(sys.argv[sys.argv.index('--real') + 1])
    for name in ('Example ex:p2 (r_a..r_e, q = 13, 45): LP(r_c)=0.9335 etc.', 'Slice a = 0.45 of Example ex:p2',
                 'Example ex:twin (1D)', 'Example ex:p3-finite, Theta = {18, 25}'):
        print('SKIP  ' + name + '  (example data is in the theory text, not in the repository)')
    bad = [r for r in results if not r[1]]
    print('\n%d passed, %d failed' % (len(results) - len(bad), len(bad)))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
