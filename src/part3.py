"""Part III: frontier for a report cap that is raised or removed (E5) and for finite type menus (E6).

Everything is the in-loop test of frontier2d with a collapsed to kappa (Part I) or with explicit menu points (a, b).

  interval_frontier(pool, q, lo, hi)      K*([lo, hi]); hi may be float('inf') (upper end point dropped from the candidate set)
  theta_hat(pool, q, lo)                  Prop. p:p3-unbounded(iv): max{lo, largest breakpoint of E_r over ALL r in R_i}
  theta_hat_envelope(pool, q, lo)         the same, computed literally from the envelopes (slow; used as a reference in the tests)
  fd_loss_threshold(pool, q)              Prop. p:p3-unbounded(v): max{(q(S_r) - K_r)/W_r : W_r > 0}
  menu_frontier(pool, q, points, mode)    mode 'strict': mu_r(theta) > eps for some theta in the menu          -> K*(Theta_fin)
                                          mode 'lex'   : Def. d:p3-lex, see below                              -> K^lex(Theta_fin)

K^lex (Def. d:p3-lex).  A fixed order omega on R_i + {idle}, not read from the reports. For a route r and a type theta, an
option for S_r is a route (or idle) v with S_v subset of S_r, in ANY bundle, with the key
        ( c_v(theta) + q(S_r \\ S_v),  |S_v|,  omega(v) )    compared lexicographically.
r is in K^lex(Theta) iff at some theta in Theta the option r itself has the smallest key. So a tie with idle + FD, or with an
option of a smaller bundle, is lost by r; a tie with another route of the same bundle is decided by omega.
Here omega = (rank of the sorted bundle, position in the pool list); position = output order of Algorithm A1.1, idle first.
The in-loop version (options of smaller bundles restricted to routes already in K^lex) is exact: an option v that is beaten at
its own bundle by w is beaten by w for every larger bundle too (q is additive, so the key of w and of v shift by the same
amount in the first component only).
"""
import itertools
import math

import numpy as np

import frontier2d as F

EPS = F.EPS_FR
KAPPA = F.KAPPA


# ------------------------------------------------------------------ envelopes in b (a fixed)
def _envelope_breaks(lines):
    """Lower envelope min_i (s_i b + c_i): returns (hull lines, breakpoints x_k between consecutive hull lines)."""
    best = {}
    for s, c in lines:
        if s not in best or c < best[s]:
            best[s] = c
    ls = sorted(best.items(), key=lambda t: -t[0])          # slopes decreasing: they take over as b grows
    hull = []
    for s, c in ls:
        while hull:
            s1, c1 = hull[-1]
            x_new = (c - c1) / (s1 - s)                      # where the new line meets hull[-1]
            if len(hull) >= 2:
                s0, c0 = hull[-2]
                x_old = (c1 - c0) / (s0 - s1)
                if x_new <= x_old:
                    hull.pop()
                    continue
            break
        hull.append((s, c))
    xs = [(hull[k + 1][1] - hull[k][1]) / (hull[k][0] - hull[k + 1][0]) for k in range(len(hull) - 1)]
    return hull, xs


def _env_value(hull, xs, b):
    k = 0
    while k < len(xs) and b > xs[k]:
        k += 1
    s, c = hull[k]
    return s * b + c


def margin_interval(planes, K_unused, lo, hi, a=KAPPA):
    """planes (A, B, C) with f = A a + B b + C at a fixed a. Returns (max mu over [lo, hi], entry threshold or None)."""
    lines = [(B, A * a + C) for (A, B, C) in planes]
    hull, xs = _envelope_breaks(lines)
    pts = [lo] + [x for x in xs if x > lo and x < hi]
    if hi != math.inf:
        pts.append(hi)
    vals = [_env_value(hull, xs, b) for b in pts]
    best = max(vals)
    entry = None
    if best > EPS:
        for k, v in enumerate(vals):
            if v > EPS:
                if k == 0:
                    entry = pts[0]
                else:
                    p0, p1, v0, v1 = pts[k - 1], pts[k], vals[k - 1], vals[k]
                    entry = p0 + (EPS - v0) * (p1 - p0) / (v1 - v0)
                break
    return best, entry


