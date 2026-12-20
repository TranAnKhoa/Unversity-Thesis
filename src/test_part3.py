"""Tests of part3.py (random drivers; the examples of the thesis; real pool of (20,40) rep 0 when --real DIR is given).

Reference implementations used as oracles:
  theta_hat_envelope      literal envelope breakpoints of every r over the FULL D(r)       (Prop. p:p3-unbounded(iv))
  menu_frontier_full_D    literal Def. d:p2-frontier / d:p3-lex over ALL routes of R, key (cost, |S_v|, omega)
"""
import itertools
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frontier2d as F  # noqa: E402
import part3 as P3  # noqa: E402
import pool_io  # noqa: E402

res = []
KAPPA = F.KAPPA


def check(name, ok, detail=''):
    res.append(ok)
    print(('PASS  ' if ok else 'FAIL  ') + name + ('  ' + detail if detail else ''), flush=True)


def norm(x):
    return {(S, K, W) for S, v in x.items() for (K, W) in v}


def cnt(x):
    return sum(len(v) for v in x.values())


def rand_driver(rng, n_orders=4):
    orders = ['o%d' % i for i in range(n_orders)]
    q = {o: rng.uniform(5, 14) for o in orders}
    pool = {}
    for r in range(1, 4):
        for S in itertools.combinations(orders, r):
            S = frozenset(S)
            pool[S] = [(rng.uniform(0.2, 0.9) * sum(q[o] for o in S) * 0.6, rng.uniform(0.05, 0.9) * r)
                       for _ in range(rng.randint(1, 4))]
    return pool, q


def tie_driver(rng, menu, n_orders=3):
    """Pool with exact ties at menu types (a = kappa): twins, routes equal to idle + FD, routes equal to a sub-bundle route + FD."""
    orders = ['o%d' % i for i in range(n_orders)]
    q = {o: float(rng.randint(8, 14)) for o in orders}
    pool = {}
    for r in range(1, n_orders + 1):
        for S in itertools.combinations(orders, r):
            S = frozenset(S)
            qS = sum(q[o] for o in S)
            rts = []
            for _ in range(rng.randint(1, 3)):
                kind = rng.random()
                b = rng.choice(menu)
                Wn = rng.choice([0.4, 0.6, 1.0]) * r
                if kind < 0.25 and rts:
                    rts.append(rng.choice(rts))                                       # twin
                elif kind < 0.5:
                    K = qS - b * Wn                                                    # ties idle + FD at b
                    rts.append((K, Wn) if K > 0 else (rng.uniform(1, 5), Wn))
                elif kind < 0.75 and r >= 2:
                    T = frozenset(rng.sample(sorted(S), r - 1))
                    if pool.get(T):
                        Kv, Wv = rng.choice(pool[T])
                        K = Kv + b * (Wv - Wn) + sum(q[o] for o in S - T)              # ties v + FD at b
                        rts.append((K, Wn) if K > 0 else (rng.uniform(1, 5), Wn))
                        continue
                    rts.append((rng.uniform(1, 0.6 * qS), Wn))
                else:
                    rts.append((rng.uniform(1, 0.6 * qS), Wn))
            pool[S] = rts
    return pool, q


MENUS = {
    'T3': [(KAPPA, 18.0), (KAPPA, 21.5), (KAPPA, 25.0)],
    'T5': [(KAPPA, 18.0), (KAPPA, 19.75), (KAPPA, 21.5), (KAPPA, 23.25), (KAPPA, 25.0)],
    'T3xA3': [(a, b) for b in (18.0, 21.5, 25.0) for a in (0.38, 0.53, 0.68)],
}


# ------------------------------------------------------------------ interval frontier
def t_interval_vs_2d():
    rng = random.Random(11)
    bad = 0
    for hi in (25.0, 40.0, 60.0):
        for _ in range(30):
            pool, q = rand_driver(rng)
            a = P3.interval_frontier(pool, q, 18.0, hi)[0]
            b = F.frontier_driver(pool, q, box=(F.KAPPA, F.KAPPA, 18.0, hi), mode='lp')[0]
            if norm(a) != norm(b):
                bad += 1
    check('interval frontier (envelope) == 2D LP frontier with a = kappa, hi in {25,40,60}, 90 drivers', bad == 0, 'bad=%d' % bad)


def t_theta_hat():
    rng = random.Random(12)
    bad_form = bad_sat = bad_inf = bad_fd = bad_mono = 0
    for _ in range(80):
        pool, q = rand_driver(rng)
        th = P3.theta_hat(pool, q, 18.0)
        if abs(th - P3.theta_hat_envelope(pool, q, 18.0)) > 1e-9:
            bad_form += 1
        kinf = P3.interval_frontier(pool, q, 18.0, math.inf)[0]
        if norm(kinf) != norm(P3.interval_frontier(pool, q, 18.0, 1e7)[0]):
            bad_inf += 1
        if norm(kinf) != norm(P3.interval_frontier(pool, q, 18.0, th)[0]):      # K*([lo, inf)) = K*([lo, theta_hat])
            bad_sat += 1
        prev = -1
        for cap in (25.0, 30.0, 40.0, 60.0, 1e3):
            n = cnt(P3.interval_frontier(pool, q, 18.0, cap)[0])
            bad_mono += n < prev
            prev = n
        fd = P3.fd_loss_threshold(pool, q)
        if fd < th - 1e-9 and fd > 18.0:                                          # theta_hat <= FD-loss threshold
            bad_fd += 1
        if cnt(P3.interval_frontier(pool, q, fd + 0.01, math.inf)[0]) != 0:       # above it no route is ever kept
            bad_fd += 1
    check('theta_hat: closed form == literal envelope breakpoints over full D(r) (80 drivers)', bad_form == 0, 'bad=%d' % bad_form)
    check('K*([18,inf)) == K*([18, theta_hat]) == K*([18, 1e7]) (80 drivers)', bad_sat == 0 and bad_inf == 0,
          'sat=%d inf=%d' % (bad_sat, bad_inf))
    check('|K*| nondecreasing in the cap; FD-loss threshold: nothing kept above it and theta_hat <= it', bad_mono == 0 and bad_fd == 0,
          'mono=%d fd=%d' % (bad_mono, bad_fd))


# ------------------------------------------------------------------ finite menus
def t_menu_vs_reference():
    rng = random.Random(13)
    bad = {'lex': 0, 'strict': 0}
    nties = 0
    n = 0
    for name, menu in MENUS.items():
        for mode in ('lex', 'strict'):
            for trial in range(40):
                if name == 'T3xA3':
                    pool, q = rand_driver(rng, 3)
                else:
                    pool, q = tie_driver(rng, [b for (_, b) in menu], 3)
                a = P3.menu_frontier(pool, q, menu, mode)
                ref = P3.menu_frontier_full_D(pool, q, menu, mode)
                n += 1
                nties += a[1]['tie_bundles'] + a[1]['tie_sub_bundles']
                if norm(a[0]) != norm(ref):
                    bad[mode] += 1
    check('in-loop menu frontier == literal definition over full R (lex and strict; 3 menus; %d drivers, %d tie bundles seen)' % (n, nties),
          bad['lex'] == 0 and bad['strict'] == 0 and nties > 0, str(bad))


def t_menu_properties():
    rng = random.Random(14)
    bad_sub = bad_cap = bad_iv = 0
    for name, menu in MENUS.items():
        for trial in range(40):
            if name == 'T3xA3':
                pool, q = rand_driver(rng, 3)
            else:
                pool, q = tie_driver(rng, [b for (_, b) in menu], 3)
            s = P3.menu_frontier(pool, q, menu, 'strict')[0]
            lx, st = P3.menu_frontier(pool, q, menu, 'lex')
            if not norm(s) <= norm(lx):
                bad_sub += 1                                                       # K* subset of K^lex
            if st['max_per_bundle'] > len(menu):
                bad_cap += 1                                                       # at most |Theta| routes per bundle
            if name != 'T3xA3':
                iv = P3.interval_frontier(pool, q, 18.0, 25.0)[0]
                if not norm(s) <= norm(iv):
                    bad_iv += 1                                                    # K*(Theta_fin) subset of K*(conv Theta_fin)
    check('K*(Theta_fin) subset of K^lex; K^lex has <= |Theta| routes per bundle; K*(Theta_fin) subset of K*([18,25])',
          bad_sub == 0 and bad_cap == 0 and bad_iv == 0, 'sub=%d cap=%d iv=%d' % (bad_sub, bad_cap, bad_iv))