def interval_frontier(pool, q, lo, hi, kappa=KAPPA, want_entry=False):
    """In-loop frontier of one driver for the report domain [lo, hi] (a = kappa). Returns (kept pool, stats, entry dict)."""
    rho_lo = lo / kappa
    rho_hi = hi / kappa if hi != math.inf else math.inf
    accepted, kept, entries = {}, {}, {}
    st = dict(routes=0, hull_rejected=0, tested=0, kept=0)
    for S in sorted(pool, key=lambda S: (len(S), sorted(S))):
        rts = pool[S]
        LW = [(K / kappa, W) for (K, W) in rts]
        n = len(LW)
        st['routes'] += n
        sub = {}
        for r in range(1, len(S)):
            for T in itertools.combinations(sorted(S), r):
                T = frozenset(T)
                if T in accepted and accepted[T]:
                    sub[T] = accepted[T]
        cand = set(F.hull_candidates(LW, rho_lo, rho_hi))
        st['hull_rejected'] += n - len(cand)
        acc = []
        for i in sorted(cand):
            planes = F.build_planes(LW[i], S, [LW[j] for j in range(n) if j != i], sub, q)
            st['tested'] += 1
            m, entry = margin_interval(planes, None, lo, hi, kappa)
            if m > EPS:
                acc.append(i)
                if want_entry:
                    entries[(S, rts[i])] = entry
        if acc:
            kept[S] = [rts[i] for i in acc]
            accepted[S] = [LW[i] for i in acc]
            st['kept'] += len(acc)
    return kept, st, entries


# ------------------------------------------------------------------ theta_hat and the FD-loss threshold
def _in_some_D(pool):
    """Routes j that belong to D(r) for at least one other route r: the bundle has a second route, or a strictly larger
    bundle of the pool has a route. Returns the set of (S, index)."""
    bigger = set()
    for T, rts in pool.items():
        if not rts:
            continue
        for r in range(1, len(T)):
            for S in itertools.combinations(sorted(T), r):
                bigger.add(frozenset(S))
    out = set()
    for S, rts in pool.items():
        for j in range(len(rts)):
            if len(rts) >= 2 or S in bigger:
                out.add((S, j))
    return out


def theta_hat(pool, q, lo, kappa=KAPPA):
    """theta_hat_i = max{lo, largest breakpoint of E_r over all r in R_i} (Prop. p:p3-unbounded(iv), d = 1, Theta = [lo, inf)).
    E_r(b) is the lower envelope of g_{r'}(b) = K_{r'} + b W_{r'} + q(S_r \\ S_{r'}) over D(r) (routes of sub-bundles AND of the
    bundle itself, all of R, plus idle: slope 0, value q(S_r)). Idle is the unique line of slope 0 (W > 0 for every route), so
    the last piece of E_r starts where idle meets the lines above it:  max_j (q(S_j) - K_j) / W_j  over j in D(r).
    Taking the maximum over r gives the maximum of this ratio over the routes j that are in D(r) of some r != j."""
    best = lo
    ok = _in_some_D(pool)
    for S, rts in pool.items():
        qS = sum(q[o] for o in S)
        for j, (K, W) in enumerate(rts):
            if W > 0 and (S, j) in ok:
                best = max(best, (qS - K) / W)
    return best


def theta_hat_envelope(pool, q, lo, kappa=KAPPA):
    """Reference implementation of theta_hat, literally: for every r, the breakpoints of the envelope of ALL its substitute
    lines (full R, no in-loop pruning). O(|R|^2 log |R|): for tests on small pools."""
    best = lo
    for S, rts in pool.items():
        LW = [(K / kappa, W) for (K, W) in rts]
        sub = {}
        for r in range(1, len(S)):
            for T in itertools.combinations(sorted(S), r):
                T = frozenset(T)
                if T in pool and pool[T]:
                    sub[T] = [(K / kappa, W) for (K, W) in pool[T]]
        for i in range(len(rts)):
            planes = F.build_planes(LW[i], S, [LW[j] for j in range(len(rts)) if j != i], sub, q)
            lines = [(B, A * kappa + C) for (A, B, C) in planes]
            _, xs = _envelope_breaks(lines)
            if xs:
                best = max(best, max(xs))
    return best


def fd_loss_threshold(pool, q):
    """max_r (q(S_r) - K_r) / W_r over the routes with W_r > 0: above this report no route of the driver beats FD
    (Prop. p:p3-unbounded(v))."""
    best = -math.inf
    for S, rts in pool.items():
        qS = sum(q[o] for o in S)
        for (K, W) in rts:
            if W > 0:
                best = max(best, (qS - K) / W)
    return best