# ------------------------------------------------------------------ examples of the thesis
def t_ex_p3_finite():
    """Example ex:p3-finite: one order, q = 50; r1 = (4, 1.0), r2 = (11.2, 0.6), r3 = (16.2, 0.4)."""
    S = frozenset(['o'])
    q = {'o': 50.0}
    r1, r2, r3 = (4.0, 1.0), (11.2, 0.6), (16.2, 0.4)
    pool = {S: [r1, r2, r3]}
    th = [(KAPPA, 18.0), (KAPPA, 25.0)]
    s = P3.menu_frontier(pool, q, th, 'strict')[0]
    lx = P3.menu_frontier(pool, q, th, 'lex')[0]
    iv = P3.interval_frontier(pool, q, 18.0, 25.0)[0]
    check('ex:p3-finite  Theta={18,25}: K*(Theta) is empty', cnt(s) == 0)
    check('ex:p3-finite  Theta={18,25}: K^lex = {r1, r2} (omega = r1, r2, r3)', lx.get(S, []) == [r1, r2], str(lx))
    check('ex:p3-finite  [18,25]: K* = {r2}', iv.get(S, []) == [r2], str(iv))
    mid = P3.margin_interval(F.build_planes((r2[0] / KAPPA, r2[1]), S, [(r1[0] / KAPPA, r1[1]), (r3[0] / KAPPA, r3[1])], {}, q), None,
                             21.5, 21.5)[0]
    check('ex:p3-finite  mu_r2(21.5) > 0', mid > 0, 'mu=%.4f' % mid)
    # Theta = {18} with r1, r2 only: {r1} and {r2} are the two minimal safe pools, K^lex picks the omega-first one
    a = P3.menu_frontier({S: [r1, r2]}, q, [(KAPPA, 18.0)], 'lex')[0]
    b = P3.menu_frontier({S: [r2, r1]}, q, [(KAPPA, 18.0)], 'lex')[0]
    check('ex:p3-finite  Theta={18}, {r1,r2}: K^lex is {r1} or {r2} depending on omega, never both',
          a.get(S, []) == [r1] and b.get(S, []) == [r2])


def t_ex_twin():
    """Example ex:twin (Part I): q(o1) = 15, q(o2) = 45, Theta = [18,25]; ra = (6,0.6), rb = (8,0.8), rc = (11,1.2)."""
    o1, o2 = 'o1', 'o2'
    q = {o1: 15.0, o2: 45.0}
    S1, S2, S12 = frozenset([o1]), frozenset([o2]), frozenset([o1, o2])
    ra, rb, rc = (6.0, 0.6), (8.0, 0.8), (11.0, 1.2)
    pool = {S1: [ra], S2: [rb], S12: [rc]}
    kept = P3.interval_frontier(pool, q, 18.0, 25.0)[0]
    check('ex:twin  K* = {rb, rc}, ra deleted',
          kept.get(S1, []) == [] and kept.get(S2, []) == [rb] and kept.get(S12, []) == [rc], str(kept))
    # numbers of the text at b = 18: substitutes of rc cost 61.8, 37.4, 60; E_rc(18) = 37.4 > c_rc(18) = 32.6
    c = lambda r, b: r[0] + r[1] * b
    check('ex:twin  substitutes of rc at b=18: 61.8 / 37.4 / 60, c_rc(18) = 32.6',
          abs(c(ra, 18) + q[o2] - 61.8) < 1e-9 and abs(c(rb, 18) + q[o1] - 37.4) < 1e-9
          and abs(q[o1] + q[o2] - 60) < 1e-9 and abs(c(rc, 18) - 32.6) < 1e-9)
    # I0: rc beats rb + FD(o1) iff b < 30; I1 (other driver serves o1 at 0.5): optimum 22.4 + 0.5 = 22.9 with rb, 32.6 without
    check('ex:twin  I0 switch point b = 30 and I1 values 22.9 / 32.6',
          abs((23.0 - 11.0) / (1.2 - 0.8) - 30.0) < 1e-9 and abs(c(rb, 18) + 0.5 - 22.9) < 1e-9
          and abs(c(rc, 18) - 32.6) < 1e-9)
    # the same pool through the menu-based test at the two ends of Theta
    m = P3.menu_frontier(pool, q, [(KAPPA, 18.0), (KAPPA, 25.0)], 'strict')[0]
    check('ex:twin  menu test on {18,25} keeps rb and rc', m.get(S2, []) == [rb] and m.get(S12, []) == [rc] and m.get(S1, []) == [], str(m))