# ------------------------------------------------------------------ finite menus
def menu_frontier(pool, q, points, mode='strict', kappa=KAPPA, tol_tie=1e-9):
    """points: [(a, b)] types of the menu. Returns (kept pool, stats). 'strict' = K*(Theta_fin); 'lex' = K^lex(Theta_fin).
    stats: kept, max_per_bundle (largest number of kept routes in one bundle), tie_bundles (bundles in which >= 2 routes of
    the bundle share the minimal cost of the bundle at some menu type), tie_sub_bundles (bundles whose best route ties, within
    tol_tie, with the best option of a smaller bundle or idle at some menu type)."""
    accepted = {}                                    # bundle -> [(L, W, omega)]
    kept = {}
    st = dict(routes=0, kept=0, tie_bundles=0, tie_sub_bundles=0, max_per_bundle=0)
    rank = {S: k for k, S in enumerate(sorted(pool, key=lambda S: sorted(S)))}
    for S in sorted(pool, key=lambda S: (len(S), sorted(S))):
        rts = pool[S]
        n = len(rts)
        st['routes'] += n
        L = np.array([K / kappa for (K, W) in rts])
        W = np.array([W for (K, W) in rts])
        qS = sum(q[o] for o in S)
        # options of smaller bundles: idle first, then the accepted routes of the proper sub-bundles
        oL, oW, oq, osz, oom = [0.0], [0.0], [qS], [0], [(-1, 0)]
        for r in range(1, len(S)):
            for T in itertools.combinations(sorted(S), r):
                T = frozenset(T)
                for (L2, W2, om) in accepted.get(T, []):
                    oL.append(L2)
                    oW.append(W2)
                    oq.append(qS - sum(q[o] for o in T))
                    osz.append(len(T))
                    oom.append(om)
        oL, oW, oq, osz = np.array(oL), np.array(oW), np.array(oq), np.array(osz)
        keep = set()
        keep_D = set()          # strict mode: routes kept as OPTIONS for larger bundles = not strictly beaten (mu >= -tol) at some type
        tied = tied_sub = False
        for (a, b) in points:
            c = a * L + b * W                                         # cost of the routes of the bundle
            co = a * oL + b * oW + oq                                 # cost of the options of smaller bundles (+ FD for the rest)
            cmin_o = co.min()
            cmin = c.min()
            if (c <= cmin + tol_tie).sum() >= 2:
                tied = True
            if abs(cmin - cmin_o) <= tol_tie:
                tied_sub = True
            if mode == 'strict':
                if n >= 2:
                    srt = np.partition(c, 1)[:2]                      # two smallest costs, to get min over j != i
                    srt = np.sort(srt)
                for i in range(n):
                    if n == 1:
                        other = np.inf
                    else:
                        other = srt[1] if c[i] <= srt[0] else srt[0]
                    mu = min(other, cmin_o) - c[i]
                    if mu > EPS:                                       # mu_r(theta) > eps: r is in K*(Theta_fin)
                        keep.add(i)
                    if mu >= -tol_tie:                                 # not strictly beaten: still an option for larger bundles
                        keep_D.add(i)                                  # (two tied twins must both stay in D(r), else r is over-kept)
            else:
                # smallest key (cost, |S_v|, omega) over all options for S: an option of a smaller bundle wins any tie
                if cmin_o <= cmin + tol_tie:
                    continue                                          # idle / a sub-bundle route is at least as good
                i = int(np.nonzero(c <= cmin + tol_tie)[0][0])        # omega-first among the routes of the bundle
                keep.add(i)
        st['tie_bundles'] += 1 if tied else 0
        st['tie_sub_bundles'] += 1 if tied_sub else 0
        if mode != 'strict':
            keep_D = keep
        if keep:
            order = sorted(keep)
            kept[S] = [rts[i] for i in order]
            st['kept'] += len(order)
            st['max_per_bundle'] = max(st['max_per_bundle'], len(order))
        if keep_D:
            accepted[S] = [(rts[i][0] / kappa, rts[i][1], (rank[S], i)) for i in sorted(keep_D)]
    return kept, st


def menu_frontier_full_D(pool, q, points, mode='lex', kappa=KAPPA, tol_tie=1e-9):
    """Reference implementation of K^lex / K*(Theta_fin) with the options taken from ALL routes of R (no in-loop pruning),
    key by key (cost, |S_v|, omega). Slow; for tests."""
    rank = {S: k for k, S in enumerate(sorted(pool, key=lambda S: sorted(S)))}
    kept = {}
    for S, rts in pool.items():
        qS = sum(q[o] for o in S)
        for i, (K, W) in enumerate(rts):
            win = False
            for (a, b) in points:
                opts = [(qS, 0, (-1, 0), None)]
                for T, rt2 in pool.items():
                    if T <= S:
                        for j, (K2, W2) in enumerate(rt2):
                            opts.append((a * K2 / kappa + b * W2 + sum(q[o] for o in S - T), len(T), (rank[T], j), (T, j)))
                if mode == 'strict':
                    me = a * K / kappa + b * W
                    others = [o[0] for o in opts if o[3] != (S, i)]
                    if me < min(others) - EPS:
                        win = True
                else:
                    cmin = min(o[0] for o in opts)
                    ties = [o for o in opts if o[0] <= cmin + tol_tie]
                    w = min(ties, key=lambda o: (o[1], o[2]))
                    if w[3] == (S, i):
                        win = True
                if win:
                    break
            if win:
                kept.setdefault(S, []).append((K, W))
    return kept