def t_ex_p2():
    """Example ex:p2: q(o1) = 13, q(o2) = 45, box [0.38,0.68] x [18,25], c = aL + bW."""
    o1, o2 = 'o1', 'o2'
    q = {o1: 13.0, o2: 45.0}
    L = dict(a=12.0, b=16.0, c=22.0, d=34.0, e=21.8)
    W = dict(a=0.60, b=0.80, c=1.20, d=0.90, e=1.25)
    S1, S2, S12 = frozenset([o1]), frozenset([o2]), frozenset([o1, o2])
    rt = {k: (KAPPA * L[k], W[k]) for k in L}                          # K = kappa L
    pool = {S1: [rt['a']], S2: [rt['b']], S12: [rt['c'], rt['d'], rt['e']]}
    full_sub = {S1: [(L['a'], W['a'])], S2: [(L['b'], W['b'])]}
    exp = dict(a=-2.36, b=24.52, c=0.93351, d=2.94, e=-0.764)
    got = {}
    for k in 'ab':
        S = S1 if k == 'a' else S2
        got[k] = F.lp_margin(F.build_planes((L[k], W[k]), S, [], {}, q))
    LWs = [(L[k], W[k]) for k in 'cde']
    for i, k in enumerate('cde'):
        got[k] = F.lp_margin(F.build_planes(LWs[i], S12, [LWs[j] for j in range(3) if j != i], full_sub, q))
    ok = all(abs(got[k][0] - exp[k]) < 5e-4 for k in exp)
    check('ex:p2  LP values r_a..r_e = -2.36, 24.52, 0.93351, 2.94, -0.764', ok, ' '.join('%s=%.5f' % (k, got[k][0]) for k in sorted(got)))
    check('ex:p2  LP(r_c) attained at (0.60505, 21.0904)', abs(got['c'][1] - 0.60505) < 5e-4 and abs(got['c'][2] - 21.0904) < 5e-3,
          '(%.5f, %.4f)' % (got['c'][1], got['c'][2]))
    kept = F.frontier_driver(pool, q, mode='hull_lp')[0]
    names = {v: k for k, v in rt.items()}
    ks = {names[r] for v in kept.values() for r in v}
    check('ex:p2  K*^2 = {r_b, r_c, r_d}', ks == {'b', 'c', 'd'}, str(sorted(ks)))
    kept1 = F.frontier_driver(pool, q, box=(KAPPA, KAPPA, 18.0, 25.0), mode='hull_lp')[0]
    ks1 = {names[r] for v in kept1.values() for r in v}
    check('ex:p2  slice a = 0.45: K* = {r_b, r_d}', ks1 == {'b', 'd'}, str(sorted(ks1)))
    check('ex:p2  slice inside K*^2 (Prop. p2-slices)', ks1 <= ks)
    cand = F.hull_candidates([(L[k], W[k]) for k in 'cde'], 18.0 / 0.68, 25.0 / 0.38)
    check('ex:p2  hull prefilter rejects r_e only, rho interval [26.47, 65.79]',
          sorted(cand) == [0, 1] and abs(18.0 / 0.68 - 26.47) < 0.01 and abs(25.0 / 0.38 - 65.79) < 0.01, str(cand))


def t_twin_generic():
    S = frozenset(['o0'])
    pool = {S: [(2.0, 0.3), (2.0, 0.3)]}
    q = {'o0': 20.0}
    th = [(KAPPA, 18.0), (KAPPA, 25.0)]
    s = P3.menu_frontier(pool, q, th, 'strict')[0]
    lx = P3.menu_frontier(pool, q, th, 'lex')[0]
    check('twin routes (identical cost; ex:twin itself is not in the repository): strict keeps none, K^lex keeps exactly one',
          cnt(s) == 0 and cnt(lx) == 1)


def t_real(d):
    inp = pool_io.load_input(pool_io.COMMON / 'inputs' / 'synthetic' / 'm20_n40_rep00.json')
    R = pool_io.load_pool(Path(d) / 'R_m20_n40_r00.jsonl.gz')
    K = pool_io.load_pool(Path(d) / 'K_m20_n40_r00.jsonl.gz')
    q = inp['q']
    bad = 0
    for i in list(R)[:8]:
        a = P3.interval_frontier(R[i], q, 18.0, 25.0)[0]
        if norm(a) != norm(K.get(i, {})):
            bad += 1
    check('interval frontier [18,25] reproduces the saved Table-4 K* (8 real drivers)', bad == 0, 'bad=%d' % bad)
    bad = 0
    for i in list(R)[:4]:
        th = P3.theta_hat(R[i], q, 18.0)
        if norm(P3.interval_frontier(R[i], q, 18.0, th)[0]) != norm(P3.interval_frontier(R[i], q, 18.0, math.inf)[0]):
            bad += 1
    check('real drivers: K*([18, theta_hat]) == K*([18, inf)) (4 drivers)', bad == 0, 'bad=%d' % bad)


if __name__ == '__main__':
    t_interval_vs_2d()
    t_theta_hat()
    t_menu_vs_reference()
    t_menu_properties()
    t_ex_p3_finite()
    t_ex_twin()
    t_ex_p2()
    t_twin_generic()
    if '--real' in sys.argv:
        t_real(sys.argv[sys.argv.index('--real') + 1])
    print('%d passed, %d failed' % (sum(res), len(res) - sum(res)))
